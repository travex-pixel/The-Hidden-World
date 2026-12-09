# SPRINT.md — Animation engine V-Next (performance, reliability, scale)

Branch: `ccr-3c48c771-jp052b` (production). The sprint was built on a separate local branch cut from production @ `34dcdc9`,
merged with the Overdrive engine `ccr-4fceea34-lz5gl2` @ `4a93bda`, and pushed to production on 2026-12-09 with the owner's approval.
Records: `benchmarks/*.json` (raw numbers), `docs/ENGINE_DECISIONS.md` (decision log), `PERFORMANCE.md` (Overdrive's report),
`docs/PRODUCTION.md` (operator runbook), `docs/PREFLIGHT.md` (validator), `docs/CREATIVE_REVIEW.md`, `docs/ORIGINAL_IP.md`.

## Status (update this block first)
| # | Workstream | State |
|---|---|---|
| 1 | Recover the baseline; adopt Overdrive | done: merged clean, `produce selftest` PASS on p4-s1 (8 shots chunked == whole) |
| 2 | Benchmark suite + profile + ceilings | done: `copycat/bench.py`, `benchmarks/*.json`, golden frames for 81 shots (567 frames) |
| 3 | Frame-maths speed-ups (effects, duo, crowd, badge, captions) | done: Python cost per frame ~103 -> ~41 ms over the whole render (2.5x), every golden frame bit-identical |
| 4 | Dialogue edits re-render only what changed (shot timebase) | done, opt-in for new segments (CONTRACT section 34); measured below |
| 5 | Scheduler: plan / run / resume / verify / clean / recover / adopt / film | done; incremental and kill/resume measured on the real segment |
| 6 | Preflight validator + waivers + state handover | done: p4-s1 and the Part 3 film PASS (3 waived, all on released segments) |
| 7 | Creative review, original-IP separation, rights notes | done as documents (`docs/CREATIVE_REVIEW.md`, `docs/ORIGINAL_IP.md`); nothing in the look was changed |
| 8 | Before/after on a full segment, independent reviews, fixes | done: results below; three reviews, fixes in; 730 tests pass |
| 9 | Production on the new engine: Part 4 segment 2 (shot timebase) | rendered 979 s at 35.1 fps (`benchmarks/p4s2_production.json`); four engine fixes from it in (744 tests); a full-master review led to a 46-shot picture fix pass, re-rendered incrementally (19 % of frames, 6m51s render+mux+QA) |

## Results (step 8) — measured on this container, project `naruto-1000y-p4-s1`
Final settings throughout: 1920x1080, 30 fps, x264 `-preset faster -crf 20`, grain on, 4 workers. 31,584 frames, 264 shots,
280 farm segments. Raw records: `benchmarks/vnext_full_segment.json`, logs in `build/copycat/vnext/logs/` (not in git).

| Measure | Overdrive (start of sprint) | V-Next | Change |
|---|---|---|---|
| Cold render of the whole segment, wall | 1,496 s (24:56) | 951 s (15:52); 950 s on a second run | 1.57x as timed; **1.5x** is the figure to rely on (see notes) |
| Cold render, CPU (user + sys) | 93m28s | 62m10s | 1.50x |
| Peak memory during the render (system-wide meter) | 7.14 GiB | 8.93 GiB on the first run, 6.7 GiB on the second | no real change: the meter counted other programs. The new caches cost ~0.1 GiB per worker |
| Frame-integrity QA warnings | 0 | 0 | |
| Output | `picture.mp4` | byte-identical `picture.mp4` | same file, bit for bit |
| Python per frame, whole render (CPU) | ~103 ms | ~41 ms | 2.5x on this part only |
| x264 and scaling per frame, whole render (CPU) | ~67 ms | ~67 ms | untouched (quality bar) |
| Per-class bench mix, frame maths (indicative only) | 129.7 ms | 42.3 ms | overstates the gain: see notes |
| Nothing changed, run again | n/a | 8.2 s | |
| `produce status` | n/a | 0.6 s | |
| `produce plan`, project with no recorded state (p3-s1) | n/a | 34.7 s the first time, 1.6 s after | fixed after the review: clip probes are remembered |
| One shot's crop edited (91 frames) | n/a | 17.4 s | 1 of 280 segments rendered |
| One chapter's camera changed (19 shots, 3,614 frames), killed after 25 s, same command again | n/a | 52.4 s | finished work kept: 16 segments rendered, 264 reused |
| Back to the accepted edit | n/a | 8.3 s | byte-identical master picture again |
| Dialogue edit, absolute timebase (released segments): one line made 0.6 s longer, halfway through the segment | every shot after the line re-renders: ~750 s (computed from the frame share, not run) | the same shots at the new speed: ~475 s (computed) | 1.57x |
| The same dialogue edit, shot timebase (new segments) | not available | **18.4 s** measured: 1 of 280 segments rendered (121 frames), 279 reused | ~26x against absolute mode on the same engine |
| Cold render in shot timebase (31,691 frames after frame-snapping) | not available | 950 s (15:50), CPU 61m28s, 0 QA warnings | same cost as absolute mode |

Notes on reading these numbers.
* **1.5x is the cold-render figure to rely on.** The baseline ran while low-priority helper processes were active (the render
  got 3.75 of 4 cores, against 3.92 for V-Next), which flatters the wall-clock ratio by about 4.5 %. CPU time improved 1.50x
  (5,608 s -> 3,730 s) and is not affected by that. One baseline run, two V-Next runs.
* **The per-class bench overstates the frame-maths gain.** It measures one shot per class and its first 90 frames; the "combat"
  shot it picked is about twice as expensive as the average power shot. Over the whole render the Python side went from ~103 to
  ~41 ms of CPU per frame, not from 130 to 42. Use `bench` to compare one class before and after, and whole-render CPU for totals.
  `benchmarks/vnext_prelim.json` was also taken one commit before the final renderer code.
* **Memory.** The farm's meter was a system-wide delta, so the 8.93 GiB peak included other programs; the same engine peaked
  at 6.7 GiB on the next run. Worker memory stayed flat at 1.3-1.8 GiB each over 100+ jobs; every new cache is bounded. The
  render report now also records `tree_rss_peak_gib`, the render's own processes.
* The gain depends on the shot mix. Segments heavy in power effects and duo shots gain most; a segment of plain dialogue
  stills gains least (dialogue frame maths went 42 -> 25 ms against ~86 ms of x264, about 1.15x).
* Nothing here is extrapolated from a small scene: the cold, incremental and resume figures are whole-segment runs.
* The released master differs slightly from both renders above (mean 54.1 dB, 13,054 of 31,584 frames decode-identical): it was
  made before the Overdrive merge, which chunks the encode differently. Overdrive vs V-Next is the like-for-like pair, and
  that pair is identical.

## Remaining bottlenecks (in order of size)
1. **x264 at the quality bar** is now ~58 % of the CPU of a cold render (~67 of ~117 ms per frame; 64 % with the QA decode).
   With all Python cost gone the cold render could gain at most another ~1.4-1.5x on this machine. The only larger levers are
   more cores or a different encoder setting, and the second is the owner's quality call (D3).
2. **Crowd composites.** The frame maths fell from 775 to 274 ms per frame, but each 30-frame crowd chunk also pays ~6.8 s of
   set-up, so the real cost is ~570 ms per frame: 1.9 % of frames, ~9 % of render time. Larger chunks or a per-worker scene
   memo would cut it; larger chunks change the encoded bitstream, so that is a decision, not a silent fix.
3. **Fixed cost per farm job**, ~3.7 s (estimate from a fit over the 280 jobs): short shots gained 1.37x, long ones 1.62x.
4. **No-change rerun** spends ~5 of its 8 s rewriting the 304 MB `picture.mp4` although every segment was reused.
5. **Released segments stay in the absolute timebase**, so a dialogue change in them still re-renders everything after the line.
   Switching one costs a full render and changes its picture (seeds), so it is not done silently (CLAUDE.md rule 13).
6. **Memory on larger machines.** A worker needs ~2 GiB with its encoder; the automatic worker count now assumes 2.2 GiB (was
   1.2), which changes nothing on this 4-core machine but stops a 16-core / 16 GiB machine from starting ten workers.
7. **Audio** is the only stage that costs money and its cache is per container. `produce run` never voices without `--audio`.
8. **Delivery encode** (`-preset slow`, bitrate-capped, in `produce film ... --encode`) was not benchmarked in this sprint.
9. **The bench** samples one shot per class (see notes above); it needs several shots per class and a check against
   whole-render CPU before its mix figure can be quoted.
Items 2-4 touch renderer modules, so they invalidate every cached segment and need the pixel-exact check; they were left for a
deliberate change, not squeezed in at the end.

## Migration
* Existing, released segments: nothing to do. They render bit for bit as before. Run `python -m copycat.produce adopt <p>` once
  so the scheduler records the release as accepted; until then `produce run` refuses to touch them. After an engine update a
  released segment shows as stale; `run` refuses to rebuild it for that alone, and `adopt` again re-accepts it. p4-s1 is adopted.
* New segments: put `"timebase": "shot"` in `_config` of `plan/cfg_base.json` before voicing, then
  `preflight` -> `produce plan --why` -> `produce run --audio` -> `produce preview` -> `produce run`.
* Old commands keep working (`produce <p>`, `compositor <p> --mux --crf 20`); they use the same driver and caches.

## Rollback
* Whole sprint: `34dcdc9` is the last commit before it. `git checkout 34dcdc9 -- copycat tests` (or a revert of the range
  `34dcdc9..HEAD`) restores the previous engine; released masters are files in `releases/` and are not affected either way.
* Only the speed-ups: every fast path keeps its reference implementation. `COPYCAT_NO_OVERLAY_CACHE=1` (badge and caption
  caches), `COPYCAT_CROWD_REFERENCE=1` (crowd), `--legacy` (pre-Overdrive renderer; say why if used).
* Only the shot timebase: remove `"timebase"` from `_config` before voicing. A segment already voiced in shot mode should
  stay in it.
* Only the scheduler: it is a layer over the existing stage commands, which all still run by hand.
* Check after any rollback or renderer change: `python -m copycat.bench verify <p> --golden <dir> --tol 0` and `produce selftest <p>`.

## Independent reviews
Three reviews ran against the finished code, each by a helper that had not written it.
* Performance: confirmed the byte-identical output, the cold-render arithmetic and the remaining ceiling; found the wall-clock
  ratio flattered by machine load (use 1.5x), the bench mix biased, the memory rise misattributed and the crowd cost
  understated: all corrected above. Code fixes from it: `produce plan` remembers audio-clip probes and large-file hashes (34.7 s
  -> 1.6 s on a project with no state), the render report measures its own process tree, and the automatic worker count uses a
  realistic memory figure. It found no shot kind that became slower and no cache that grows without bound.
* Found while applying those fixes: a harmless edit to `render_farm.py` marked audio, map, mux and qa of the adopted, released
  p4-s1 as stale, and `produce run` would have rebuilt its master. `run` now refuses when a released project's only change is
  engine code (`produce adopt` re-accepts, `--rebuild-released` rebuilds on purpose).
* Reliability (`b1fba8d`): `produce run` could have replaced an accepted master of a project with no pipeline state (now refused
  until `adopt`); mux, join and encode now write to a temporary file and rename; `clean` keeps everything when the manifest is
  missing; the audio money gate also covers offline mode (`--fish-offline`).
* Regression (`68c47ab`): the sticky mapper could keep frames for a slot whose script had changed; the first shot's badge key
  had a hole; the glow memo was keyed by object identity; a kept slot could carry a stale `transition_in`; impact and
  speed-burst layers were made pure functions of their inputs. Golden verify stayed 567 of 567 after the fixes.

## Baseline recovered (step 1)
* The Naruto engine is `copycat/`: a Python stills compositor (Pillow + OpenCV + NumPy) piping RGB frames to `ffmpeg libx264
  -preset faster -crf 20`; no browser, no GPU. Machine: 4 vCPU, 15 GiB, ffmpeg 6.1.
* Overdrive's claims, checked against this container and project `naruto-1000y-p4-s1` (31,584 frames, 264 shots, 280 farm
  segments): the farm, content keys, resume and `produce` are present and work (tests, selftest). Its cold-render and
  dialogue-edit figures were measured on p3-s1 in another container: treated as history; step 8 re-measures here.
