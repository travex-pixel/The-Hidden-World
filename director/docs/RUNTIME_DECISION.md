# Runtime and authentication decision

**Decision: Option C, a standalone Node orchestrator that uses Claude Code
(`claude -p`) as its model runtime.** OpenWorker is integrated as an optional
backend but is **blocked** in this configuration.

## What was tested (2026-12-08, in a Claude Code cloud session)

| Probe | Result |
|---|---|
| Install `@openworkerai/harness-sdk@0.1.0-beta.6` (the version the installed skill pins) | Installs, including the Linux x64 runtime |
| `Harness.start`, `registerTools`, `createAgent`, `agent.ready()` with no key | All succeed: the Rust harness runs here |
| `setModelProvider({api:'anthropic', apiKeyEnv:'ANTHROPIC_API_KEY'})` with no key | `Provider key is unavailable` |
| Running a turn | `Harness rejected the request` |
| `claude -p ... --model haiku --output-format json` | Works, about 1 s |
| `claude -p ... --json-schema <schema>` | Returns validated `structured_output` |

## Why not Option A (native OpenWorker)

The SDK's provider types are `"responses" | "chat-completions" | "anthropic"`
over HTTP with `apiKey`, `apiKeyEnv` or bearer `getToken()`. It has no
Claude-subscription login, and its `scripted` mode only works in a development
harness built with test support. Making it work would mean extracting this
session's credentials or pointing it at a private proxy endpoint. Both are
explicitly out of bounds.

## Why not Option B (Claude Agent SDK)

The docs say: "Unless previously approved, Anthropic does not allow third party
developers to offer claude.ai login or rate limits for their products,
including agents built on the Claude Agent SDK. Use the API key authentication
methods…" ([agent-sdk overview](https://code.claude.com/docs/en/agent-sdk/overview)).
It is the same API-key requirement.

## Why Option C is legitimate

- Claude Code non-interactive mode is a documented, supported interface.
- Cloud sessions and scheduled tasks "always use your subscription credentials".
  Usage "counts toward your plan's usage limits" ([docs](https://code.claude.com/docs/en/claude-code-on-the-web)).
- In CI, `CLAUDE_CODE_OAUTH_TOKEN` from `claude setup-token` is documented for
  "CI pipelines and scripts" ([authentication](https://code.claude.com/docs/en/authentication)).
  The official GitHub Action accepts it: "runs use your Claude subscription
  instead of API billing" ([github-actions](https://code.claude.com/docs/en/github-actions)).
- DIRECTOR never reads, stores or forwards a token. It runs the `claude` binary,
  which authenticates itself.
- Expectation: subscription limits assume "ordinary, individual usage". DIRECTOR
  is a personal tool for one person's studio, not a product offered to others.

## Consequences

- **Zero extra spend.** `config.json` has `extraSpendLimitUsd: 0` and
  `allowPaidApi: false`. `notionalUsd` in job usage is Claude Code's list-price
  equivalent, recorded for visibility. It is not billed.
- **DIRECTOR needs a signed-in Claude Code** wherever it runs: a cloud session,
  a scheduled task (cloud routine), or a GitHub Action with a subscription
  OAuth token. `claude setup-token` needs a computer with a browser once, so
  the Action route is blocked for a phone-only setup until then.
- **To switch to OpenWorker later:** set `ANTHROPIC_API_KEY`, set
  `allowPaidApi: true` and a non-zero `extraSpendLimitUsd`, run
  `npm install` in `director/`, and set `reasoner.backend: "openworker"`.
  The engine, tools, adapters and state are unchanged.
