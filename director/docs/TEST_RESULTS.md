# Test results (2026-12-08, Claude Code cloud session, 4 vCPU)

Legend: ✅ working and tested · 🟡 implemented, unverified · 📋 planned ·
🔒 blocked by authentication · ⛔ blocked by environment

## Automated tests

`node --test tests/unit.test.mjs`: **25/25 pass** (about 2 s). These use isolated
components: a fake adapter and the labelled fixture reasoner. **They are not
end-to-end evidence.**

`node --test tests/integration.test.mjs`: **6/6 pass** (about 4 min). These use
the real pipeline: real schema validation, Piper narration, Chromium frames and
ffmpeg. The reasoner is the fixture backend, because these tests target the
engine and the tools. The timeout test failed on the first run (a real
contract mismatch). It was fixed and rerun separately.

| Acceptance criterion | Test | Status |
|---|---|---|
| Invalid episode schema | integration: seeded missing `transition` → fails at validation, 1 attempt | ✅ |
| Missing assets | integration: missing renderer JS and research.md detected at discovery | ✅ |
| Failed rendering | integration: seeded renderer crash → exit 5, retried once, job failed | ✅ |
| Render timeout | integration: 4 s limit → `timeout`, no orphaned render processes | ✅ |
| Failed QA | real E2E: frozen scene → `qa_failed` | ✅ |
| Successful targeted correction | real E2E: model chose `restore_scene_from_source(s08_frozen)` → technical QA passed | ✅ |
| Duplicate job prevention | unit | ✅ |
| Interrupted execution and recovery | integration: process group SIGKILLed mid-render + artifacts deleted → resume redoes only render/QA/package | ✅ |
| Recovery in a fresh container | real demo: new `git clone` of the pushed branch → `director resume` → finished at the approval gate | ✅ |
| Retry limit enforcement | unit: stage retries, per-kind correction cycles, escalation | ✅ |
| Invalid tool arguments | unit (and a real case in the integration run) | ✅ |
| Missing credentials | unit: fake `claude` reporting a login failure → `missing_credentials`; OpenWorker without a key | ✅ |
| Unavailable model provider | unit: missing `claude` binary → `unavailable`, hard fail, no retries | ✅ |
| Publication approval enforcement | unit: approve refused unless awaiting approval with technical pass and a named approver; no upload code exists | ✅ |
| Cancellation, step limit, call budget, redaction, path confinement | unit | ✅ |

## Real end-to-end run (no fixtures in reasoning)

Job `20261208t102838-hidden-world-54142e`, ep004, preview quality, **labelled seeded defect**
(`seed_blank_scene` on `s08_frozen`). Every reasoning step was a real `claude -p` call.

1. Plan (director/opus): episode-specific. It flagged on its own that the
   episode makes 1 claim with 0 sources.
2. Discovery → brief (creative/opus) → working copy plus seeded defect → validation ✓ → render (74 s).
3. QA: stock `verify.py` 12/12 PASS, but DIRECTOR's freeze detection found
   **4.13 s frozen in s08_frozen** (critical).
4. Correction 1 (director/opus): diagnosed that s08 was the only scene differing
   from the approved source, and chose `restore_scene_from_source`.
   Re-render → technical PASS.
5. Independent review (reviewer/opus, separate process, viewed the 12-frame
   contact sheet): **70/100** with specific observations. Examples: a soft hook
   with no stake in the first 3 s; a 6.6 s mid-video stretch with no voiceover;
   a top-bar artifact; the end title over Theo's face; a -0.6 dB peak.
6. Editorial correction (creative/opus): 2 captions plus 1 timing change →
   re-render → **70/100** (no change).
7. Escalated for human review. Correct per policy: the score target was not met.

**Bugs this run exposed, all fixed:**

- The planner was told the overall cycle number instead of the per-kind cycle,
  so it acted as if this was its final attempt.
- The escalated stage was left marked `running`.
- The editorial lesson verdict was mislabelled.
- The checkpoint log line dirtied the job folder.

The two records written by the buggy version were corrected, with a
`manual_record_fix` event in the job log.

## Packaging and approval gate demo

Job `20261208t103739-hidden-world-7cb535`. **DEMO with the editorial gate
disabled**: the score is recorded but does not block. It ran with
`--max-steps 6` to pause after render. Then a **fresh clone** of the branch
(no local files) ran `director resume`: recovery detected the missing render,
re-rendered, ran QA (technical PASS, editorial 69), packaged, and stopped at
`awaiting_approval`. The package contains:

- a title, 3 alternatives, a description and 14 tags
- AI and fiction disclosures
- a thumbnail extracted from the real render at 22.8 s
- `recommendPublication: false` (score below 85; preview render)
- `NOT PUBLISHED`

Usage for both jobs: 12 reasoner calls in total, **extra spend $0**.

## Not verified / blocked

- 🔒 OpenWorker backend live run: needs an API key and a spend limit. Code exists.
- 🔒 GitHub Action route: needs `claude setup-token` on a computer once.
- 🟡 `--quality final` through DIRECTOR (should work; not run, to save compute).
- 🟡 Audio-only correction reusing the video (`--reuse-video` path): implemented,
  not exercised by a real run.
- 📋 New-episode authoring, scheduled unattended runs, second adapter, control centre.
- Cross-machine render determinism: the same machine reproduced identical
  bytes; a fresh container produced a 0.15 s longer render.
