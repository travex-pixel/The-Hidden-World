#!/usr/bin/env node
// DIRECTOR command line. Every command prints a short human summary; add
// --json for machine-readable output (for a future control-centre UI).
import { JobStore, TERMINAL } from '../core/store.mjs';
import { loadConfig } from '../core/config.mjs';
import { Engine } from '../core/engine.mjs';
import { STAGES } from '../core/lifecycle.mjs';
import { makeReasoner } from '../reasoners/index.mjs';
import { loadAdapter, ADAPTERS, PLANNED } from '../adapters/index.mjs';
import { checkpoint } from '../core/persist.mjs';
import { readFileSync, existsSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const HELP = `DIRECTOR - autonomous production orchestrator

  director produce <episode> [--objective "..."] [--quality preview|final] [--seed-defect <scene>] [--no-editorial-gate] [--max-steps N] [--force]
        Create a production job for an existing episode and run it to the approval gate.
  director autopilot           One unattended tick: resume unfinished jobs, else start the next queued item (director/queue.json).
  director resume [<job>]      Continue a job (default: every unfinished job) from its last checkpoint.
  director status [<job>]      Show jobs, or one job's stages, QA and next action.
  director log <job>           Show a job's event log.
  director cancel <job>        Ask a running job to stop at the next stage boundary.
  director approve <job> --by <name> [--note "..."]   Record human approval (does NOT upload).
  director reject <job> --by <name> --note "..."      Record rejection.
  director retry <job>         Re-attempt the failed stage of a failed job.
  director resolve <job> --by <name> --decision accept-editorial|retry-editorial|retry-technical [--note ...]
        Settle an escalated job (accept-editorial: package despite the score; never skips technical gates).
  director adapters            List connected and planned production engines.
  director tools [<adapter>]   List structured tool contracts.
  director tool <adapter> <tool> '<json-args>'   Call one tool directly (validated).
  director doctor              Check runtime prerequisites.

  Options: --json  machine-readable output
           --reasoner claude-code|openworker|fixture  (fixture = canned test answers)`;

const argv = process.argv.slice(2);
const flags = {}; const pos = [];
for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  if (a.startsWith('--')) { const k = a.slice(2); const nxt = argv[i + 1]; if (nxt === undefined || nxt.startsWith('--')) flags[k] = true; else { flags[k] = nxt; i++; } }
  else pos.push(a);
}
if (flags.reasoner) process.env.DIRECTOR_REASONER = flags.reasoner;
const json = !!flags.json;
const say = (...x) => { if (!json) console.log(...x); };
const emit = (obj) => { if (json) console.log(JSON.stringify(obj, null, 2)); };

const config = loadConfig();
const store = new JobStore();

function engineFor(job) {
  const adapter = loadAdapter(job.adapter, { store, config });
  return new Engine({ store, adapter, reasoner: makeReasoner(config), config, log: say });
}

