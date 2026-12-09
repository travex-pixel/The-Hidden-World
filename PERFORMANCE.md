# PERFORMANCE.md — Naruto engine (copycat) production performance

Status: optimised pipeline is the default on branch `ccr-4fceea34-lz5gl2`. Benchmarks below are MEASURED in one Claude Code
cloud container (4 vCPU, 15 GiB RAM, no GPU, ffmpeg 6.1 / libx264) unless marked *estimate*.

> **Update (V-Next sprint, 2026-12):** the numbers below are Overdrive's, measured on p3-s1 in another container. `SPRINT.md`
> has the re-measurement on p4-s1 and the further gains (cold render 1,496 s -> 951 s, byte-identical picture; shot timebase for
> dialogue edits; scheduler, preflight, handover). The profile statement "x264 is about half the CPU" held for one still shot
> only; on the programme mix frame maths was the larger share until V-Next, and x264 is the larger share now.

## Benchmarks (measured)
Segment `naruto-1000y-p3-s1`: 1,055.9 s of video, 31,677 frames at 1920x1080 / 30 fps, 263 shots (272 farm segments), x264 crf 20
(production settings). Same container for every row: 4 vCPU, 15 GiB, no GPU. "Before" = the previous driver exactly as production
ran it (`compositor --mux --crf 20 --workers 2`).

| Task | Before | After | Speed-up |
|---|---|---|---|
| First full render (cold, picture) | 2,386 s (0.44x realtime) | 1,707 s / 1,803 s (two runs; 0.62x / 0.59x realtime) | **1.32-1.40x** |
| Same render, nothing changed | ~10-15 s (concat) *estimate* | 7.3 s | ~1.5x |
| `produce status` (what is cached, ETA) | — | 0.6 s | new |
| One shot changed (s120 crop, 123 fr) | ~20-25 s *estimate from the baseline's per-shot time (10.5 s) + concat* | 21.7 s | ~1x |
| One caption changed (95 fr) | ~25 s *estimate (12.8 s shot)* | 23.2 s | ~1x |
| One chapter's camera changed (40 shots, 5,077 fr) | ~330 s *estimate (2-worker LPT of the baseline's shot times + concat)* | 270 s | ~1.2x |
| Dialogue line re-voiced at 700 s (+0.6 s; everything after moves) | 2,386 s (the old key hashed the programme length: everything re-renders) | ~560 s for 84 of 272 segments (10,721 fr); measured as 150 s, killed, + 497 s resumed | **~4.3x** |
| Render killed mid-way, same command again | starts from zero (markers were written after the whole pool) | keeps every published segment (demonstrated twice: a full render killed after its last segment resumed in 8.3 s; the dialogue render killed at 150 s kept its 8 finished segments) | from zero -> resume |
| Renderer code touched without a content change (checkout, merge, re-download of identical images) | everything re-renders (mtime keys) | nothing re-renders (content keys; measured: `touch` on every renderer file and every vault image, `status` still 272/272 cached) | 2,386 s -> 7 s |
| Look at 3 exact frames (Mode A) | full render or manual script | 4.3 s | new |
| Preview one shot / one chapter at 540p (Mode B) | — | 4.2 s / 130 s (295 s of programme, 2.26x realtime) | new |
| mux + `qa_verify` (same master; reports compared field by field: identical) | 9.2 s + 273.6 s | 9.2 s + 186.3 s | 1.47x (QA) |
| **Whole picture pipeline, cold** (render + mux + QA) | ~2,669 s (44.5 min) | ~1,900-2,000 s (32-33 min) | **~1.35x** |

* **CPU**: before 81 % busy (19 % idle with 2 workers), after 98-99 % busy (4 workers, ffmpeg 1 thread each).
* **Memory**: peak +9.4 GiB over idle with 4 workers (crowd-scene chunks are the peak), within 15 GiB; the farm caps workers by
  available memory (1.2 GB each) and shares the CPU budget with other renders running in the container.
