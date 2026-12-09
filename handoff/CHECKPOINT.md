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

## Waiting on the owner (do NOT do these without an explicit yes)
1. **QA gate "distinct Fish voices >= 8" fails with 7.**  The approved script has seven speaking voices (CLONE shares NARUTO's
   voice by design).  Proposed rule: `>= min(8, distinct cast voices of the roles used)` AND every role on its cast voice AND
   0 fallbacks.  An attempt to edit `qa_verify.py` was blocked by the safety classifier as weakening oversight: it is the
   owner's call.  Adding a speaker would rewrite the story (not allowed).
2. After a yes: change the gate, `produce run naruto-1000y-p4-s2` (re-runs qa only), then
   `python -m copycat.encode_bench naruto-1000y-p4-s2 --full --deliver segment2_1080p.mp4` (832 s) and send the file.
3. Deleting `/tmp/claude-0/joined/` (634 MB stray test join from another session) frees disk; needs the owner's OK.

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
Nothing is in flight.  Segment 2 is finished apart from the owner's decisions above.  With a yes on item 1: change the gate,
`python -m copycat.produce run naruto-1000y-p4-s2` (re-runs qa only), then `python -m copycat.encode_bench naruto-1000y-p4-s2 --full
--deliver segment2_1080p.mp4` (~14 min) and send the file.  Segment 3 starts when the owner sends its approved script (new segments
use the shot timebase: CLAUDE.md rule 13).
Note: `build/copycat/naruto-1000y-p4-s2/review/master_sheets/` show the PRE-fix master (regenerate with `scratchpad/master_sheets.py`
if a new full review is wanted); the QA contact sheet and the review copy are current.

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
