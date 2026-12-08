// Production adapter: THE HIDDEN WORLD (pipeline/ on this branch).
// Wraps the existing, unmodified engine. It never edits episodes/<id>/: every
// job works on a copy in director/jobs/<job>/work/episode/.
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync, cpSync, copyFileSync, rmSync, statSync, appendFileSync } from 'node:fs';
import { join, relative } from 'node:path';
import { hostname } from 'node:os';
import { REPO_ROOT, DIRECTOR_ROOT, confine, assertId } from '../../core/paths.mjs';
import { sha256File, atomicWriteJson, memoryRoot } from '../../core/store.mjs';
import { ToolRegistry } from '../../core/tools.mjs';
import { OPERATIONS, applyOperation } from './operations.mjs';

const HERE = join(DIRECTOR_ROOT, 'adapters', 'hidden-world');
const RUNNER = join(HERE, 'runner.py');
const PRELOAD = join(HERE, 'pw-preload.mjs');

export const descriptor = {
  id: 'hidden-world',
  title: 'The Hidden World / Dark Psychology / FIVE MESSAGES shorts',
  formats: ['vertical short 9:16, 30-75 s', 'templates: hidden-mechanism, cascade, counterintuitive-truth, thriller'],
  requiredInputs: ['episodes/<id>/episode.json', 'episodes/<id>/research.md', 'renderer/scenes/<id>.js', 'characters/<who>.json for dialogue'],
  schema: 'pipeline/schema.py (validated through runner.py validate)',
  assets: ['Piper voices from github.com/k2-fsa/sherpa-onnx releases (approved list in pipeline/voices.py)', 'optional art panels (art_manifest)'],
  validation: 'python director/adapters/hidden-world/runner.py validate <dir>',
  render: 'python director/adapters/hidden-world/runner.py build <dir> --out <dir> --quality preview|final [--reuse-video]',
  outputs: ['<out>/<id>.mp4', 'verify.json', 'contact_sheet.png', 'script.md', 'timeline.json'],
  qa: ['pipeline/verify.py (12 checks)', 'runner.py extra-qa: black stretches, frozen stretches, caption length', 'independent editorial review (reviewer role, sees contact sheet)'],
  corrections: Object.keys(OPERATIONS),
  runtime: ['python3 + requirements.txt', 'ffmpeg', 'node 20+ with playwright 1.56.1 (npm install --no-save playwright@1.56.1)', 'Chromium (set DIRECTOR_CHROMIUM_PATH if the pinned build is absent)'],
  limitations: ['The engine has no scene-range renderer: video changes re-render all frames (~70 s preview). Audio-only corrections reuse the silent video.'],
};

// Technical checks whose failure is a hard gate.
const CRITICAL = ['has_video_stream', 'has_audio_stream', 'decodes_without_errors', 'audio_not_silent', 'no_clipping', 'audio_video_duration_match', 'dimensions', 'fps'];

function sh(cmd, args, { timeoutSec = 600, env = {}, cwd = REPO_ROOT, logFile, pidFile } = {}) {
  return new Promise((resolve) => {
    // Own process group so a timeout kills the whole tree (python -> node -> chromium).
    const child = spawn(cmd, args, { cwd, env: { ...process.env, ...env }, stdio: ['ignore', 'pipe', 'pipe'], detached: true });
    if (pidFile && child.pid) writeFileSync(pidFile, JSON.stringify({ pgid: child.pid, host: hostname(), at: new Date().toISOString() }));
    const killGroup = (sig) => { try { process.kill(-child.pid, sig); } catch { /* already gone */ } };
    const onExit = () => killGroup('SIGTERM');
    process.once('exit', onExit);
    let out = '', err = '', timedOut = false;
    const t = setTimeout(() => { timedOut = true; killGroup('SIGTERM'); setTimeout(() => killGroup('SIGKILL'), 5000); }, timeoutSec * 1000);
    const onData = (buf, which) => { const s = buf.toString(); if (which === 'o') out += s; else err += s; if (logFile) appendFileSync(logFile, s); };
    child.stdout.on('data', (d) => onData(d, 'o'));
    child.stderr.on('data', (d) => onData(d, 'e'));
    const done = (r) => { clearTimeout(t); process.removeListener('exit', onExit); if (timedOut) killGroup('SIGKILL'); if (pidFile) rmSync(pidFile, { force: true }); resolve(r); };
    child.on('error', (e) => done({ code: -1, out, err: err + e.message, timedOut }));
    child.on('close', (code) => done({ code, out, err, timedOut }));
  });
}

/** Kill a render left running by a crashed DIRECTOR process (same machine only). */
function reapStaleRender(outDir) {
  const f = join(outDir, 'render.pid');
  if (!existsSync(f)) return null;
  try {
    const { pgid, host } = JSON.parse(readFileSync(f, 'utf8'));
    if (host === hostname()) { try { process.kill(-pgid, 'SIGKILL'); return pgid; } catch { /* not running */ } }
  } finally { rmSync(f, { force: true }); }
  return null;
}

function renderEnv() {
  const env = {};
  const chromium = process.env.DIRECTOR_CHROMIUM_PATH || (existsSync('/opt/pw-browsers/chromium') ? '/opt/pw-browsers/chromium' : '');
  if (chromium) { env.DIRECTOR_CHROMIUM_PATH = chromium; env.NODE_OPTIONS = `${process.env.NODE_OPTIONS || ''} --import=${PRELOAD}`.trim(); }
  return env;
}

const lastJson = (s) => { const lines = s.trim().split('\n').reverse(); for (const l of lines) { try { return JSON.parse(l); } catch { /* keep looking */ } } return null; };

