# CLAUDE.md — production policy for this repository

The Naruto "What If" films are made by the `copycat/` engine (Python stills compositor; contract: `copycat/CONTRACT.md`).
The optimised production pipeline is the default. Follow these rules in every session.

## The commands (use these, not hand-assembled compositor runs)
| Goal | Command |
|---|---|
| Fresh container: restore the project's vault images (+ scene composites) | `python -m copycat.produce setup <project>` |
| What is cached / what changed / how much work a render is | `python -m copycat.produce status <project>` |
| Look at exact frames (Mode A, seconds) | `python -m copycat.produce frames <project> --t 12.5,40` or `--shots s012` |
| Creative review (Mode B, 960x540 + real audio) | `python -m copycat.produce preview <project> --changed` / `--shots s012,s013` / `--chapter ch2` / `--range 120 180` / no selection = whole segment / `--audio-only` |
| Final master (Modes C+D: incremental, resumable, muxed, QA-gated) | `python -m copycat.produce <project>` |
| Prove chunked rendering is exact on this machine | `python -m copycat.produce selftest <project>` |

`python -m copycat.compositor <project> --mux --crf 20` still works and uses the same optimised driver (adaptive workers, cached
segments). Do not pass `--workers 2` out of habit: the default `auto` already shares the CPU with other renders in this container.

## Policy
1. **Inspect before rebuilding.** Run `produce status <project>` first. Finished segments live in `build/copycat/<p>/video/seg/`
   (content-addressed). Never delete them to "force" a render; a shot re-renders by itself when anything that can change its
   pixels changes (shot data, captions, images, renderer code, fonts, encoder settings, render env knobs).
2. **Preview before final.** Check creative changes with `produce frames` / `produce preview --changed`; render the full-quality
   master only when the picture is ready for QA. Preview files stay in `build/copycat/<p>/preview/` (never `releases/`).
3. **Minor revisions are incremental.** Edit the project data, re-run the mapper if the plan changed, then `produce <project>`:
   only changed shots render. A dialogue/timing change (audio re-run) re-renders the shots from the edit onward; earlier shots are reused.
4. **Interrupted? Run the same command again.** Finished segments are verified (frame count + size) and kept; partial ones are discarded.
5. **Audio costs money.** `produce` never re-synthesises audio implicitly. `--audio` runs `audio_drama` + `words` (both cached by
   content); in a new container the Fish cache is empty, so re-voicing an old segment calls Fish again — avoid unless asked.
6. **Quality bar is unchanged.** Final = 1920x1080, 30 fps, x264 crf 20, AAC 192k, `qa_verify` PASS, and LOOK at storyboard sheets and
   frames before accepting. Never lower resolution, fps, crf or effects to save time. Frame-integrity warnings (`QA WARNING` lines:
   frozen / blank / black_rect / boundary) must be explained or fixed before acceptance.
7. **Legacy renderer = fallback only.** `--legacy` (compositor or produce) exists for debugging/regression recovery. If you use it,
   say why in your report. Never fall back silently.
8. **Performance regressions are bugs.** Each render writes `build/copycat/<p>/video/picture_render_report.json` (fps, workers,
   reuse, memory). If throughput drops well below PERFORMANCE.md's numbers on the same container size, investigate.
9. **Disk.** After a segment is accepted: `python -m copycat.compositor <p> --gc` keeps only the current (+ previous) manifest's segments;
   delete the whole `build/copycat/<p>/video` only when the segment will not be revised again.
10. **Caption palette is pinned** to the accepted masters' look (legacy table; see PERFORMANCE.md "Known issues"). Changing it
    is the owner's creative call, not a performance or cleanup change.
11. **Branches.** Commit to your own session branch; never push to another session's branch.

More: `PERFORMANCE.md` (architecture, benchmarks, adopting the farm in other engines), `PERFORMANCE_PROGRESS.md` (work log).