async function main() {
  const cmd = pos[0];
  switch (cmd) {
    case 'produce': {
      const episode = pos[1]; if (!episode) throw usage('produce needs an episode id');
      const fixtures = [];
      if (flags['seed-defect']) fixtures.push({ op: 'seed_blank_scene', args: { scene: flags['seed-defect'] }, label: 'DELIBERATELY SEEDED TEST DEFECT' });
      if (flags['seed-render-crash']) fixtures.push({ op: 'seed_render_crash', args: { scene: flags['seed-render-crash'] }, label: 'DELIBERATELY SEEDED TEST DEFECT' });
      if (flags['seed-schema-error']) fixtures.push({ op: 'seed_broken_schema', args: { scene: flags['seed-schema-error'] }, label: 'DELIBERATELY SEEDED TEST DEFECT' });
      loadAdapter('hidden-world', { store, config });
      const job = store.create({
        objective: flags.objective || `Produce ${episode} to publication-ready quality`, adapter: flags.adapter || 'hidden-world', target: episode, kind: 'produce-existing',
        options: { quality: flags.quality || 'preview', editorialGate: !flags['no-editorial-gate'], editorialReview: !flags['no-editorial-review'], ...(flags['render-timeout'] ? { renderTimeoutSec: Number(flags['render-timeout']) } : {}) },
        fixtures,
      }, { force: !!flags.force });
      say(`job ${job.id} created${fixtures.length ? ' (with labelled test fixtures)' : ''}`);
      const done = await engineFor(job).run(job.id, { maxSteps: flags['max-steps'] ? Number(flags['max-steps']) : undefined });
      report(done); return exitFor(done);
    }
    case 'resume': {
      const ids = pos[1] ? [pos[1]] : store.list().filter((j) => !TERMINAL.has(j.status)).map((j) => j.id);
      if (!ids.length) { say('nothing to resume'); emit({ resumed: [] }); return 0; }
      let code = 0;
      for (const id of ids) {
        const j = store.get(id);
        say(`resuming ${id} (status ${j.status}, next ${j.stage || '-'})`);
        const done = await engineFor(j).run(id, { maxSteps: flags['max-steps'] ? Number(flags['max-steps']) : undefined });
        report(done); code = Math.max(code, exitFor(done));
      }
      return code;
    }
    case 'autopilot': {
      // One unattended tick: resume unfinished work, else start the next queued item.
      // Safe to run from a cloud routine: duplicate and lock checks prevent overlap.
      const unfinished = store.list().filter((j) => !TERMINAL.has(j.status));
      const ran = [];
      for (const j of unfinished) {
        say(`autopilot: resuming ${j.id} (${j.status})`);
        try { ran.push(await engineFor(j).run(j.id, { maxSteps: flags['max-steps'] ? Number(flags['max-steps']) : undefined })); } catch (e) { if (e.code === 'JOB_LOCKED') say(`autopilot: ${j.id} is running elsewhere; skipped`); else throw e; }
      }
      if (!ran.length) {
        const qf = process.env.DIRECTOR_QUEUE_FILE || join(process.cwd(), 'director', 'queue.json');
        const q = existsSync(qf) ? JSON.parse(readFileSync(qf, 'utf8')) : { items: [] };
        const item = q.items.find((i) => i.status === 'queued');
        if (!item) { say('autopilot: nothing to do (no unfinished jobs, queue empty)'); emit({ ran: [] }); return 0; }
        const job = store.create({ objective: item.objective || `Produce ${item.episode}`, adapter: item.adapter || 'hidden-world', target: item.episode, kind: 'produce-existing',
          options: { quality: item.quality || 'preview', editorialGate: item.editorialGate !== false, editorialReview: true } });
        item.status = 'started'; item.job = job.id; item.startedAt = new Date().toISOString();
        writeFileSync(qf, JSON.stringify(q, null, 2) + '\n');
        say(`autopilot: started queue item ${item.id} as job ${job.id}`);
        const done = await engineFor(job).run(job.id, { maxSteps: flags['max-steps'] ? Number(flags['max-steps']) : undefined });
        item.status = done.status === 'awaiting_approval' ? 'awaiting_approval' : done.status; writeFileSync(qf, JSON.stringify(q, null, 2) + '\n');
        if (config.persistence.gitCheckpoint) await checkpoint(done, 'autopilot queue update', config, store.dir(done.id));
        ran.push(done);
      }
      { // keep queue entries in step with their jobs
        const qf = process.env.DIRECTOR_QUEUE_FILE || join(process.cwd(), 'director', 'queue.json');
        if (existsSync(qf)) { const q = JSON.parse(readFileSync(qf, 'utf8')); let dirty = false;
          for (const j of ran) for (const it of q.items) if (it.job === j.id && it.status !== j.status) { it.status = j.status; dirty = true; }
          if (dirty) { writeFileSync(qf, JSON.stringify(q, null, 2) + '\n'); if (config.persistence.gitCheckpoint && ran[0]) await checkpoint(ran[0], 'autopilot queue sync', config, store.dir(ran[0].id)); } }
      }
      for (const j of ran) report(j);
      emit(ran.map(brief));
      return Math.max(0, ...ran.map(exitFor));
    }
    case 'status': {
      if (pos[1]) { const j = store.get(pos[1]); emit(j); report(j, true); return 0; }
      const jobs = store.list(); emit(jobs.map(brief));
      if (!jobs.length) say('no jobs yet');
      for (const j of jobs) say(`${j.id}  ${pad(j.status, 18)} stage=${j.stage || '-'}  score=${j.quality?.editorialScore ?? '-'}  ${j.objective}`);
      return 0;
    }
    case 'log': { const ev = store.events(pos[1]); emit(ev); for (const e of ev) say(`${e.at}  ${e.type}${e.stage ? ' ' + e.stage : ''}${e.status ? ' → ' + e.status : ''}${e.errors?.length ? '  ' + e.errors[0].slice(0, 120) : ''}`); return 0; }
    case 'cancel': { store.requestCancel(pos[1]); const j = store.get(pos[1]); if (!['running'].includes(j.status) && !TERMINAL.has(j.status)) { j.status = 'cancelled'; store.save(j); store.clearCancel(j.id); } say(`cancel requested for ${pos[1]}`); return 0; }
    case 'approve': case 'reject': {
      const j = store.get(pos[1]);
      if (!flags.by || flags.by === true) throw usage(`${cmd} needs --by <your name>`);
      if (cmd === 'approve' && j.status !== 'awaiting_approval') throw usage(`job is ${j.status}; only jobs awaiting approval can be approved`);
      if (cmd === 'approve' && !j.quality?.technicalPass) throw usage('technical QA has not passed; approval refused');
      j.approval = { decision: cmd === 'approve' ? 'approved' : 'rejected', by: String(flags.by), note: flags.note || null, at: new Date().toISOString(), video: j.artifacts.render?.sha256 };
      j.status = cmd === 'approve' ? 'approved' : 'escalated';
      j.stages.approval = { status: cmd === 'approve' ? 'done' : 'rejected', at: j.approval.at };
      store.save(j); store.log(j.id, { type: cmd === 'approve' ? 'approved' : 'rejected', by: j.approval.by, note: j.approval.note });
      if (config.persistence.gitCheckpoint) await checkpoint(j, cmd, config, store.dir(j.id));
      say(`${cmd}d by ${j.approval.by}. ${cmd === 'approve' ? 'Nothing was uploaded: publishing stays a separate, manual step (upload-youtube workflow).' : ''}`);
      return 0;
    }
    case 'retry': {
      // Give a failed job one more attempt at its failed stage (e.g. after a fix).
      const j = store.get(pos[1]);
      if (j.status !== 'failed') throw usage(`job is ${j.status}; only failed jobs can be retried`);
      const st = j.failure?.stage; if (st && j.stages[st]) j.stages[st] = { status: 'invalidated', attempts: 0, retriedAt: new Date().toISOString() };
      (j.retries ||= []).push({ stage: st, at: new Date().toISOString(), by: flags.by || 'operator' });
      delete j.failure; j.status = 'paused'; store.save(j); store.log(j.id, { type: 'retry', stage: st });
      say(`job ${j.id} will retry ${st}; run  director resume ${j.id}`); return 0;
    }
    case 'resolve': {
      // Human resolution of an escalated job. Never approves publication.
      const j = store.get(pos[1]);
      if (j.status !== 'escalated') throw usage(`job is ${j.status}; only escalated jobs can be resolved`);
      if (!flags.by || flags.by === true) throw usage('resolve needs --by <your name>');
      const decision = flags.decision;
      const record = { by: String(flags.by), decision, note: flags.note || null, at: new Date().toISOString(), scoreAtDecision: j.quality?.editorialScore ?? null };
      if (decision === 'accept-editorial') {
        if (!j.quality?.technicalPass) throw usage('technical QA has not passed: an editorial override cannot skip a technical defect');
        j.editorialOverride = record; j.pendingCorrection = null;
        j.stages.qa = { ...(j.stages.qa || {}), status: 'done', override: record };
        delete j.stages.correction;
      } else if (decision === 'retry-editorial' || decision === 'retry-technical') {
        const k = decision.split('-')[1]; (j.extraCycles ||= {})[k] = ((j.extraCycles || {})[k] || 0) + 1;
        j.stages.qa = { status: 'invalidated', attempts: 0 }; delete j.stages.correction; j.pendingCorrection = null;
      } else throw usage('--decision must be accept-editorial, retry-editorial or retry-technical');
      (j.resolutions ||= []).push(record); j.status = 'paused'; delete j.escalation;
      store.save(j); store.log(j.id, { type: 'resolved', ...record });
      say(`recorded ${decision} by ${record.by}; run  director resume ${j.id}`);
      return 0;
    }
    case 'adapters': emit({ connected: Object.fromEntries(Object.entries(ADAPTERS).map(([k, m]) => [k, m.descriptor])), planned: PLANNED });
      for (const [k, m] of Object.entries(ADAPTERS)) say(`✓ ${k}: ${m.descriptor.title}`);
      for (const [k, p] of Object.entries(PLANNED)) say(`· ${k}: ${p.status}${p.branch ? ` (${p.branch})` : ''}${p.note ? ' - ' + p.note : ''}`);
      return 0;
    case 'tools': { const a = loadAdapter(pos[1] || 'hidden-world', { store, config }); const d = a.tools.describe(); emit(d); for (const t of d) say(`${t.name}  [${t.sideEffects}]  ${t.description}`); return 0; }
    case 'tool': {
      const a = loadAdapter(pos[1], { store, config });
      let args; try { args = JSON.parse(pos[3] || '{}'); } catch { throw usage('tool arguments must be JSON'); }
      const r = await a.tools.call(pos[2], args); console.log(JSON.stringify(r, null, 2)); return r.ok ? 0 : 1;
    }
    case 'doctor': return doctor();
    case 'stages': emit(STAGES); for (const s of STAGES) say(`${pad(s.id, 11)} ${s.title}: done when ${s.done}; fails when ${s.fails}; retries ${s.retries}`); return 0;
    default: console.log(HELP); return cmd ? 2 : 0;
  }
}