export function createAdapter({ store, config }) {
  const workDir = (job) => join(store.dir(job.id), 'work', 'episode');
  const sourceDir = (id) => confine(`episodes/${assertId(id, 'episode id')}`);
  const rel = (p) => relative(REPO_ROOT, p);

  // ---------------- structured tools ----------------
  const tools = new ToolRegistry();
  tools.register({
    name: 'hw.inspect_episode', sideEffects: 'none',
    description: 'Inventory a source episode: scenes, dialogue/narration, claims, sources, required assets.',
    input: { type: 'object', properties: { episode: { type: 'string', pattern: '^[a-z0-9][a-z0-9._-]{0,79}$' } }, required: ['episode'], additionalProperties: false },
    output: { type: 'object', required: ['episode', 'scenes', 'missing'] },
    run: async ({ episode }) => inspect(episode),
  });
  tools.register({
    name: 'hw.validate', sideEffects: 'none',
    description: 'Validate an episode directory with pipeline/schema.py.',
    input: { type: 'object', properties: { dir: { type: 'string' } }, required: ['dir'], additionalProperties: false },
    output: { type: 'object', required: ['ok'] },
    run: async ({ dir }) => {
      const abs = confine(dir);
      const r = await sh('python3', [RUNNER, 'validate', abs], { timeoutSec: 120 });
      const j = lastJson(r.out);
      if (!j) return { status: 'error', errors: [r.err.slice(-800) || 'validator produced no output'] };
      return j.ok ? { data: j } : { status: 'invalid', data: j, errors: j.errors };
    },
  });
  tools.register({
    name: 'hw.render', sideEffects: 'writes render output directory',
    description: 'Render an episode directory with the unmodified pipeline. Returns MP4 path, checksum and verify report.',
    input: { type: 'object', properties: {
      dir: { type: 'string' }, out: { type: 'string' }, quality: { enum: ['preview', 'final'] },
      seed: { type: 'integer', minimum: 1, maximum: 999999 }, reuseVideo: { type: 'boolean' }, timeoutSec: { type: 'integer', minimum: 1, maximum: 7200 },
    }, required: ['dir', 'out', 'quality'], additionalProperties: false },
    output: { type: 'object', required: ['mp4', 'sha256', 'verify'] },
    run: async (a) => render(a),
  });
  tools.register({
    name: 'hw.technical_qa', sideEffects: 'none',
    description: 'Deterministic technical QA on a render: stock verify.json plus black/frozen/caption checks.',
    input: { type: 'object', properties: { dir: { type: 'string' }, out: { type: 'string' } }, required: ['dir', 'out'], additionalProperties: false },
    output: { type: 'object', required: ['findings', 'checks'] },
    run: async (a) => technicalQa(a),
  });
  tools.register({
    name: 'hw.apply_correction', sideEffects: 'edits the job working copy only',
    description: 'Apply one targeted correction operation to a job working copy.',
    input: { type: 'object', properties: { dir: { type: 'string' }, source: { type: 'string' }, op: { enum: Object.keys(OPERATIONS) }, args: { type: 'object' } }, required: ['dir', 'op', 'args'], additionalProperties: false },
    output: { type: 'object', required: ['op', 'changed', 'scope'] },
    run: async ({ dir, source, op, args }) => applyOperation(confine(dir), source ? confine(source) : null, op, args),
  });
  tools.register({
    name: 'hw.extract_frame', sideEffects: 'writes one PNG',
    description: 'Extract a single frame (e.g. a thumbnail candidate) from a render.',
    input: { type: 'object', properties: { mp4: { type: 'string' }, at: { type: 'number', minimum: 0, maximum: 600 }, png: { type: 'string', pattern: '\\.png$' } }, required: ['mp4', 'at', 'png'], additionalProperties: false },
    output: { type: 'object', required: ['png'] },
    run: async ({ mp4, at, png }) => {
      const r = await sh('ffmpeg', ['-v', 'error', '-y', '-ss', String(at), '-i', confine(mp4), '-frames:v', '1', confine(png)], { timeoutSec: 60 });
      return r.code === 0 ? { data: { png }, artifacts: [png] } : { status: 'error', errors: [r.err.slice(-500)] };
    },
  });

  function inspect(episode) {
    const dir = sourceDir(episode);
    if (!existsSync(join(dir, 'episode.json'))) return { status: 'invalid', errors: [`episode not found: episodes/${episode}/episode.json`] };
    let ep;
    try { ep = JSON.parse(readFileSync(join(dir, 'episode.json'), 'utf8')); } catch (e) { return { status: 'invalid', errors: [`episode.json is not valid JSON: ${e.message}`] }; }
    const missing = [];
    if (!existsSync(join(dir, 'research.md'))) missing.push(`episodes/${episode}/research.md`);
    if (!existsSync(join(REPO_ROOT, 'renderer', 'scenes', `${ep.id}.js`))) missing.push(`renderer/scenes/${ep.id}.js`);
    const who = new Set([...(ep.cast || []), ...(ep.scenes || []).flatMap((s) => (s.lines || []).map((l) => l.who))]);
    for (const w of who) if (!existsSync(join(REPO_ROOT, 'characters', `${w}.json`))) missing.push(`characters/${w}.json`);
    if (ep.visual_mode === 'art' && ep.art_manifest && !existsSync(join(REPO_ROOT, ep.art_manifest))) missing.push(ep.art_manifest);
    const scenes = (ep.scenes || []).map((s) => ({
      id: s.id, kind: s.scene, minDuration: s.min_duration, caption: s.caption || null,
      narration: s.narration || null, lines: (s.lines || []).map((l) => `${l.who}: ${l.text}`), silent: !!s.silent,
    }));
    return { data: {
      episode, id: ep.id, title: ep.title, series: ep.series || null, template: ep.template, centralQuestion: ep.central_question,
      targetDuration: ep.target_duration_seconds, fictionNotice: ep.fiction_notice || null,
      scenes, claims: (ep.claims || []).length, sources: (ep.sources || []).map((s) => ({ id: s.id, title: s.title || s.name || null, url: s.url || null })),
      missing, performanceData: 'none available in repository (no analytics connected)',
    }, evidence: [`${scenes.length} scenes`, `${missing.length} missing assets`] };
  }

  async function render({ dir, out, quality, seed = 1, reuseVideo = false, timeoutSec }) {
    const absDir = confine(dir), absOut = confine(out);
    mkdirSync(absOut, { recursive: true });
    const reaped = reapStaleRender(absOut);
    const logFile = join(absOut, 'render.log');
    writeFileSync(logFile, reaped ? `[director] killed stale render process group ${reaped} left by an interrupted run\n` : '');
    const args = [RUNNER, 'build', absDir, '--out', absOut, '--quality', quality, '--seed', String(seed)];
    if (reuseVideo) args.push('--reuse-video');
    const r = await sh('python3', args, { timeoutSec: timeoutSec || config.limits.renderTimeoutSec, env: renderEnv(), logFile, pidFile: join(absOut, 'render.pid') });
    if (r.timedOut) { const e = new Error(`render exceeded ${timeoutSec || config.limits.renderTimeoutSec}s`); e.code = 'TIMEOUT'; throw e; }
    const tail = (r.out + r.err).split('\n').filter(Boolean).slice(-12);
    const ep = JSON.parse(readFileSync(join(absDir, 'episode.json'), 'utf8'));
    const mp4 = join(absOut, `${ep.id}.mp4`);
    const codeMeaning = { 2: ['invalid', 'schema error'], 3: ['invalid', 'duration outside target range'], 4: ['invalid', 'missing art or scene renderer'], 5: ['error', 'frame rendering failed'] }[r.code];
    if (codeMeaning) return { status: codeMeaning[0], errors: [`exit ${r.code}: ${codeMeaning[1]}`, ...tail.slice(-4)], evidence: [`log: ${rel(logFile)}`] };
    if (!existsSync(mp4) || !existsSync(join(absOut, 'verify.json'))) return { status: 'error', errors: [`exit ${r.code}: no MP4/verify.json produced`, ...tail.slice(-4)] };
    const verify = JSON.parse(readFileSync(join(absOut, 'verify.json'), 'utf8'));
    return {
      data: { mp4: rel(mp4), sha256: sha256File(mp4), bytes: statSync(mp4).size, verify, contactSheet: rel(join(absOut, 'contact_sheet.png')), script: rel(join(absOut, 'script.md')), timeline: rel(join(absOut, 'timeline.json')), exitCode: r.code },
      artifacts: [rel(mp4)], evidence: [`duration ${verify.duration}s`, `verify all_passed=${verify.all_passed}`, `log: ${rel(logFile)}`],
    };
  }

  async function technicalQa({ dir, out }) {
    const absDir = confine(dir), absOut = confine(out);
    const ep = JSON.parse(readFileSync(join(absDir, 'episode.json'), 'utf8'));
    const verify = JSON.parse(readFileSync(join(absOut, 'verify.json'), 'utf8'));
    const r = await sh('python3', [RUNNER, 'extra-qa', join(absOut, `${ep.id}.mp4`), absDir, join(absOut, 'timeline.json')], { timeoutSec: 300 });
    const extra = lastJson(r.out);
    if (!extra || extra.error) return { status: 'error', errors: [extra?.error || r.err.slice(-500)] };
    const findings = [];
    for (const [k, v] of Object.entries(verify.checks)) if (!v) findings.push({ id: `verify.${k}`, kind: 'technical', severity: CRITICAL.includes(k) ? 'critical' : 'major', scene: null, evidence: `verify.json ${k}=false` });
    for (const b of extra.unexpected_black) findings.push({ id: 'black_frames', kind: 'technical', severity: 'critical', scene: b.scene, evidence: `black ${b.start.toFixed(2)}-${b.end.toFixed(2)}s (${b.duration.toFixed(2)}s)` });
    for (const f of extra.frozen_segments) findings.push({ id: 'frozen_frames', kind: 'technical', severity: 'critical', scene: f.scene, evidence: `no visual change for ${f.duration.toFixed(2)}s from ${f.start.toFixed(2)}s` });
    for (const c of extra.long_captions) findings.push({ id: 'caption_too_long', kind: 'technical', severity: 'major', scene: c.scene, evidence: `${c.chars} chars > 90` });
    return { data: { findings, checks: { ...verify.checks, no_unexpected_black: !extra.unexpected_black.length, no_frozen_stretches: !extra.frozen_segments.length, captions_within_limit: !extra.long_captions.length },
      measurements: { duration: verify.duration, meanVolumeDb: verify.mean_volume_db, maxVolumeDb: verify.max_volume_db, longSilences: verify.long_silences, sceneDurations: extra.scene_durations } },
      evidence: findings.map((f) => `${f.severity} ${f.id} ${f.scene || ''} ${f.evidence}`) };
  }

  // ---------------- lifecycle stage handlers ----------------
  const stages = {
    async objective({ job, engine }) {
      const insp = await tools.call('hw.inspect_episode', { episode: job.target });
      const res = await engine.ask(job, {
        role: 'director', purpose: 'production plan',
        task: 'Create a production plan for this objective using the adapter and stage contracts provided. Be concrete about what each stage must check for THIS episode. Do not invent capabilities the adapter does not list.',
        input: { objective: job.objective, adapter: descriptor, stages: engine.constructor.STAGE_CONTRACTS, episode: insp.data || { errors: insp.errors }, options: job.options },
        schema: { type: 'object', additionalProperties: false, required: ['summary', 'steps', 'risks', 'qaFocus'], properties: {
          summary: { type: 'string', maxLength: 1200 },
          steps: { type: 'array', maxItems: 12, items: { type: 'object', required: ['stage', 'intent'], additionalProperties: false, properties: { stage: { type: 'string' }, intent: { type: 'string', maxLength: 400 } } } },
          risks: { type: 'array', maxItems: 8, items: { type: 'string', maxLength: 300 } },
          qaFocus: { type: 'array', maxItems: 8, items: { type: 'string', maxLength: 300 } } } },
      });
      if (res.status !== 'ok') return { status: res.status, errors: res.errors };
      job.plan = res.output;
      return { status: 'ok', outputs: { plan: res.output }, summary: res.output.summary };
    },

    async discovery({ job }) {
      const r = await tools.call('hw.inspect_episode', { episode: job.target });
      if (!r.ok) return { status: r.status === 'invalid_arguments' ? 'invalid' : r.status, errors: r.errors };
      if (r.data.missing.length) return { status: 'invalid', errors: r.data.missing.map((m) => `missing required asset: ${m}`), evidence: r.evidence };
      writeJob(job, 'discovery.json', r.data);
      return { status: 'ok', outputs: { inspection: `${rel(store.dir(job.id))}/discovery.json` }, evidence: r.evidence, summary: `${r.data.scenes.length} scenes, ${r.data.sources.length} sources` };
    },

    async brief({ job, engine }) {
      const insp = readJob(job, 'discovery.json');
      const res = await engine.ask(job, {
        role: 'creative', purpose: 'creative brief',
        task: 'Write a creative brief for this existing episode: what the hook promises, the emotional arc, where tension rises and falls, the payoff, and the specific moments most at risk of losing viewers. Ground every point in the scene text supplied.',
        input: { objective: job.objective, episode: insp, channelGuidelines: memoryText('channels') },
        schema: { type: 'object', additionalProperties: false, required: ['logline', 'hook', 'arc', 'payoff', 'atRisk', 'keep'], properties: {
          logline: { type: 'string', maxLength: 400 }, hook: { type: 'string', maxLength: 600 }, arc: { type: 'string', maxLength: 1200 },
          payoff: { type: 'string', maxLength: 600 },
          atRisk: { type: 'array', maxItems: 8, items: { type: 'object', additionalProperties: false, required: ['scene', 'issue'], properties: { scene: { type: 'string' }, issue: { type: 'string', maxLength: 400 } } } },
          keep: { type: 'array', maxItems: 8, items: { type: 'string', maxLength: 300 } } } },
      });
      if (res.status !== 'ok') return { status: res.status, errors: res.errors };
      writeJob(job, 'brief.json', res.output);
      return { status: 'ok', outputs: { brief: `${rel(store.dir(job.id))}/brief.json` }, summary: res.output.logline };
    },

    async script({ job }) {
      if (job.kind !== 'produce-existing') return { status: 'blocked', errors: [`kind '${job.kind}' (authoring a new episode) is planned, not implemented in the MVP`] };
      const src = sourceDir(job.target), dst = workDir(job);
      if (!existsSync(join(dst, 'episode.json'))) {
        mkdirSync(dst, { recursive: true });
        for (const f of ['episode.json', 'research.md']) if (existsSync(join(src, f))) copyFileSync(join(src, f), join(dst, f));
        // Deliberately seeded TEST FIXTURE defects (labelled in job.fixtures and the log).
        for (const fx of job.fixtures || []) {
          const r = applyOperation(dst, src, fx.op, fx.args);
          store.log(job.id, { type: 'fixture_seeded', label: 'DELIBERATELY SEEDED TEST DEFECT', fixture: fx, result: r.data });
        }
      }
      const ep = JSON.parse(readFileSync(join(dst, 'episode.json'), 'utf8'));
      job.artifacts.workingCopy = { path: rel(dst), sha256: sha256File(join(dst, 'episode.json')) };
      return { status: 'ok', outputs: { workingCopy: rel(dst) }, summary: `${ep.scenes.length} scenes in working copy` };
    },

    async validation({ job }) {
      const r = await tools.call('hw.validate', { dir: rel(workDir(job)) });
      if (!r.ok) return { status: r.status === 'invalid' ? 'invalid' : r.status, errors: r.errors };
      return { status: 'ok', outputs: r.data, summary: 'schema OK' };
    },

    async render({ job }) {
      const n = (job.artifacts.renders || []).length + 1;
      const out = join(store.artifactsDir(job.id), `render-${n}`);
      const reuse = job.nextRenderAudioOnly && job.artifacts.render;
      if (reuse) {
        const prev = join(REPO_ROOT, job.artifacts.render.dir);
        mkdirSync(out, { recursive: true });
        if (existsSync(join(prev, 'video_silent.mp4'))) copyFileSync(join(prev, 'video_silent.mp4'), join(out, 'video_silent.mp4'));
      }
      const r = await tools.call('hw.render', { dir: rel(workDir(job)), out: rel(out), quality: job.options.quality || 'preview', seed: job.options.seed || 1, reuseVideo: !!(reuse && existsSync(join(out, 'video_silent.mp4'))), ...(job.options.renderTimeoutSec ? { timeoutSec: job.options.renderTimeoutSec } : {}) });
      if (!r.ok) {
        const last = (job.corrections || []).at(-1);
        if (r.status === 'invalid' && last && last.awaitingVerdict && last.kind === 'editorial') return rollbackEditorial(job, last, r.errors);
        return { status: r.status, errors: r.errors, evidence: r.evidence };
      }
      job.nextRenderAudioOnly = false;
      job.artifacts.render = { dir: rel(out), mp4: r.data.mp4, sha256: r.data.sha256, bytes: r.data.bytes, contactSheet: r.data.contactSheet, script: r.data.script, reusedVideo: !!reuse };
      (job.artifacts.renders ||= []).push({ n, ...job.artifacts.render, at: new Date().toISOString() });
      return { status: 'ok', outputs: job.artifacts.render, evidence: r.evidence, summary: `${r.data.verify.duration}s, ${(r.data.bytes / 1e6).toFixed(1)} MB${reuse ? ' (audio-only re-render, video reused)' : ''}` };
    },

    async qa({ job, engine }) {
      const tech = await tools.call('hw.technical_qa', { dir: rel(workDir(job)), out: job.artifacts.render.dir });
      if (!tech.ok) return { status: tech.status, errors: tech.errors };
      // Regression rule: a still or black stretch in a scene identical to the owner's
      // approved source is an accepted characteristic (e.g. a held chart under narration),
      // reported as 'major' for the reviewer. In a scene this job changed it is critical.
      const changed = new Set(scenesDifferingFromSource(sourceDir(job.target), workDir(job)));
      const findings = tech.data.findings.map((f) => (['frozen_frames', 'black_frames'].includes(f.id) && f.scene && !changed.has(f.scene))
        ? { ...f, severity: 'major', baseline: 'present in approved source scene (not a regression)' } : f);
      recordDefects(job, findings.filter((f) => f.severity === 'critical'));
      // Independent editorial review: separate reviewer role, no access to the brief
      // or the creative reasoning, sees the rendered contact sheet and the script.
      const scorecard = JSON.parse(readFileSync(join(DIRECTOR_ROOT, config.quality.scorecard), 'utf8'));
      const sheet = join(REPO_ROOT, job.artifacts.render.contactSheet);
      const scriptText = existsSync(join(REPO_ROOT, job.artifacts.render.script)) ? readFileSync(join(REPO_ROOT, job.artifacts.render.script), 'utf8').slice(0, 12000) : '';
      let editorial = { status: 'skipped', reason: 'disabled by job option' };
      if (job.options.editorialReview !== false) {
        const crit = scorecard.criteria;
        const res = await engine.ask(job, {
          role: 'reviewer', purpose: 'editorial scorecard',
          allowRead: existsSync(sheet) ? [sheet] : [],
          task: `Score this rendered vertical short against the editorial scorecard. ${existsSync(sheet) ? `Open the contact sheet image at ${sheet} with the Read tool: it shows 12 frames sampled evenly across the video. Judge visual execution ONLY from those frames.` : 'No frames are available: mark visual unassessed.'} You cannot hear audio: judge audio only from the measured loudness evidence and the dialogue text, and set assessed=false if that is insufficient. Score each criterion 0..max with specific observations and concrete improvements.`,
          input: { scorecard: crit, script: scriptText, technical: tech.data.measurements, technicalFindings: findings },
          schema: { type: 'object', additionalProperties: false, required: ['criteria', 'summary'], properties: {
            summary: { type: 'string', maxLength: 1200 },
            criteria: { type: 'object', additionalProperties: false, required: crit.map((c) => c.id), properties: Object.fromEntries(crit.map((c) => [c.id, {
              type: 'object', additionalProperties: false, required: ['score', 'assessed', 'observations', 'improvements'],
              properties: { score: { type: 'integer', minimum: 0, maximum: c.max }, assessed: { type: 'boolean' }, observations: { type: 'string', maxLength: 800 }, improvements: { type: 'string', maxLength: 800 } } }])) } } },
        });
        if (res.status === 'ok') {
          const total = crit.reduce((a, c) => a + (res.output.criteria[c.id].assessed ? res.output.criteria[c.id].score : 0), 0);
          const unassessed = crit.filter((c) => !res.output.criteria[c.id].assessed).map((c) => c.id);
          editorial = { status: 'ok', total, max: 100, unassessed, threshold: config.quality.publishThreshold, reviewer: { backend: res.backend, model: res.model, sawFrames: existsSync(sheet) }, ...res.output };
        } else {
          editorial = { status: res.status, errors: res.errors, note: 'editorial review unavailable: human review required' };
        }
      }
      const report = { technical: tech.data, editorial, at: new Date().toISOString(), render: job.artifacts.render.mp4 };
      const n = (job.artifacts.qaReports || []).length + 1;
      writeJob(job, `qa-${n}.json`, report);
      (job.artifacts.qaReports ||= []).push(`${rel(store.dir(job.id))}/qa-${n}.json`);
      job.artifacts.lastQa = `${rel(store.dir(job.id))}/qa-${n}.json`;
      settleLessons(job, findings, editorial);

      const critical = findings.filter((f) => f.severity === 'critical');
      const editorialFail = editorial.status === 'ok' && editorial.total < config.quality.publishThreshold && job.options.editorialGate !== false;
      job.quality = { technicalPass: critical.length === 0, critical: critical.length, editorialScore: editorial.total ?? null, unassessed: editorial.unassessed || [], needsHumanReview: editorial.status !== 'ok' || (editorial.unassessed || []).length > 0 };
      if (critical.length) return { status: 'qa_failed', findings: critical.concat(findings.filter((f) => f.severity !== 'critical')), outputs: { report: job.artifacts.lastQa }, errors: critical.map((f) => `${f.id} ${f.scene || ''}: ${f.evidence}`), summary: `${critical.length} critical technical defect(s)` };
      if (editorialFail) {
        const weak = Object.entries(editorial.criteria).filter(([, v]) => v.assessed).map(([id, v]) => ({ id: `editorial.${id}`, kind: 'editorial', severity: 'major', scene: null, evidence: `${v.score}: ${v.observations}`, improvement: v.improvements }));
        return { status: 'qa_failed', findings: weak, outputs: { report: job.artifacts.lastQa }, errors: [`editorial score ${editorial.total} < ${config.quality.publishThreshold}`], summary: `editorial ${editorial.total}/100` };
      }
      return { status: 'ok', outputs: { report: job.artifacts.lastQa }, evidence: tech.evidence, summary: `technical pass; editorial ${editorial.total ?? 'n/a'}${editorial.unassessed?.length ? ` (unassessed: ${editorial.unassessed.join(', ')})` : ''}` };
    },

    async correction({ job, engine }) {
      const findings = job.pendingCorrection || [];
      const src = sourceDir(job.target), dst = workDir(job);
      const differs = scenesDifferingFromSource(src, dst);
      const allowed = Object.entries(OPERATIONS).map(([name, o]) => ({ name, description: o.description, args: o.args, scope: o.scope, example: o.example }));
      let plan, planBackend = 'reasoner';
      const res = await engine.ask(job, {
        role: findings.some((f) => f.kind === 'editorial') ? 'creative' : 'director', purpose: 'correction plan',
        task: 'Create a targeted correction plan. Fix exactly the failing findings with the fewest operations from the allowed list. Do not rebuild the episode. For technical defects, a scene that differs from the approved source is the prime suspect. Distinguish technical fixes from editorial changes.',
        input: { constraints: durationBudget(job), findings, correctionKind: kindOf(findings), cycleOfThisKind: ((job.cycles || {})[kindOf(findings)] || 0) + 1, maxCyclesOfThisKind: config.limits.maxCorrectionCycles + ((job.extraCycles || {})[kindOf(findings)] || 0), scoreThreshold: config.quality.publishThreshold, lessons: recentLessons(), scenesDifferingFromSource: differs, allowedOperations: allowed },
        schema: { type: 'object', additionalProperties: false, required: ['diagnosis', 'operations', 'expectedEffect'], properties: {
          diagnosis: { type: 'string', maxLength: 1200 }, expectedEffect: { type: 'string', maxLength: 600 },
          operations: { type: 'array', maxItems: 6, items: { type: 'object', additionalProperties: false, required: ['op', 'args', 'reason'], properties: { op: { enum: Object.keys(OPERATIONS) }, args: { type: 'object' }, reason: { type: 'string', maxLength: 400 } } } } } },
      });
      if (res.status === 'ok') plan = res.output;
      else {
        // Deterministic fallback for known technical defect patterns only.
        const ops = findings.filter((f) => f.kind === 'technical' && f.scene && differs.includes(f.scene)).map((f) => ({ op: 'restore_scene_from_source', args: { scene: f.scene }, reason: `${f.id} in a scene that differs from the approved source (rule-based fallback)` }));
        if (!ops.length) return { status: 'escalate', reason: `correction planner unavailable (${res.status}) and no rule-based fix applies`, findings };
        plan = { diagnosis: 'rule-based fallback', operations: ops, expectedEffect: 'scene restored to approved source' }; planBackend = 'rules';
      }
      if (!plan.operations.length) return { status: 'escalate', reason: 'planner proposed no operations', findings };
      copyFileSync(join(dst, 'episode.json'), join(store.dir(job.id), `correction-${job.correctionCycles + 1}.before.json`));
      const applied = [];
      for (const op of plan.operations) {
        const r = await tools.call('hw.apply_correction', { dir: rel(dst), source: rel(src), op: op.op, args: op.args });
        applied.push({ ...op, status: r.status, errors: r.errors, result: r.data });
        if (!r.ok) return { status: 'escalate', reason: `correction ${op.op} failed: ${r.errors.join('; ')}`, findings };
      }
      job.correctionCycles++;
      const kind = kindOf(findings);
      (job.cycles ||= { technical: 0, editorial: 0 })[kind]++;
      const audioOnly = applied.every((a) => a.result?.scope === 'audio');
      const n = job.correctionCycles;
      writeJob(job, `correction-${n}.json`, { cycle: n, kind, findings, plan, planBackend, applied, audioOnly });
      (job.corrections ||= []).push({ cycle: n, kind, plan: `${rel(store.dir(job.id))}/correction-${n}.json`, operations: applied.map((a) => `${a.op}(${JSON.stringify(a.args)})`), awaitingVerdict: true });
      job.pendingCorrection = null;
      job.nextRenderAudioOnly = audioOnly;
      // Invalidate only what the correction affects.
      for (const s of ['validation', 'render', 'qa']) if (job.stages[s]) job.stages[s] = { status: 'invalidated', attempts: 0, invalidatedBecause: `correction cycle ${n}` };
      return { status: 'ok', outputs: { plan: `${rel(store.dir(job.id))}/correction-${n}.json` }, summary: `${applied.length} op(s): ${applied.map((a) => a.op).join(', ')}${audioOnly ? ' (audio-only)' : ''}` };
    },

    async package({ job, engine }) {
      const ep = JSON.parse(readFileSync(join(workDir(job), 'episode.json'), 'utf8'));
      const qa = JSON.parse(readFileSync(join(REPO_ROOT, job.artifacts.lastQa), 'utf8'));
      const res = await engine.ask(job, {
        role: 'creative', purpose: 'publication package',
        task: 'Write the YouTube publication package for this short. Title must be honest to the content (no claims the video does not support), under 70 characters. Choose a thumbnail moment (seconds) from the scene durations supplied.',
        input: { title: ep.title, centralQuestion: ep.central_question, fictionNotice: ep.fiction_notice || null, scenes: readJob(job, 'discovery.json').scenes, sceneDurations: qa.technical.measurements.sceneDurations, brief: readJob(job, 'brief.json') },
        schema: { type: 'object', additionalProperties: false, required: ['title', 'altTitles', 'description', 'tags', 'thumbnailAt', 'thumbnailConcept'], properties: {
          title: { type: 'string', maxLength: 100 }, altTitles: { type: 'array', maxItems: 3, items: { type: 'string', maxLength: 100 } },
          description: { type: 'string', maxLength: 3000 }, tags: { type: 'array', maxItems: 15, items: { type: 'string', maxLength: 40 } },
          thumbnailAt: { type: 'number', minimum: 0, maximum: 600 }, thumbnailConcept: { type: 'string', maxLength: 500 } } },
      });
      if (res.status !== 'ok') return { status: res.status, errors: res.errors };
      const pkgDir = join(store.dir(job.id), 'package'); mkdirSync(pkgDir, { recursive: true });
      const thumb = join(store.artifactsDir(job.id), 'thumbnail.png');
      const fr = await tools.call('hw.extract_frame', { mp4: job.artifacts.render.mp4, at: Math.min(res.output.thumbnailAt, (qa.technical.measurements.duration || 1) - 0.1), png: rel(thumb) });
      const disclosures = [
        'Made with AI assistance (script review, packaging) and code-rendered animation.',
        ...(ep.fiction_notice ? [ep.fiction_notice] : []),
        ...(ep.sources?.length ? [] : ['Dramatised fiction: no factual sources are cited.']),
      ];
      const pkg = {
        schema: 'director.package/v1', episode: ep.id, ...res.output, disclosures,
        sources: (ep.sources || []).map((s) => ({ id: s.id, title: s.title || s.name || null, url: s.url || null })),
        video: { path: job.artifacts.render.mp4, sha256: job.artifacts.render.sha256, quality: job.options.quality || 'preview' },
        thumbnail: fr.ok ? { path: rel(thumb), at: res.output.thumbnailAt } : { error: fr.errors },
        quality: job.quality, qaReport: job.artifacts.lastQa,
        recommendation: recommendation(job),
        publication: { status: 'NOT PUBLISHED', requires: 'explicit human approval (director approve <job>) and then the existing upload-youtube workflow', privacyDefault: 'private' },
        rights: ['Voices: approved commercially usable Piper voices (pipeline/voices.py)', 'Music/SFX: generated in-repo (pipeline/audio.py)'],
      };
      atomicWriteJson(join(pkgDir, 'package.json'), pkg);
      writeFileSync(join(pkgDir, 'description.md'), `# ${pkg.title}\n\n${pkg.description}\n\n---\n${disclosures.map((d) => `- ${d}`).join('\n')}\n\nTags: ${pkg.tags.join(', ')}\n`);
      job.artifacts.package = `${rel(pkgDir)}/package.json`;
      if ((job.options.quality || 'preview') === 'preview') store.log(job.id, { type: 'note', message: 'Package references a PREVIEW render (540x960). Re-run with --quality final before publishing.' });
      return { status: 'ok', outputs: { package: job.artifacts.package }, summary: pkg.title };
    },
  };

  /** Recovery: confirm committed state still matches files on disk. */
  function verifyArtifacts(job) {
    const problems = [];
    const wc = join(workDir(job), 'episode.json');
    if (job.stages.script?.status === 'done' && !existsSync(wc)) problems.push({ reason: 'working copy missing', invalidate: ['script', 'validation', 'render', 'qa', 'package'] });
    else if (job.artifacts.workingCopy && existsSync(wc) && job.stages.script?.status === 'done' && !job.corrections?.length && sha256File(wc) !== job.artifacts.workingCopy.sha256) problems.push({ reason: 'working copy changed outside DIRECTOR', invalidate: ['validation', 'render', 'qa', 'package'] });
    const r = job.artifacts.render;
    if (r && job.stages.render?.status === 'done') {
      const mp4 = join(REPO_ROOT, r.mp4);
      if (!existsSync(mp4)) problems.push({ reason: `render missing (${r.mp4}); container was probably replaced`, invalidate: ['render', 'qa', 'package'] });
      else if (sha256File(mp4) !== r.sha256) problems.push({ reason: 'render checksum mismatch', invalidate: ['render', 'qa', 'package'] });
    }
    return problems;
  }

  // ---------------- small helpers ----------------
  function writeJob(job, name, data) { atomicWriteJson(join(store.dir(job.id), name), data); }
  function readJob(job, name) { return JSON.parse(readFileSync(join(store.dir(job.id), name), 'utf8')); }
  function memoryText(sub) {
    const d = join(memoryRoot(), sub);
    try { return readFileSync(join(d, 'hidden-world.md'), 'utf8').slice(0, 4000); } catch { return null; }
  }
  function recentLessons() {
    const f = join(memoryRoot(), 'lessons.jsonl');
    if (!existsSync(f)) return [];
    return readFileSync(f, 'utf8').trim().split('\n').filter(Boolean).slice(-10).map((l) => JSON.parse(l));
  }
  function recordDefects(job, findings) {
    const f = join(memoryRoot(), 'defects.jsonl');
    for (const d of findings.filter((x) => x.kind === 'technical')) appendFileSync(f, JSON.stringify({ at: new Date().toISOString(), job: job.id, adapter: 'hidden-world', episode: job.target, ...d, seededFixture: (job.fixtures || []).some((fx) => fx.args?.scene === d.scene) }) + '\n');
  }
  function settleLessons(job, findings, editorial) {
    const pending = (job.corrections || []).filter((c) => c.awaitingVerdict);
    if (!pending.length) return;
    const f = join(memoryRoot(), 'lessons.jsonl');
    for (const c of pending) {
      c.awaitingVerdict = false;
      const prev = (job.artifacts.qaReports || []).length >= 2 ? JSON.parse(readFileSync(join(REPO_ROOT, job.artifacts.qaReports.at(-2)), 'utf8')).editorial?.total ?? null : null;
      if (c.kind === 'editorial') c.verdict = editorial.total == null || prev == null ? 'editorial_unmeasured' : editorial.total > prev ? `editorial_improved ${prev}→${editorial.total}` : editorial.total < prev ? `editorial_worse ${prev}→${editorial.total}` : `editorial_no_change ${prev}`;
      else c.verdict = findings.some((x) => x.severity === 'critical') ? 'did_not_fix' : 'fixed_technical';
      appendFileSync(f, JSON.stringify({ at: new Date().toISOString(), job: job.id, adapter: 'hidden-world', episode: job.target, cycle: c.cycle, kind: c.kind, operations: c.operations, verdict: c.verdict, editorialAfter: editorial.total ?? null }) + '\n');
    }
  }
  /** An editorial correction broke a hard constraint (schema/duration): undo it,
   *  keep the last good render, and hand the editorial call to the human. */
  function rollbackEditorial(job, corr, errors) {
    const snap = join(store.dir(job.id), `correction-${corr.cycle}.before.json`);
    const dst = workDir(job);
    if (existsSync(snap)) copyFileSync(snap, join(dst, 'episode.json'));
    else if (corr.cycle === 1) { // job predates snapshots: rebuild = source + labelled fixtures
      copyFileSync(join(sourceDir(job.target), 'episode.json'), join(dst, 'episode.json'));
      for (const fx of job.fixtures || []) applyOperation(dst, sourceDir(job.target), fx.op, fx.args);
    } else return { status: 'error', errors: ['cannot roll back: no snapshot', ...errors] };
    const prev = (job.artifacts.renders || []).at(-1);
    if (!prev) return { status: 'error', errors: ['cannot roll back: no previous render', ...errors] };
    job.artifacts.render = { dir: prev.dir, mp4: prev.mp4, sha256: prev.sha256, bytes: prev.bytes, contactSheet: prev.contactSheet, script: prev.script, reusedVideo: prev.reusedVideo };
    corr.awaitingVerdict = false; corr.verdict = `rolled_back: ${errors[0]}`;
    appendFileSync(join(memoryRoot(), 'lessons.jsonl'), JSON.stringify({ at: new Date().toISOString(), job: job.id, adapter: 'hidden-world', episode: job.target, cycle: corr.cycle, kind: 'editorial', operations: corr.operations, verdict: corr.verdict, lesson: 'Editorial rewrites must stay inside the episode duration budget.' }) + '\n');
    const reason = `editorial correction ${corr.cycle} rolled back (${errors[0]}); previous render kept`;
    job.stages.validation = { status: 'done', attempts: 1, note: 'working copy restored to pre-correction snapshot' };
    job.stages.qa = { status: 'done', attempts: 1, editorialHandoff: reason };
    job.quality = { ...(job.quality || {}), needsHumanReview: true, editorialHandoff: reason };
    store.log(job.id, { type: 'correction_rolled_back', cycle: corr.cycle, errors });
    return { status: 'ok', outputs: job.artifacts.render, summary: reason };
  }
  function durationBudget(job) {
    const ep = JSON.parse(readFileSync(join(workDir(job), 'episode.json'), 'utf8'));
    const lastQa = job.artifacts.lastQa ? JSON.parse(readFileSync(join(REPO_ROOT, job.artifacts.lastQa), 'utf8')) : null;
    const now = lastQa?.technical?.measurements?.duration ?? null;
    const [lo, hi] = ep.target_duration_seconds;
    return { targetDurationSeconds: [lo, hi], currentDurationSeconds: now, headroomSeconds: now == null ? null : +(hi - now).toFixed(2),
      rule: 'The render fails if total duration leaves this range. Narration is spoken at roughly 2.5 words per second: keep rewritten narration no longer than the original unless headroom allows.' };
  }
  function recommendation(job) {
    const q = job.quality || {}; const t = config.quality.publishThreshold; const why = [];
    if (!q.technicalPass) why.push('technical QA has not passed');
    if (q.editorialScore == null) why.push('no editorial score');
    else if (q.editorialScore < t) why.push(`editorial score ${q.editorialScore} is below the ${t} target`);
    if (q.needsHumanReview) why.push('some criteria were not assessable: human review needed');
    if (job.editorialOverride) why.push(`editorial gate overridden by ${job.editorialOverride.by}`);
    if ((job.options.quality || 'preview') === 'preview') why.push('preview render (540x960): re-render with --quality final before publishing');
    return { recommendPublication: why.length === 0, reasons: why };
  }
  function kindOf(findings) { return findings.length && findings.every((f) => f.kind === 'editorial') ? 'editorial' : 'technical'; }
  function scenesDifferingFromSource(src, dst) {
    const a = JSON.parse(readFileSync(join(src, 'episode.json'), 'utf8')), b = JSON.parse(readFileSync(join(dst, 'episode.json'), 'utf8'));
    const byId = Object.fromEntries(a.scenes.map((s) => [s.id, JSON.stringify(s)]));
    return b.scenes.filter((s) => byId[s.id] !== JSON.stringify(s)).map((s) => s.id);
  }

  return { id: 'hidden-world', descriptor, tools, stages, verifyArtifacts };
}

export { rmSync, cpSync }; // re-exported for tests that build fixtures
