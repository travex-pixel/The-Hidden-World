# Engine decision log (V-Next sprint, 2026-12)

One entry per decision: context, what was measured, the decision, what was rejected. Newest last. Numbers are from
`benchmarks/*.json` unless marked estimate.

## D1. Adopt Overdrive as the base, do not restart
Context: the Overdrive branch (content-addressed segment store, resumable farm, `produce`, frame QA) was finished the day
before and not yet used by production. Checked: clean merge onto the Part 4 production line, 401 tests pass, `produce selftest`
PASS on p4-s1. Decision: build on it. Rejected: a new render driver.

## D2. Measure the programme mix, not one shot
Overdrive concluded "x264 is about half the CPU, so little headroom" from one still shot (79-86 ms Python vs 72-94 ms x264).
`copycat.bench` measures seven scene classes weighted by their share of frames: on p4-s1 Python frame maths is ~97 ms per
frame against ~84 ms for x264, because 40 % of frames carry power effects (50-240 ms each) and every frame pays ~32 ms for
the badge and captions. Decision: frame maths is worth optimising; the ceiling with the encoder untouched is ~2.1-2.5x, a
realistic gain 1.2-1.35x.

## D3. Encoder, resolution, frame rate, grain and effects are fixed
x264 `-preset faster -crf 20`, 1920x1080, 30 fps, per-frame film grain. Changing any of them is a quality decision for the
owner, not an optimisation. Rejected without authorisation: a faster preset, encoding the delivery bitstream directly,
removing or pre-baking grain, lowering effect resolution.

## D4. Two equivalence tiers, enforced by golden frames
Tier 1: bit-identical composed frames (`bench verify --tol 0`); the default for every change. Tier 2: at most one level of
difference per channel and >= 60 dB PSNR on any changed frame, allowed per effect only when tier 1 cannot give the gain, and
listed with evidence. Nothing beyond tier 2. Golden set: 81 shots x up to 7 frames of p4-s1 covering every power kind, vfx,
grade, transition, layout, camera, scene composite, counter tick and the flash-forward preview. Grain is tested separately
(it is a per-frame overlay) so compressed references stay small.

## D5. Cache what is constant, do not change the maths
The badge canvas and the caption planes are memoised on the exact inputs that determine them (bit-identical by construction).
Rejected: collapsing the caption blend into one affine pass per page (about 2-3x faster on captions, but up to 2 levels of
difference where word shadows overlap, for ~3 % of total render time).

## D6. Shot timebase (opt-in) instead of shift-tolerant absolute keys
Problem: a one-beat dialogue edit moves every later beat, and absolute time is baked into cache keys and into the renderer
(caption and counter times, grain phase, badge breathing phase, seeds from positional shot ids), so everything after the edit
re-renders (~560 s average). Decision: with `timebase: "shot"` the audio engine pads beat starts to the frame grid (0-33 ms of
silence), the mapper keeps unchanged slots' assignments and writes beat anchors, and the compositor renders every shot from
times rebased to its own first frame, with seeds from the stable `beat#cut` key. A shot's pixels are then a pure function of
its own data. Existing projects stay in absolute time and reproduce bit for bit; the two visible consequences in shot
timebase (grain sequence and badge glow phase restart at a cut) are not perceptible and are documented.
Rejected: snapping beats to 100 ms so ms-rounded times stay exact (adds up to 100 ms to tight pauses: a pacing change);
hashing per-frame renderer state as the key (slow status, float-fragile); keeping absolute phases in the key (reuse only
when the shift is a multiple of 8 and 102 frames).

## D7. Scheduler = fingerprints over the existing stages, not a new build system
One stage graph (audio, words, plan, map, setup, storyboard, render, mux, qa; film: join, encode), content fingerprints with
the same digests the render cache uses, atomic state, pid + start-time lock, one CPU-heavy stage at a time. The render stage
delegates to the farm, which is already incremental per shot. Audio never runs without `--audio` unless the cache proves
zero API calls. Rejected: a daemon, a task queue, Make/Snakemake (new dependency, weaker "why is this stale" messages).

## D8. Validators report, never rewrite; released breaches are waived explicitly
`preflight` wraps the existing rule sources (script_tools, tells, beast, registers, mapper/QA gates) and adds identity,
cast, asset, timing, audio-staleness, counter-continuity and handover checks. Three breaches exist in released segments
(flash-forward window by 0.1-0.2 s twice, one counter gap of 4.0 min): recorded as dated waivers with reasons, so the
validator passes without hiding them and an unused waiver warns.

