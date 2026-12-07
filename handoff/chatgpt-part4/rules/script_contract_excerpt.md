# Script contract (excerpt of the engine contract)

Section 1 shows the original Black Clover speaker names; for Naruto use the speakers in cast_roster.json.

## Subject vocabulary (canonical keys used by script, vault tags and mapper)
asta, asta_young, asta_black_form, yuno, yuno_young, liebe, licita, five_leaf_grimoire, four_leaf_grimoire,
demon_slayer_sword, anti_magic, father_orsi, sister_lily, revchi, yami, noelle, magna, luck, vanessa, finral,
julius, william_vangeance, patolli, licht, sylph, dark_triad, lucifero, magic_knights, black_bulls, golden_dawn,
crowd, hage_village, hage_church, demon_skull, grimoire_tower, royal_capital, exam_arena, black_bulls_hideout,
dungeon, mindscape, night_sky.
Moods: quiet, ominous, determined, shock, combat, emotional, triumphant, comedic, mysterious, epic.
Shot types: wide, medium, closeup, extreme_closeup, action, group, establishing, panel.


## 1. `copycat/projects/<id>/script.json`
```
{ "id","domain","title","part","target_wpm",
  "cast": { "<SPEAKER>": {"description": str} },
  "chapters": [ { "id": "cold_open"|"ch1"..., "numeral": "I"|null, "title": str|null,
                  "card_seconds": float (0 = no card), "music": "<mood cue>",
                  "beats": [ {
      "id": "b001",                       # unique, ordered
      "speaker": "NARRATOR"|"ASTA"|"LIEBE"|"YUNO"|"YAMI"|"REVCHI"|"JULIUS"|"FATHER_ORSI"|"SISTER_LILY"|...,
      "text": str,                         # spoken words only, no stage directions, no "he said"
      "emotion": str,                      # delivery hint
      "pause_after_ms": int,               # 180-320 inside an exchange, up to 700 on dramatic holds
      "visuals": [ {"subjects":[..], "location": str|null, "mood": str, "shot": str|null,
                    "query": str,          # free-text description of the ideal real Black Clover image
                    "non_canon": bool} ],  # 1-3 cuts; beat time is split evenly across them
      "camera": "slow_push_in"|"slow_pull_out"|"pan_lr"|"pan_rl"|"impact_punch_zoom"|"drift_up"|null,
      "vfx": ["embers"|"dust"|"wind_streaks"|"impact_flash"|"speed_lines"|"red_glow"],
      "sfx": ["whoosh"|"page_flutter"|"anti_magic_hum"|"sword_ring"|"bass_drop"|"chain_rattle"|"wind"|"heartbeat"|"bell"|"crowd_murmur"|"riser"]
  } ] } ] }
```


## 22. Voice registers (Part 2 delivery, `copycat/registers.py`) + odometer moment from the scoreboard config
Owner's note on Part 1: "Needs more voice tone variation."  **Opt-in**: a script with top-level `"registers": true`; every beat then has
`"register"` in `whisper / low / level / drive / shout / break` (NARRATOR: `low / level / drive`).  Without the flag nothing changes: same Fish
requests and cache keys, pauses, mix and master (tests; a finished segment rebuilt with the old and the new code gives identical files).

* **Mapping** (`registers.TABLE`, `registers.NARRATOR`; pace = Fish prosody speed, gain = dB after each clip is level-normalised):

  | register | cue (characters) | pace | temp | gain dB | narrator cue / pace / gain (temp always 0.7) |
  |---|---|---|---|---|---|
  | whisper | `in a hushed whisper` | 0.94 | 0.80 | -4.0 | (folded to low) |
  | low | `softly` | 0.95 | 0.75 | -2.0 | `softly` / 0.94 / -2.5 |
  | level | none | 1.00 | 0.80 | 0 | none / 1.00 / 0 (= his approved Part 1 request) |
  | drive | `excited` | 1.08 | 0.90 | +1.5 | none / 1.08 / +1.5 |
  | shout | `shouting` | 1.05 | 1.00 | +4.0 | (folded to drive) |
  | break | `crying` | 0.95 | 1.00 | +1.0 | (folded to drive) |

  Characters keep the writer's `direction` when it is a deliberate non-speech cue (laughing / sigh / gasping) or a verified cue
  (`registers.VERIFIED_CUES`) that fits the register; otherwise the register cue.  The narrator always gets the register cue (tested for names),
  never respelling, never post-FX.  Pace is clamped to 0.94-1.08, character temperature to 0.7-1.0, gain to +/-4 dB.
* **Role overrides** in `config/naruto-cast.json` (`registers` block: `max_pace`, or per-register `cue/pace/temperature/gain_db`):
  HIRUZEN and IRUKA `max_pace` 1.0 (speed > 1.0 hurts those models, DELIVERY_NOTES), KURAMA and ITACHI whisper -3 dB (deep voices).
  Voice ids and settings of the pinned picks are unchanged.