* Overdrive's profile ("x264 is about half the CPU") was taken on ONE still shot. On the whole programme mix it is not half:
  see below. That changes where the remaining headroom is.

## Profile (step 2) — `python -m copycat.bench run naruto-1000y-p4-s1 --label baseline_overdrive`
One core, 1920x1080, production encoder settings, 90 frames per class.
| class (share of frames) | frame maths ms | of which scene / captions / badge / grain | x264 CPU ms | 1-core fps |
|---|---|---|---|---|
| dialogue (34.1 %) | 42.4 | 11.9 / 13.1 / 15.7 / 1.7 | 83.1 | 10.9 |
| multi = duo (7.6 %) | 156.0 | 119.6 / 16.3 / 17.6 / 2.6 | 66.6 | 6.1 |
| crowd composite (1.9 %) | 775.5 | 735.4 / 17.7 / 18.4 / 4.0 | 74.7 | 1.3 |
| combat = power effects (40.1 %) | 198.8 (this shot; median power shot ~60-90) | 161.1 / 15.1 / 20.4 / 2.2 | 92.2 | 4.7 |
| camera punch (1.0 %) | 48.3 | 12.8 / 16.1 / 17.5 / 1.8 | 69.4 | 12.9 |
| static = grid / card (5.2 %) | 54.7 | 21.0 / 17.9 / 13.7 / 2.0 | 71.5 | 10.6 |
| environment vfx (10.0 %) | 55.5 | 16.6 / 20.1 / 16.7 / 2.0 | 74.2 | 10.5 |