* **Why the first render is "only" ~1.4x.** Profiling one still shot (cProfile + child rusage): Python frame maths 79-86 ms/frame,
  x264 (`-preset faster -crf 20`, 1080p, per-frame film grain) **72-94 ms/frame** on one core; the RGB->YUV conversion is 10 ms
  of that. The encoder settings are a quality requirement and every frame carries grain, so ~half of the CPU per frame cannot be
  reduced without lowering quality. The old run left ~19 % of 4 CPUs idle and spent 244 ms of CPU per frame; the new one keeps
  all 4 busy and spends 211 ms (crowd culling + single-threaded x264, which is more CPU-efficient). On this hardware the
  remaining headroom for a cold render is small; more cores scale it (no shared state between workers).
* **Visual regression**: every composed frame is bit-identical to the old renderer's (frame-hash harness on 11 shots of every
  type; `produce selftest` chunked == whole-shot for 9 shots incl. the 2,600-sprite crowd). Encoded pictures, all 31,677 frames:
  PSNR 52.8 dB average, SSIM 0.9977, 12,963 frames decode identically; the rest differ only by x264 run-to-run variance (the old
  run used 4 encoder threads, chunked shots start new GOPs): against the exact source frames both encodes score the same
  (stills 39.4-41.8 dB both; crowd 29.1-30.3 dB both, optimised marginally ahead on average). Two optimised cold runs produced
  byte-identical pictures (deterministic).
* **Frame-integrity QA** (`frame_qa`) on the whole segment: 0 frozen, 0 blank, 0 black-rectangle frames (after the rectangle test
  removed 20 false positives on a night-graded close-up).

Repeat any row: `produce status`, `compositor <p> --crf 20` (cold: empty `build/copycat/<p>/video/seg`), `compositor <p> --crf 20
--edit <revised edit.json>`, `produce frames|preview|selftest <p>`. Raw logs were kept in the session scratchpad only.

## What was slow (evidence)
| Finding | Evidence | Fix |
|---|---|---|
| Production ran `--workers 2` on 4 CPUs | vmstat during the baseline: ~25-40 % idle CPU | `--workers auto` = CPU budget (affinity + cgroup quota), shared with other renders, capped by memory |
| Cache keys used **mtimes** of code and images | `compositor.code_stamp()` / `shot_hash()` | content hashes (`render_cache.py`); fresh clones, checkouts and re-downloaded images reuse identical work |
| Key missed renderer modules (`captions_kinetic.py`, `words.py`, `whitelist.py`, `franchise.py`, ...) | static import scan vs `CODE_FILES` | key = content of the renderer's whole import closure + fonts |
| Key contained the programme length | `shot_hash` hashed `job["total"]` | only shots inside the fade-out depend on it |
| Resume did not work: `.hash` markers written after the WHOLE pool | `render_project` loop | each segment is verified and published atomically the moment it finishes |
| One failure aborted everything; a dead worker could hang `Pool.imap` | `multiprocessing.Pool` | `ProcessPoolExecutor`, per-job retries, pool rebuilt after a crash |
| Scene-builder crowd shots: 0.2-0.3 fps in ONE process (long pole at the end of every LPT schedule) | cProfile: `scene.Sprite.draw` 2,600 calls / frame, 190 M px blended per frame | 30-frame chunks across all workers + exact occlusion culling (1.5-3x) |
| `qa_verify` decoded the master 3x in sequence | code | the passes run side by side |
| Fresh container has no vault images | `.gitignore` | `produce setup` / `vault_fetch` restores exactly the ids a project uses, dHash-verified |

Measured and left alone: x264 encoding (~half the CPU per frame, but its settings are the quality bar), pipe backpressure,
filesystem I/O, concat (stream copy, ~5 s). The per-frame still path (Pillow bicubic resample from a pre-graded, pre-scaled source)
was already lean; in-place versions of the caption / scoreboard blends were bit-exact but saved ~3 % (noise) and were reverted.

