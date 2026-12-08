# PERFORMANCE.md — Naruto engine (copycat) production performance

Status: optimised pipeline is the default on branch `ccr-4fceea34-lz5gl2`. Benchmarks below are MEASURED in one Claude Code
cloud container (4 vCPU, 15 GiB RAM, no GPU, ffmpeg 6.1 / libx264) unless marked *estimate*.

<!-- BENCHMARKS -->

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

Not bottlenecks (measured, left alone): x264 segment encoding (~10 % of a core per worker at our frame rates), pipe
backpressure, filesystem I/O, concat (stream copy, seconds). The per-frame still path (Pillow float-box resample) was
already optimised by the original authors; per-frame micro-optimisations there would change output bits and were not made.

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