Per power kind (scene stage, ms/frame x share): ray_sweep 92 x 5.2 %, surge 68 x 6.6 %, impact+shake 59 x 5.4 %, memory 58 x
4.6 %, speed_burst 59 x 2.9 %, impact 52 x 2.9 %; all power shots together cost ~30 ms per programme frame.
Programme-weighted estimate: scene ~63 ms (effects 30, crowd 14, duo 9, stills 10), captions ~15, badge ~17, grain 2 = **~97 ms
of Python per frame; x264 ~84 ms; pipe ~4 ms**. Python frame maths is ~52 % of the CPU, the encoder ~45 %.
Hot functions (cProfile): `captions_kinetic._blend` 11-16 ms/frame, `scoreboard._paste` 8-9 ms/frame (the badge is rebuilt from
sprites on every frame although it changes ten times per segment), `vfx._screen` 22-25 ms on effect shots, `Surge.apply` 23 ms,
`vfx_motion` ray sweep 41 ms.

Checked afterwards against whole-render CPU (performance review): the Python share was right in size (~103 ms per frame), the
encoder was lower than the per-shot bench said (~67 ms with scaling, not ~84). The per-class table above is one shot per class
and is a guide to where the cost sits, not a programme average.

## Ceilings (Amdahl, 4 cores) — `python -m copycat.bench ceiling benchmarks/baseline_overdrive.json`
The encoder settings are the quality bar and are not touched, so with x264 at ~84 ms + pipe 4 ms per frame:
* frame maths free (impossible limit): **~2.1-2.5x** on a cold render;
* frame maths halved: **~1.35-1.4x**;
* realistic target of this sprint (badge and captions cached, effects in ROIs): **~1.2-1.35x** cold.
Outcome: 1.5x cold, above this estimate, because the encoder turned out cheaper than the bench measured.
A cold render cannot gain 3x or 5x on this hardware at these encoder settings. The larger win is in revisions: a one-line
dialogue change costs ~560 s of re-render on average today (up to ~1,700 s) and can be ~30-60 s when shots are keyed in their
own timebase (step 4).

