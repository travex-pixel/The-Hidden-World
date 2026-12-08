# Running DIRECTOR automatically (Claude Code cloud routines)

A routine (scheduled task) starts a fresh Claude Code cloud session on your
subscription. There are no API keys and no extra charge; runs count toward
your plan's usage. The session runs one autopilot tick:

1. Check out `claude/openworker-harness-builder-vhjm8p` and run `bash director/bin/setup.sh`.
2. `node director/bin/director.mjs autopilot`: this resumes unfinished jobs
   from their git checkpoints, otherwise starts the first `queued` item in
   `director/queue.json`.
3. DIRECTOR pushes a checkpoint after every stage, so a session that dies
   mid-run is picked up by the next tick.
4. It stops at the approval gate. It never approves or uploads, and the
   PreToolUse hook blocks publishing commands.

## Routine prompt (paste as a scheduled task, "new session each run")

```
Run one DIRECTOR autopilot tick for The Hidden World studio, unattended.
1. In the The-Hidden-World repository: git fetch origin claude/openworker-harness-builder-vhjm8p
   && git checkout claude/openworker-harness-builder-vhjm8p && git pull --ff-only.
   The owner authorises pushing DIRECTOR checkpoints to this branch.
2. bash director/bin/setup.sh
3. Run `node director/bin/director.mjs autopilot` in the background and wait for it
   to finish (it can take 10-20 minutes; do not start a second copy).
4. Make sure nothing under director/ is left uncommitted; if a push failed, push again.
5. Finish with: job id, final status, technical QA result, editorial score, package
   path, and anything that needs the owner. Never approve, upload or publish.
```

Suggested schedule: once a day. Routines can't run more often than hourly.
Each tick does at most one production, so overlapping ticks are safe (job lock
plus duplicate-job prevention).

## Manual trigger from the phone

Open a Claude Code session on the branch and say "run autopilot", or
"produce ep003". The `/director` skill handles it.
