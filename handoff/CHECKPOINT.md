# Checkpoint — Part 4 segment 2 production (resume here)

Updated: 2026-12-09.  Branch `ccr-3c48c771-jp052b` (production branch, owner-approved for pushes).  Last pushed commit: see `git log -1`.
Read CLAUDE.md first; this file says where the work stands.

## The request being worked (owner, verbatim essentials)
Approved Segment 2 script rev 2 (`copycat/projects/naruto-1000y-p4-s2/script.json`, byte-identical upload).  Run all native
validators, shot timebase, preserve the approved creative direction, benchmark the delivery encode, report render performance,
audio quality, counter accuracy and visual regressions.  No story rewrite, no experimental creative changes.  Separately: a short
A/B of the proposed "living" camera on holds > 6 s.  Standing: a YouTube title + description for every segment as it is made.

## Done and verified
| Item | Evidence |
|---|---|
| S2 set-up, shot timebase, preflight | `preflight naruto-1000y-p4-s2` PASS errors=0, 204 waived with reasons (`preflight_waivers.json`) |
| Voicing + words | 342 Fish calls, 0 retries/429; 215/215 words aligned; -14.0 LUFS, TP -1.9, LRA 6.1; beast check OK |
| Picture edit (editor subagent) + 2 crop fixes (b006 Minato, b156 Sakura: mouth under caption) | `plan/plan_s2.py`, frames checked |
| Master | `releases/copycat/naruto-1000y-p4-s2/master.mp4` (979.2 s, git-ignored); QA 22/23 hard gates pass, 0 `QA WARNING` |
| Counter | badge read before/after each tick on the master: 325,000 > 355,600 > 389,800 > 425,900 > 463,900 > 503,800 > 550,000 |
| Render performance | cold 35.1 fps (p4-s1: 33.2), crop-fix increment 2/266 segments in 17 s: `benchmarks/p4s2_production.json` |
| Delivery encode benchmark | `benchmarks/delivery_encode_p4s2.json`; review copy `build/copycat/naruto-1000y-p4-s2/encode_bench/full_production.mp4` (sent to owner) |
| Living-camera A/B | `python -m copycat.living_ab`; output `build/copycat/naruto-1000y-p4-s1/review/living_ab/` (sent to owner) |
| Metadata | `releases/copycat/naruto-1000y-p4-s{1,2}/youtube_metadata.json` |
| Handover for S3 | `copycat/projects/naruto-1000y-p4-s2/handover.json` (story curated), `handover check` PASS |

## Waiting on the owner
Nothing.  Decided 2026-12-09 ("Ok go please"): (1) cast-aware voice gate in qa_verify (min(8, cast voices), every role on its cast
voice, 0 fallbacks) -> S2 QA OVERALL PASS and `segment2_1080p.mp4` delivered; (2) `/tmp/claude-0/joined/` deleted; (3) living
camera ON for new segments from P4 S3 (CLAUDE.md rule 13; released segments unchanged).

## Open engine items (found in this production)
All four were FIXED in d494b1d (744 tests pass; S2, p4-s1 and p3-s4 edit.json byte-identical):
- mapper `_beat_spans` now starts beat 1 at the opening card's end.
- the scheduler keeps the last frame-drawing render report as `picture_render_report_last.json`.
- preflight `CAST_FEWER_VOICES_THAN_QA` warns at script time (S2: 8 speakers -> 7 voices, CLONE/NARUTO shared).
- the audio stage no longer imports the mapper/renderer (`copycat/timebase_switch.py`): closure 46 -> 17 modules.  The one-time
  re-run this change needed hit ENOSPC on S2 (outputs byte-identical); S2 was re-accepted with `produce adopt` instead.
## Known limitations
- Disk: ~0.65 GB free of the session allowance; a new master needs ~0.3 GB; S2 audio stems hold 0.85 GB until S2 is accepted.
- `produce clean` removes `build/copycat/<p>/preview/` wholesale: keep review artefacts under `review/`.

## Exact next action
Nothing in flight.  Segment 3 starts when the owner sends its approved script: new project with `"timebase": "shot"` and
`"camera_profile": "living"` in cfg_base `_config`, preflight, voice, picture, `produce run`, QA, `encode_bench --full --deliver`.
p4-s1 (released) shows `render` stale only because renderer code changed (segment keys): intended; do not rebuild it
(`produce run` refuses; the master is accepted).  `review/master_sheets/` for S2 show the pre-fix master.

