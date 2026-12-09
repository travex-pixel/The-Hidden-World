# Segment production checklist (reusable)

One page per segment. Every line here cost a review round on Part 4 segments 2–3 when it was done by hand. Commands run from the
repo root.

## Before voicing (money is spent after this point)
- [ ] Script is approved, or written from the approved bible and passes `python -m copycat.preflight <p> --stage script` with 0 errors.
  Waivers need a reason each; never waive counter, continuity or loop findings.
- [ ] `plan/cfg_base.json` `_config` has `"timebase": "shot"`, `"camera_profile": "living"` and the segment's `scoreboard.start_years`
  equal to the previous segment's last tick.
- [ ] Counter: start + ticks = spoken numbers. The last tick lands where the bible says (the finale: 1,000,000 in the final 90 s).
- [ ] Continuity against `handover.json` of the previous segment:
  - alive, dead and `dead_may_speak`;
  - eye states (Sasuke: own Mangekyo + Rinnegan, **never** Eternal Mangekyo while Itachi lives);
  - no retired characters (no Kaguya in Part 4);
  - Black Zetsu has no voice.
- [ ] Spoken copy never says "canon". Naruto's voice and casting are unchanged.
- [ ] Disk: `python -m copycat.produce disk`. A segment needs about 2 GB (audio stems ~1.1 GB, render cache ~0.6 GB, frames).

## One command
```
python -m copycat.ship <p> --audio
```
It stops only for:
- preflight errors;
- a QA gate it cannot repair;
- the Fish call cap.

Read `releases/copycat/<p>/ship_report.json`.

## Picture (the editor's job; the mapper does the rest)
- [ ] Explicit pins only where the beat needs a specific image. Put them in `plan/plan_sN.py`; `gen.py` writes `shot_overrides.json`.
- [ ] Baby or infant stills only on birth or infancy lines.
- [ ] Speaking shots keep the mouth and chin above the caption band (y < 780 of 1080).
- [ ] One still at most 4 times per segment, never twice within 45 s.
- [ ] Soft images and `sc_` composites held longer than ~0.7 s: `cam_amp` ≥ 1.0. `ship` repairs a QA freeze automatically, but starting
  there saves a render round.
- [ ] Look at real frames (`produce frames <p> --shots ...`) and the QA contact sheet. Tests don't replace eyes.

## After QA PASS
- [ ] `segmentN_1080p.mp4` delivered (`ship` does it) and QA warnings explained.
- [ ] `youtube_metadata.json` curated:
  - 3 titles ≤ 100 characters;
  - description with chapters from `timing.json` (first chapter at 0:00, no two at the same time);
  - pinned comment that asks one question;
  - thumbnail note naming the files.
- [ ] Thumbnails: 1280×720, under 2 MB, real vault stills, ≤ 3 words, never over the face (`copycat.thumbnail_*`).
- [ ] `handover build` + curate the `story` block. `handover check` gives PASS.
- [ ] `produce adopt` the released segments if an engine change made them stale (rule 12). Never rebuild them by accident.
- [ ] Owner accepted the segment: `produce clean <p> --accepted` (rule 9).
- [ ] Checkpoint line in `handoff/CHECKPOINT.md`; commit; push the session branch.
