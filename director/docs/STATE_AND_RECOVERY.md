# State, checkpoints and recovery

## What is persisted where

| Data | Location | In git? | Survives a reclaimed container? |
|---|---|---|---|
| Job state (stages, attempts, decisions, usage, artifact refs + sha256) | `director/jobs/<id>/job.json` | yes | yes (pushed after every stage) |
| Event log | `director/jobs/<id>/events.jsonl` | yes | yes |
| Plan, brief, QA reports, correction plans, package | `director/jobs/<id>/*.json`, `package/` | yes | yes |
| Working copy of the episode | `director/jobs/<id>/work/episode/` | yes (JSON + research.md) | yes |
| Renders, thumbnails, logs | `director/jobs/<id>/artifacts/` | **no** (binary, git-ignored) | **no**: detected and re-rendered |
| Memory: lessons, defects, history | `director/memory/*.jsonl` | yes | yes |
| Run lock, cancel flag | `.lock`, `CANCEL` | no | not needed |

Checkpoint = `git add` + pathspec-only `git commit` of that job's folder and
`director/memory`, then `git push` with 4 retries and backoff. A failed push is
recorded in `checkpoints.jsonl` (kept out of git, so a checkpoint never dirties its own folder) and printed by the CLI. It is never hidden.

## Resume rules (`director resume`)

1. A stale `.lock` (dead pid or a different machine) is removed.
2. A stage left `running` is marked `interrupted` and re-run. Its attempt counts.
3. `verifyArtifacts` checks each completed render's MP4 exists and matches its
   sha256. If it doesn't, render → QA → package are invalidated. Plan, brief,
   discovery and validation are kept, so no reasoner calls are repeated.
4. A render process group left alive by a crash on the same machine is killed
   (`render.pid`) before re-rendering.
5. Renders are deterministic (fixed seed), so a re-render reproduces the same
   video bytes. The recovery test checks the sha256 matches.

## Limits (config.json)

`maxStepsPerRun` 40 · `maxStageRetries` 2 · `maxCorrectionCycles` 2 ·
`renderTimeoutSec` 900 · `reasonerTimeoutSec` 300 · `maxReasonerCallsPerJob` 30 ·
`extraSpendLimitUsd` 0. Duplicate jobs for the same adapter, target and kind are
refused while one is unfinished (use `--force` to override).
