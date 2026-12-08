# DIRECTOR: autonomous production director

DIRECTOR operates the studio's existing video engines. It plans a production,
runs the real engine, checks the output, fixes what failed with targeted edits,
packages the result, and stops at a human approval gate. Its state lives in
git, so a phone-driven cloud session can die at any point and the next one
carries on.

- **Runtime:** a Node orchestrator. Its reasoning steps call Claude Code
  (`claude -p`) on your subscription. There is no API key and no extra spend.
  See [docs/RUNTIME_DECISION.md](docs/RUNTIME_DECISION.md).
- **OpenWorker:** integrated as a backend (`reasoners/openworker.mjs`) but
  blocked: it needs a paid API key.
- **Connected engine:** The Hidden World / Dark Psychology / FIVE MESSAGES
  shorts (`pipeline/` on this branch). Other engines are listed by
  `director adapters`.

## Using it from your Android phone

Open a Claude Code session on this repository and branch, and talk normally.
The `/director` skill maps what you say onto the commands:

| You say | What happens |
|---|---|
| "Produce ep004 and get it ready for review" | `director produce ep004-compliment-deadline`, run in the background |
| "What is DIRECTOR doing?" | `director status`: jobs, stages, QA score, next action |
| "Carry on" (in a new session) | `director resume`: continues every unfinished job from its last checkpoint |
| "Show me the QA report" | Claude reads `director/jobs/<job>/qa-N.json` and summarises it |
| "Approve it" | `director approve <job> --by <you>`. This records approval; nothing is uploaded |
| "Stop" | `director cancel <job>` |

First command in a fresh session, if the skill doesn't do it for you:

```bash
pip install -q -r requirements.txt && npm install --no-save --silent playwright@1.56.1
node director/bin/director.mjs doctor
```

A preview production of a 45 s episode takes about 3–6 minutes: one or two
renders of about 75 s each, plus 4–6 model calls.

## Commands

```
director produce <episode> [--quality preview|final] [--objective "..."] [--no-editorial-gate]
director resume [<job>]          director status [<job>] [--json]     director log <job>
director cancel <job>            director approve|reject <job> --by <name> [--note ...]
director adapters                director tools                      director tool <adapter> <tool> '<json>'
director stages                  director doctor
Test-only flags (clearly labelled in the job): --seed-defect <scene>, --seed-schema-error <scene>,
  --seed-render-crash <scene>, --reasoner fixture
```

## What a job produces

`director/jobs/<job>/`: `job.json` (state), `events.jsonl` (log), `plan.json`,
`brief.json`, `discovery.json`, `qa-N.json` (technical checks and editorial
scorecard), `correction-N.json`, `package/package.json` and `description.md`,
and `work/episode/` (the working copy). Renders are in `artifacts/`, which is
not in git.

## Docs

[Architecture](docs/ARCHITECTURE.md) · [Runtime decision](docs/RUNTIME_DECISION.md) ·
[Adapters](docs/ADAPTERS.md) · [Tool contracts](docs/TOOLS.md) ·
[State & recovery](docs/STATE_AND_RECOVERY.md) · [Repository audit](docs/AUDIT.md) ·
[Test results](docs/TEST_RESULTS.md) · [Limitations & roadmap](docs/LIMITATIONS_AND_ROADMAP.md)

## Tests

```bash
cd director && node --test tests/unit.test.mjs          # ~2 s, isolated components
cd director && node --test tests/integration.test.mjs   # ~10 min, real pipeline renders
```
