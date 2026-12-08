// Path confinement for every tool argument that names a file.
import { resolve, relative, isAbsolute, sep } from 'node:path';
import { realpathSync, existsSync, lstatSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

export const REPO_ROOT = resolve(fileURLToPath(new URL('../../', import.meta.url)));
export const DIRECTOR_ROOT = resolve(REPO_ROOT, 'director');

export class PathError extends Error {}

/** Resolve a repo-relative path and refuse anything outside `root`. */
export function confine(relPath, root = REPO_ROOT) {
  if (typeof relPath !== 'string' || !relPath.length) throw new PathError('path must be a non-empty string');
  if (relPath.includes('\0')) throw new PathError('path contains NUL');
  if (isAbsolute(relPath)) throw new PathError(`absolute paths are not accepted: ${relPath}`);
  const abs = resolve(root, relPath);
  const rel = relative(root, abs);
  if (rel === '' ) return abs;
  if (rel.startsWith('..') || isAbsolute(rel)) throw new PathError(`path escapes its root: ${relPath}`);
  // Refuse symlinks on the existing part of the path (they could point outside).
  let cur = root;
  for (const part of rel.split(sep)) {
    cur = resolve(cur, part);
    if (!existsSync(cur)) break;
    if (lstatSync(cur).isSymbolicLink()) throw new PathError(`symlinks are not accepted: ${relPath}`);
  }
  if (existsSync(abs)) {
    const real = realpathSync(abs);
    const r2 = relative(realpathSync(root), real);
    if (r2.startsWith('..') || isAbsolute(r2)) throw new PathError(`path escapes its root: ${relPath}`);
  }
  return abs;
}

export const ID_PATTERN = '^[a-z0-9][a-z0-9._-]{0,79}$';
export function assertId(id, what = 'id') {
  if (typeof id !== 'string' || !new RegExp(ID_PATTERN).test(id)) throw new PathError(`invalid ${what}: ${JSON.stringify(id)}`);
  return id;
}
