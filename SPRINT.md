# SPRINT.md — Animation engine V-Next (performance, reliability, scale)

Branch: `claude/engine-vnext-jp052b` (local; cut from the production branch `ccr-3c48c771-jp052b` @ `34dcdc9`, then merged with
the Overdrive engine `ccr-4fceea34-lz5gl2` @ `4a93bda`). The production branch is NOT modified by this sprint.
Records: `benchmarks/*.json` (raw numbers), `docs/ENGINE_DECISIONS.md` (decision log), `PERFORMANCE.md` (Overdrive's report),
`docs/PRODUCTION.md` (operator runbook), `docs/PREFLIGHT.md` (validator), `docs/CREATIVE_REVIEW.md`, `docs/ORIGINAL_IP.md`.

## Status (update this block first)
| # | Workstream | State |
|---|---|---|
| 1 | Recover the baseline; adopt Overdrive | done: merged clean, 401 tests pass, `produce selftest` PASS on p4-s1 (8 shots chunked == whole) |
| 2 | Benchmark suite + profile + ceilings | done: `copycat/bench.py`, `benchmarks/baseline_overdrive.json`, golden frames for 81 shots |
| 3 | Frame-maths speed-ups (effects, duo, crowd, badge, captions) | in progress |
| 4 | Dialogue edits re-render only what changed (shot timebase) | in progress |
| 5 | Scheduler: plan / run / resume / verify / clean / recover / film | done (stubs tested; real end-to-end run pending in step 8) |
| 6 | Preflight validator + waivers + state handover | done: p4-s1 and the Part 3 film PASS (3 waived, all on released segments) |
| 7 | Creative review, original-IP separation, rights notes | in progress |
| 8 | Before/after on a full segment, independent reviews, fixes | pending |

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

## Ceilings (Amdahl, 4 cores) — `python -m copycat.bench ceiling benchmarks/baseline_overdrive.json`
The encoder settings are the quality bar and are not touched, so with x264 at ~84 ms + pipe 4 ms per frame:
* frame maths free (impossible limit): **~2.1-2.5x** on a cold render;
* frame maths halved: **~1.35-1.4x**;
* realistic target of this sprint (badge and captions cached, effects in ROIs): **~1.2-1.35x** cold.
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
1. Pushing: this session may push only to `ccr-3c48c771-jp052b` (the production branch). Pushes of the sprint branch and of
   the Overdrive merge were refused by the session's permission rules, so the sprint exists as local commits until the owner
   says where it should go (see the final report).
2. Caption colours: Overdrive found that every accepted master uses the legacy caption palette, not the speaker colours
   CONTRACT section 31 describes. Unchanged here; a creative decision.
