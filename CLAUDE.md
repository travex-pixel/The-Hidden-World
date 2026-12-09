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

| Validate a script, a segment or a film before spending anything | `python -m copycat.preflight <project> [--film <prefix>] [--remediate]` |
| What is stale, why, what it costs, ETA | `python -m copycat.produce plan <project> --why` |
| Do exactly the stale work, in order, resumable (same command again = resume) | `python -m copycat.produce run <project> [--audio] [--to STAGE]` |
| A released segment made before the scheduler: record it as accepted | `python -m copycat.produce adopt <project>` |
| Whole film: segments, join, delivery encode | `python -m copycat.produce film <prefix> run --join --encode` |
| Check the cache / reclaim disk safely / diagnose | `produce verify <p> [--deep]`, `produce clean <p> [--dry-run] [--accepted]`, `produce disk`, `produce recover <p>` |
| Continuity for the next segment or writer | `python -m copycat.handover build|check <project>`, `handover film <prefix>` |
| **One command: script -> QA-passed, delivered, packaged release** (auto QA freeze repair, Fish call cap, resumable) | `python -m copycat.ship <project> --audio` (report: `releases/copycat/<p>/ship_report.json`; checklist `docs/PRODUCTION_CHECKLIST.md`) |
| Receive a package from the pre-production factory | `python -m copycat.intake check|install <package> [--as <prefix>]` (contract: `docs/FACTORY_INTEGRATION.md`) |
| Benchmarks and pixel regression | `python -m copycat.bench run|compare|ceiling|golden|verify` (records in `benchmarks/`) |
| Benchmark (and optionally deliver) the YouTube delivery encode of a QA-passed master | `python -m copycat.encode_bench <p> [--full] [--alternatives] [--deliver segmentN_1080p.mp4] [--out benchmarks/x.json]` |

`python -m copycat.compositor <project> --mux --crf 20` still works and uses the same optimised driver (adaptive workers, cached
segments). Do not pass `--workers 2` out of habit: the default `auto` already shares the CPU with other renders in this container.

## Policy
1. **Inspect before rebuilding.** Run `produce status <project>` first. Finished segments live in `build/copycat/<p>/video/seg/`
   (content-addressed). Never delete them to "force" a render; a shot re-renders by itself when anything that can change its
   pixels changes (shot data, captions, images, renderer code, fonts, encoder settings, render env knobs).
2. **Preview before final.** Check creative changes with `produce frames` / `produce preview --changed`; render the full-quality
   master only when the picture is ready for QA. Preview files stay in `build/copycat/<p>/preview/` (never `releases/`).
3. **Minor revisions are incremental.** Edit the project data, re-run the mapper if the plan changed, then `produce <project>`:
   only changed shots render. A dialogue/timing change (audio re-run) re-renders the shots from the edit onward in an
   absolute-timebase project; in a shot-timebase project (rule 13) only the shots under the changed line.
4. **Interrupted? Run the same command again.** Finished segments are verified (frame count + size) and kept; partial ones are discarded.
5. **Audio costs money.** `produce` never re-synthesises audio implicitly. `--audio` runs `audio_drama` + `words` (both cached by
   content); in a new container the Fish cache is empty, so re-voicing an old segment calls Fish again — avoid unless asked.
6. **Quality bar is unchanged.** Final = 1920x1080, 30 fps, x264 crf 20, AAC 192k, `qa_verify` PASS, and LOOK at storyboard sheets and
   frames before accepting. Never lower resolution, fps, crf or effects to save time. Frame-integrity warnings (`QA WARNING` lines:
   frozen / blank / black_rect / boundary) must be explained or fixed before acceptance.
7. **Legacy renderer = fallback only.** `--legacy` (compositor or produce) exists for debugging/regression recovery. If you use it,
   say why in your report. Never fall back silently.
8. **Performance regressions are bugs.** Each render writes `build/copycat/<p>/video/picture_render_report.json` (fps, workers,
   reuse, memory; the mux pass rewrites it, so the last run that rendered frames is kept as `picture_render_report_last.json`). If throughput drops well below PERFORMANCE.md's numbers on the same container size, investigate.
9. **Disk.** After a segment is accepted: `python -m copycat.compositor <p> --gc` keeps only the current (+ previous) manifest's segments;
   delete the whole `build/copycat/<p>/video` only when the segment will not be revised again.
10. **Caption palette is pinned** to the accepted masters' look (legacy table; see PERFORMANCE.md "Known issues"). Changing it
    is the owner's creative call, not a performance or cleanup change.
11. **Branches.** Commit to your own session branch; never push to another session's branch.

12. **Never rebuild a released segment by accident.** `produce run` refuses a project that has a QA-passed release master and no
    pipeline state: `produce adopt <p>` first. It also refuses when a released project is stale only because engine code changed
    (`adopt` again re-accepts it; `--rebuild-released` rebuilds on purpose). Deliverables are only replaced by a finished, verified file.
13. **New segments use the shot timebase.** Put `"timebase": "shot"` in `_config` of `plan/cfg_base.json` BEFORE voicing a new
    segment (CONTRACT section 34): the audio engine then snaps beats to frames and a one-line dialogue change re-renders only the
    shots under that line (~0.4-4 % of frames) instead of everything after it. Never switch a released segment: its picture
    would change (seeds) and it would need one full render. Also put `"camera_profile": "living"` in the same `_config` (owner's
    decision, 2026-12-09: the subtle living camera on still holds over 6 s, CONTRACT section 35); never add it to a released segment.
14. **Validators report, they never rewrite.** `preflight` errors are fixed by the writer or editor, or waived explicitly in
    `preflight_waivers.json` with a reason. Do not edit a script to silence a check.
15. **Renderer changes must stay pixel-exact.** Before committing a change to any renderer module, run `python -m copycat.bench
    verify <project> --golden <dir> --tol 0` against golden frames made from the previous commit (`bench golden`), plus
    `produce selftest`. A change that is not bit-identical needs the owner's say (docs/ENGINE_DECISIONS.md, D4).

More: `SPRINT.md` (V-Next sprint: measurements, commands, open items), `docs/PRODUCTION.md` (operator runbook),
`docs/PREFLIGHT.md`, `docs/ENGINE_DECISIONS.md`, `PERFORMANCE.md` (architecture, benchmarks, adopting the farm in other engines), `PERFORMANCE_PROGRESS.md` (work log).
