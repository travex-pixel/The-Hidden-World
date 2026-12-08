// Integration tests against the REAL Hidden World pipeline (real validation,
// real Piper narration, real Chromium frames, real ffmpeg). The reasoner is the
// labelled fixture backend here, because these tests exercise the engine and
// the production tools, not model judgement. Slow: several real renders.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, rmSync, existsSync, cpSync, readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { spawn, spawnSync } from 'node:child_process';
import { REPO_ROOT } from '../core/paths.mjs';

const CLI = join(REPO_ROOT, 'director/bin/director.mjs');
mkdirSync(join(REPO_ROOT, 'director/jobs-test'), { recursive: true });
const JOBS = mkdtempSync(join(REPO_ROOT, 'director/jobs-test', 'int-'));
const ENV = { ...process.env, DIRECTOR_JOBS_DIR: JOBS, DIRECTOR_NO_GIT: '1', DIRECTOR_REASONER: 'fixture', DIRECTOR_MEMORY_DIR: mkdtempSync(join(tmpdir(), 'director-mem-')) };
const EP = 'ep004-compliment-deadline';
const cli = (...a) => spawnSync('node', [CLI, ...a, '--json'], { env: ENV, encoding: 'utf8', timeout: 1800000 });
const job = (id) => JSON.parse(readFileSync(join(JOBS, id, 'job.json'), 'utf8'));
const lastJob = () => JSON.parse(cli('status').stdout).at(-1);

test('invalid episode schema fails at validation (hard gate, not retried)', () => {
  const r = cli('produce', EP, '--seed-schema-error', 's01_hook', '--force');
  assert.equal(r.status, 4, r.stderr);
  const j = job(lastJob().id);
  assert.equal(j.failure.stage, 'validation');
  assert.match(JSON.stringify(j.stages.validation.result.errors), /transition/);
  assert.equal(j.stages.validation.attempts, 1);
  assert.ok(!j.stages.render, 'never reached render');
});

test('unknown episode fails at discovery', () => {
  const r = cli('produce', 'no-such-episode', '--force');
  assert.equal(r.status, 4);
  assert.match(JSON.stringify(job(lastJob().id).failure), /episode not found/);
});

test('missing required assets are detected before rendering', () => {
  const tmpEp = join(REPO_ROOT, 'episodes', 'zz-director-test-missing');
  try {
    cpSync(join(REPO_ROOT, 'episodes', EP), tmpEp, { recursive: true });
    const e = JSON.parse(readFileSync(join(tmpEp, 'episode.json'), 'utf8')); e.id = 'zz-director-test-missing';
    writeFileSync(join(tmpEp, 'episode.json'), JSON.stringify(e)); rmSync(join(tmpEp, 'research.md'));
    const r = cli('produce', 'zz-director-test-missing', '--force');
    assert.equal(r.status, 4);
    const errs = JSON.stringify(job(lastJob().id).failure);
    assert.match(errs, /renderer\/scenes\/zz-director-test-missing\.js/);
    assert.match(errs, /research\.md/);
  } finally { rmSync(tmpEp, { recursive: true, force: true }); }
});

test('a render that crashes is retried once, then the job fails with the engine error', () => {
  const r = cli('produce', EP, '--seed-render-crash', 's05_reveal', '--force');
  assert.equal(r.status, 4, r.stderr);
  const j = job(lastJob().id);
  assert.equal(j.failure.stage, 'render'); assert.equal(j.stages.render.attempts, 2);
  assert.match(JSON.stringify(j.failure), /frame rendering failed/);
});

test('a render that exceeds its timeout is killed and reported as timeout', () => {
  const r = cli('produce', EP, '--render-timeout', '4', '--force');
  assert.equal(r.status, 4);
  const j = job(lastJob().id);
  assert.equal(j.failure.stage, 'render'); assert.equal(j.failure.result.status, 'timeout');
  const ps = spawnSync('pgrep', ['-f', `runner.py build .*${j.id}`], { encoding: 'utf8' }).stdout.trim();
  assert.equal(ps, '', 'no orphaned render process');
});

test('interrupted execution and lost artifacts: resume redoes only the missing work', async () => {
  // 1. run until the render stage completes, then pause (step limit)
  let r = cli('produce', EP, '--max-steps', '6', '--force');
  assert.equal(r.status, 0, r.stderr);
  const id = lastJob().id;
  assert.equal(job(id).status, 'paused'); assert.equal(job(id).stages.render.status, 'done');
  const firstRender = job(id).artifacts.render.sha256;
  // 2. simulate a replaced container: render binaries are gone, committed JSON remains
  rmSync(join(JOBS, id, 'artifacts'), { recursive: true, force: true });
  // 3. resume, and kill the whole process group mid-render (simulated crash)
  const child = spawn('node', [CLI, 'resume', id], { env: ENV, detached: true, stdio: 'ignore' });
  await waitFor(() => job(id).stages.render?.status === 'running' && existsSync(join(JOBS, id, 'artifacts', 'render-2', 'render.log')) && readFileSync(join(JOBS, id, 'artifacts', 'render-2', 'render.log'), 'utf8').includes('render:'), 240000);
  process.kill(-child.pid, 'SIGKILL');
  await new Promise((res) => setTimeout(res, 1000));
  assert.equal(job(id).stages.render.status, 'running', 'state shows the crash');
  // 4. resume again: stale lock cleared, interrupted render re-run, then QA → package → approval gate
  r = cli('resume', id);
  assert.equal(r.status, 0, r.stderr);
  const j = job(id);
  assert.equal(j.status, 'awaiting_approval');
  const events = readFileSync(join(JOBS, id, 'events.jsonl'), 'utf8');
  assert.match(events, /recovery_invalidated/); assert.match(events, /recovery_interrupted_stage/);
  assert.equal(j.stages.objective.attempts, 1, 'completed planning was not repeated');
  assert.equal(j.usage.reasonerCalls, 4, 'plan + brief + review + package: no repeated reasoner calls');
  assert.equal(j.artifacts.render.sha256, firstRender, 'deterministic re-render reproduces the same video');
});

test.after(() => { rmSync(JOBS, { recursive: true, force: true }); });

async function waitFor(fn, ms) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) { try { if (fn()) return; } catch { /* file mid-write */ } await new Promise((r) => setTimeout(r, 500)); }
  throw new Error('timed out waiting');
}
