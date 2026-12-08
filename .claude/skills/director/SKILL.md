---
name: director
description: Operate DIRECTOR, the studio's production orchestrator - produce or resume an episode job, check status, review QA and packages, approve or reject at the publication gate. Use when the user asks to produce, render, QA, fix, package, resume or approve an episode, or asks what DIRECTOR is doing.
---

# Operating DIRECTOR

DIRECTOR is a Node CLI at `director/bin/director.mjs`. It owns the production
state machine; you (this Claude Code session) are its operator. Its reasoning
steps call `claude -p` on the user's subscription. Never call a paid API.

## Native pieces

- Hooks (`.claude/settings.json`): SessionStart runs `director/bin/setup.sh` in cloud
  sessions and prints `director status`. The PreToolUse guard blocks any upload/publish
  command unless the owner approved it in this conversation.
- Subagents (`.claude/agents/director-*.md`): planner, creative, reviewer (opus) and
  assistant (haiku). The engine's reasoning calls use these definitions. In an
  interactive session you may also call them with the Agent tool for ad-hoc
  creative or review questions. Never let `director-creative` review its own work.
- Routines: `director autopilot` is the unattended entry point (see director/docs/ROUTINES.md).

If setup did not run: `bash director/bin/setup.sh && node director/bin/director.mjs doctor`.

If `status` shows a job that is `running`/`paused`, run `director resume` first.

## Commands (map the user's words to these)

| User says | Run |
|---|---|
| "produce ep004" / "make the next episode publish-ready" | `node director/bin/director.mjs produce <episode-id> [--quality final]` |
| "carry on" / "resume" | `node director/bin/director.mjs resume` |
| "do the next thing" / "run autopilot" | `node director/bin/director.mjs autopilot` (resume unfinished, else next item in `director/queue.json`) |
| "add X to the queue" | edit `director/queue.json` (status `queued`), commit and push |
| "accept it anyway" (escalated job) | `resolve <job> --by "<name>" --decision accept-editorial` then `resume` |
| "what's happening" | `node director/bin/director.mjs status [<job>]` and `log <job>` |
| "stop it" | `node director/bin/director.mjs cancel <job>` |
| "approve it" | Show the package and QA first, then `approve <job> --by "<user's name>"` only on explicit approval |
| "what engines do we have" | `node director/bin/director.mjs adapters` |

Long renders: run `produce`/`resume` with the Bash tool in the background and
tell the user you'll report back; never poll in a tight loop.

## Rules

- Publication needs the user's explicit approval in THIS conversation. `approve`
  never uploads; uploading remains the separate `upload-youtube` workflow and
  you must not trigger it without a separate explicit instruction.
- Report results from `status --json` and the QA report files, never from memory.
  Say plainly when a score was produced by the `fixture` backend (test only),
  or when a criterion is `unassessed`.
- Do not edit `episodes/<id>/` to fix a job: corrections happen in the job's
  working copy through DIRECTOR's correction operations.
- After a run, `git push` is done by DIRECTOR's checkpoints; confirm with
  `git status` that nothing under `director/jobs/` is left uncommitted.