## Progress log
- Opus continuation started: independent full-storyboard visual review of S2, then the open engine items, then docs.
- Master contact sheets (every shot): `build/copycat/naruto-1000y-p4-s2/review/master_sheets/` + `shot_index.json`; an Opus reviewer
  subagent is reviewing them (read-only).  S2 living-camera A/B: `build/copycat/naruto-1000y-p4-s2/review/living_ab/` (7 holds, 44.9 s).
- Engine fixes (uncommitted until verified): render-report copy (`pipeline.last_render_report`), timebase switch split into
  `copycat/timebase_switch.py` (audio stage fingerprint 46 -> 17 modules), `CAST_FEWER_VOICES_THAN_QA` preflight warning,
  `mapper._beat_spans` opening-card fix.  Full suite 740 passed before the last two; new tests pass.
- Verifying: S2 audio stage re-run offline (one-time, code change) must be byte-identical
  (`scratchpad/s2_audio_before.sha`); then re-map S2 and check edit.json is unchanged (sha1 266a8c2bbf0d).
- DONE: engine fixes committed and pushed (d494b1d).  `produce adopt naruto-1000y-p4-s2`: audio/map/storyboard/mux recorded; only qa is
  stale (voice gate pending the owner anyway).
- RUNNING: S2 picture fix pass.  An Opus editor subagent has brief `scratchpad/s2_fix_brief.txt` (findings H1-H3, M1-M7, L1-L6, sticky map,
  frames only, no render).  NEXT: when it reports, re-check every changed shot with `produce frames`, then
  `produce run naruto-1000y-p4-s2` (incremental render + mux + QA; expect only the voice gate to fail), LOOK at the frames, run
  `produce clean naruto-1000y-p4-s2 --dry-run` then clean, re-run the delivery encode benchmark on the new master, commit, push and report.

- DONE: fix pass mapped (sticky; 46 of 252 shots changed, timing/captions/counter identical; `scratchpad/s2_editdiff.py` checks this
  against `scratchpad/s2_edit_before.json`).  Lead review of every changed shot at 960x540 with the caption band drawn: two editor
  choices corrected: s007 kept its approved nr_0597 (the editor's nr_0637 shows Kushina pregnant; b053/b197 use it on purpose:
  "waiting for me", "a day before I was born"), s209 -> nr_2444 (Naruto above the Leaf, "favourite place"; nr_1183's label needs an
  eyes crop for its later collar).  Preflight PASS errors=0.
- RUNNING: `produce run naruto-1000y-p4-s2` (47 segments / 5580 frames), log `build/copycat/vnext/logs/s2_render_3.log`.
- DONE: S2 fix-pass master rendered (47 segments / 5580 frames in 3m25s at 31.6 fps, mux 44 s, QA 2m38s; 6m51s wall).  New master
  979.2 s; captions.srt byte-identical; QA: every hard gate passes except the owner-pending voice gate (7 < 8); single-frame reuse
  max 5 -> 4; 6/6 ticks; 0 QA WARNINGs; same info flags as before (tick-flash "blurry" shots, opening card fade).  Stills from
  the master itself checked (12 fixed shots).
- DONE: delivery encode of the new master (`benchmarks/delivery_encode_p4s2_fixpass.json`): 858 s wall, 896 kb/s video + 132.5 kb/s
  audio, SSIM 0.9924, PSNR 47.0 dB; review copy sent to the owner (replaces the earlier one).  `produce clean` reclaimed 45.7 MiB
  (superseded segments + old logs); `produce verify`: 266/266 segments valid.  ~0.6 GB free.
