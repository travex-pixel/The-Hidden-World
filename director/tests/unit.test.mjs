// Unit tests: isolated components. Fake adapters and the fixture reasoner are
// used here deliberately; they are NOT evidence of end-to-end agent execution.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, mkdirSync, rmSync, chmodSync, existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { execFileSync, spawnSync } from 'node:child_process';
import { validate } from '../core/validate.mjs';
import { confine, REPO_ROOT, assertId } from '../core/paths.mjs';
import { redact } from '../core/redact.mjs';
import { ToolRegistry } from '../core/tools.mjs';
import { JobStore } from '../core/store.mjs';
import { Engine } from '../core/engine.mjs';
import { makeReasoner } from '../reasoners/index.mjs';

const TMP = mkdtempSync(join(tmpdir(), 'director-unit-'));
mkdirSync(join(REPO_ROOT, 'director', 'jobs-test'), { recursive: true });
process.env.DIRECTOR_MEMORY_DIR = join(TMP, 'memory');
const baseConfig = () => ({
  spending: { extraSpendLimitUsd: 0, allowPaidApi: false },
  limits: { maxStepsPerRun: 40, maxStageRetries: 2, maxCorrectionCycles: 2, renderTimeoutSec: 30, reasonerTimeoutSec: 20, maxReasonerCallsPerJob: 30 },
  reasoner: { backend: 'fixture', models: { director: 'opus', creative: 'opus', reviewer: 'opus', routine: 'haiku' } },
  quality: { publishThreshold: 85, scorecard: 'qa/scorecard.json' },
  persistence: { gitCheckpoint: false, push: false },
});
const newStore = () => new JobStore(mkdtempSync(join(TMP, 'jobs-')));
const spec = (target = 'ep-x') => ({ objective: 'test', adapter: 'fake', target, kind: 'produce-existing' });

/** Fake adapter: each stage returns whatever the script says (default ok). */
function fakeAdapter(script = {}) {
  const calls = [];
  const stages = {};
  for (const id of ['objective', 'discovery', 'brief', 'script', 'validation', 'render', 'qa', 'correction', 'package']) {
    stages[id] = async ({ job }) => { calls.push(id); const f = script[id]; return f ? f(job, calls) : { status: 'ok' }; };
  }
  return { id: 'fake', stages, calls, verifyArtifacts: script.verifyArtifacts };
}
const engine = (store, adapter, config = baseConfig()) => new Engine({ store, adapter, config, reasoner: makeReasoner(config) });

// ---------- validation & tool contracts ----------
test('validator: types, required, additionalProperties, enum, bounds', () => {
  const s = { type: 'object', required: ['a'], additionalProperties: false, properties: { a: { type: 'integer', minimum: 1, maximum: 3 }, b: { enum: ['x'] } } };
  assert.equal(validate(s, { a: 2 }).ok, true);
  assert.equal(validate(s, {}).ok, false);
  assert.equal(validate(s, { a: 9 }).ok, false);
  assert.equal(validate(s, { a: 1, c: 1 }).ok, false);
  assert.equal(validate(s, { a: 1, b: 'y' }).ok, false);
});

test('invalid tool arguments are rejected before execution', async () => {
  const reg = new ToolRegistry(); let ran = false;
  reg.register({ name: 't', description: 'd', input: { type: 'object', required: ['n'], additionalProperties: false, properties: { n: { type: 'integer' } } }, output: { type: 'object' }, run: async () => { ran = true; return { data: {} }; } });
  const r = await reg.call('t', { n: 'nope', extra: 1 });
  assert.equal(r.status, 'invalid_arguments'); assert.equal(ran, false); assert.ok(r.errors.length >= 2);
  assert.equal((await reg.call('missing', {})).status, 'invalid_tool');
});

test('tool output is validated and errors are wrapped', async () => {
  const reg = new ToolRegistry();
  reg.register({ name: 'bad', description: 'd', input: { type: 'object' }, output: { type: 'object', required: ['x'] }, run: async () => ({ data: {} }) });
  reg.register({ name: 'boom', description: 'd', input: { type: 'object' }, output: { type: 'object' }, run: async () => { throw new Error('kaboom sk-ant-abcdefghijklmnopqrstuvwxyz'); } });
  assert.equal((await reg.call('bad', {})).status, 'invalid_output');
  const b = await reg.call('boom', {});
  assert.equal(b.status, 'error'); assert.ok(!b.errors[0].includes('sk-ant-abc'), 'secret redacted in tool error');
});

test('path confinement rejects traversal, absolute paths and bad ids', () => {
  assert.throws(() => confine('../etc/passwd'));
  assert.throws(() => confine('/etc/passwd'));
  assert.throws(() => confine('episodes/../../x'));
  assert.ok(confine('episodes').startsWith(REPO_ROOT));
  assert.throws(() => assertId('../x'));
  assert.throws(() => assertId('A B'));
});

