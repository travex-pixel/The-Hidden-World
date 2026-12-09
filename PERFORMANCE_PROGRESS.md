# PROJECT OVERDRIVE — progress log (Naruto engine performance overhaul)

Branch: `ccr-4fceea34-lz5gl2` (session branch; created from `ccr-3c48c771-jp052b` @ `1b62720`, the active production branch).
The production branch is never modified by this work. Results and architecture: `PERFORMANCE.md`. Policy: `CLAUDE.md`.

## Current stage
**Done: stages 1-10.** Remaining for the owner: approve the migration into the production branch (procedure in `PERFORMANCE.md`).

## Stages
1. [done] Audit (the Naruto engine is `copycat/`, a Python stills compositor; no Chromium), vault restore tool, measured baseline.
2. [done] Driver: content-addressed segment store (`render_cache.py`), resumable farm (`render_farm.py`), chunked heavy shots,
   adaptive workers, retries, telemetry, manifests. Legacy driver kept behind `--legacy`.
3. [done] Hot paths, bit-exact only: crowd occlusion culling in `scene.CrowdLayer` (1.3-2.4x on crowd frames); `qa_verify` passes
   in parallel. Tried and reverted: in-place float ops in caption / scoreboard blending (bit-exact but ~3 % = noise).
4. [done, scoped] Incremental revisions: shots before a timing edit are reused; shift-invariance after it is out of scope
   (it would change the timeline contract: grain phase, scoreboard phase, beat timing).
5. [not possible here] Cross-session cache: GitHub release creation is refused (HTTP 403) for this session type; git must not
   hold video. Documented; the store layout is ready for an external sync.
6. [done] `copycat.produce` (setup / status / frames / preview / final / selftest), frame-integrity QA (`frame_qa.py`).
7. [done] Benchmarks + visual regression (PERFORMANCE.md).
8-10. [done] Defaults (`compositor` and `produce` both use the farm; `--legacy` explicit and loud), CLAUDE.md, CONTRACT.md §32-33,
   handoff prompt, README pointer, tests (`tests/test_render_farm.py`, 16 tests).

## Benchmark summary (details: PERFORMANCE.md)
Cold picture 2,386 s -> 1,707 / 1,803 s (1.32-1.40x; CPU-bound, x264 ~half the CPU); dialogue edit 2,386 s -> ~560 s (4.3x);
killed render -> resumes (demonstrated twice); touched code/images -> 0 re-renders; one-shot / caption edit ~22 s (parity with
the old in-container path); chapter edit ~330 s -> 270 s; qa_verify 274 s -> 186 s; status 0.6 s, frames 4.3 s, chapter preview 130 s.
Visual: composed frames bit-identical; encodes PSNR 52.8 dB / SSIM 0.9977 vs baseline, equal fidelity to the exact source.

## Decisions
* Bit-exact or nothing for frame maths: no change to resampling, grain, effects, encoder settings (x264 `faster`, crf 20 final).
* x264 at the mandated settings is ~45-50 % of all CPU per frame (measured 72-94 ms/frame/core vs 79-86 ms for all Python
  frame maths). With 4 vCPUs and no GPU the cold-render ceiling is therefore ~1.5-2x over the old 2-worker run; the big wins are
  in revisions, interruptions and new sessions (content keys), not in the first render.
* Cards are never chunked (their text cache makes a mid-shot start differ by one frame); everything else chunks bit-exactly.
* Kinetic-caption palette pinned to what production rendered (see Known issues).
* No cross-session claims: nothing persisted outside the container was demonstrated, so none is claimed.

## Known issues / findings for the owner
* **Caption colours differ from CONTRACT §31.** Production (`python -m copycat.compositor`) imported the compositor twice
  (`__main__` and `copycat.compositor`); `apply_franchise()` only recoloured the first, so kinetic captions always used the
  legacy table: lit word warm yellow and speaker labels grey for every speaker, where §31 describes speaker colours. Every
  accepted film looks like that, so the engine now pins that palette explicitly for every entry point (no visible change).
  Switching to the franchise colours is a one-line creative decision (`build_jobs` in `compositor.py`), left to the owner.
* Without `build/copycat/<p>/audio/words.json` (a fresh container) kinetic captions use estimated word times. The benchmark
  renders here used estimated times (no audio in this container); production always has words.json from `copycat.words`.
