# PROJECT COPYCAT — pipeline contract

Anime "What If" productions (16:9, stills-driven, full-cast audio drama). Python 3 package `copycat/`
at repo root, sibling of the existing `pipeline/` (which must keep working untouched except for the
domain gate hook). Everything runs as `python -m copycat.<module> <project_id>`.

## Paths
| What | Path | Git |
|---|---|---|
| Project source (script, edit plan, curation) | `copycat/projects/<id>/` | tracked |
| Asset vault (downloaded images + index) | `assets/cache/<franchise>/` (`images/`, `raw/`, `vault.json`, `pinned_ids.json`); franchise from `script.json["franchise"]` via `copycat.franchise` (default `black-clover`) | `images/` + `raw/` ignored, `vault.json` + `pinned_ids.json` tracked |
| Intermediate build files | `build/copycat/<id>/` | ignored |
| Final deliverables | `releases/copycat/<id>/` | tracked |
| Downloaded fonts | `assets/fonts/copycat/` | tracked |

Project id for this run: `bc-whatif-ep01`. Domain: `anime_black_clover`.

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

## 2. `assets/cache/black-clover/vault.json`
```
{ "domain":"anime_black_clover", "assets":[ {
   "id":"bc_0001", "path":"assets/cache/black-clover/images/bc_0001.jpg", "domain":"anime_black_clover",
   "kind":"anime_still"|"manga_panel"|"key_art"|"portrait", "source":"fandom"|"jikan"|"local"|"generated",
   "source_url": str, "page": str, "file_title": str, "caption": str,
   "width": int, "height": int, "dhash": hex,
   "tags": {"subjects":[..], "location": str|null, "mood":[..], "shotType": str, "aspectRatio": "16:9"|"4:3"|"portrait"|..., "dominantPalette":["#rrggbb",..]},
   "focus": [x,y] 0-1 (point of interest for cropping, default [0.5,0.4]),
   "quality": 0-1 } ] }
```

## 3. `build/copycat/<id>/audio/timing.json` (written by the audio engine, which OWNS the timeline)
```
{ "duration": float, "sample_rate": 48000,
  "beats":[{"id","speaker","chapter","start","end","text"}],
  "cards":[{"chapter","numeral","title","start","end"}] }
```
Audio master: `build/copycat/<id>/audio/master.wav` (48 kHz stereo, -14 LUFS, TP < -1 dBTP).

## 4. `copycat/projects/<id>/edit.json` (written by the mapper, consumed by the compositor)
```
{ "id","width":1920,"height":1080,"fps":30,"duration": float,
  "shots":[ { "id":"s001","start": float,"end": float,       # contiguous, no gaps, cover [0,duration]
     "type":"still"|"card", "asset_id": str|null, "asset_path": str|null,
     "layout":"fill"|"depth_frame",                          # depth_frame = blurred 16:9 bg + sharp framed fg
     "focus":[x,y], "camera": str, "vfx":[..], "transition_in":"cut"|"flash"|"dissolve"|"whip",
     "treatment":"anime"|"manga_motion", "accent":"crimson"|"emerald"|"gold"|null,
     "beat_id": str|null, "speaker": str|null, "chapter": str,
     "card": {"numeral","title"}|null } ],
  "captions":[ {"start","end","text","speaker"} ] }
```
Silent picture: `build/copycat/<id>/video/picture.mp4`; final mux: `releases/copycat/<id>/master.mp4`
(H.264 yuv420p 1920x1080 30fps, AAC 192k).

## Rules
- Domain gate: an anime project may only ever receive assets whose `domain` is `anime_black_clover`
  (or `anime_fantasy`). No procedural cartoon / SVG / stickman / stock fallback — a missing match is an error.
- An asset may not repeat within 8 consecutive shots or 45 s.
- No frame may be static: every shot has camera motion.
- Do not commit; do not touch files outside your assignment; pipe noisy output through `tail -n 30`.

## Run order (project `bc-whatif-ep01`)
```
python -m copycat.visuals.harvester            # fetch + cache real Black Clover stills -> assets/cache/black-clover/
python -m copycat.script_tools  bc-whatif-ep01 # validate script.json
python -m copycat.audio_drama   bc-whatif-ep01 # full-cast mix -> build/.../audio/master.wav + timing.json
python -m copycat.mapper        bc-whatif-ep01 # beats -> edit.json (applies shot_overrides.json, domain gate)
python -m copycat.storyboard    bc-whatif-ep01 # review sheets -> build/.../storyboard/
python -m copycat.compositor    bc-whatif-ep01 --mux   # 1080p render -> releases/.../master.mp4
python -m copycat.qa_verify     bc-whatif-ep01 # gates on the real MP4 + qa_contact_sheet.png
python -m copycat.packaging     bc-whatif-ep01 && python -m copycat.thumbnail bc-whatif-ep01 && python -m copycat.shorts bc-whatif-ep01
```
`master.mp4` exceeds GitHub's 100 MB limit and is git-ignored; `master_web_1080p.mp4` is the committed copy.


## 5. Franchises (added with the Naruto series)
`copycat.franchise.for_project(pid)` / `.load(id)` resolve the vault dir, wiki API, subject vocabulary and
`speaker_colours` (caption speaker tags) from `config/franchises/<id>.json`. `subjects: null` = the legacy built-in
Black Clover vocabulary. Black Clover stays the default and behaves exactly as before.
* Vault assets carry `"franchise": "<id>"` (absent = `black-clover`); `AssetDomainGate(domain, franchise)` and the mapper refuse
  an asset of another franchise (a Black Clover frame never appears in a Naruto episode and vice versa). Naruto assets use
  domain `anime_naruto` (`anime_fantasy` also admits it); kinds stay `anime_still` / `manga_panel`.
* Harvest: `python -m copycat.visuals.harvester --franchise naruto [--lang-wikis es,pt-br,pl,fr] [--search-places] [--max N] [--rebuild]`
  (Narutopedia screenshot categories + file-page metadata; Part I sections of es/pt-br/pl/fr character pages; keyword search for character-free place/object frames, tagged `conf: low`)
  (ids `nr_0001...`). Contact sheets: `python -m copycat.visuals.sheets --franchise naruto [--era part1] <subject>`.