## Architecture
```
copycat.produce  (one command: setup | status | frames | preview | final | selftest)
   └─ compositor.render_project  ── build_jobs (unchanged frame maths) ── segment_jobs: chunk_ranges + render_cache.segment_key
         └─ render_farm.run  (generic: store, LPT schedule, workers, retries, telemetry, report)
               └─ compositor._farm_worker = render_segment(frame range) + frame_qa.segment_findings
         └─ concat (stream copy) ── frame_qa.boundary_findings ── manifest + render report
   └─ mux (unchanged) ── qa_verify (passes in parallel) ── production_report.json
```
* **Segment store** `build/copycat/<p>/video/seg/<key>.mp4|.json`. A segment is valid only with a sidecar whose frame count and byte
  size match; publication = verify packets -> rename -> write sidecar (atomic). `.part` files are never trusted.
* **Determinism contract.** `chunk_ranges` depends only on the shot (never on the worker count), so keys are stable across
  machines. Chunked frames are bit-identical to whole-shot frames for every shot type in a real segment (stills, powers,
  duos, clone grids, inserts, dissolves, flash-forward, scene composites incl. the 2,600-member crowd); cards are never chunked
  (their text cache makes a mid-shot start differ by one frame). Re-check on any machine: `python -m copycat.produce selftest <p>`.
* **Legacy** `--legacy` = the previous driver, untouched, for regression recovery.

## Incremental revisions — what re-renders
| Change | Re-rendered |
|---|---|
| A shot's frame, crop, camera, power, grade, transition | that shot (+ the next one if it dissolves from it) |
| Caption text / timing | shots where that caption is on screen |
| A vault image's pixels (re-edit, rebuilt `ns_` / `sc_`) | shots using it |
| Renderer code / fonts | everything (by design: any pixel may change) |
| Dialogue line (audio re-run moves the timeline) | shots from the edited beat onward; shots before it are reused |
| Duration only (tail) | only shots inside the fade-out |

Shots AFTER a timing change are not reused even if their pictures are identical: their absolute frame numbers, caption timings,
grain phase and scoreboard timing change, and making them shift-invariant would need the audio engine to move later beats by whole
frames plus renderer changes (grain phase, badge breathing phase). Deliberately out of scope: it touches the timeline contract.

## Persistence across Claude Code sessions
* **Within a container** (all runs, revisions, interruptions of a session): fully persistent, demonstrated.
* **Across sessions: not available here.** Each session starts on a fresh container; `build/` and git-ignored caches are gone.
  The only free store that survives is git, and video segments (~0.3-1 GB per 17-minute segment) must not go into git.
  GitHub Release assets were tried as an external store: creating releases is refused for this session type (HTTP 403).
  What makes a new session fast instead: content keys (nothing depends on mtimes), `produce setup` (restores the vault images a
  project needs in ~2.5 min) and the committed edit/project data. A future option if the owner wants it: a GitHub Actions
  workflow (allowed to write releases/caches) or an environment with a persistent volume; the store layout (`seg/<key>.*`) is
  ready to be synced as-is.

## Adopting the farm in other engines
| Piece | Portable? | How |
|---|---|---|
| `render_farm.py` (store, resume, retries, workers, telemetry) | yes, no Naruto code | jobs = `{key, frames, cost, label}`, worker writes `job["out"]` |
| `render_cache.file_digest`, content keys | yes | hash the job's inputs: plan slice JSON + asset bytes + renderer code |
| `frame_qa.py` | yes | any H.264 segment |
| `produce` modes A-D | pattern | per engine CLI |
| chunking, crowd culling, scoreboard keys | Naruto-specific | — |

* **True crime** (`claude/true-crime-documentary-vwz6m8`, `documentary/render.mjs`): already splits frames over N Chromium workers
  but deletes `.segments` every run (no reuse, no resume). Adoption: Python farm job per scene (key = scene plan JSON + assets +
  renderer JS digest), worker = `node documentary/render.mjs plan.json out --from S --to S`.
* **Psychology shorts / historical docs / Hidden World shorts** (`pipeline/render.mjs`): one Chromium page, sequential screenshots;
  short videos, so the farm's value is resume + parallel scenes when they get longer.
* **BREAKPOINT / Reddit stories**: not in this repository's branches; same recipe.
Nothing in those branches was modified.

