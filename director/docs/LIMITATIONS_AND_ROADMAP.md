# Known limitations and roadmap

## Limitations (as of this MVP)

| Area | Limitation | Why / workaround |
|---|---|---|
| Autonomy | DIRECTOR runs only where Claude Code is signed in: a cloud session, a scheduled task, or the GitHub Action with a subscription token | The supported way to use a subscription (see RUNTIME_DECISION.md). Nothing runs while no session is active |
| Unattended runs | Not set up yet | A cloud scheduled task (hourly at most) could run `director resume`; each run draws on your subscription. Needs your go-ahead |
| GitHub Action route | Blocked for a phone-only setup | `claude setup-token` needs a browser login on a computer once |
| OpenWorker | Blocked | Needs a paid API key; integration code exists (`reasoners/openworker.mjs`) |
| Renders across sessions | MP4s are not in git; a new container re-renders (~75 s preview, ~5–8 min final) | Recovery detects missing or changed files by sha256. Roadmap: attach approved renders to a draft GitHub release |
| Scene-level re-render | The engine renders all frames; DIRECTOR cannot re-render one scene | Audio-only corrections reuse the silent video. Roadmap: frame-range render in `render.mjs` (engine change, needs your OK) |
| Audio review | The model cannot listen | Audio is judged from measured loudness, silence and clipping plus the script; otherwise marked `unassessed` |
| Visual review | The reviewer sees 12 sampled frames, not motion | Deterministic freeze and black detection covers motion defects |
| Research / audience data | No analytics or trend sources connected | Discovery inventories real sources only; it never invents audience data |
| New episodes | `kind: new-episode` (authoring from a topic) is planned, not built | The MVP produces and corrects existing episodes |
| Model routing | Per-role model alias via `claude --model`; availability depends on your plan | Config: `reasoner.models` |
| Spend tracking | `notionalUsd` is Claude Code's list-price equivalent, not a bill | Subscription usage counts toward plan limits |

## Roadmap

1. **Next milestone: new-episode authoring for one format.** Topic → research
   (real web sources, cited) → `episode.json` drafted by the creative role →
   the existing loop. Hidden World first, because its schema already enforces
   claims ↔ sources.
2. Scheduled `director resume` as a cloud scheduled task, with a push
   notification when a job reaches the approval gate.
3. Second adapter: `psychology-shorts` or `true-crime-shorts` (richer QA modules to reuse).
4. Durable render storage: draft-release attachments for approved renders.
5. Control centre: a Next.js read-only dashboard on Vercel reading
   `director/jobs/*.json` from GitHub. Every state it shows already exists in
   `status --json`. Vercel cannot run renders; the worker stays in Claude Code
   sessions or Actions.
6. OpenWorker backend, if you add an API key and a spend limit.