* Naruto asset tags add: `era` = `part1|kid|none|unknown` (`shippuden`/`boruto` are never kept in the vault; `none` = place/object
  frames with no character), `time` = `night|day|dusk|null`, `text_free` (bool), `series`, `src_episode`; shot scale in `shotType`
  (`closeup|medium|wide|action`); moods use both the franchise words (`comedy`, `action`) and the legacy ones (`comedic`, `combat`).
  Manual corrections: `copycat/projects/<id>/curation.json` (`reject`, `subjects`, `add_subjects`, `remove_subjects`, `era`, `time`,
  `text_free`, `shotType`, `mood`, `location`, `focus`, `keep`); `"_config"` there (or in `shot_overrides.json`, or `mapper_config.json`)
  holds mapper knobs: `avg_shot_s` (target average shot length, 0.6x in action/comedy beats), `lock_seconds` (default 90 for Naruto),
  `era` (default `part1`), `avoid_assets_from: [project ids]` (+ `avoid_penalty`, default 3.0: soft penalty for hero frames those
  projects' edit.json already used).
* Repetition (Naruto): no asset more than twice, never within 8 shots or 90 s. Character frames whose era differs from the project era
  (script `era`, default `part1`) are penalised (shippuden/boruto -12/-14, kid -6, unknown -1); visuals may set `"era"` / `"time"`.

## 6. CANON stamp (retired for the 1,000 Years projects; the code path stays for the old ones)
A beat may carry `"stamp": {"label": "CANON", "note": "<= 60 chars"}`. The mapper copies it to the shot that starts the beat
(`edit.json` `shots[].stamp`, same shape); `copycat/stamp.py` renders it in the compositor: upper-right safe area, rubber-stamp
(Anton, double-ruled box rotated -7 degrees, distressed ink), note on a clean strip beneath. Slam 1.6 -> 1.0 over 5 frames with a small
overshoot and a 2-frame white border flash, hold, fade over 8 frames; on screen min(2.6 s, shot length). It never reaches the caption zone.


---------------------------------------------------------------------------------------------------------------------
# Season 1 engine (Naruto "What If", Episodes 1-4): shared by every episode project

Episode 1 (`naruto-whatif-ep01`) is the reference: its `edit.json` must stay byte-identical when the engine changes
(`python -m copycat.mapper naruto-whatif-ep01 --dry-run` vs the committed file; same for `bc-whatif-ep01`).
**Episode editors never touch shared code** (`copycat/*.py`): everything below is per-project data in
`copycat/projects/<id>/` (`script.json`, `whitelist.json`, `shot_overrides.json`, optional `thumbnails.json`, `shorts.json`,
`packaging_copy.json`).

## 7. Episode run order
```
1  audio       python -m copycat.audio_drama <id>                 # -> build/copycat/<id>/audio/master.wav + timing.json (owns the timeline)
2  whitelist   hand-verify frames -> copycat/projects/<id>/whitelist.json  (labels below)
3  inserts     put "insert": {...} on beats in script.json (or "extra_inserts" in _config) -> stills:  python -m copycat.inserts stills-s1
4  mapper      python -m copycat.mapper <id> --dry-run            # stats only; fix _config (windows, grid_plan, chapter ctx) until unmatched = 0
               python -m copycat.mapper <id>                      # writes edit.json + build/.../mapper_report.json
5  storyboard  python -m copycat.storyboard <id>                  # build/copycat/<id>/storyboard/sheet_*.jpg (weak / unmatched boxed red)
6  render      python -m copycat.compositor <id> --plan           # validates files + estimate, writes nothing
               python -m copycat.compositor <id> --mux --crf 20   # -> releases/copycat/<id>/master.mp4 (+ captions.srt)
7  qa          python -m copycat.qa_verify <id>                   # gates on the real MP4;  --plan = picture-plan gates only (no video)
8  extras      python -m copycat.shorts <id> [--plan]  ·  python -m copycat.thumbnail <id> [--plan|--out DIR]  ·  python -m copycat.packaging <id> [--dry-run|--out DIR]
```
`--plan` / `--dry-run` / `--out` never write under `releases/`.  Before the first real mapper run there is no `edit.json`: storyboard,
compositor `--plan`, qa_verify `--plan` and thumbnail props then use an in-memory mapper dry run.
`thumbnail` writes starter variants from the whitelist when `thumbnails.json` is missing; `shorts` picks three starter windows from the
timing when `shorts.json` is missing; `packaging` derives titles / chapters / tags from `script.json` + `timing.json` when
`packaging_copy.json` is missing - replace all three with hand-made files before upload (same shapes as Episode 1's).

## 8. Whitelist mode
A project with `whitelist.json` and `_config.wl` (in `shot_overrides.json`) may only use frames a person looked at and approved,
plus designed inserts and clone grids made from the same frames.  Every cut is scored from the labels, never from wiki tags.
Labels per frame id: `scene time who expression scale ok_as_night note w h` and optional `focus [x,y]`, `faces {who:[x,y]}`,
`clone_points [[x,y]..]`, `crops [{x,y,zoom}]`, `crop_only {x,y,zoom}` (forced framing), `maxz`, `only ["b012..b020"]` (beat ranges the frame
may serve), `flashback true` (never night-graded), `fight`.
* `scene` is free text: `_config.wl.chapters[ch].scenes` lists the scenes a chapter may use, best first.  Seen so far: forest_night_ep1,
  village_day / village_night, hokage_office, archive_library, classroom_academy, training_ground, ichiraku, mission_desk, mail_desk,
  parents_flashback, uchiha_flashback, seal_mindscape, neutral_portrait, object, establishing, road_day, woods_morning, shore_fight, ice_mirrors,
  boat_mist, bridge_battle_mist, tazuna_house, gato_office, aftermath, exam_hall, forest_of_death, arena, stands_asleep, barrier_roof,
  village_under_attack, rooftop_night, hospital.
* `time`: `day | night | dusk | interior`.  `who`: any key of `whitelist.CHAR_KEYS` / `EXTRA_CHAR_KEYS` (Episode 1 cast + obito, rin, danzo, root,
  anbu, tazuna, inari, zabuza, haku, gato, ibiki, anko, orochimaru, kabuto, gaara, jiraiya, rock_lee ...) or any key named in `wl.extra_who`.
  `team7` expands to naruto + sasuke + sakura + kakashi.
* **Speaker -> who**: `whitelist.SPEAKER_WHO` (NARUTO, CLONE, IRUKA ... DANZO, TAZUNA, ZABUZA, HAKU, INARI, GATO, KABUTO, IBIKI, ANKO,
  OROCHIMARU, GAARA, JIRAIYA, KURAMA ...); override / extend with `wl.speaker_who {"SPEAKER": ["key", ..]}`.  Dialogue always shows its speaker.
  Narration shows the characters the beat's visuals / text mention (`wl.mention {key: regex}` adds patterns).
* **Speaker fallback** (`wl.speaker_fallback`): a speaker with fewer than `min_frames` (default 3) own approved frames may be shown by a
  stand-in set instead of leaving the cut unmatched, e.g.
  `{"DANZO": {"who": ["anbu","root"], "scenes": ["hokage_office","object"], "min_frames": 3, "allow_empty": true}}` - frames with those `who`
  (and, with `allow_empty`, character-free frames of those scenes) count as the speaker; combine with an insert on the beat.
* **Introduction windows** (`wl.windows {who: ["b159..b167", ..]}`): nobody is on screen outside the beats where the story has met them.
* **Chapter / beat context** (`wl.chapters {ch: ctx}`, `wl.beats {"b006": ctx | "b215..b225": ctx}`; beat ctx merges over chapter ctx):
  `scenes`, `time` (`day | night | dusk | interior | lamp | mist`), `who` (allowed cast; others are rejected), `graded_scenes` (frames of these scenes
  may be graded to fit the time), `shot`.
* **Grades** (`vfx.GRADES`, applied by the compositor, picked by the mapper per shot -> `shots[].grade`): `night` (cool teal, moon rim) for a day
  frame in a `night` scene; `interior_lamp` (warm tungsten) in `lamp` scenes; **`mist`** (desaturated cool grey-green haze, lifted blacks, soft
  bloom) for `time: "mist"` scenes (Episode 3 boat / bridge) - frames of `wl.mist_native_scenes` (default boat_mist, bridge_battle_mist) are not graded.
  `seal_mindscape`, `parents_flashback`, `uchiha_flashback` (`wl.no_grade_scenes`) and `flashback` frames keep their own light.
* **Re-crops**: one asset may serve several cuts (`reuse_cap`, default 4) but never twice with the same crop; crops come from `crops`,
  `faces`, `clone_points`, `focus` (natural / tight / left / right ...).  `repeated_asset_crop` must be 0.
* **Relaxation** (when a cut finds nothing): `wl.relax_scenes`, `relax_night_scenes`, `no_relax_scenes`, `relax_who`; the report counts WEAK frames.
* **Insert backdrops** come from the project's own whitelist: `whitelist.BG_SCENES[type]`, overridden by `wl.insert_bg {type: [scenes]}`,
  `wl.insert_tone {type: "day"|"night"}` or per insert `"bg_scenes": [...]`, `"bg_tone"`; pin one with `shot_overrides["b012#0"] = {"bg": "nr_0123"}`.

## 9. `_config` keys (`shot_overrides.json`, also read from `curation.json` / `mapper_config.json`)
`avg_shot_s`, `avg_by_chapter {ch: s}`, `cold_avg`, `split_bias`, `max_shot`, `cold_max_shot`, `merge_short_s`, `merge_cross_s`, `merge_max_s`,
`lock_seconds` (min seconds between uses of one asset), `lock_shots`, `strict_reuse`, `era`, `crowd_penalty`, `avoid_assets_from [project ids]`,
`avoid_penalty`, `extra_inserts {beat_id: insert}` (inserts without touching script.json), `grid_plan [...]`, `gap_exempt ["b035..b038"]`,
`time_by_chapter / time_by_beat`, and the `wl` block of section 8: `reuse_cap`, `min_gap_s`, `chapters`, `beats`, `windows`, `speaker_who`,
`speaker_fallback`, `extra_who`, `mention`, `relax_*`, `no_relax_scenes`, `no_grade_scenes`, `lamp_scenes`, `mist_native_scenes`, `insert_bg`,
`insert_tone`, `avoid [asset ids]`, **`grid_faces`**.  Starter configs for Episodes 2-4 set whitelist mode on, chapter contexts guessed from the
script (`lamp` for archive / office, `day` for the village / exam, `mist` for Episode 3's boat and bridge, `night` for the rooftop), Episode 1's reuse
rules, and empty `windows` / `grid_plan` / `extra_inserts` for the editor to fill.

## 10. Clone grid (`type: "clone_grid"`, see `clone_grid.py`)
Comic-page grids of Naruto / clone face crops (2, 3, 4, 6, 9 panels, `split`, 16-tile `mosaic`) that pop in one by one; the speaker's panel gets a
border in the speaker colour.  `grid_plan` in `_config` lists runs of beats: `{"cuts": [{"k": "g6"|"g2"|"g9z"|"g16z"|"real", "b": "b049..b050", "f": [0, 0.5]}]}`
(`f` = fraction of the beat).  Panels come only from whitelisted frames whose `who` is naruto / naruto_clones.  `wl.grid_faces`:
`"library"` (default = Episode 1's hand-made crop table, which names Episode 1 frame ids), `"auto"` (library crops that exist in this whitelist +
crops derived from the labels: `faces.naruto` / `focus` for close-ups, `clone_points` for crowds), `"derived"` (labels only).  Episodes 2-4 use `"auto"`.
Time of day follows the chapter ctx (`night` / `lamp` / `mist` grades per panel).

## 11. Designed inserts (`copycat/inserts.py` engine + `copycat/inserts_s1.py` season-1 prop pack)
A beat opts in with `"insert": {"type": ..., params}` (script.json or `_config.extra_inserts[beat_id]`).  Each shot shows a paper prop over a blurred,
darkened real frame; ink is revealed from *phrases of the beat text* (`say`), so it follows the real voices.  Common keys: `variant`, `views`
(`[{frm, to, z:[z0,z1], ty}]`, one shot per view; `frm`/`to` = an anchor name or paper coordinates `[x, y]`), `at` (fraction of the beat after which the
insert starts), `present` (groups already on the page), `animate` (groups written during the beat), `say {group|name: phrase}`,
`bg_scenes`, `bg_tone`, `hold` + `reveal`.  Groups not in `present` / `animate` use the type's default (written in sequence over the beat; in a held
document: not yet drawn).  `python -m copycat.inserts stills-s1 [type...]` renders review stills to `build/copycat/inserts_s1/` (+ `_overview/`);
the printed `lint` lists legibility-critical ink that enters the caption zone for the default view - choose `views` so it does not.

**Held documents** (`hold`): beats whose inserts share `"hold": "<id>"` show the same document, with the same backdrop; `"reveal": ["g1","g2"]` names the
groups that write in on *this* beat, earlier reveals stay (`present`), `"reveal": "rest"` writes everything left.  Explicit `present` / `animate` win.
Example: `b061 {type: incident_file, hold: inc, reveal: [r1,r2]}`, `b062 {..., reveal: [r3]}`, `b063 {..., reveal: rest}`.

| type (variant) | params (defaults reproduce the Episode 2-4 script lines) | groups |
|---|---|---|
| `scroll_note`, `notebook_rules`, `maths_card`, `staff_form`, `kazekage_letter`, `mission_report` (`ambush`, `formation`, `cat`, `puddle`, `names`, `tabs`), `evaluation_folder`, `roster` | Episode 1 props, unchanged (see `inserts.py`) | per type |
| `mission_report` `signed_doodle` | `lines [str]`, `rank`, `team`, `date`, `client`, `signature` | l1.., doodle, sig |
| `patrol_report` | `lines [{text, say, ul}]`, `signature`, `week`, `title`, `doodle` (ramen) | l1.., ul, doodle, sig |
| `incident_file` | `rows [{item, cause, cost, say}]`, `final`, `stamps [{text,x,y,rot,color,size}]` | r1.., final, st_invoice, st_paid |
| `team_report` | `entries [{name, text | weeks [..], say}]` | e1.. |
| `notebook_dates` | `dates [11]`, `circled [idx,idx]`, `file_dates`, `title`, `note` | dates, c1, c2, file, a1, a2, note |
| `regulation` (`overlay: "requisition"`) | `sections [str]`, `highlight` (1-based), `requester`, `item` | s1.., hl, ul, slip, denied |
| `bingo_appendix` | `steps [str]`, `village`, `rule`, `margin` | st1.., diagram, rule, ul, margin |
| `mission_board` (`empty`) | `ticked`, `prev_ticked`, `total`, `tora` (tally), `missions [str]` | tick, tora, sign |
| `box_label` | `names [str]`, `sub [str]` | l1.. |
| `price_sheet` | `rows [{rank,text,fee,say}]`, `circle` (row idx), `note` | r1.., circ, note |
| `work_schedule` | `equation [[text, phrase]]`, `batches`, `title` | e1.., total, gantt, pop |
| `ledger` | `rows [{date,item,amount,paid,say}]`, `highlight` (idx or name) | r1.., hl, circ |
| `registration_form` | `fields [[LABEL,value,phrase]]`, `circle ["ATTEMPTS"]`, `signature` | f1.., circ, stamp |
| `info_card` (`naruto`, `sasuke`) | `name`, `rank`, `stats [[label,0-5]]`, `notes [str]`, `underline` | portrait, stats, n1.. |
| `cheater_report` | `rows [[row,seat,name,method]]`, `circle` (name), `note` | r1.., c1-c3, note |
| `scout_map` | `sectors`, `sector` (circled), `note_lines [str]`, `seed` | ring, note |
| `hospital_report` | `fields [[LABEL,value,phrase]]`, `circle [LABELS]`, `note` | f1.., circ, chart, note |
| `signature_compare` | `ref_new` (the old letter is Episode 1's `kazekage_letter` signature, stroke for stroke) | circ, old, new |
| `postponement_form` | `fields`, `applicant`, `reason`, `filed`, `by` | f1.., signature, stamp |
| `leave_slip` | `date`, `rank`, `destination`, `countersigned`; the name line is always inked out | date, counter, seal, name |

**Stamps.**  (1) The series CANON stamp: a beat's `"stamp": {"label": "CANON", "note": "<= 60 chars"}` (section 6) - upper-right safe area, never
on a stamped shot's caption zone; inserts keep clear of `STAMP_RECT` when the shot carries one.  (2) In-world rubber stamps inside props
(`rubber()` in `inserts_s1.py`: PAID IN FULL, INVOICE, DENIED, RECEIVED, ACCEPTED, RESTRICTED): Anton text in a double-ruled box, slam-in, own
group name (`st_paid`, `denied`, `stamp`).


---------------------------------------------------------------------------------------------------------------------
# Long-form series ("What If Naruto Trained For 1,000 YEARS", projects `naruto-1000y-s1` .. `s4`)

Four ~17-minute segments, rendered separately and joined into one ~70-minute film.  No CANON stamps (scripts carry no `stamp`); the show's
on-screen device is the SCOREBOARD.

## 12. Scoreboard (`copycat/scoreboard.py`)
* **Beat field** `"counter": {"years": N}` in `script.json` (values: 0, 0.5, 1, 13 | 51, 68, 100, 178 | 216, 402, 660, 690, 770, 835 | 900, 999, 1000).
  The narrator never mentions it; the picture draws it.
* **Event time**: `timing.json` `"counters": [{"beat": id, "time": s, "years": N}]` (exported by the audio build, the instant of the tick sound).
  Missing list or entry -> the start time of the beat that carries the `counter`.  The mapper writes `edit.json`
  `"scoreboard": {"start_years", "events": [{"t","years","beat"}], optional "label", "moment_text", "moment_years"}` (absent for old projects, whose
  `edit.json` stay byte-identical) and the compositor draws the badge on EVERY frame (cards included) after the transition, above the captions' layer.
* **`_config` keys** (`shot_overrides.json`): `scoreboard: {"start_years": null | N, "label": "YEARS TRAINED", "moment_text": "1,000 YEARS"}`
  (s1 `null` = the badge first appears on the counter-0 beat; s2 = 13, s3 = 178, s4 = 835 = the previous segment's last value, showing from frame 0),
  `fade_in_s` / `fade_out_s` (edit.json `fade`; default for old projects = 12 / 30 frames; 1,000 Years: s1 0.4 / 0, s2-s4 0 / 0 -> no fade-from-black
  on the bridge, no fade-to-black at the end: the join is one continuous film), `whitelist_file` (path override; env `COPYCAT_WHITELIST` does the
  same for dry runs against a borrowed whitelist).
* **Look**: top-left safe area, 10 % of the frame height, dark rounded plate + orange keyline, caps label "YEARS TRAINED" (Bebas Neue) over odometer drums
  (Anton, one tile per digit, drum shading, motion blur).  Calm between ticks (breathing glow only).  0.5 shows as a single "1/2" glyph.  Thousands
  separator from 1,000.  A value repeated by a later `counter` beat (b164 = 1000 again) is not a tick.
* **Events**: `first` = slide-in (0.6 s, small overshoot); `tick` = drums roll 0.9 s (units first, higher digits land later, ease-out, small settle),
  plate pop 1.0 -> 1.18 -> 1.0, warm glow pulse, sparks, badge stays 6 % larger for 1.6 s; `moment` (first event reaching 1,000) = 1.5 s roll while the
  badge swings to top-centre at 1.6x, landing: gold plate flash, two ring shockwaves, a 6-frame full-frame white flash (30 % peak), gold spark burst,
  "1,000 YEARS" tag, 2 s hold, 0.85 s return to the corner; gold for the rest of the video (including segment 4's end).
* **Corner rule** (`badge_mode`): `insert` (paper prop) and `clone_grid` shots with a panel reaching the badge (and every mosaic) -> COMPACT badge
  (0.70x, docked at (30, 20)); stills / cards -> full size.  Eased over 9 frames at the cut; overridden during the moment.  With a scoreboard the mapper
  sets `clone_grid.TOP_INSET = 73` so grid panels start below the compact badge (the page margin shrinks, old projects keep 0).
* Review: `python -m copycat.scoreboard test [--out DIR]` -> stills + a 12 s clip in `build/copycat/scoreboard_test/`.  The storyboard draws the badge
  on every cell (ticks tagged); `qa_verify` blanks the badge zone for the sharpness check, reports `scoreboard: ticks found / expected` (a gate),
  puts every tick (and the 1,000 landing) in the 32-frame contact sheet, and, for projects with `fade`, checks the first / last frame are not black.

## 13. Join (`python -m copycat.join <out_dir> <project> <project> ...`)
Stream-copies `releases/copycat/<project>/master.mp4` of each project, in the order given, into `<out_dir>/master.mp4`; writes the merged `captions.srt`
(offset by the cumulative durations), `chapters.txt` (YouTube `0:00 ...`, one line per chapter card of every segment, first line the cold open
`0:00 The Promise`; `--intro-title`) and `join_report.json`.  Verification (exit code 1 on a failure): duration = sum, video / audio durations agree,
audio continuous and A/V starting together at every join, no black frames within 0.6 s of a join.  (Masters rendered with the old 12/30-frame fades will
fail the black-frame check, as intended.)

## 14. Run order for the 4-segment video
```
for s in 1 2 3 4:                                          # segments are independent until the join
  python -m copycat.audio_drama naruto-1000y-s$s           # -> timing.json (+ "counters")
  (whitelist.json  ->  shot_overrides.json windows / grid_plan  ->  python -m copycat.inserts stills-s1)
  python -m copycat.mapper naruto-1000y-s$s --dry-run      # unmatched = 0, then without --dry-run
  python -m copycat.storyboard naruto-1000y-s$s            # badge + ticks visible on the sheets
  python -m copycat.compositor naruto-1000y-s$s --plan  ->  --mux --crf 20
  python -m copycat.qa_verify naruto-1000y-s$s             # incl. scoreboard ticks found == expected
python -m copycat.join releases/copycat/naruto-1000y-full naruto-1000y-s1 naruto-1000y-s2 naruto-1000y-s3 naruto-1000y-s4
```
Segment 1 and its scoreboard start (`start_years` null) are independent of the others; s2-s4 start values must equal the previous segment's last
counter (13, 178, 835).  s4's `fade_out_s` stays 0 (the end card / final frame is the editors' choice, not an automatic fade).

---------------------------------------------------------------------------------------------------------------------
# Picture-editing tools added with segment 1 (used unchanged by segments 2-4)

## 15. Duo / reaction layout (`copycat/duo.py`, shot `type: "duo"`)
A comic-style split of two (or three) REAL whitelisted frames; the mapper builds it from a shot override (the cut it replaces keeps its beat / time slot;
beats after the first that the duo should also cover are absorbed with `_config.cut_n {beat: 0}`):
```
"b086#0": {"duo": {"variant": "side" | "diag" | "inset" | "trio", "big": 0, "react": 0.4, "tilt": -3.0,
                   "a": {"asset_id": "nr_1042", "crop": {"x": .5, "y": .45, "zoom": 1.3}, "speaker": "IRUKA", "grade": "night"|null},
                   "b": {...}, "c": {...}   # c only for "trio"
                   "power": {...}}}          # optional vfx.Power spec over the whole page
```
`a` is the left panel (the big one when `big` = 0; in `inset` it is the full-frame one); the big panel owns the frame until `react` (fraction of the
shot, or seconds when > 1), then the other panel(s) pop over it (scale overshoot, white edge flash, dark gutter).  The panel whose `speaker` matches the
beat being spoken is edged in the speaker's caption colour (`speakers` schedule derived from the beats, override with `duo.speakers`), the others dim 14 %.
Panels drift in opposite directions.  All panel assets must be whitelisted; they count as uses of the asset (reuse cap, 45 s / `lock_shots` spacing,
never the same crop twice - the mapper and `qa_verify` both check).  Storyboard cells render the real scene; `qa_verify` contact sheet picks two duos.

## 16. Power treatments (`vfx.Power`, key `power` on a still or duo shot)
`"b167#0": {"asset_id": ..., "crop": ..., "power": {"kind": "impact", "t": 0.3}}` (one dict or a list; stacked).  Kinds and keys (all optional):
`rasengan` (`r` 0.13 of frame height, `grow` 0.45 s, `pulse` 1.9 Hz, `arms` 6, `wrap` 1.0) | `impact` (`flash` 3 frames, `punch` 0.04 zoom, `lines`, `lines_s`
0.7, `hue` blue|white) | `surge` (`count` 110 motes, `ramp` 0.35, `glow` 0.7, `tone` gold|blue) | `memory` (`times [s]`, `len` 0.55, `echoes` 4, `spread` px,
`tint`) | `seal` (`r` 0.26, `rings` 3, `glyphs` 16, `draw` 1.1 s, `color` ink|gold|blue, `spin`).  Common: `t` start (s after the shot start), `dur`, `k` strength,
`at [x, y]` centre as OUTPUT-frame fractions or `src_at [x, y]` as SOURCE-image fractions (follows the camera move; use it for hands / glows in the picture).
Everything stays out of the caption band (y > 72 %) and the scoreboard corner, is deterministic, and never leaves the frame static.
`python -m copycat.power_demo [project] [--only kind|duo] [--clips]` renders review stills to `build/copycat/<id>/fx_test/`.

## 17. Other `_config` keys added
* `cut_n {beat: n}` - exactly n equal cuts of that beat (never merged / absorbed); `0` = the beat shares the previous shot (a duo / exchange covers it).
* `scoreboard.align: "landing"` - the exported `counters[].time` is the landing click: the badge's roll / slide starts early enough that the drums land on it.
* `wl.frame_only {asset_id: ["b135..b192"]}` - beat ranges a frame may serve (continuity: flashback frames, Rasengan frames, the fox) without editing whitelist.json.
* `wl.reuse_cap` up to 5 uses of a frame is fine when every use is a different crop (`qa_verify` reads the cap from here).
* Shot override `cam_amp` (camera travel multiplier) and `power`; `"layout": "fill_force"` with a `crop` is the usual way to pin a re-crop.


---------------------------------------------------------------------------------------------------------------------
# "What If Naruto Had 1,000 SHARINGAN?" (projects `naruto-sharingan-s1` .. `s4`)

The film reuses the whole engine.  Three additions: edited frames (18), a power treatment (19), scoreboard + scaffolding (20).

## 18. Sharingan eye edit (`copycat/sharingan_edit.py`)
Naruto has ONE Sharingan in his LEFT eye (the eye on the viewer's right when he faces us).  No real frame shows it, so the picture is a REAL frame with
the eye repainted.  Spec: `copycat/projects/naruto-sharingan-s1/sharingan_frames.json` (committed) = `{"frames": [{"src": "nr_0402", "id": "ns_0002",
"eye": {"cx", "cy" (fractions of the source), "r" (iris radius, source px), "ry" (default 1.15 r), "rot" deg, "tomoe" 3, "glow" 0..1, "spin", "mask": "ellipse"|"blue",
"hue": [lo, hi], "pattern": "tomoe"|"mangekyo_shisui"}, "note"}]}`.
* **`pattern`** (default `"tomoe"`; an entry without the key is tomoe and rebuilds byte-identically): `"mangekyo_shisui"` = Shisui's Mangekyo (Part 2
  from the end of s3): black four-bladed pinwheel - pupil (0.10 r), red ring to 0.22 r, small black hub to 0.36 r, four blades that sweep clockwise
  (+66 deg from hub to rim) and widen to the rim with thin red gaps (0.10 r at the hub to 0.74 r at the rim), dark rim (reaches 1.24 r so iris pixels
  a slightly small ellipse leaves outside go dark, not bright red). Inside the rim the red ramp starts higher (`MK_FLOOR` 0.3; shading kept) and the inner
  ring is lifted where the source pupil was dark, so the blades read at full frame. Size levels: r >= 20 px full design; 9-20 px one dark centre + four
  blades with wider gaps; 4.5-9 px dark centre + four stubby blades; < 4.5 px plain red iris (as tomoe). `spin` turns it like the tomoe.
  Same mask, eyelid clipping, softness / grain and highlights as tomoe. Vault entry: caption `[edit: Mangekyo Sharingan (Shisui's four-bladed pinwheel) ...]`
  and `eye_pattern: "mangekyo_shisui"` (absent = tomoe). An entry key `"unusable": "reason"` keeps the frame built but marks it never-use
  (copied to the vault entry; left out of the catalogue). A Mangekyo version of an existing frame is a second entry:
  `add nr_1187 --like ns_0004 --pattern mangekyo_shisui --new` (copies src + eye measurements). Library: `copycat/projects/naruto-sharingan-p2-s1/eye_library.md`.
* **Identity**: derived id `ns_NNNN` (never an `nr_` number, so harvests cannot collide); image `assets/cache/naruto/images/ns_NNNN.jpg` (git-ignored like all
  vault images: rebuild with `python -m copycat.sharingan_edit build`); vault entry = copy of the source's entry + `derived_from`, `edit: "sharingan_left"`,
  `edit_note`, new `dhash`, subjects `+ naruto, naruto_sharingan` (the key is in `config/franchises/naruto.json`).  `build` re-reads `vault.json` right before an
  atomic write and only touches `ns_*` entries (the harvester `--rebuild` rewrites the vault from its registry: run `build` again afterwards).
* **Pipeline use**: they are ordinary vault frames - whitelist them (`who: [naruto]`, `scene`, `expression`, ...), duo panels, clone grids, `qa_verify` all work.
  `mapper.load_assets` ignores any asset carrying `edit` unless the project runs in whitelist mode, so other projects never pick them for ordinary beats.
* **Method**: (1) iris mask inside the dilated ellipse: pixels of the adaptive iris hue (median hue +-24 of the saturated non-skin pixels), plus darker-than-sclera
  pixels and the dark pupil, only components touching the eye centre, holes filled (pupil / highlights), soft edge; `mask: "ellipse"` = whole ellipse minus
  eye-white and anything as bright as the surroundings (grey / sepia irises); (2) recolour to a red ramp from the ORIGINAL luminance (shading and the dark outline
  survive, highlights restored); (3) pupil (0.19 r), ring at 0.55 r, `tomoe` comma shapes on the ring every 360/n degrees (clockwise tails), dark outer edge, drawn 3-10x
  supersampled and clipped by the SAME mask (eyelids / lashes cover the pattern); (4) the painted layer gets the source's measured edge softness (gradient
  amplitude / peak slope) and grain, optional red bloom (`glow`).  Deterministic (noise seeded from src + eye).  r < 9 px: no tomoe (pupil + ring); r < 4.5 px: plain red iris, dark centre.
* **CLI**: `add nr_XXXX --cx .. --cy .. --r .. [--ry --rot --tomoe --glow --spin --mask --pattern --like ns_XXXX --note --new]` (same src again = update; `--new` = second edit),
  `build [ids] [--out DIR]`, `catalogue` (-> `eye_review/catalogue.jpg`: every usable entry, full frame + eye zoom, labelled with its pattern), `sheet [ids] [--name sheet --per 6]` -> `build/copycat/naruto-sharingan/eye_review/<name>_NN.jpg` (per row: before zoom / after zoom / 100 % nearest-neighbour
  crop / full frame before / after), `detect nr_XXXX [--out png]` (blue blob candidates), `snap ids` (experimental: fit centre / radius to the detected iris), `list`.
  Measure an eye by viewing a zoomed crop with a coordinate grid, always check the sheet at 100 % and full frame; drop a frame whose result is not convincing.
* **Several specs (Part 3).** Global `--spec FILE|PROJECT` (before or after the subcommand; default the Part 1-2 spec): Part 3's is
  `copycat/projects/naruto-sharingan-p3-s1/sharingan_frames.json` (`python -m copycat.sharingan_edit --spec naruto-sharingan-p3-s1 build`). A spec key
  `id_start` sets where new ids start (Part 3: `ns_0201`); new ids skip every id of every `copycat/projects/*/sharingan_frames.json` and the vault, and
  `build` with any spec keeps the vault entries of all specs (only entries in no spec are dropped), so the Part 1-2 frames are never touched.
* **`dim`** (eye key, 0..1, default 0; Part 3's Izanagi price, one thousandth of the eye's light per use). 0 / absent = the plain edit, byte-identical
  (every existing `ns_` frame rebuilds unchanged); the seed ignores `dim`, so a series shares its base's grain. As it rises the eye loses light: the red ramp
  desaturates and darkens (through about 0.6 the eye reads darker and duller, as the narration says), the tomoe / ring / pupil are blurred, thinned (raised
  threshold) and faded, the ink greys, a milky white-grey film spreads from the iris edge inward with an irregular front (shaded by the source's broad light, so
  lids still shade it), the highlight dulls, `glow` fades; at 1.0 the iris is a blank pale white-grey disc with a faint grey outline, no pattern and no pupil
  (Danzo's spent eyes). Schedule in `dim_curves()`; steps `DIM_STEPS` 0.2 / 0.4 / 0.6 / 0.8 / 0.95 / 1.0 (editors map the count to the nearest step:
  1,000 -> 0, 760 -> 0.2, 400 -> 0.6, 100 -> 0.8, 1 -> 0.95, 0 -> 1.0). A series is one entry per step with `dim_of: <base id>` (same src + eye, `dim` set):
  `series ns_0201 [--steps ..]` creates / updates them (dim 0 is the base itself); `dimsheet [bases] [--name dim]` -> `eye_review/<name>_NN.jpg` (per base a
  row of eye zooms and a row of full frames, dim 0 -> 1; reads the built images). Vault entry: `eye_dim`, `dim_of`, caption `[edit: Sharingan in his left
  eye, dimmed 60 % (Izanagi)]` or, at 1.0, `[edit: his left eye blind, a blank white-grey iris (Izanagi spent)]`. `add ... --dim 0.6` sets it on one entry.
* **Edit kinds.** Entry key `edit` (default `sharingan_left`): `danzo_arm_sharingan` = Danzo's arm, id prefix `da_`, subjects `+ danzo` (vocabulary key), caption
  `[edit: ten open Sharingan in Danzo's right arm]`. Its `clones: [{"from": [x, y], "r": px, "to": [x, y], "scale", "rot"}]` copies whole eye patches
  (eye + skin folds) of the same frame to new places (`apply_clones`: rotated / scaled, skin tone matched, soft round edge where the darker of patch and
  target wins so the target's folds run on); `eye` / `eyes` are optional there. `da_0001` = nr_2359 with five upper-arm eyes added to its five forearm eyes.
* `catalogue --out PATH` labels each tile with its dim; Part 3: `--spec naruto-sharingan-p3-s1 catalogue --out build/copycat/naruto-sharingan/p3_eye_catalogue.jpg`
  (base frames as tiles, then one strip of eye zooms per dim series). Library: `copycat/projects/naruto-sharingan-p3-s1/eye_library.md`.

## 19. `eyes` and `eye_open` power kinds (`vfx.py`)
* `{"kind": "eyes", "src_pts": [[x, y], ..] | "at_pts" | "auto": N, "region": [x0,y0,x1,y1], "avoid": [[cx,cy,rx,ry]], "r": 5 (px at 1080p), "stagger": 2.5 s, "t", "flicker": .35,
  "glow": .8, "k"}`: every point ignites in a deterministic random order over `stagger` (accelerating wave), with a quick over-bright pop (+110 %, settles in ~0.2 s), then breathes;
  opaque red core + soft red glow (readable on day and night frames); points follow the camera (`src_at` mapping).  `auto` scatters N spread-out glints (best-candidate sampling) inside
  `region` minus the `avoid` ellipses (use it for the dark clearing so eyes sit on the crowd); it does not know where clones are - check the still.
* `{"kind": "eye_open", "src_at": [x, y], "r": 34, "t", "dur": 0.5}`: red flare + one expanding ring on the eye for 0.5 s, then nothing.
* Both multiply by `safe_mask` (caption band, scoreboard corner).  Demos: `python -m copycat.power_demo naruto-sharingan-s1 --only eyes|eye_open [--clips]` -> `build/copycat/naruto-sharingan-s1/fx_test/`.

## 20. Scoreboard label + project scaffolding
* `_config.scoreboard {"label": "JUTSU COPIED", "moment_text": "1,000 JUTSU", "start_years": null|61|118|640, "align": "landing"}` flows mapper -> `edit.json scoreboard` -> compositor.  A label wider than 86 % of
  the plate shrinks (size and tracking) to fit; "YEARS TRAINED" is unchanged.  `python -m copycat.scoreboard test --stills-only --label "JUTSU COPIED" --moment-text "1,000 JUTSU" [--start N] --out DIR` (also writes a compact-mode still).
* `copycat/projects/naruto-sharingan-s{1..4}/shot_overrides.json` hold only `_config` (tuning of `naruto-1000y-sN`, without grid_plan / windows / extra_inserts / chapters / pins; s1 fade_in 0.4, s4 fade_out 1.5)
  and `plan/` (`plan.py`, `uses.py`, `cfg_base.json`; project id taken from the folder).  `script.json`, `whitelist.json`, `edit.json` are written by the editors.


---------------------------------------------------------------------------------------------------------------------
# Part 2 films: "10,000 YEARS" (`naruto-1000y-p2-s1` .. `s4`) and "1,000 SHARINGAN" Part 2 (`naruto-sharingan-p2-s1` .. `s4`)

Both continue a finished film: the badge starts at 1,000 in the gold style.  Everything below is opt-in: a project without the new keys
renders exactly as before (Part 1's badge is pixel-identical, and mapper dry runs of all 13 finished projects reproduce their `edit.json`).

## 21. Scoreboard: gold start, five digits, event moments; engine fixes
* **`_config.scoreboard` keys** (`moment_years`, `moment_beat`, `gold_from_start` flow into `edit.json scoreboard`; `align_moment` acts in the mapper):

  | key | default | meaning |
  |---|---|---|
  | `moment_years` | 1000 | the first counter event that reaches it from below is the moment; `null` = no number milestone |
  | `moment_beat` | null | a beat id with a `counter`: THAT event is the moment whatever its value (a repeated value still plays it; not the badge's first appearance). Replaces the number rule |
  | `moment_text` | `"<moment_years> YEARS"` (= "1,000 YEARS") | the tag that slides out under the plate |
  | `gold_from_start` | `start_years >= moment_years` | gold from frame 0, with the residual after-moment glow (0.25) so the joins inside a film stay seamless |
  | `align_moment` | false | with `align: "landing"` the moment's 1.5 s roll starts 1.5 s (not 0.9 s) before its click, so it lands on it (Part 1 landed 0.6 s late) |

  A placeholder `start_years` (any non-number, e.g. `"TODO"`) or a `moment_beat` that is not a counter beat stops the mapper with a clear error.
  In the moment every drum spins, also one that lands where it was.
* **Five digits**: `plate_width(n)` = max(208, number width + 2 x 23): "10,000" is 246 design px (compact 0.70x).  In the corner the plate grows to
  the right, in the moment pose it stays centred; it grows over 0.5 s with the new leading drum's fade-in (that drum starts last), so no empty slot
  shows.  The label keeps its size.  Up to "9,999" the plate is 208 as always.  Corner rule unchanged (grid panels start at x = 70); `qa_verify`'s
  badge zone (360 x 170) still covers it.
* **Review**: `python -m copycat.scoreboard test --scenario 10000 --out build/copycat/part2/scoreboard_test` (15 JPEG stills + 13 s clip: gold 1,000,
  tick to 1,016, 7,500 -> 8,600, 9,470 -> 10,000 moment, compact 10,000 / 8,600); `--scenario mangekyo --stills-only` (event moment, "MANGEKYO");
  `--scenario part1` (default) is the old test.
* **Configs**: 10,000 YEARS `{"start_years": 1000 | 1038 | 1500 | 7500, "label": "YEARS TRAINED", "moment_years": 10000, "moment_text": "10,000 YEARS",
  "gold_from_start": true, "align": "landing", "align_moment": true}`.  1,000 SHARINGAN Part 2 `{"start_years": 1000 | "TODO", "label": "JUTSU COPIED",
  "moment_years": null, "moment_text": "MANGEKYO", "gold_from_start": true, ...}` + s3 `"moment_beat": "TODO"` (the eye changes shape; see the
  `README.md` in each folder).  Scaffolds follow section 20: tuning of the matching Part 1 segment; `wl` keeps reuse_cap / min_gap_s / speaker_fallback /
  extra_who / insert_bg / speaker_who / mention, drops beats / avoid / frame_only (and `cut_n`), empty windows / chapters / grid_plan / extra_inserts /
  gap_exempt; `grid_faces: "auto"`; `avg_by_chapter` keys are still Part 1's chapter ids (rename them to the new scripts' ids).
* **Audio (not changed here)**: `sfx.ODO_BIG_YEARS = 1000` gives the big landing roll to the first counter >= 1,000 of every segment, so in Part 2
  it lands on each segment's first tick and never on the 10,000 / MANGEKYO moment.  The audio build needs the project's moment before Part 2 is voiced.  (Done: section 22, "Odometer moment".)
* **`grid_faces` at the top of `_config`** is now honoured (`wl.grid_faces` wins).  It used to be ignored, so the finished projects that carried a
  top-level `"auto"` (1000y s1-s4, sharingan s1 / s3, whatif ep02-04) were cut with the `"library"` crops; their `shot_overrides.json` (and
  `plan/cfg_base.json`) now say `"library"`, which keeps their mapper output identical (section 10's "Episodes 2-4 use auto" was never in effect).
* **Dropped pins**: a shot override `asset_id` that breaks the reuse lock / cap prints `WARNING [mapper] pin b195#0 -> ns_0020 DROPPED: <reason>`
  (the conflicting beat and distance, a near-duplicate frame, or the cap) and stays in `rep['warnings']` with the reason.
* **Join**: black frames within +-0.6 s of a join that lie inside a chapter card (a card that opens a segment rendered with `fade.in` 0, or closes one
  with `fade.out` 0) are the card fading in / out: reported as `info`, not a failure.  Any other black (old 12 / 30-frame fades included) still fails.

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