test('redaction removes credentials from logs', () => {
  const r = redact({ apiKey: 'abc', nested: { text: 'token ghp_abcdefghijklmnopqrstuvwxyz0123 and Bearer abcdefghijklmnopqrstu' } });
  assert.equal(r.apiKey, '[REDACTED]');
  assert.ok(!JSON.stringify(r).includes('ghp_abc')); assert.ok(!JSON.stringify(r).includes('Bearer abcdef'));
});

// ---------- job store ----------
test('duplicate job prevention', () => {
  const store = newStore();
  const a = store.create(spec('ep-dup'));
  assert.throws(() => store.create(spec('ep-dup')), (e) => e.code === 'DUPLICATE_JOB' && e.existing === a.id);
  assert.ok(store.create(spec('ep-other')));
  const forced = store.create(spec('ep-dup'), { force: true });
  assert.notEqual(forced.id, a.id);
});

test('a terminal job no longer blocks a new one for the same target', () => {
  const store = newStore();
  const a = store.create(spec('ep-t')); a.status = 'failed'; store.save(a);
  assert.ok(store.create(spec('ep-t')));
});

test('single-runner lock; stale lock from a dead process is cleared', () => {
  const store = newStore(); const j = store.create(spec());
  const release = store.lock(j.id);
  assert.throws(() => store.lock(j.id), (e) => e.code === 'JOB_LOCKED');
  release();
  writeFileSync(join(store.dir(j.id), '.lock'), JSON.stringify({ pid: 999999, host: (process.env.HOSTNAME || require_hostname()), at: 'x' }));
  const r2 = store.lock(j.id); r2();
});
function require_hostname() { return execFileSync('hostname').toString().trim(); }

// ---------- engine control flow ----------
test('happy path stops at the human approval gate, never auto-approves', async () => {
  const store = newStore(); const a = fakeAdapter(); const j = store.create(spec());
  const done = await engine(store, a).run(j.id);
  assert.equal(done.status, 'awaiting_approval');
  assert.deepEqual(a.calls, ['objective', 'discovery', 'brief', 'script', 'validation', 'render', 'qa', 'package']);
  assert.notEqual(done.status, 'approved');
});

test('stage retry limit is enforced, then the job fails', async () => {
  const store = newStore(); const j = store.create(spec());
  const a = fakeAdapter({ render: () => ({ status: 'error', errors: ['boom'] }) });
  const done = await engine(store, a).run(j.id);
  assert.equal(done.status, 'failed'); assert.equal(done.failure.stage, 'render');
  assert.equal(a.calls.filter((c) => c === 'render').length, 2, 'render retries = 1 → 2 attempts');
});

test('hard gates are not retried (invalid / unavailable / missing credentials)', async () => {
  for (const status of ['invalid', 'unavailable', 'missing_credentials', 'blocked']) {
    const store = newStore(); const j = store.create(spec());
    const a = fakeAdapter({ validation: () => ({ status, errors: [status] }) });
    const done = await engine(store, a).run(j.id);
    assert.equal(done.status, 'failed'); assert.equal(a.calls.filter((c) => c === 'validation').length, 1, status);
  }
});

test('QA failure → correction → re-QA; correction cycles capped at 2 then escalate', async () => {
  const store = newStore(); const j = store.create(spec());
  const a = fakeAdapter({
    qa: () => ({ status: 'qa_failed', findings: [{ id: 'x', severity: 'critical' }] }),
    correction: (job) => { job.correctionCycles++; (job.cycles ||= { technical: 0, editorial: 0 }).technical++; job.pendingCorrection = null; for (const s of ['validation', 'render', 'qa']) job.stages[s] = { status: 'invalidated', attempts: 0 }; return { status: 'ok' }; },
  });
  const done = await engine(store, a).run(j.id);
  assert.equal(done.status, 'escalated');
  assert.equal(a.calls.filter((c) => c === 'correction').length, 2);
  assert.equal(a.calls.filter((c) => c === 'qa').length, 3);
  assert.equal(a.calls.filter((c) => c === 'render').length, 3);
});

test('technical and editorial correction budgets are separate', async () => {
  const store = newStore(); const j = store.create(spec()); let qa = 0;
  const a = fakeAdapter({
    qa: () => (++qa <= 2 ? { status: 'qa_failed', findings: [{ id: 't', kind: 'technical', severity: 'critical' }] } : { status: 'qa_failed', findings: [{ id: 'e', kind: 'editorial' }] }),
    correction: (job) => { const k = job.pendingCorrection.every((f) => f.kind === 'editorial') ? 'editorial' : 'technical'; job.correctionCycles++; (job.cycles ||= { technical: 0, editorial: 0 })[k]++; job.pendingCorrection = null; for (const s of ['render', 'qa']) job.stages[s] = { status: 'invalidated', attempts: 0 }; return { status: 'ok' }; },
  });
  const done = await engine(store, a).run(j.id);
  assert.equal(done.status, 'awaiting_approval', 'editorial misses are handed to the human at the approval gate');
  assert.deepEqual(done.cycles, { technical: 2, editorial: 2 });
  assert.equal(done.quality.needsHumanReview, true);
  assert.match(done.quality.editorialHandoff, /editorial/);
  assert.ok(a.calls.includes('package'));
});

