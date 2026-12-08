import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { DIRECTOR_ROOT } from './paths.mjs';
export function loadConfig() {
  const cfg = JSON.parse(readFileSync(join(DIRECTOR_ROOT, 'config.json'), 'utf8'));
  // Environment overrides for tests and one-off runs (never for spending).
  if (process.env.DIRECTOR_REASONER) cfg.reasoner.backend = process.env.DIRECTOR_REASONER;
  if (process.env.DIRECTOR_RENDER_TIMEOUT_SEC) cfg.limits.renderTimeoutSec = Number(process.env.DIRECTOR_RENDER_TIMEOUT_SEC);
  if (process.env.DIRECTOR_NO_PUSH) cfg.persistence.push = false;
  if (process.env.DIRECTOR_NO_GIT) cfg.persistence.gitCheckpoint = false;
  return cfg;
}
