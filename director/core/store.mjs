// Durable job store. Everything needed to resume lives in plain JSON under
// director/jobs/<jobId>/ so it can be committed to git (the only storage that
// survives a cloud container being reclaimed). Large binaries (renders) live
// under jobs/<jobId>/artifacts/ which is git-ignored; they are referenced by
// sha256 so recovery can tell whether they still exist and are intact.
import { mkdirSync, writeFileSync, readFileSync, renameSync, existsSync, readdirSync, appendFileSync, rmSync, openSync, closeSync } from 'node:fs';
import { createHash, randomBytes } from 'node:crypto';
import { join, resolve } from 'node:path';
import { hostname } from 'node:os';
import { DIRECTOR_ROOT, assertId } from './paths.mjs';
import { redact } from './redact.mjs';

export function jobsRoot() {
  return process.env.DIRECTOR_JOBS_DIR ? resolve(process.env.DIRECTOR_JOBS_DIR) : join(DIRECTOR_ROOT, 'jobs');
}

export function memoryRoot() {
  const d = process.env.DIRECTOR_MEMORY_DIR ? resolve(process.env.DIRECTOR_MEMORY_DIR) : join(DIRECTOR_ROOT, 'memory');
  mkdirSync(d, { recursive: true }); return d;
}

export function atomicWriteJson(file, data) {
  const tmp = `${file}.${process.pid}.${randomBytes(4).toString('hex')}.tmp`;
  writeFileSync(tmp, JSON.stringify(data, null, 2) + '\n');
  renameSync(tmp, file);
}

export function readJson(file) { return JSON.parse(readFileSync(file, 'utf8')); }

export function sha256File(file) {
  return createHash('sha256').update(readFileSync(file)).digest('hex');
}

export function jobKey(spec) {
  const basis = JSON.stringify({ adapter: spec.adapter, target: spec.target, kind: spec.kind });
  return createHash('sha256').update(basis).digest('hex').slice(0, 16);
}

export const TERMINAL = new Set(['awaiting_approval', 'approved', 'failed', 'escalated', 'cancelled']);

export class JobStore {
  constructor(root = jobsRoot()) { this.root = root; mkdirSync(root, { recursive: true }); }

  dir(jobId) { return join(this.root, assertId(jobId, 'job id')); }
  file(jobId) { return join(this.dir(jobId), 'job.json'); }
  artifactsDir(jobId) { const d = join(this.dir(jobId), 'artifacts'); mkdirSync(d, { recursive: true }); return d; }

  list() {
    if (!existsSync(this.root)) return [];
    return readdirSync(this.root, { withFileTypes: true })
      .filter((d) => d.isDirectory() && existsSync(join(this.root, d.name, 'job.json')))
      .map((d) => readJson(join(this.root, d.name, 'job.json')))
      .sort((a, b) => a.createdAt.localeCompare(b.createdAt));
  }

  get(jobId) {
    const f = this.file(jobId);
    if (!existsSync(f)) throw new Error(`no such job: ${jobId}`);
    return readJson(f);
  }

  /** Create a job unless an unfinished job with the same key exists. */
  create(spec, { force = false } = {}) {
    const key = jobKey(spec);
    const dup = this.list().find((j) => j.key === key && !TERMINAL.has(j.status));
    if (dup && !force) {
      const e = new Error(`duplicate job: ${dup.id} is already ${dup.status} for this target`);
      e.code = 'DUPLICATE_JOB'; e.existing = dup.id; throw e;
    }
    const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\..+/, '').toLowerCase();
    const id = `${stamp}-${spec.adapter}-${randomBytes(3).toString('hex')}`.slice(0, 80);
    const job = {
      id, key, schema: 'director.job/v1',
      objective: spec.objective, adapter: spec.adapter, target: spec.target, kind: spec.kind,
      options: spec.options || {},
      status: 'pending', stage: null,
      createdAt: new Date().toISOString(), updatedAt: new Date().toISOString(),
      stages: {}, plan: null, steps: 0, correctionCycles: 0,
      usage: { reasonerCalls: 0, inputTokens: 0, outputTokens: 0, notionalUsd: 0, extraSpendUsd: 0 },
      artifacts: {}, decisions: [], fixtures: spec.fixtures || [],
    };
    mkdirSync(this.dir(id), { recursive: true });
    this.save(job);
    this.log(id, { type: 'job_created', objective: spec.objective, key });
    return job;
  }

  save(job) {
    job.updatedAt = new Date().toISOString();
    atomicWriteJson(this.file(job.id), job);
  }

  log(jobId, event) {
    const line = JSON.stringify(redact({ at: new Date().toISOString(), ...event }));
    appendFileSync(join(this.dir(jobId), 'events.jsonl'), line + '\n');
  }

  logCheckpoint(jobId, r) {
    appendFileSync(join(this.dir(jobId), 'checkpoints.jsonl'), JSON.stringify({ at: new Date().toISOString(), ...r }) + '\n');
  }

  events(jobId) {
    const f = join(this.dir(jobId), 'events.jsonl');
    if (!existsSync(f)) return [];
    return readFileSync(f, 'utf8').trim().split('\n').filter(Boolean).map((l) => JSON.parse(l));
  }

  // ---- single-runner lock (process-local; not committed to git) ----
  lock(jobId) {
    const f = join(this.dir(jobId), '.lock');
    if (existsSync(f)) {
      const held = readJson(f);
      const alive = held.host === hostname() && pidAlive(held.pid);
      if (alive) { const e = new Error(`job ${jobId} is already running (pid ${held.pid})`); e.code = 'JOB_LOCKED'; throw e; }
      rmSync(f, { force: true }); // stale: previous container/process died
    }
    const fd = openSync(f, 'wx');
    writeFileSync(fd, JSON.stringify({ pid: process.pid, host: hostname(), at: new Date().toISOString() }));
    closeSync(fd);
    return () => rmSync(f, { force: true });
  }

  requestCancel(jobId) { writeFileSync(join(this.dir(jobId), 'CANCEL'), new Date().toISOString()); this.log(jobId, { type: 'cancel_requested' }); }
  cancelRequested(jobId) { return existsSync(join(this.dir(jobId), 'CANCEL')); }
  clearCancel(jobId) { rmSync(join(this.dir(jobId), 'CANCEL'), { force: true }); }
}

function pidAlive(pid) { try { process.kill(pid, 0); return true; } catch { return false; } }
