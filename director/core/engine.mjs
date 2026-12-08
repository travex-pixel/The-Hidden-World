// The DIRECTOR engine: a resumable state machine. After every stage it writes
// job.json and (optionally) a git checkpoint, so a fresh container can resume
// from the last completed stage without repeating expensive work.
import { STAGES, stageDef, nextStage } from './lifecycle.mjs';
import { checkpoint } from './persist.mjs';
import { appendFileSync } from 'node:fs';
import { join } from 'node:path';
import { memoryRoot } from './store.mjs';

export class Engine {
  static STAGE_CONTRACTS = STAGES;
  constructor({ store, adapter, reasoner, config, tools, memory, log = () => {} }) {
    Object.assign(this, { store, adapter, reasoner, config, tools, memory, out: log });
  }

  async run(jobId, { maxSteps } = {}) {
    const release = this.store.lock(jobId);
    try { return await this.#loop(jobId, maxSteps ?? this.config.limits.maxStepsPerRun); }
    finally { release(); }
  }

  async #loop(jobId, maxSteps) {
    let job = this.store.get(jobId);
    if (['approved', 'cancelled'].includes(job.status)) return job;
    if (job.status === 'awaiting_approval' || job.status === 'escalated' || job.status === 'failed') return job;
    job.status = 'running'; this.store.save(job);
    this.#recover(job);
    let steps = 0;
    while (true) {
      if (this.store.cancelRequested(job.id)) {
        job.status = 'cancelled'; this.store.log(job.id, { type: 'cancelled', stage: job.stage }); this.store.clearCancel(job.id);
        break;
      }
      if (steps >= maxSteps) { job.status = 'paused'; this.store.log(job.id, { type: 'step_limit', steps }); break; }
      const stage = job.pendingCorrection ? 'correction' : nextStage(job);
      if (!stage) break;
      if (stage === 'approval') {
        job.stage = 'approval'; job.status = 'awaiting_approval';
        job.stages.approval = { status: 'waiting', since: new Date().toISOString() };
        this.store.log(job.id, { type: 'awaiting_approval' });
        this.out(`⏸  ${job.id}: stopped at the human approval gate`);
        break;
      }
      steps++; job.steps++;
      job.stage = stage; this.store.save(job);
      const outcome = await this.#runStage(job, stage);
      this.store.save(job);
      if (outcome === 'stop') break;
      await this.#checkpoint(job, `${stage}`);
    }
    this.store.save(job);
    if (['awaiting_approval', 'escalated', 'failed', 'cancelled'].includes(job.status)) {
      appendFileSync(join(memoryRoot(), 'history.jsonl'), JSON.stringify({ at: new Date().toISOString(), job: job.id, adapter: job.adapter, target: job.target, status: job.status,
        quality: job.quality || null, corrections: (job.corrections || []).length, reasonerCalls: job.usage.reasonerCalls, fixtures: (job.fixtures || []).length, video: job.artifacts?.render?.sha256 || null }) + '\n');
    }
    await this.#checkpoint(job, `run ended: ${job.status}`);
    return job;
  }

  async #runStage(job, stage) {
    const def = stageDef(stage);
    const st = (job.stages[stage] ||= { status: 'pending', attempts: 0 });
    // A new pass over a stage (new correction cycle, invalidated by a correction
    // or by recovery) gets a fresh retry allowance; an interrupted attempt counts.
    if (stage === 'correction' || ['invalidated', 'done', 'failed_qa', 'needs_correction'].includes(st.status)) st.attempts = 0;
    const maxAttempts = 1 + (stage === 'correction' ? 0 : Math.min(def.retries, this.config.limits.maxStageRetries));
    while (st.attempts < maxAttempts) {
      st.attempts++; st.status = 'running'; st.startedAt = new Date().toISOString();
      this.store.save(job);
      this.store.log(job.id, { type: 'stage_started', stage, attempt: st.attempts });
      this.out(`▶  ${stage} (attempt ${st.attempts}/${maxAttempts})`);
      let res;
      try { res = await this.adapter.stages[stage].call(this.adapter, { job, engine: this }); }
      catch (e) { res = { status: 'error', errors: [String(e.stack || e).slice(0, 1500)] }; }
      st.finishedAt = new Date().toISOString();
      st.result = summarize(res);
      this.store.log(job.id, { type: 'stage_finished', stage, status: res.status, errors: res.errors || [], evidence: (res.evidence || []).slice(0, 20) });
      this.out(`   → ${res.status}${res.errors?.length ? ': ' + res.errors[0].slice(0, 200) : ''}`);
      if (res.status === 'ok') {
        st.status = 'done';
        if (res.outputs) st.outputs = res.outputs;
        if (res.next === 'correction') { job.pendingCorrection = res.findings; st.status = 'needs_correction'; }
        this.store.save(job); return 'continue';
      }
      if (res.status === 'qa_failed') {
        st.status = 'failed_qa'; st.outputs = res.outputs;
        const kind = (res.findings || []).every((f) => f.kind === 'editorial') ? 'editorial' : 'technical';
        const used = (job.cycles ||= { technical: 0, editorial: 0 })[kind];
        if (used >= this.config.limits.maxCorrectionCycles + ((job.extraCycles || {})[kind] || 0)) {
          if (kind === 'editorial') return this.#editorialHandoff(job, `editorial score still below target after ${used} editorial correction cycle(s)`);
          st.status = 'failed_qa';
          return this.#escalate(job, `${kind} QA still failing after ${used} ${kind} correction cycle(s)`, res);
        }
        job.pendingCorrection = res.findings; this.store.save(job); return 'continue';
      }
      if (res.status === 'escalate') {
        if (stage === 'correction' && (res.findings || []).length && res.findings.every((f) => f.kind === 'editorial')) { st.status = 'done'; return this.#editorialHandoff(job, res.reason || 'no further editorial correction proposed'); }
        st.status = 'escalated'; return this.#escalate(job, res.reason || 'adapter requested human review', res);
      }
      if (['invalid', 'invalid_arguments', 'invalid_tool', 'blocked', 'missing_credentials', 'unavailable', 'budget_exceeded'].includes(res.status)) {
        st.status = 'failed'; break; // hard gates: retrying cannot help
      }
      st.status = 'failed';
      this.store.save(job);
    }
    job.status = 'failed'; job.failure = { stage, result: st.result };
    this.store.save(job);
    this.store.log(job.id, { type: 'job_failed', stage });
    return 'stop';
  }