## D9. Compact handover instead of loading old scripts
`handover.json` per segment: a mechanical `auto` block (counter ledger, speakers, last three beats, open loops, script hash)
and a curated `story` block (alive / dead / changed facts) that the tool never overwrites. `handover check` compares a
segment with its predecessor. The next writer reads ~4 KB per segment instead of ~100 KB.

## D10. Ideas evaluated and not built
| Idea | Verdict | Why |
|---|---|---|
| Sprite atlases | no | sprites are already cached arrays in memory; no texture upload or draw-call cost in a CPU compositor |
| Scene-graph compilation | no | a shot is one image + a short effect list; the cost is per-pixel float maths, not traversal |
| Dirty-region updates across frames | partly | every frame moves (camera) and carries grain; applied inside effects as ROIs instead |
| Frame / layer deduplication | no | grain and camera make every frame unique; segment-level content keys already dedupe identical shots |
| Precomposed crowds | done by Overdrive | occlusion culling + 30-frame chunks; crowd shots are 1.9 % of frames |
| Static / dynamic layer split | yes, as caches | badge canvas, caption planes, per-shot effect masks |
| Temporal reuse | yes | shot timebase (D6) |
| Memory-efficient transfer, backpressure | no change | the pipe costs ~4 ms of ~185 ms per frame; ffmpeg applies backpressure by blocking the write |
| Process start-up | no change | ~1 s per worker per render; negligible against a 25-minute render, and single-shot edits render in ~20 s |
| GPU / alternative renderer | no | no GPU in the environment; x264 would remain the floor |

## D11. Everything landed in tier 1; tier 2 was not used
Every fast path (badge, captions, effects, duo, crowd, cards) reproduces the reference frames bit for bit: 567 of 567 golden
frames at tolerance 0, and the full-segment `picture.mp4` is byte-identical to the baseline's. No effect needed the "within one
level" tier, so no visual sign-off is owed for the speed-ups. Each fast path keeps its reference implementation
(`_apply_ref`, `_frame_ref`, `_flash_forward_ref`, `COPYCAT_NO_OVERLAY_CACHE=1`, `COPYCAT_CROWD_REFERENCE=1`) for rollback and
for future regression checks.

## D12. Released projects are adopted, never rebuilt implicitly
Found by the reliability review: a project with a release master and no pipeline state looked "all stale" to the scheduler,
and `produce run` would have rebuilt and replaced an accepted file. Now `run` refuses until `produce adopt <p>` records the
release; mux, join and encode write to a temporary file and rename only after verification; `clean` deletes nothing when the
manifest is missing. Deliverables are replaced only by a finished, verified file.

## D13. Sticky mapping is keyed by script content, not position
Found by the regression review: in shot timebase the mapper keeps unchanged slots across a re-map, and the first version
kept a slot whose beat text had changed. A kept slot must now match on `script_sig` (a hash of the beat's text, speaker, visuals, camera and
emotion, the beats it covers, and an insert's own spec) and carries no inherited `transition_in` or `vfx`. The same review closed a hole in the first shot's badge key and replaced an identity-keyed glow
memo with a value key.

## D14. Creative changes are recommendations until the owner picks one
The creative review lists reusable improvements (`docs/CREATIVE_REVIEW.md`). None was applied: each one changes the accepted
look, and the brief keeps visual quality fixed unless an alternative is authorised. They are specified so that each can go in
as an opt-in with a preview.

## D15. A released master is not rebuilt because engine code changed
Stage fingerprints include the code each stage imports, which is right for work in progress (a mapper fix must re-map). For a
released segment it meant any engine edit, even telemetry, made `produce run` rebuild and replace an accepted master. The
scheduler now separates the two: when a project has a QA-passed master and every stale stage is stale for code alone, `run`
refuses and points to `adopt` (keep) or `--rebuild-released` (rebuild). A project edit of any kind lifts the refusal.

## D16. Quote whole-render CPU, not the bench mix
The performance review showed the per-class bench (one shot per class, first 90 frames) predicted 216 -> 136 ms of CPU per
frame where the full render measured 178 -> 118. Totals in SPRINT.md are whole-render figures; `bench` stays as the tool
for comparing one class before and after a change and for the golden-frame check. The cold-render gain is stated as 1.5x (CPU
ratio), not the 1.57x wall-clock ratio, because the baseline ran with slightly less CPU available.