* **Pauses** (`registers.PAUSES`): +180 ms before and +220 ms after a whisper, -90 ms before a shout; never above 1.2 s, counter pauses untouched.
* **Best of three**: character `whisper / shout / break` beats (first 60 per segment, `BEST_OF_CAP`) are synthesised three times with identical
  settings (Fish ignores a `seed` field: same seed, different audio, measured), take k cached as `<beat>~t<k>` (take 0 = the plain beat id).  Each take
  is measured (`registers.measure_clip`, cached beside the clip as `.meas.json`) and `choose_take` keeps the best fit: whisper = quieter, more
  breath, lower and narrower pitch; shout = louder, higher, wider; break = wider and less steady pitch.  Takes that look broken (clipping, a
  1.2 s+ internal gap, length 35 % off the siblings) are never kept.  A rebuild makes no Fish calls.  `voice_report.json` gains `registers`
  (counts) and `best_of_three` (per beat: takes, scores, kept); `episode1_beats.json` rows gain register / cue / speed / temperature / gain_db / take.
  Cost: up to 120 extra calls per segment (about 6,000 characters); the free model `s2.1-pro-free` charged no credit (balance unchanged).
* **Mix** (registers scripts only): dialogue bus compressor -14 dB / 1.35:1 (was -18 / 1.8), mix bus -17 / 1.3 (was -20 / 1.6); music ducks a
  further 6 dB under whisper lines and 3 dB under low lines; the master is gain + `alimiter` (sample-peak ceiling TP - 0.85) then loudnorm, which
  therefore runs **linear** (Part 1 masters ran loudnorm's dynamic mode, input LRA 3.3).  Targets unchanged: -14 LUFS, TP < -1.5 dBTP; the LRA QA
  cap is 11 LU (loudnorm's own LRA target is 20 so it may stay linear).  `loudness.json` gains `register_speech_rms_db` (master level per register).
  Measured on a real Part 2 chapter (32 beats): whisper-to-shout speech level in the master 2.7 dB with the Part 1 chain, 6.6 dB with registers; LRA
  3.2 -> 5.2; music under speech -18.0 -> -20.0 dB.
* **Checker**: `python -m copycat.registers check <project>` (exit 1 on a violation; `script_tools` runs it too for registers scripts): every beat
  has a register; narrator only low/level/drive; never three consecutive beats in one register; per chapter >= 20 % whisper/low and >= 14 %
  shout/break and a run of 3+ whisper/low/level beats; per segment >= 6 whisper and >= 6 break, <= 8 non-speech cues (laugh / sigh / gasp in
  `direction`/`direction2`); `direction` must not contradict the register (no shout/yell/excited on whisper/low, no whisper/soft/quiet on
  drive/shout, neither extreme on level).
* **Measure / reel**: `FISH_API_KEY=... python -m copycat.registers measure` (same line per role in every register ->
  `build/copycat/part2-voice/register_measurements.json`; cue and pace studies in `cue_study.json`, `pace_study.json`) and `... registers reel`
  (`build/copycat/part2-voice/ab_reel.mp3` + `ab_reel_index.txt`: twelve lines before/after, then the new voices; the owner's ear decides).
* **New roles** (name match on fish.audio, English model of that character first, then usage; speed 1.0, temperature 0.7, no post-FX; top-3 in
  `candidates`): TSUNADE, FUKASAKU, DEIDARA, SASORI, PAIN, SHIKAMARU, SHIZUNE (Spanish model: no English Shizune exists).
* **Odometer moment**: when a project's `_config.scoreboard` has `moment_years` or `moment_beat` (section 21), `audio_drama.odometer_config` /
  `sfx.odometer_moment` pick the moment with the scoreboard's rule (moment_beat wins; else the first counter that reaches moment_years from
  below; null / start already above = none).  Only that beat gets the big roll, the music dip and the 1.5 s counter pause; ordinary ticks keep the
  tick; a repeated value (no tick on the picture) gets no roll unless it is the moment beat.  Without those keys (all Part 1 projects) the old rule
  (first counter >= 1,000 of the segment) runs unchanged.  A `moment_beat` that is not a counter beat, or a placeholder `start_years`, stops the
  build with a clear error.


---------------------------------------------------------------------------------------------------------------------
# Part 3 films: "100,000 YEARS" (`naruto-1000y-p3-s1` .. `s4`) and "1,000 IZANAGI" (`naruto-sharingan-p3-s1` .. `s4`): the retention engine

Plan: `docs/PART3_STRATEGY.md`; bibles `copycat/projects/naruto-1000y-p3-s1/brief.md`, `copycat/projects/naruto-sharingan-p3-s1/brief.md`
("THE BEAST SPEC", "The scoreboard").  Everything is opt-in: a script with top-level `"beast": true` and / or the `_config` keys below.  Finished
projects render exactly as before except for the code stamp (mapper dry runs of every finished project reproduce their `edit.json`; the
Part 1 / Part 2 badge is pixel-identical).


## 23. The beast validator (`copycat/beast.py`)
`python -m copycat.beast check <project> [<project> ...]` (one segment each) and `python -m copycat.beast check --film <s1> <s2> <s3> <s4>`
(or `--film naruto-1000y-p3` = the prefix's -s1..-s4 that have a script; the segments are laid end to end on the film's clock).
`python -m copycat.script_tools <project>` runs it too for `"beast": true` scripts (breaches listed as `beast: ...`).  Exit code 1 on any breach.
* **Times**: `build/copycat/<id>/audio/timing.json` when its beat ids match the script; otherwise an estimate built with the audio engine's own
  `audio_drama.build_timeline` (Naruto profile: lead-in, card gap, pause classes, register breaths, counter pauses, the scoreboard's odometer
  moment) from speech at **165 wpm** (+1 s for a `[laughing]` / `[sigh]` / `[gasping]` cue).
* **Beat fields read**: `spike` (`tick | reveal | fight | averted | quote | turn`), `loop_open` / `loop_close` (an id or a list of ids),
  `flash_forward`, `ladder` (optional: marks the promise-ladder beats; default = the narrator run after the flash-forward up to its first
  spike), `midpoint` (optional), `end_scene`, `music_hit` (`drop | slam`), `counter` (+ `flip`); chapter `music` / `music_changes`; script
  `segment`, `loops_carried` (loops open when a single segment starts; default: replayed from the earlier segments' scripts).
* **Rules**: segment 1: the first beat is the title statement (<= 12 words, ends by 0:06, not a flash-forward); the `flash_forward` beats are
  one run inside 0:05-0:30 (start tolerance 1 s); the promise ladder ends by 1:00; the first counter tick by 1:15; the first loop opens by 0:30.
  Every segment: >= 6 counter ticks (a counter beat that changes the value; a flip counts), consecutive ticks never more than 4:00 apart; a
  spike in every 3:00 window (segment start / end count as edges); average sentence <= 12 words; chapter music from the Part 3 score
  (`shakuhachi_mist, koto_grief, shamisen_chase, taiko_war, temple_dread, festival_triumph, silence` + any key of `score_jp.CUES`), at most
  one `silence` chapter.  Loops: a `loop_close` needs that loop open; from 0:30 of segment 1 to the end at least two loops are open.  Film:
  a spike between 33:00 and 37:00 (a beat marked `midpoint` must lie there); ticks <= 4:00 apart across the joins; segment 4 ends on one run of
  `end_scene` beats (12-25 s noted; the design holds 15-20 s); no `end_scene` elsewhere.
* **Output**: a header (length, timing source), the spike map (`minute:kinds`, T tick, R reveal, F fight, A averted, Q quote, U turn, `-` none;
  ten minutes a row), notes (sentence average, flash-forward / ladder times, loops open at the end, midpoint spikes, end-scene length) and
  `BREACH: ...` lines.


## 24. Counter 2.0 (`copycat/scoreboard.py`; mapper -> `edit.json scoreboard` -> compositor)
New `_config.scoreboard` keys (all flow into `edit.json scoreboard`; absent = the Part 1 / 2 badge, unchanged):

| key | meaning |
|---|---|
| `progress: {"from": a, "to": b}` | thin bar under the plate (same width; gold, blood-red in the blood style; faint tenth marks, bright head) that fills with the value, eased with the drums on a tick; it fades out in compact mode; the moment's tag slides out below it |
| `style` | `null` (orange, gold after the moment), `"gold"` (gold from frame 0, implies `gold_from_start`), `"blood"` (IZANAGI LEFT: blood-red plate, white digits / keyline / label, red glow, sparks, rings and tag) |
| `mode` | `"up"` (default) or `"down"`: a count-down; the number moment is then the first event that reaches `moment_years` from ABOVE (the audio odometer only knows the "from below" rule: use `moment_beat` for count-downs) |
| `preview` | a number or `{"years", "label", "style", "mode"}`: during the beats with `"flash_forward": true` (edit.json `preview.spans`, mapper-computed) the badge shows that FUTURE value (label / style default to the current ones); needs `start_years` |

* **Flip**: a counter beat `"counter": {"years": 1000, "flip": {"label": "IZANAGI LEFT", "mode": "down", "style": "blood"}}` (style defaults to
  `blood` for `mode: down`) turns the badge over: 1.15 s, the old face squashes to edge-on (darkening as it turns) by 0.40 s, the faces swap,
  the new face lands with an overshoot (scale bump +22 %), a plate flash, a sheen, 34 sparks and a 0.8 s frame-edge colour pulse in the new
  style.  From then on the badge shows the new label / style / mode.  A flip is an event even when the value does not change.  With
  `align: "landing"` its edge-on instant (`FLIP_MID`) lands on the exported click.
* **Count-down ticks** roll every drum the other way; a dropped leading drum (1,000 -> 999, 10 -> 1) rolls to 0 and fades, the comma fades,
  the rest close up after it.  The badge shows 0.  `moment_beat` on the value-1 beat + `moment_text: "1 LEFT"` = the "1 LEFT" moment
  (backward 1.5 s roll in the big pose, blood-red tag and rings).
* **Six digits**: `plate_width(6)` = 284 design px ("100,000"), compact 0.70x; the 99,999 -> 100,000 moment adds the sixth drum exactly like
  9,470 -> 10,000 did (the plate grows with the new drum; centred in the moment pose).  Everything stays inside `qa_verify`'s 360 x 170 badge zone.
* **Preview events** (`Timeline` kinds `ff_in` / `ff_out`): entering, every drum spins forward to the future value (0.6 s); leaving, a quick
  reverse roll back to the real value (0.45 s); when label / style differ, a quick face swap (0.55 s) instead.  Real counter events inside a
  span are folded into its `ff_out`.  The preview never counts as the moment.  Kinds now: `first | tick | moment | flip | ff_in | ff_out`
  (`qa_verify` counts all of them as expected badge events; flips join the contact sheet).
* **timing.json** (beast scripts): every `counters[]` entry also carries `"kind": "tick" | "flip" | "moment"` (moment = the big roll the audio
  build gave it) and, on a flip, `"flip": {...}` as in the script; `time` stays the landing click, `roll_start` the roll's start.  The music
  engine reads these for risers / hits.
* **Review**: `python -m copycat.scoreboard test --scenario 100k` and `--scenario izanagi` (default out `build/copycat/part3/scoreboard_test/<scenario>/`,
  JPEG stills + a clip; `--stills-only`).  100k: gold 10,000 + bar, preview 100,000 over a flash-forward look, snap back, tick, 99,999, the
  100,000 moment, compact.  izanagi: JUTSU COPIED 3,400, preview "1" IZANAGI LEFT (swap in / out), 3,600 tick, the flip, 1,000 -> 999,
  400 -> 300, the 1 LEFT moment, 0, compact.


## 25. Izanagi, dim and the flash-forward look (`copycat/vfx.py`)
* Power kind **`izanagi`** (`"power": {"kind": "izanagi", "t": 0.4, "dur": 0.17, "k": 1.0, "at" | "src_at": [x, y]}`): reality rewinds.  `dur`
  = the grey phase, 0.10-0.20 s = 3-6 frames: on its first frame the picture jumps in (zoom 1 + 0.10 k about the centre point) and pulls back
  out over the phase (the rewind) while it drains to cold grey and a glowing scan band travels UP the frame rippling the rows (thin tracking
  lines); then 2 frames of white flash (78 %, 36 %) with the colour back underneath, then the colour snaps back with a 2.5 % settle punch.
* Power kind **`dim`** (`{"kind": "dim", "v": 0.3, "v1": null, "t", "dur", "k"}`): the eye dimming as a frame-wide vignette: darkens the centre
  by 16 % x v and the edges up to 90 % x v, with a little desaturation toward the edges; `v1` ramps from `v` over `dur` (default the shot).
  Use lightly (0.1-0.4).
* **Flash-forward look**: beats with `"flash_forward": true` -> `edit.json "flash_forward": [[t0, t1], ...]` (runs of beats, from the first
  beat's start to the next beat's start).  The compositor wraps those frames (`vfx.FlashForwardScene`, before captions and badge): a cold silver
  bleach that grows toward the edges (30 % centre, 88 % corners), lifted washed corners, a faint 11 Hz projector flicker, and a 4-frame white
  "time skip" (26 %) at each end of a span.  The badge shows `scoreboard.preview` meanwhile.
* `python -m copycat.power_demo <project> --only izanagi | dim | end_scene [--out DIR]` (review set: `build/copycat/part3/fx_test/`).


## 26. End scene (opt-in: the last beats carry `"end_scene": true`)
The mapper (`end_scene_shots`) folds the shots of the end-scene beats into ONE held shot: the first of them (its frame, crop and type), extended
to the end of the video, camera `slow_push_in` with `cam_amp` = `push` (1.6), carrying `shots[].end_scene = {layout, darken, ramp}`.  The
compositor (`vfx.EndSceneWrap`) darkens it with a gradient that grows in over `ramp` s (1.2) to `darken` (0.62) with a little extra depth
behind the two end-screen rectangles, slightly desaturated.  Two 16:9 rectangles (YouTube end-screen video elements, 1080p px) are left clean:
`layout: "side"` (default) = (230, 384)-(870, 744) and (1050, 384)-(1690, 744); `"right"` = (1250, 120)-(1810, 435) and (1250, 462)-(1810, 777).
Captions stay in their band (top >= 780 px for two lines + tag), the badge in its corner (bottom <= 170 px): neither reaches a rectangle.
`_config.end_scene` overrides `layout / darken / ramp / push`.  Segment 4 keeps `fade_out_s` 0: the end scene is the ending (no fade to black).
Review: `python -m copycat.power_demo <project> --only end_scene` (`end_scene_guides.png` outlines the rectangles; the film never does).


## 29. Scene builder: real characters staged on real backgrounds (`copycat/scene.py`, `copycat/vfx_motion.py`)
The hero shots no frame shows (Sasuke over Naruto in the rain, a hundred thousand clones, the brothers walking home) are built from REAL
frames: characters cut out of real stills, scaled, graded, lit and placed over a real background with weather and a parallax camera.
Every result is an EDIT of real frames and says so in its vault entry.
* **Matting** (`get_matte(asset, spec)`): `method` `isnet` (rembg `isnet-anime`, models from GitHub releases into `~/.rembg`; the model sees
  `box` [x0, y0, x1, y1] (source fractions, padded 4 %)), `grabcut` (OpenCV GrabCut seeded by the model's soft matte (`hint_sure: false` = no
  sure-foreground from the model) + `keep` / `sure` / `cut` polygons: the route for figures the model is unsure of or that touch same-coloured
  scenery), `poly` (hand polygon only: the thumbnails' route, used automatically when rembg is missing), `full`.  Clean-up: `lo` / `hi`
  levels, `keep` (`keep_blur` px at 1080 rows), `add`, `cut`, `seed` / `largest` (one connected figure), `fill` (small holes), `erode`
  (sub-pixel), `feather`; colour decontamination (`defringe`: edge pixels take the colour of the nearest solid foreground = the line art,
  so no halo of the old background survives).  Cache: raw model output per (asset, box) `assets/cache/naruto/mattes/raw/`, final matte per
  spec `assets/cache/naruto/mattes/<asset>_<hash>.png` (git-ignored; quantised to 8 bits before use so cold and warm builds are identical).
  `python -m copycat.scene matte nr_XXXX [--box ..] [--method ..]` previews one over a checkerboard.
* **Spec** `copycat/projects/<film>/scenes.json` (`{"scenes": [...]}`; ids `sc_NNNN` unique across films and the vault): `bg` (asset, `crop`,
  `z` 8, `blur`, `grade`, `focus`, `zoom`, `offset`), `layers` (default type `cutout`: asset, `matte`, `x` / `y` anchor in output fractions,
  `h` (cut-out height / frame) or `scale`, `anchor` feet | center | [ax, ay], `flip`, `rot`, `z` (1 = subject plane; parallax g = 1/z),
  `grade` {exp, contrast, sat, tint, lift, gamma, `match` 0..1 = pull the Lab mean / contrast toward the background under it}, `line` auto | px
  (keep the stroke weight when scaled down), `soften` / `sharpen` (match the line softness of the other sources), `rim` (bool or
  {k, width, color}: light on the matte edge facing `light.dir`), `wrap` (light wrap: background colour bleeds into the edge, the seam
  killer), `shadow` {k, w, h, cast [dx, sy], cast_k, blur, color} (contact ellipse at the feet + optional cast silhouette); other types
  `plate` (a full frame / ground strip: `top` = full-width plate whose top edge sits at that y, `fade` [y0, y1] soft top edge, `matte`),
  `crowd`, `inset`, `rain`, `mist`, `rays`), `light` {dir (the side light comes FROM), color, k}, `fog` {color, density, z0}
  (atmospheric perspective by depth), `atmosphere` {rain {z, k, density, angle, speed, length, splash, ground}, mist {z, k, y0, y1,
  drift, color}, rays {at, z, k, count, spread, sweep, color}, embers, dust, bloom}, `grade` (`rain` | `sunset` | `dusk` | `night` |
  `overcast` | `none` or {preset, k, exp, sat, tint, ...}: applied to the whole composite through a dithered 64^3 LUT), `camera`
  {move push_in | pull_out | pan_lr | pan_rl | drift_up | push_lr | push_rl | fractal | static, amp, shake [{t, k, dur}], z0 / target /
  hold (fractal)}, `still_t` (move position of the vault still, 0.5), `subjects`, `mood`, `time`, `location`, `shotType`, `note`.
* **Crowd** (`type: "crowd"`): `sources` (cut-outs), `count`, ground plane `horizon` / `near_y` / `near_h` / `depth` [d0, d1] (depth sampled
  so the ground fills evenly; size and feet height follow 1/d), `x_range`, `region` (polygon the feet must fall in: a hill), `flip`,
  `tint_var` (brightness only), `fog` (haze toward the horizon), `z_near`, `carpet` (figures under N px are baked once into one band),
  `hero` {x, y, h} (one chosen member, the fractal zoom's anchor), `seed`.  Every figure gets its own parallax.
* **Fractal zoom-out** (the 100,000 moment): `camera {"move": "fractal", "z0": 16, "target": [x, y], "hold": .12}` zooms log-linearly from
  z0 on `target` to the full frame (no parallax: one continuous zoom); an `inset` layer (a real close-up, `rect` [cx, cy, w, h] in scene
  coordinates over the hero's face, `fade` [z_lo, z_hi], `feather`) carries the first beat: one face -> the hero clone -> the crowd -> the horizon.
* **CLI**: `python -m copycat.scene add <film> <name> --bg nr_XXXX` (skeleton), `build [film | sc_ids] [--out DIR] [--clips] [--seconds 5]
  [--no-vault]` (still at 1920x1080; with `--out` nothing touches the vault; `--clips` = H.264 parallax clips), `sheet` (still + background +
  mattes on a checkerboard), `matte`.  Review files: `build/copycat/part3/scenes_test/`.
* **Vault**: `build` without `--out` writes `assets/cache/naruto/images/sc_NNNN.jpg` and an ADDITIVE vault entry (re-read right before an
  atomic write; only `sc_*` entries with `edit: "scene_composite"` are added / replaced, anything else under that id is refused):
  `kind anime_still`, `source local`, `derived_from` [every source id], `edit: "scene_composite"`, `edit_note`, `caption` ending
  `[edit: composite of real frames nr_..; scene builder]`, `scene` {spec, id}, tags from the spec.  Like `ns_` frames they are ignored by
  `mapper.load_assets` outside whitelist mode; whitelist / pin them like any frame.  Rebuild after editing a spec (the segment cache keys on
  the still's mtime).
* **Compositor hook** (`compositor.make_scene`): a still shot whose `asset_id` starts with `sc_` renders the layer stack (`SceneShot`: the
  scene's own camera; the shot's `camera` only when the scene has none; `scene_camera` {..} overrides; `cam_amp` multiplies; shot `vfx`,
  `grade`, `power` work as on any still).  `camera: "parallax"` on an ORDINARY still: automatic `isnet` matte of the main figure
  (largest component) over the frame with that figure inpainted (`assets/cache/naruto/mattes/*_bg.jpg`), subject z 1 against background
  z 4, `push_lr` move (`parallax_move` picks another).  Neither path changes any existing shot.
* **Motion polish** (`vfx_motion.py`, registered into `vfx.Power`; opt-in): `shake` {t, dur .45, k 16 px, rot .5}, `speed_burst` {t, dur .7,
  at / src_at, count 110, r0 .16} (radial lines + zoom blur), `chroma` {t, dur .35, k 9 px} (chromatic split), `ray_sweep` {t, dur 1.6,
  at / src_at, from / to deg, width, rays, color, k}.  Camera shake inside a scene: `camera.shake`.
* **Method that works**: pick sources whose light and line weight already agree; scale so heads and shoulders agree with the people next to
  them; put a figure's cut edge at the frame edge (or under fog); `match` .3-.45 + the global grade does most of the matching; `wrap` and
  `rim` from the background's light direction hide the seam; LOOK at the still at full size and at a 100 % crop of every edge.
* **Hero shots (vault, `edit: scene_composite`)**: sc_0001 six Pain bodies above the Leaf, sc_0002 Itachi + Sasuke at the Leaf at
  sunset, sc_0003 Naruto + Sasuke vs the masked man (film B), sc_0006 one face -> 100,000 sage Narutos (fractal zoom-out). Dropped
  (`"dropped"` in the spec, never registered): sc_0004 Valley-of-the-End rain (no real frame of Naruto lying down whole), sc_0005 clones vs
  army (low-res near clones, army reads as texture); Naruto carrying Jiraiya: no usable real carrying pose. Review files:
  `build/copycat/part3/scenes_test/`.


## 30. Part 3 score and sound design (`copycat/score_jp.py`, `copycat/sound_design.py`)
**Score.** Seven chapter `music` keys (also `music_changes`), rendered by `score_jp.render_cue` through `music.render_score` (sections,
pre-roll, equal-power crossfades exactly as before; `silence` crossfades out / in like a cue).  Every pre-Part 3 cue renders bit-identically
(tests hold the hashes taken before the change).  Any Naruto script may name them (`script_tools` and `beast` accept them); the sound design
below runs only for `"beast": true`.

| cue | mode (tonic) | tempo | what plays |
|---|---|---|---|
| `shakuhachi_mist` | in-sen (D: D Eb G A C) | free, 60 | shakuhachi phrases with long *ma* between them, wind, D-A / C-G / G-D drone, sho clusters, a low koto pluck per phrase |
| `koto_grief` | miyako-bushi (A: A Bb D E F) | 66 | koto arpeggios in 8ths, soft strings + cello (A5, Dm, Bb, Asus4); from bar 9 a koto melody with oshide bends and tremolo, rin |
| `shamisen_chase` | in-sen (E: E F A B D) | 152 | shamisen 16th ostinato (melody on even 16ths, open-string pedal on odd, suri slides, riff a step up in bars 5-6), second shamisen an octave up on alternate phrases, shime 16ths (3-3-2), nagado from bar 3, odaiko + hyoshigi every 8 bars, taiko fill bar 8, low string drone, fue line from phrase 3 |
| `taiko_war` | miyako-bushi (D: D Eb G A Bb) | 84 | three nagado players (call, answer, 16th rolls), odaiko every 2 bars, shime 8ths, kara; low string 8ths; brass swells (D5, Eb, Gm, Dsus); choir + fue cry from bar 9 |
| `temple_dread` | miyako-bushi (D) | 48 | bonsho every 3 bars, D1/D2 drone + a beating Eb cluster, mokugyo, distant chant (D2 / A2), breathy shakuhachi fragments with falls and muraiki, heartbeat taiko, sho |
| `festival_triumph` | yo (G: G A C D E) | 126 | matsuri taiko (don don doko don), odaiko, shime 16ths, atarigane chan-chiki, shamisen strum, brass / strings; after a 2-bar intro a shinobue hero melody (8-bar periods), shakuhachi an octave down on the second period, choir on the peaks |
| `silence` | | | nothing |

* **Instruments** (numpy / scipy only; nothing sampled, so no licence): Karplus-Strong strings (5-tap Lagrange-tuned loop, triangular pluck at
  1/8 (koto) / 1/11 (shamisen), velocity brightness, body-resonance IR, oshide / suri bends between neighbouring mode tones, shamisen sawari
  buzz); flutes (harmonics + band breath + pitch-synchronous air, chiff, meri scoop, delayed yuri vibrato, muraiki burst); membrane drums
  (6 modes, tension pitch drop, stick, shell; heads tuned to the cue's tonic or fifth, `drum_pitch`); bonsho / rin bells (inharmonic beating
  doublets); hyoshigi, kara, mokugyo, atarigane; PolyBLEP strings, brass (brightness follows the swell) and formant choir / chant; sho; wind.
  A convolution hall (`hall_ir`: wooden-hall early reflections + band-dependent RT60, 1.9-6 s per cue).  Cue master: HP 30 Hz, low shelf
  -3 dB at 100 Hz, -1.5 dB at 3.2 kHz.  Every written note is in the cue's mode (`plan_cue` + `melodic_notes`; tested over seeds).
* **Level**: each section is normalised by K-weighted (BS.1770) loudness to `REF_K_DB` + the cue's `trim_db` instead of RMS, so drum cues
  and flute cues sit at equal loudness; it lands about where the old cues sat for `duck_curve`.  Deterministic: seed = project seed + section
  index, as before.  Cost: about 0.13 x real time, 1.5 GB peak for a 5-minute section.
* **Review**: `build/copycat/part3/music_demo/` (each cue 50 s at -16 LUFS, `sound_design_hits.mp3`, `demo_after.mp3` / `demo_before.mp3` =
  Part 2 segment 1 beats b042-b057 rebuilt from the clip cache with the new / old sound, `score_reel.mp3` + `score_reel_index.txt`).

**Sound design** (`"beast": true` only; `audio_drama.run` keeps every other script on the old path):
* **Counter events** = the rows timing.json exports as `counters` (section 24: `kind` tick | flip | moment, `time` = landing).  tick: a 1.0 s
  riser (accelerating shime roll + rising air + reversed rin) ending on the landing, then a tuned nagado + soft odaiko + bell shimmer.  flip:
  the same + a hyoshigi clack (the kabuki reveal cue) and a swish.  moment: a 1.2 s riser that stops 0.5 s before the landing, 0.5 s of hush
  (music -32 dB, nothing else), then the big hit (odaiko, three nagado, bonsho, sub drop, long shimmer, hall).  For beast scripts the moment
  lands `MOMENT_AFTER_S` = 0.6 s after its line (was 0.25; `sfx.plan_events` `odo["moment_after"]`) so the hush is speech-free; the export
  follows.  A flip with an unchanged value still gets its event.  The odometer roll and the card boom are not played (still planned, so
  timing.json is unchanged in shape).
* **Beat `"music_hit"`**: `drop` = the music is cut (40 ms fade) from the beat's start to its end and comes back over 0.35 s; `slam` = an
  odaiko hit on the beat's start.  **Cards**: a whoosh peaking on the card + a soft odaiko.
* **Speech**: risers and hit tails duck 9 dB under dialogue; music ducks a further 9 dB under whisper and 5 dB under low lines (registers.py:
  6 / 3), and under every line the music's sub (< 120 Hz) and presence band (1.5-4.5 kHz) step down 4 dB (whisper 6 / 7, low 5 / 5.5;
  zero-phase band split, untouched outside speech).  Masters unchanged: -14 LUFS, TP < -1.5 dBTP.  Demo measurements: -13.9 LUFS,
  TP -1.8 dBTP, LRA 3.9, music -19.4 dB under speech (old chain on the same beats: -17.6), every band of the music >= 19 dB under the
  speech while it plays.


## 31. Kinetic captions (opt-in: `_config.captions: "kinetic"`; `copycat/words.py`, `copycat/captions_kinetic.py`)
Phone-first captions: the line being spoken in short pages, the spoken word lit.  **Opt-in**: the mapper copies `_config.captions == "kinetic"`
into `edit.json` as `"caption_style": "kinetic"`; without that key the compositor draws the classic `CaptionPainter` blocks exactly as
before (same caps, same pixels, same segment hashes; tested).  Re-run the mapper (or add the key) to switch a project over.

* **Word timing** `python -m copycat.words <project> [--estimate] [--force]` -> `build/copycat/<id>/audio/words.json`
  `{project, version, aligner, duration, methods{align, estimate}, beats:[{id, speaker, start, end, method, key, conf?, words:[{w, start, end}]}]}`
  (caption words = the beat's `text` split on spaces, punctuation kept; times on the master timeline).  Per beat, the clip the audio engine
  placed (the `*_48k_*.npz` beside the Fish MP3 of `episode1_beats.json`, matched by its `dry` length = end - start) is force-aligned to the
  caption text: NeMo Conformer-CTC medium (int8 ONNX, 40 ms frames, onnxruntime, Kaldi fbank), Viterbi over the text's BPE pieces (numbers
  spelled out); starts moved 110 ms earlier (CTC fires late); after a punctuation pause a start snaps to the level rise out of the gap; a word
  spelled with a fricative (f, s, sh, th, z, v, soft c) walks back over its noise.  No clip / no aligner / audio that does not fit the text
  (forced score < -1.2 nats per frame under free decoding): syllable-weighted estimate inside the beat (pauses after punctuation).
  Deterministic; cached per beat (key = version, text, start, end: an aligned beat stays aligned after the Fish cache is cleaned).  About
  75 s per segment on 4 cores, then about 1 s.  The aligner lives outside git in `build/asr/` (`sherpa-onnx-nemo-ctc-en-conformer-medium/`
  model.int8.onnx + tokens.txt from the GitHub release k2-fsa/sherpa-onnx `asr-models`, 68 MB; `pylib/` = `pip install --target
  build/asr/pylib kaldi-native-fbank`); `COPYCAT_ASR_DIR` overrides.  **Run it before the Fish cache is cleaned** (clips are its input).
  Measured on `naruto-1000y-p2-s1` against hand-labelled acoustic onsets (spectrogram): 9 held-out words in connected speech, mean
  absolute error 33 ms, max 85 ms, bias -33 ms (early); 14 tuning words 19 ms.  Raw CTC was 115 ms late; Parakeet-TDT token times 56 ms
  MAE with 270 ms misses (both rejected).
* **Pages** (`kinetic_caps(edit)`): words.json of the edit's project when its beats span the captions, else each caption estimated.  Pages
  never cross a beat; a sentence end always closes a page, a comma closes one of 2+ words, a pause > 0.45 s closes one; longer clauses
  are cut into near-equal pages of <= 4 (max 6) words; a lone word joins its neighbour.  A page opens 0.12 s before its first word and
  holds 0.35 s after its last, or until the next page when that comes within 0.6 s (hand-over, never a blank frame or an overlap); a page
  start within 0.2 s before a picture cut moves onto the cut.  Each page is a caption dict `{start, end, text, speaker, kin:{words:[{w, t, e,
  pop}], hl, col, cont, prev_sp, v, code}}` (`code` = this module's hash, so kinetic segments re-render when the painter changes).
* **Look** (1080p px, scaled): Anton caps 96 px (cap height 84 px = 16 px on a 360 px-wide phone), 9 px dark outline, offset drop shadow +
  soft dark halo, white text; the lit word (from 60 ms before its onset, 2-frame cross-fade, so it never flickers) in the speaker's colour
  lifted to a readable lightness, warm yellow (255, 212, 58) for the narrator and pale speaker colours.  CAPS words (2+ letters) pop to 1.30x
  and the first word of a sentence ending in "!" to 1.20x (75 ms rise, settle 1.08x, back to 1.0 when the next word lights); the line
  re-centres so a popping word pushes its neighbours.  One line up to 74 % of the width (almost every page); longer pages two balanced lines
  at 0.80x (smaller if needed to stay in the band).  Speaker label (Bebas 54 px, speaker colour) above the line for non-narrator pages,
  steady across consecutive pages of one speaker.  Pages enter with a 4-frame scale-in (fade only after a silence), fade out over 5 frames
  only before a silence.  No plate on paper inserts (the outline carries it).
* **Safe zones** (tested on every page, pops at their peak): the words stay in the band y >= 780 px, everything above 94 % of the height
  (progress bar), clear of the scoreboard badge and of both end-scene layouts' rectangles (`vfx.END_RECTS`, the label included).
* **Compositor hook** (8 lines): `build_jobs` swaps the caption list when `edit["caption_style"] == "kinetic"`; `CaptionPainter.draw` hands a
  page with `kin` to `captions_kinetic.painter(W, H)`; `draw_plate` skips it.
* **Review**: `python -m copycat.captions_kinetic review <project> START END [--stills t1,t2] [--out DIR]` renders that window of the edit
  with kinetic captions (sound: master.wav, else the joined release containing the project, else the dialogue clips) ->
  `DIR/review.mp4` + full-size and 640x360 stills (default DIR `build/copycat/part3/captions_test/`).