* Dialogue / timing edits re-render every shot after the edit (see PERFORMANCE.md "Incremental revisions").
* Test suite: `tests/test_render_farm.py` 16/16 pass. Elsewhere in `tests/`, 11 failures + 5 errors (clone_grid, packaging, part2,
  season1, whitelist: stale packaging-text assertions and data-dependent mapper fixtures) are identical on the untouched source
  commit `1b62720`: pre-existing, not touched here.

## Sync with production (2026-12-08)
* Merged `origin/ccr-3c48c771-jp052b` @ `34dcdc9` into this branch (clean). Production itself was not touched.
* Verified on production's live project `naruto-1000y-p4-s1`: setup (106 images restored), frames (looked at: seven-digit
  scoreboard, captions correct), selftest (duo, clone_grid, scene still: identical), new vs old driver on 460-500 s (SSIM 0.997).
* Fixed while doing so: `produce setup` crashed when a scene composite's matte is not in git (now reports the matte, continues,
  exits 1); `status` lists blocked shots; final refuses to start a master it cannot finish; `--shots` / `--range` /
  `produce frames` no longer need the images of shots they do not render (previous-shot files only for dissolves; 651-frame
  hash check: no pixel change). Tests: 16/16.
* For the production session to do: commit the two Part 4 mattes (PERFORMANCE.md "Finding from the Part 4 sync").
* 2026-12-09: production had already merged this engine up to `4a93bda` (its commit `f219a81`) and built on it (37 commits to
  `c911ef4`). Merged those in here (clean; 256 engine tests pass; 651-frame hash check vs production's compositor: identical).
  What production still lacks is only the sync-fix commit `d14602d` (setup survives uncommitted mattes, status lists blocked
  shots, selection before asset resolution): 6 files, a fast-forward from `c911ef4`.
* To re-sync later: `git fetch origin ccr-3c48c771-jp052b && git merge --no-edit FETCH_HEAD`, then
  `python -m pytest tests/test_render_farm.py` and `produce selftest <project>`; push this branch only.

## Matte durability (2026-12-09)
* Finding: 13 final cut-out mattes in 11 scenes (sc_0123, 0142, 0144, 0161, 0203, 0221, 0241, 0242, 0301, 0340, 0341) are
  used by released or in-progress films (p3-s2..s4, sharingan p3-s2/s3, p4-s1..s3) but exist only in the container that built
  them: `assets/cache/naruto/mattes/` was git-ignored (36 mattes had been force-added). A fresh container cannot rebuild those
  scene composites, so their shots cannot render, unless rembg recomputes the matte.
* Measured: with rembg 2.0.91 / onnxruntime 1.29, recomputing the committed isnet mattes gives 3 of 4 byte-identical and the
  4th off by one level on one pixel; grabcut mattes do not recompute identically. Two Part 4 scenes (sc_0123, sc_0301) rebuilt
  here from recomputed mattes, twice, byte-identical composites both times. 12 of the 13 lost mattes are isnet; for 4 of the 11
  scenes (sc_0144, sc_0161, sc_0241, sc_0242) the source frame was not on disk here either, so they could not be tried.
* Changes (none in the render-key closure, so no cached segment is invalidated):
  `.gitignore` now ignores only `mattes/raw/` and the derived parallax `*_bg.jpg`, so new final mattes show up in `git status`;
  `vault_fetch.scene_mattes` / `untracked_mattes` derive a scene's mattes from its spec (matches what a real build reads on
  all 18 buildable scenes); preflight warns `SCENE_MATTE_UNTRACKED` / `SCENE_MATTE_MISSING` per matte with the shots that need
  it; `produce setup` lists mattes it had to recompute and gives the rembg install hint when it cannot; `requirements.txt`
  names rembg as optional. Tests: `tests/test_scene_mattes.py` (5). Full suite: same 11 failures + 5 errors as before (data
  this container lacks), 735 pass.
* For the production session: commit the mattes preflight lists (`python -m copycat.preflight <project>`), from the
  container where they were made. Recomputed copies from here were NOT committed: the originals may still exist there.

## Continuation
* `git fetch origin ccr-4fceea34-lz5gl2 && git checkout ccr-4fceea34-lz5gl2`
* Restore images for a project: `python -m copycat.produce setup <project>`; then `produce status <project>`.
* Re-verify exactness on a new machine: `python -m copycat.produce selftest <project>`; tests: `python -m pytest tests/test_render_farm.py`.
* Benchmarks were run with scratch scripts (not committed): the commands are listed in PERFORMANCE.md so they can be repeated.