function brief(j) { return { id: j.id, status: j.status, stage: j.stage, objective: j.objective, quality: j.quality || null, updatedAt: j.updatedAt }; }
function pad(s, n) { return String(s).padEnd(n); }
function exitFor(j) { return { awaiting_approval: 0, approved: 0, paused: 0, escalated: 3, failed: 4, cancelled: 5 }[j.status] ?? 0; }
function usage(m) { const e = new Error(m); e.code = 'USAGE'; return e; }

function report(j, full = false) {
  if (json && !full) { emit(brief(j)); return; }
  if (json) return;
  say(`\n${j.id}: ${j.status.toUpperCase()}${j.stage ? ` (stage ${j.stage})` : ''}`);
  for (const s of STAGES) { const st = j.stages[s.id]; if (st) say(`  ${pad(s.id, 11)} ${pad(st.status, 16)} ${st.result?.summary || st.result?.errors?.[0]?.slice(0, 140) || ''}`); }
  if (j.quality) say(`  quality: technical ${j.quality.technicalPass ? 'PASS' : 'FAIL'}, editorial ${j.quality.editorialScore ?? 'n/a'}/100${j.quality.unassessed?.length ? `, unassessed: ${j.quality.unassessed.join(', ')}` : ''}${j.quality.needsHumanReview ? ' (human review needed)' : ''}`);
  if (j.corrections?.length) say(`  corrections: ${j.corrections.map((c) => `#${c.cycle} ${c.operations.join(' + ')} → ${c.verdict || 'pending'}`).join('; ')}`);
  say(`  usage: ${j.usage.reasonerCalls} reasoner calls, ${j.usage.outputTokens} output tokens, extra spend $${j.usage.extraSpendUsd}`);
  if (j.artifacts?.render) say(`  render: ${j.artifacts.render.mp4}`);
  if (j.artifacts?.package) say(`  package: ${j.artifacts.package}`);
  if (j.escalation) say(`  ESCALATED: ${j.escalation.reason}`);
  if (j.failure) say(`  FAILED at ${j.failure.stage}: ${j.failure.result?.errors?.[0] || ''}`);
  if (j.status === 'awaiting_approval') say(`  next: review the package, then  director approve ${j.id} --by <name>`);
}

async function doctor() {
  const { execFileSync } = await import('node:child_process');
  const chk = (name, fn) => { try { const v = fn(); say(`✓ ${name}${v ? ': ' + v : ''}`); return { name, ok: true, detail: v || null }; } catch (e) { say(`✗ ${name}: ${String(e.message).split('\n')[0]}`); return { name, ok: false, detail: String(e.message).split('\n')[0] }; } };
  const out = [
    chk('node', () => process.version),
    chk('python3 + pipeline deps', () => execFileSync('python3', ['-c', 'import numpy, PIL, piper; print("ok")'], { stdio: 'pipe' }).toString().trim()),
    chk('ffmpeg', () => execFileSync('ffmpeg', ['-version']).toString().split('\n')[0]),
    chk('playwright (repo)', () => execFileSync('node', ['-e', "console.log(require('playwright/package.json').version)"], { cwd: join(process.cwd()), stdio: 'pipe' }).toString().trim()),
    chk('claude CLI (reasoner)', () => execFileSync('claude', ['--version']).toString().trim()),
    chk('reasoner backend', () => config.reasoner.backend),
    chk('extra spend limit', () => `$${config.spending.extraSpendLimitUsd} (paid API ${config.spending.allowPaidApi ? 'allowed' : 'refused'})`),
    chk('OpenWorker SDK', () => { const p = join(process.cwd(), 'director', 'node_modules', '@openworkerai', 'harness-sdk', 'package.json'); if (!existsSync(p)) throw new Error('not installed (optional; needs an API key to run)'); return JSON.parse(readFileSync(p, 'utf8')).version; }),
  ];
  emit(out);
  return 0;
}

main().then((code) => process.exit(code ?? 0)).catch((e) => {
  if (json) console.log(JSON.stringify({ error: e.message, code: e.code || 'ERROR', existing: e.existing }));
  else console.error(`error: ${e.message}`);
  process.exit(e.code === 'USAGE' ? 2 : e.code === 'DUPLICATE_JOB' ? 6 : e.code === 'JOB_LOCKED' ? 7 : 1);
});
