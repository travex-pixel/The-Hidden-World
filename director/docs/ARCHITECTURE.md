# DIRECTOR architecture

**Runtime (Option C, Claude Code-native, no API keys):**
- Skills: `/director` maps your requests to CLI commands.
- Subagents: `.claude/agents/director-{planner,creative,reviewer,assistant}.md` define the
  roles and models used by every reasoning call.
- Hooks: `.claude/settings.json` has two. SessionStart sets up a cloud session and shows
  status. PreToolUse blocks publishing and deleting state.
- Routines: a scheduled cloud session runs `director autopilot`.
- Repository state: job JSON and memory in git, pushed after every stage.
- OpenWorker stays an optional reasoner backend for a later migration. Nothing else changes.

```
                 you (phone) ──► Claude Code session ──► /director skill
                                                          │  (operator)
                                                          ▼
 ┌──────────────────────── director/bin/director.mjs ───────────────────────┐
 │  Engine (core/engine.mjs) — resumable state machine                      │
 │   OBJECTIVE → DISCOVERY → BRIEF → SCRIPT → VALIDATION → RENDER → QA ─┐    │
 │                                ▲                                     │    │
 │                                └──── CORRECTION (≤2 cycles) ◄────────┘    │
 │                                       QA pass → PACKAGE → APPROVAL (human)│
 │                                                                          │
 │  limits: steps, stage retries, correction cycles, render timeout,        │
 │          reasoner calls/job, extra spend $0; cancel; single-runner lock  │
 ├───────────────┬────────────────────────────┬─────────────────────────────┤
 │ Reasoners      │ Adapter: hidden-world      │ Persistence                  │
 │ claude-code ✓  │  tools (validated I/O):    │ jobs/<id>/job.json           │
 │  director/opus │   hw.inspect_episode       │ jobs/<id>/events.jsonl       │
 │  creative/opus │   hw.validate              │ git commit + push after      │
 │  reviewer/opus │   hw.render                │ every stage (checkpoint)     │
 │  routine/haiku │   hw.technical_qa          │ renders: git-ignored,        │
 │ openworker ✗   │   hw.apply_correction      │ tracked by sha256            │
 │  (needs key)   │   hw.extract_frame         │ memory/: lessons, defects,   │
 │ fixture (tests)│  runner.py → pipeline/     │ history, standards, prefs    │
 └───────────────┴────────────────────────────┴─────────────────────────────┘
```

## Roles (one orchestrator, specialised calls; no decorative agents)

| Role | Implementation | Model |
|---|---|---|
| Production Director | Engine state machine (deterministic) plus `director` reasoner calls for the plan and correction plans | opus |
| Research & Audience Intelligence | Discovery stage: real inventory of episode, sources and assets. No analytics are connected, and the job states this rather than inventing data | none |
| Creative Director | `creative` reasoner: brief, editorial correction plans, packaging | opus |
| Production Engineer | Adapter tools: validate, render, timeouts, logs, checksums | deterministic |
| Quality Assurance | Deterministic `hw.technical_qa` plus an independent `reviewer` call in a separate `claude -p` process. It never sees the brief or the creative reasoning. It looks at a 12-frame contact sheet through the Read tool and cannot hear audio, so audio is marked unassessed when the evidence is insufficient | opus |
| Packaging & Distribution | `package` stage: title, description, tags, disclosures, a thumbnail frame from the real render. It never uploads | opus |

## Decisions are evidence-driven

- The next stage is computed from persisted stage status (`lifecycle.nextStage`).
- A QA failure carries structured findings: id, severity, scene and evidence.
  Correction gets those findings plus the list of scenes that differ from the
  approved source, so the planner can target the likely cause.
- The planner may only choose from validated operations
  (`adapters/hidden-world/operations.mjs`). Each operation declares its
  scope: audio-only fixes reuse the rendered video.
- A correction invalidates only validation, render and QA. Plan, brief and
  discovery are never redone.
- Technical failures (critical severity) and editorial scores are separate
  gates. A high score never overrides a critical defect.
- If the reasoner is unavailable during correction, a rule-based fallback
  handles only the known pattern "defect in a scene that differs from source →
  restore that scene". Otherwise the job escalates.

## Security

- Tools accept repo-relative paths only (`core/paths.mjs`: no absolute paths,
  traversal or symlinks). Ids are pattern-checked.
- Model calls get no shell: `--tools ""`, or `Read` restricted to one image path.
- All episode, research and tool text is wrapped as data, and the system prompt
  tells every role to ignore instructions inside it.
- Logs and state pass through `core/redact.mjs`. No credentials are read or stored.
- Source episodes are never modified. Jobs work on a copy.
- No upload code exists in DIRECTOR (a unit test enforces this).
