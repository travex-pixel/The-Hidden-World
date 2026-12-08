// Git checkpoints: the only storage that reliably outlives a cloud container.
// Commits ONLY this job's state directory and director/memory (render binaries
// and locks are git-ignored), using a pathspec commit so unrelated staged work
// is never swept in. Push is best-effort with backoff; a failed push leaves a
// local commit and is reported, never hidden.
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { relative } from 'node:path';
import { REPO_ROOT } from './paths.mjs';
const pexec = promisify(execFile);

async function git(args, opts = {}) {
  return pexec('git', args, { cwd: REPO_ROOT, timeout: 60000, maxBuffer: 1 << 20, ...opts });
}

export async function checkpoint(job, label, config, jobDir) {
  try {
    const dir = relative(REPO_ROOT, jobDir || `${process.env.DIRECTOR_JOBS_DIR || REPO_ROOT + '/director/jobs'}/${job.id}`);
    if (dir.startsWith('..')) return { status: 'skipped', detail: 'jobs dir outside repository' };
    const paths = [dir, 'director/memory', 'director/queue.json'];
    await git(['add', '--', ...paths]);
    const { stdout: staged } = await git(['diff', '--cached', '--name-only', '--', ...paths]);
    if (!staged.trim()) return { status: 'nothing_to_commit' };
    await git(['commit', '-q', '-m', `director: checkpoint ${job.id} (${label})`, '--', ...paths]);
    const { stdout: sha } = await git(['rev-parse', '--short', 'HEAD']);
    if (!config.persistence.push) return { status: 'ok', commit: sha.trim(), pushed: false };
    const { stdout: branch } = await git(['rev-parse', '--abbrev-ref', 'HEAD']);
    for (let i = 0, wait = 2000; i < 4; i++, wait *= 2) {
      try { await git(['push', '-q', '-u', 'origin', branch.trim()], { timeout: 120000 }); return { status: 'ok', commit: sha.trim(), pushed: true }; }
      catch (e) { if (i === 3) return { status: 'push_failed', commit: sha.trim(), detail: String(e.stderr || e.message).slice(0, 300) }; await new Promise((r) => setTimeout(r, wait)); }
    }
  } catch (e) {
    return { status: 'error', detail: String(e.stderr || e.message).slice(0, 300) };
  }
}