test('a successful targeted correction continues to package', async () => {
  const store = newStore(); const j = store.create(spec()); let qa = 0;
  const a = fakeAdapter({
    qa: () => (++qa === 1 ? { status: 'qa_failed', findings: [{ id: 'x' }] } : { status: 'ok' }),
    correction: (job) => { job.correctionCycles++; job.pendingCorrection = null; for (const s of ['render', 'qa']) job.stages[s] = { status: 'invalidated', attempts: 0 }; return { status: 'ok' }; },
  });
  const done = await engine(store, a).run(j.id);
  assert.equal(done.status, 'awaiting_approval');
  assert.equal(a.calls.filter((c) => c === 'validation').length, 1, 'validation was not invalidated so not repeated');
});

test('step limit pauses; resume continues without repeating completed stages', async () => {
  const store = newStore(); const j = store.create(spec()); const a = fakeAdapter();
  const p = await engine(store, a).run(j.id, { maxSteps: 3 });
  assert.equal(p.status, 'paused');
  const done = await engine(store, a).run(j.id);
  assert.equal(done.status, 'awaiting_approval');
  assert.equal(a.calls.filter((c) => c === 'objective').length, 1);
  assert.equal(a.calls.length, 8);
});

test('cancellation stops at the next stage boundary', async () => {
  const store = newStore(); const j = store.create(spec());
  const a = fakeAdapter({ brief: (job) => { store.requestCancel(job.id); return { status: 'ok' }; } });
  const done = await engine(store, a).run(j.id);
  assert.equal(done.status, 'cancelled');
  assert.ok(!a.calls.includes('script'));
});

test('recovery: a stage left "running" by a dead process is re-run; lost artifacts are invalidated', async () => {
  const store = newStore(); const j = store.create(spec());
  const a = fakeAdapter();
  await engine(store, a).run(j.id, { maxSteps: 6 }); // through render
  const saved = store.get(j.id);
  saved.status = 'running'; saved.stages.qa = { status: 'running', attempts: 1 }; store.save(saved); // simulate crash mid-QA
  let lost = true;
  a.verifyArtifacts = () => (lost ? (lost = false, [{ reason: 'render missing', invalidate: ['render', 'qa', 'package'] }]) : []);
  const before = a.calls.length;
  const done = await engine(store, a).run(j.id);
  assert.equal(done.status, 'awaiting_approval');
  assert.deepEqual(a.calls.slice(before), ['render', 'qa', 'package'], 'only the lost/interrupted work is redone');
  assert.ok(store.events(j.id).some((e) => e.type === 'recovery_invalidated'));
});

// ---------- reasoners, credentials, spending ----------
test('reasoner output that violates its schema is rejected', async () => {
  const r = makeReasoner(baseConfig());
  const res = await r.ask({ role: 'director', task: 'production plan', input: {}, schema: { type: 'object', required: ['nope'] } });
  assert.equal(res.status, 'invalid_output');
});

test('unavailable model provider: missing claude binary → unavailable (job fails fast, no retries)', async () => {
  const cfg = baseConfig(); cfg.reasoner.backend = 'claude-code';
  process.env.DIRECTOR_CLAUDE_BIN = '/nonexistent/claude';
  try {
    const res = await makeReasoner(cfg).ask({ role: 'routine', task: 't', input: {}, schema: { type: 'object' } });
    assert.equal(res.status, 'unavailable');
  } finally { delete process.env.DIRECTOR_CLAUDE_BIN; }
});

test('missing credentials: claude CLI reporting it is not logged in → missing_credentials', async () => {
  const fake = join(TMP, 'fake-claude.sh');
  writeFileSync(fake, '#!/bin/sh\necho "Invalid API key · Please run /login" >&2\nexit 1\n'); chmodSync(fake, 0o755);
  const cfg = baseConfig(); cfg.reasoner.backend = 'claude-code';
  process.env.DIRECTOR_CLAUDE_BIN = fake;
  try {
    const res = await makeReasoner(cfg).ask({ role: 'routine', task: 't', input: {}, schema: { type: 'object' } });
    assert.equal(res.status, 'missing_credentials');
  } finally { delete process.env.DIRECTOR_CLAUDE_BIN; }
});