- DONE (owner's go): voice gate changed (d7e414e, 744 tests), S2 QA OVERALL PASS (188dd88), `p4-s1` adopted after the code changes,
  `releases/copycat/naruto-1000y-p4-s2/segment2_1080p.mp4` delivered (997 s encode, 121.1 MiB, SSIM 0.9924) and sent; ~1.1 GB free.

## Segment 3 (started 2026-12-09)
- Owner sent approved script rev 2 (213 beats, 2,761 words, chapters IX-XII, ticks 582,200 / 615,800 / 650,800 / 689,800 / 733,000 /
  775,000 = the bible's table).  Project `naruto-1000y-p4-s3` from S2's scaffolding: `timebase: shot`, `camera_profile: living`, counter
  start 550,000.  Preflight PASS errors=0 with 227 explicit waivers (210 PAUSE_CLASS: engine uses pause_class on all 213 beats;
  SEGMENT_TARGET: 31 reveal pauses vs 24; 16 VISUAL_SPEAKER voice-overs, reasons per beat).
- Disk (owner approved "Both"): deleted p4-s1's render cache (invalid after the renderer change) and ran `produce clean
  naruto-1000y-p4-s2 --accepted` (812 MiB): ~3.0 GB free.  An S2 revision now needs a full render (~14 min) and an offline re-mix.
- RUNNING: voicing (`build/copycat/vnext/logs/s3_audio.log`); Opus picture editor with brief `scratchpad/p4s3_editor_brief.txt`.
- Voiced: 313 Fish calls, -14.0 LUFS, TP -1.8, 997.6 s, 213/213 aligned.  BUG found: `timebase_switch.project_timebase` ignored
  `plan/cfg_base.json` before gen.py had written shot_overrides.json, so the first voicing assembled on the ABSOLUTE timebase.
  Fixed (falls back to cfg_base `_config`; tests/test_timebase_cfg_base.py; CONTRACT 34 updated).  Re-assembly from cached clips
  (0 API calls): `build/copycat/vnext/logs/s3_audio_snap.log`.
- Editor (Opus) finished the picture: plan_s3.py, wl_s3.py, shot_overrides.json, edit.json, two scenes sc_0340 (Kurama+Naruto) and
  sc_0341 (memory ghosts) - both inspected, faces above caption band.  NEXT: gen.py -> `mapper --fresh` -> preflight -> tick check ->
  independent storyboard review -> `produce run` -> look at frames -> encode_bench --deliver segment3_1080p.mp4 -> metadata.
- Re-assembled on the shot timebase (0 API calls, 5 min): 997.48 s, -14.0 LUFS, TP -2.0, snap_fps 30.  gen + `mapper --fresh` +
  preflight PASS (errors 0).  Counter: 6/6 ticks = spoken numbers, roll lands 0.2-1.0 s after the line (same rule as S2).
- First master: render 14m58s (33.7 fps, 4 workers; benchmarks/p4s3_production.json), mux 43 s, QA FAIL on one 0.97 s freeze at s164
  (HOLD cam_amp 0.3 on soft sc_0341; sc_0341 also has a dark right-edge band).  Independent Opus review of master sheets: 3 must-fix
  (baby-Naruto nr_0602 on s141/s257; plain-eyed Sasuke nr_1421 on eye lines), 8 should-fix; lead verified the key ones on real frames.
- RUNNING: Opus fix editor, brief scratchpad/s3_fix_brief.txt (sticky mapping, explicit pins).  NEXT: lead re-check of changed shots ->
  `produce run naruto-1000y-p4-s3` (incremental) -> QA -> encode_bench --full --deliver segment3_1080p.mp4 -> metadata runtime check.
- S3 metadata drafted: releases/copycat/naruto-1000y-p4-s3/youtube_metadata.json (runtime 16:37 to re-check on the final master).
- DONE 2026-12-09: S3 delivered. Fix pass (26 shots, Opus editor; lead swapped its 3 Eternal-Mangekyo picks for nr_0925 / nr_3175 and
  dropped nr_1245 from the whitelist) + s164 cam_amp 1.0 (0.5 still froze after x264).  QA PASS.  segment3_1080p.mp4 124.5 MiB, PSNR 46.65,
  SSIM 0.992 (benchmarks/delivery_encode_p4s3.json).  Handover curated (HANDOVER PASS).  S1 and S2 re-adopted (code-only staleness from the
  timebase_switch fix + vault scenes).  Disk after: see `df`; S3 render cache can be gc'd once the owner accepts S3 (rule 9).

- DONE 2026-12-09: Part 4 episodes 1 and 2 packaging completed. New thumbnails by `python -m copycat.thumbnail_1000000y --seg 1|2`
  (S1: A 1,000,000 lead + C "18 SECONDS"; S2: B "DON'T WAKE UP" lead, from nr_0255 doorway + nr_2794 + nr_3163, + A). The Segment 3
  output was rebuilt byte-identical. youtube_metadata.json thumbnail notes updated. Upload kits (one-file MP4 save, sha-checked):
  Ep1 https://claude.ai/artifact/M9vUCyqyLe4UC9hqdc835U, Ep2 https://claude.ai/artifact/S1J1EqhHf6CY2biRCKeDBz,
  Ep3 https://claude.ai/artifact/G993HZ1f5sma2sw7YdrezW.

## SPRINT 2026-12-09 (autonomous production sprint) — PAUSED for a model change. Resume here.
DONE (pushed):
- `copycat.ship <p> --audio`: one command, script -> QA-passed, delivered, packaged release. Resumable; QA freeze on a still ->
  repairs.json cam_amp ladder 1.0/1.3/1.6 (mapper.apply_repairs overlay; edit.json byte-identical without it, verified on S3);
  Fish hard cap COPYCAT_FISH_MAX_CALLS (default 2 x beats); stops only for preflight errors / unrepairable gates / the cap.
  Report: releases/copycat/<p>/ship_report.json. Tests: tests/test_ship.py.
- `copycat.intake check|install <package> [--as prefix]` for factory packages (tests/test_intake.py). Contract docs/FACTORY_INTEGRATION.md.
- Bug fixed: copycat.packaging overwrote curated youtube_metadata.json (it did on S3; restored from git). Now writes
  youtube_metadata.generated.json beside a curated one (--force replaces); no duplicate 0:00 chapter.
- docs/PRODUCTION_CHECKLIST.md; handoff/PART5_HANDOVER.md (draft: confirm against final S4); CLAUDE.md command table.
- pytest 752 passed (+4 intake). S1-S3 re-adopted (code-only staleness from mapper/fish_audio/pipeline edits).
- Disk (owner approved): deleted S3 video cache + S3 audio/master.wav + S2 audio stems (all rebuildable, 0 Fish calls). ~2.2 GB free.
  Note: S3 render inputs differ from the released master on 11 shots (sc_0264-0266 were rebuilt by vault_fetch after release); adopted as is.
IN PROGRESS: S4 finale script `copycat/projects/naruto-1000y-p4-s4/` (draft committed: 213 beats, 2,672 words, ticks b010 806,900 /
  b050 839,900 / b088 874,000 / b114 912,400 / b153 953,200 / b195 1,000,000 (84.5 s before the end), preflight script stage 0 errors,
  0 waivers; WRITER_NOTES.md maps the relay setup/failure/payoff). Workflow run wf_7c5f0761-13f (review: payoff / continuity / technical ->
  writer fix -> independent verify). If it did not finish, resume: Workflow({scriptPath:
  "/root/.claude/projects/-home-user-The-Hidden-World/34309135-d8a6-5aa6-94f3-9e908abc2fc8/workflows/scripts/p4-s4-script-wf_7c5f0761-13f.js",
  resumeFromRunId: "wf_7c5f0761-13f"}) (same session only); otherwise re-run the review lenses by hand against the committed draft.
NEXT (in order):
1. Confirm the final script: `python -m copycat.preflight naruto-1000y-p4-s4 --stage script` = 0 errors; ticks as above; commit.
2. Voice: `python -m copycat.produce run naruto-1000y-p4-s4 --audio --to words` (Fish, cached, ~300 calls; or `copycat.ship ... --audio`).
3. In parallel: picture editor (Opus) with handoff/briefs/p4s4_editor_brief.txt (payoff = visual rhyme of S1's relay failure frames; A07/A08
   scenes sc_0360-0379; no Eternal Mangekyo; cam_amp >= 1.0 on soft composites).
4. `python -m copycat.ship naruto-1000y-p4-s4` (render, QA + auto repair, segment4_1080p.mp4, packaging, handover). LOOK at frames.
5. Curate releases/copycat/naruto-1000y-p4-s4/youtube_metadata.json (bible Stage 4: pinned question, 10,000,000 teaser) + thumbnails
   (`copycat.thumbnail_1000000y`, add a --seg 4 variant) + upload kit artifact as for Ep1-3.
6. Film: `python -m copycat.produce film naruto-1000y-p4 run --join --encode` (full film, no redundant transitions), then
   `handover film naruto-1000y-p4` and finalise handoff/PART5_HANDOVER.md.
- UPDATE (after the pause note): the S4 script workflow FINISHED. Review: 56 findings (7 must, 34 should) from payoff / continuity /
  technical lenses; writer applied them (commit d130df9); independent verifier: checks clean, ticks OK, all musts resolved.
  Final: 214 beats, 2,697 words, narrator 64 %, preflight script stage 0 errors / 0 warnings / 0 waivers (lead re-ran it).
  Ticks: b010 806,900 / b050 839,900 / b088 874,000 / b114 912,400 / b154 953,200 / b196 1,000,000 (slam; drop b195), est. 83.8 s
  before the end (re-check on real timing). Key fix: the four-shadow drill now FAILS (b111) and the final cohort's correction
  ("Stand still. Make it move first.") is what lands the relay at b200-b206. Editor notes from the verifier: b111 needs a picture that
  shows the failure; the marked-kunai insert recurs on purpose (rhyme with S1). Step 1 of NEXT is DONE; start at step 2 (voice).
- S4 VOICED (2026-12-09): 17:45 (1065.0 s), -14.0 LUFS, TP -1.9, 152 wpm, 0 silences; 1,000,000 tick b196 at 978.8 s = 86.3 s before the
  end (inside 90 s). First run made 205 clips then hit a transient proxy reset; resumed run: 11 API calls, 315 cache hits. Picture editor
  (Opus, handoff/briefs/p4s4_editor_brief.txt) running. NEXT: lead check of the editor's frames -> `python -m copycat.ship naruto-1000y-p4-s4`.
- S4 PICTURE (2026-12-10): editor's edit accepted after the lead check (storyboard sheets 21-24, payoff b197-b210, stand-ins). sc_0360
  (b169 doorway) rebuilt without the painted door rectangle and the dark foreground plate (face + warm key light only). edit.json
  unchanged by it; preflight PASS 0 errors / 2 warnings. Disk: deleted S3 audio stems (rebuildable, 0 Fish) + old scratch mixes.
  Thumbnails D (lead) + A and youtube_metadata.json committed. RUNNING: `python -m copycat.ship naruto-1000y-p4-s4` (log:
  build/copycat/naruto-1000y-p4-s4/ship.log). If interrupted, run the same command again. NEXT: LOOK at the QA sheet + frames, then
  free S4 audio stems/video cache, then the film join (needs ~1.7 GB), handover film, PART5_HANDOVER, upload kit.
- S4 SHIPPED (2026-12-10, `copycat.ship`, 39 min, 0 Fish calls, 0 repairs): master 17:42 (1062.2 s, frame-snapped shot timebase;
  1,000,000 tick at 975.9 s = 86.3 s before the end), QA PASS (-14.5 LUFS, 0 freezes; one boundary warning at frame 29385 = the designed
  1,000,000 slam flash, frames checked), segment4_1080p.mp4 133 MB. Render 31,866 frames at 37.0 fps (4 workers, 6.3 GiB peak).
  Upload kit: https://claude.ai/artifact/EvSEXPxq9sfdXohWRWY2RJ. Freed: S4 video cache + master.wav (produce clean --accepted) and S4 stems.
- PART 4 FILM: `produce film naruto-1000y-p4 run --join --encode --intro-title "One Million Years in Eighteen Seconds"` -> releases/copycat/
  naruto-1000y-part4/ (master 1:08:12, join verified: no gaps / black at the 3 joins; joins are hard cuts into the next chapter card, no
  redundant transitions). S1-S3 re-adopted first (stale only from vault.json gaining sc_0360). Metadata + description.txt + thumbnails
  (lead D, test C/B). handover film written (open loops: black_escape, six_worlds). PART5_HANDOVER.md confirmed against the final S4.
- PART 4 FILM ENCODE DONE (after a container restart; `film run` resumed with only the encode, nothing re-rendered): full_movie_1080p.mp4
  374 MiB (< 400 MiB), 1920x1080 30 fps, 1:08:12. Part 4 is COMPLETE. Nothing published. Remaining for the owner: upload (Ep4 kit link
  above; film files in releases/copycat/naruto-1000y-part4/), Part 5 script (start from handoff/PART5_HANDOVER.md).