## Known issues and findings
* **Kinetic-caption colours vs CONTRACT §31** (found while checking that `produce` and `python -m copycat.compositor` give the
  same keys). Production ran the compositor as `__main__`; `captions_kinetic` imported a second copy of the module that never
  saw `apply_franchise()`, so every accepted master has the legacy caption palette (lit word warm yellow, labels grey for
  every speaker) where §31 describes speaker colours. Importing callers (`storyboard`, the new `produce`) got the franchise
  palette, i.e. a picture that differed from the master. `build_jobs` now passes the legacy table explicitly: every entry
  point renders the accepted look, byte for byte (checked on NARUTO / MASKED_MAN / CLONE captions and a duo). Turning on
  speaker colours is a creative decision for the owner (one line in `build_jobs`; it re-renders captioned shots).
* Timing edits re-render every shot after the edit (shift-invariant reuse would change the timeline contract).
* Single-shot edits were already incremental in the old driver within one container; the new driver is at parity there
  (~22 s). A changed shot renders on one worker unless it is heavy or long (chunking is a property of the shot, so keys stay
  stable); splitting every shot into chunks would make a one-shot edit ~2x faster at the cost of more keyframes - not done.
* No cross-session cache (see above): a new session re-renders a segment once (~29 min) before revisions become incremental.

## Finding from the Part 4 sync: uncommitted mattes
`assets/cache/naruto/mattes/` is git-ignored; mattes only reach other sessions when force-added. Part 4 s1 uses two scene
composites whose mattes exist only in the production container: `sc_0301` (matte `nr_3023_48e8871eb9.png`, shot s001) and
`sc_0123` (matte `nr_1749_871e334f0a.png`, shots s144, s155, s216, s249). Any NEW container (either driver) cannot rebuild
them without `rembg`. Fix on the production side: `git add -f assets/cache/naruto/mattes/nr_3023_48e8871eb9.png
assets/cache/naruto/mattes/nr_1749_871e334f0a.png` and commit. Until then `produce setup` names the missing mattes (it used to
crash), `status` lists the blocked shots, a final refuses to start, and every other shot can still be previewed / rendered
(`--shots`, `--range`, `produce frames`).

## Migrating into the production branch (needs the owner's approval; not done)
**This branch already contains production up to `34dcdc9`** (merged in on 2026-12-08: Part 4 s1 data + accepted picture, vault
entries, cast, seven-digit scoreboard, mapper fix; no conflicts). `git diff origin/ccr-3c48c771-jp052b HEAD` shows only the
performance files, so merging this branch into production is a fast-forward for as long as production has not moved further.
Checked on production's live project (`naruto-1000y-p4-s1`): `produce setup` / `status` / `frames` / `selftest` work, and a
48.6 s range rendered by the new and the old driver matches (SSIM 0.997, the same encoder-variance level as the p3 benchmark).
To stay in step while production keeps changing, repeat step 2 at any time (it only writes to this branch). Procedure:
1. Make sure no render or audio job of the production session is running (`python -m copycat.renders`), or agree a moment.
2. On the performance branch: `git fetch origin ccr-3c48c771-jp052b && git merge --no-edit FETCH_HEAD` (bring production in
   first, so its newest data wins wherever both touched a file; likely conflict spots if it moves further: `copycat/CONTRACT.md`,
   `handoff/NEW_SESSION_PROMPT.md`, `copycat/compositor.py`).
3. `python -m pytest tests/test_render_farm.py`, then on a project with images: `python -m copycat.produce setup <p>`,
   `produce selftest <p>`, `produce frames <p> --t 12.5,300` and LOOK at the frames.
4. Only with the owner's go-ahead, from the production session: `git fetch origin ccr-4fceea34-lz5gl2 &&
   git merge --no-edit FETCH_HEAD` (fast-forward after step 2). Never force-push either branch; episode data, `vault.json` and
   `releases/` are untouched by this work (no commit here changes them).
5. Rollback: `git revert -m 1 <merge commit>`; or per run, `--legacy` (loud) gives the old driver without reverting anything.