  /** Editorial target missed after the allowed cycles: technical gates have passed,
   *  so package it and hand the editorial call to the human at the approval gate. */
  #editorialHandoff(job, reason) {
    job.pendingCorrection = null;
    job.stages.qa = { ...(job.stages.qa || {}), status: 'done', editorialHandoff: reason };
    job.quality = { ...(job.quality || {}), needsHumanReview: true, editorialHandoff: reason };
    this.store.save(job); this.store.log(job.id, { type: 'editorial_handoff', reason });
    this.out(`⚑  ${reason}: packaging for human editorial review (not recommended for publication)`);
    return 'continue';
  }

  #escalate(job, reason, res) {
    job.status = 'escalated'; job.escalation = { reason, at: new Date().toISOString(), findings: res.findings || null };
    this.store.save(job); this.store.log(job.id, { type: 'escalated', reason });
    this.out(`⚠  escalated for human review: ${reason}`);
    return 'stop';
  }

  /** On resume, re-verify artifacts of completed stages; invalidate what is missing. */
  #recover(job) {
    const problems = this.adapter.verifyArtifacts ? this.adapter.verifyArtifacts(job) : [];
    for (const p of problems) {
      for (const s of p.invalidate) if (job.stages[s]?.status === 'done') {
        job.stages[s].status = 'invalidated'; job.stages[s].invalidatedBecause = p.reason;
      }
      this.store.log(job.id, { type: 'recovery_invalidated', reason: p.reason, stages: p.invalidate });
      this.out(`↺  recovery: ${p.reason} → redo ${p.invalidate.join(', ')}`);
    }
    // A stage left 'running' means the previous process died mid-stage.
    for (const [id, st] of Object.entries(job.stages)) if (st.status === 'running') {
      st.status = 'interrupted'; this.store.log(job.id, { type: 'recovery_interrupted_stage', stage: id });
      this.out(`↺  recovery: stage ${id} was interrupted; it will be re-run`);
    }
    this.store.save(job);
  }

  /** Account a reasoner call against the job; enforce limits. */
  async ask(job, req) {
    const fresh = job; // single in-memory job object owned by this run
    if (fresh.usage.reasonerCalls >= this.config.limits.maxReasonerCallsPerJob)
      return { status: 'budget_exceeded', errors: [`maxReasonerCallsPerJob (${this.config.limits.maxReasonerCallsPerJob}) reached`] };
    const res = await this.reasoner.ask(req);
    const u = res.usage || {};
    fresh.usage.reasonerCalls++;
    fresh.usage.inputTokens += u.inputTokens || 0; fresh.usage.outputTokens += u.outputTokens || 0;
    fresh.usage.notionalUsd = +(fresh.usage.notionalUsd + (u.notionalUsd || 0)).toFixed(4);
    fresh.usage.extraSpendUsd = +(fresh.usage.extraSpendUsd + (u.extraSpendUsd || 0)).toFixed(4);
    fresh.decisions.push({ at: new Date().toISOString(), role: req.role, purpose: req.purpose, backend: res.backend, model: res.model, status: res.status });
    if (fresh.usage.extraSpendUsd > this.config.spending.extraSpendLimitUsd) {
      this.store.save(fresh);
      return { status: 'budget_exceeded', errors: ['extra spend limit exceeded'] };
    }
    this.store.save(fresh);
    this.store.log(job.id, { type: 'reasoner_call', role: req.role, purpose: req.purpose, backend: res.backend, model: res.model, status: res.status, usage: u, errors: res.errors });
    return res;
  }

  async #checkpoint(job, label) {
    if (!this.config.persistence.gitCheckpoint) return;
    const r = await checkpoint(job, label, this.config, this.store.dir(job.id));
    // Recorded outside git (checkpoints.jsonl is ignored) so a checkpoint never
    // leaves its own job folder dirty and containers never conflict on it.
    this.store.logCheckpoint(job.id, { label, ...r });
    if (r.status !== 'ok' && r.status !== 'nothing_to_commit') this.out(`   checkpoint: ${r.status} ${r.detail || ''}`);
  }
}

function summarize(res) {
  return { status: res.status, errors: (res.errors || []).slice(0, 10), summary: res.summary || null };
}