test('OpenWorker backend: blocked by zero spend limit; missing key reported when spend is allowed', async () => {
  const cfg = baseConfig(); cfg.reasoner.backend = 'openworker';
  assert.equal((await makeReasoner(cfg).ask({ role: 'routine', task: 't', input: {}, schema: { type: 'object' } })).status, 'blocked');
  cfg.spending.allowPaidApi = true; cfg.spending.extraSpendLimitUsd = 1;
  const saved = process.env.ANTHROPIC_API_KEY; delete process.env.ANTHROPIC_API_KEY;
  try { assert.equal((await makeReasoner(cfg).ask({ role: 'routine', task: 't', input: {}, schema: { type: 'object' } })).status, 'missing_credentials'); }
  finally { if (saved) process.env.ANTHROPIC_API_KEY = saved; }
});

test('per-job reasoner call budget is enforced', async () => {
  const cfg = baseConfig(); cfg.limits.maxReasonerCallsPerJob = 1;
  const store = newStore(); const j = store.create(spec());
  const e = engine(store, fakeAdapter(), cfg);
  const schema = { type: 'object' };
  assert.equal((await e.ask(j, { role: 'routine', purpose: 'a', task: 'production plan', input: {}, schema })).status, 'ok');
  assert.equal((await e.ask(j, { role: 'routine', purpose: 'b', task: 'production plan', input: {}, schema })).status, 'budget_exceeded');
});

// ---------- publication approval ----------
test('approval is refused unless the job is awaiting approval with technical QA passed; approval never uploads', () => {
  const jobs = mkdtempSync(join(REPO_ROOT, 'director', 'jobs-test', 'unit-'));
  const store = new JobStore(jobs);
  const env = { ...process.env, DIRECTOR_JOBS_DIR: jobs, DIRECTOR_NO_GIT: '1' };
  const cli = (...a) => spawnSync('node', [join(REPO_ROOT, 'director/bin/director.mjs'), ...a], { env, encoding: 'utf8' });
  const j = store.create({ ...spec('ep-appr'), adapter: 'hidden-world' });
  let r = cli('approve', j.id, '--by', 'tester');
  assert.equal(r.status, 2); assert.match(r.stderr, /only jobs awaiting approval/);
  j.status = 'awaiting_approval'; j.quality = { technicalPass: false }; store.save(j);
  r = cli('approve', j.id, '--by', 'tester'); assert.equal(r.status, 2); assert.match(r.stderr, /technical QA has not passed/);
  j.quality.technicalPass = true; store.save(j);
  r = cli('approve', j.id); assert.equal(r.status, 2, 'approver must be named');
  r = cli('approve', j.id, '--by', 'tester'); assert.equal(r.status, 0); assert.match(r.stdout, /Nothing was uploaded/);
  assert.equal(store.get(j.id).status, 'approved');
  rmSync(jobs, { recursive: true, force: true });
});

test('no code path in DIRECTOR uploads or publishes', () => {
  const out = spawnSync('grep', ['-rlE', 'youtube_upload|videos\\.insert|upload-youtube.yml.*dispatch|gh workflow run', join(REPO_ROOT, 'director'), '--include=*.mjs', '--include=*.py', '--exclude-dir=tests', '--exclude-dir=node_modules'], { encoding: 'utf8' }).stdout.trim();
  assert.equal(out, '', `unexpected upload references: ${out}`);
});

test('resolve: only escalated jobs; accept-editorial refused while a technical defect is open', () => {
  const jobs = mkdtempSync(join(REPO_ROOT, 'director', 'jobs-test', 'unit-'));
  const store = new JobStore(jobs);
  const env = { ...process.env, DIRECTOR_JOBS_DIR: jobs, DIRECTOR_NO_GIT: '1' };
  const cli = (...a) => spawnSync('node', [join(REPO_ROOT, 'director/bin/director.mjs'), ...a], { env, encoding: 'utf8' });
  const j = store.create({ ...spec('ep-res'), adapter: 'hidden-world' });
  assert.equal(cli('resolve', j.id, '--by', 't', '--decision', 'accept-editorial').status, 2);
  j.status = 'escalated'; j.quality = { technicalPass: false }; store.save(j);
  assert.match(cli('resolve', j.id, '--by', 't', '--decision', 'accept-editorial').stderr, /technical QA has not passed/);
  j.quality.technicalPass = true; store.save(j);
  assert.equal(cli('resolve', j.id, '--by', 't', '--decision', 'accept-editorial').status, 0);
  const after = store.get(j.id);
  assert.equal(after.status, 'paused'); assert.equal(after.stages.qa.status, 'done'); assert.equal(after.editorialOverride.by, 't');
  assert.notEqual(after.status, 'approved', 'resolving never approves publication');
  rmSync(jobs, { recursive: true, force: true });
});
