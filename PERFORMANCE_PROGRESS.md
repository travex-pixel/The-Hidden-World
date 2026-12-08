# PROJECT OVERDRIVE — progress log (Naruto engine performance overhaul)

Branch: `ccr-4fceea34-lz5gl2` (session branch; created from `ccr-3c48c771-jp052b` @ `1b62720`, the active production branch).
The production branch is never modified by this work. See "Continuation" at the bottom to resume.

## Facts established (Stage 1 audit)
* The Naruto engine is `copycat/` (Python stills compositor: PIL/OpenCV frames piped to libx264), NOT the Playwright/SVG
  `pipeline/` (that one makes the 60-second Hidden World shorts). No Chromium is involved in Naruto production.
* Production order per segment: `audio_drama` (Fish TTS, MP3 cache by content key) -> `words` (CTC alignment, cached per beat)
  -> plan / mapper -> storyboard -> `compositor --mux --crf 20 --workers 2` -> `qa_verify` -> (4 segments) `join` -> 1080p web encode.
* The compositor dominates wall-clock: 17.6-minute segment (31,677 frames) ~ 0.3-0.5x realtime.
* Existing compositor already had per-shot segments + a hash marker, but:
  - cache key used file **mtimes** (code + images): a fresh clone / new container / image re-download invalidates everything;
  - key omitted renderer modules (`captions_kinetic.py`, `words.py`, `whitelist.py`, `franchise.py` ...) -> stale reuse possible;
  - key included the programme's total length: any change of duration invalidated every shot;
  - `.hash` markers were written only after the WHOLE pool finished: an interrupted render reused nothing;
  - one failed shot aborted the run; a crashed worker could hang `multiprocessing.Pool`;
  - production ran `--workers 2` on a 4-CPU container (CPU ~60 % busy);
  - scene-builder crowd shots (`sc_0006`, 2,600 cut-out sprites) render at **0.2 fps** in one process = the long pole.
* Vault images are git-ignored: a new container must re-fetch them (`copycat/vault_fetch.py`, new).
* No GPU; ffmpeg 6.1 with libx264; 4 CPUs, 15 GiB RAM in this container.

## Plan / stages
1. [done] Audit, vault restore tool, baseline instrumentation.
2. [in progress] Driver: content-addressed segment store (`render_cache.py`), resumable farm (`render_farm.py`), chunked heavy shots,
   adaptive workers, retries, telemetry, manifests. Legacy driver kept behind `--legacy`.
3. Hot paths (bit-exact only): crowd sprite compositing, still resampling, flash-forward, captions/scoreboard blits.
4. Incremental revisions: shift-aware keys (dialogue edits move later shots in time).
5. Persistent cross-session cache (GitHub release assets) for segments / Fish audio.
6. One-command production + previews (`copycat.produce`), QA frame-integrity checks.
7. Benchmarks + visual regression; 8-10 defaults, docs, CLAUDE.md, migration.

## Benchmarks
(see PERFORMANCE.md once written; raw logs in the session scratchpad are not kept)

## Known issues
* (none yet)

## Continuation
* `git fetch origin ccr-4fceea34-lz5gl2 && git checkout ccr-4fceea34-lz5gl2`
* Restore images for a project: `python -m copycat.vault_fetch <project>`
* Next step: see the first unchecked stage above.
