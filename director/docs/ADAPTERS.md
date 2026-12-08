# Production adapter guide

An adapter connects one production engine to DIRECTOR without changing the
orchestrator. Connected: `hidden-world`. Planned engines from the branch audit
are listed in `adapters/index.mjs` (`director adapters`).

## Contract

`adapters/<id>/index.mjs` exports:

```js
export const descriptor = {
  id, title, formats, requiredInputs, schema, assets,
  validation, render, outputs, qa, corrections, runtime, limitations,
};
export function createAdapter({ store, config }) {
  return {
    id, descriptor,
    tools,            // ToolRegistry: every side effect goes through a validated tool
    stages: {         // one async handler per lifecycle stage
      objective, discovery, brief, script, validation, render, qa, correction, package,
    },
    verifyArtifacts,  // (job) => [{ reason, invalidate: [stageIds] }] used on resume
  };
}
```

A stage handler receives `{ job, engine }`. It may mutate `job` (artifacts,
quality) and call `engine.ask(job, {role, purpose, task, input, schema})` for
model decisions. It returns:

| status | Engine behaviour |
|---|---|
| `ok` | stage done; checkpoint; next stage |
| `qa_failed` + `findings` | enter correction (or escalate after `maxCorrectionCycles`) |
| `escalate` + `reason` | stop for human review |
| `invalid`, `blocked`, `unavailable`, `missing_credentials`, `budget_exceeded` | hard failure, no retry |
| `error`, `timeout`, `provider_error`, `invalid_output` | retry up to the stage limit |

## Adding the next engine (recommended: `psychology-shorts` or `true-crime-shorts`)

1. Bring the engine's code onto this branch, or run it from its own branch in
   a worktree. Keep its CLI unchanged.
2. Write `runner.py` (or `.mjs`) that runs the engine against a job working copy.
3. Copy `adapters/hidden-world/index.mjs` and replace the tool bodies and the
   QA mapping (which checks are critical).
4. Define correction operations with argument schemas and an `audio`/`video` scope.
5. Add it to `ADAPTERS` in `adapters/index.mjs`, then run
   `director produce <episode> --adapter <id>`.

The COPYCAT (Naruto/Black Clover) engine uses harvested official anime stills.
Automating it at scale is a rights decision for you, not a technical one.