## Decisions (short; full log in docs/ENGINE_DECISIONS.md)
* Keep the encoder, resolution, frame rate, grain and every effect. Equivalence tiers: tier 1 bit-identical (default);
  tier 2 <= 1 level per channel and >= 60 dB, only with evidence, per effect.
* Opt-in shot timebase for new segments; existing projects keep absolute time and reproduce bit for bit.
* Validators never edit writing; released segments get explicit, dated waivers instead of silent passes.
* No farm rewrite, no GPU path, no alternative renderer: the measured bottleneck does not justify one (see log).

## Operator commands (after this sprint)
| Goal | Command |
|---|---|
| Validate a script / segment / film | `python -m copycat.preflight <p> [--film <prefix>] [--remediate]` |
| What is stale, why, cost, ETA | `python -m copycat.produce plan <p> --why` |
| Do exactly the stale work, resumable | `python -m copycat.produce run <p> [--audio] [--to STAGE]` (same command again = resume) |
| Preview / exact frames | `python -m copycat.produce preview <p> --changed` / `produce frames <p> --t 12.5,40` |
| Whole film: segments, join, delivery encode | `python -m copycat.produce film <prefix> run --join --encode` |
| Verify / clean / disk / recover | `produce verify <p> [--deep]`, `produce clean <p> [--dry-run] [--accepted]`, `produce disk`, `produce recover <p>` |
| Continuity for the next writer | `python -m copycat.handover build <p>`, `handover check <p>`, `handover film <prefix>` |
| Benchmarks and visual regression | `python -m copycat.bench run|compare|ceiling|golden|verify ...` |

## Open items for the owner
1. Where the sprint goes: decided, on production (see the top of this file).
2. Caption colours: every accepted master uses the legacy caption palette, not the speaker colours CONTRACT section 31
   describes. Unchanged here; a creative decision.
3. Creative recommendations (`docs/CREATIVE_REVIEW.md`): none was applied to a master, because each changes the look. The
   "living" camera on holds longer than six seconds now exists as an opt-in (`_config.camera_profile: "living"`) with A/B previews
   (`python -m copycat.living_ab <p>`; p4-s1 and p4-s2 under `build/copycat/<p>/review/living_ab/`). The owner chose it for new segments from Part 4 segment 3 (CLAUDE.md rule 13); released segments are unchanged.
4. Rights (`docs/ORIGINAL_IP.md`): the engine is general, the current projects use third-party characters and stills. That is
   the owner's risk to judge, not something the sprint settled.
5. Delivery encode: measured on p4-s2 (`benchmarks/delivery_encode_p4s2.json`, `python -m copycat.encode_bench`).
6. Segment 2 QA gate (decided by the owner): the cast gate now asks for min(8, distinct cast voices of the speaking roles), every
   role on its cast voice and no fallback voice, so p4-s2 (CLONE in Naruto's voice: 7 voices) passes; preflight notes shared voices
   as info (`CAST_SHARED_VOICES`).
