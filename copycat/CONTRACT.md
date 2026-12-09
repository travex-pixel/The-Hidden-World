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
               python -m copycat.produce preview <id> --changed    # 960x540 review of what changed (Mode B; see CLAUDE.md)
               python -m copycat.produce <id>                     # = compositor --mux --crf 20 + qa_verify, incremental + resumable
               (python -m copycat.compositor <id> --mux --crf 20  # the render step alone; same optimised driver)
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
  python -m copycat.compositor naruto-1000y-s$s --plan  ->  python -m copycat.produce naruto-1000y-s$s   # render + mux + qa_verify
                                                           # (qa_verify incl. scoreboard ticks found == expected)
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
A treatment is a pure function of (shot, frame index): the scene hands `Power.apply` its camera (`map_at(j)` = the `src_at` map of any frame j, no drawing;
`StillScene.map_at`, `Scene.src_map`), so what `impact` (speed lines) and `speed_burst` (line layers, one per 8 px cell of the centre) anchor to an earlier
frame of a tracked centre is computed, not remembered: a frame rendered alone, in a chunk or in the whole shot is the same picture.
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

## 27. Fixes from Part 2 (PART3_STRATEGY section 9)
* **Mux limiter**: `compositor.mux` encodes AAC after `volume=-0.5dB,alimiter=limit=0.79:attack=1:release=40:level=disabled` for projects whose
  script has `"beast"` or `"registers"` (`compositor.mux_audio_filter`); older projects keep `volume=-0.5dB`.
* **Duo lock**: `mapper.lock_check(shots, lock_shots, min_gap, cap, exempt_beats)` applies `qa_verify`'s picture lock to stills AND duo panels
  (the same shot / seconds spacing, cap, and exemption: both shots `lock_exempt` or on `gap_exempt` beats).  The mapper prints
  `WARNING [mapper] duo lock: ...` / `duo cap: ...`, lists them in `warnings`, adds `duo_lock_violations` / `duo_lock_detail` to the report
  and exits 1 while any remain (duo panels are the editor's choice: it never swaps them).  `qa_verify.provenance` honours the same exemptions for
  duos as for stills (`exempt_beats` = `_config.gap_exempt` expanded in script order, `qa_verify.gap_exempt_beats`).
* **Same picture at two sizes** (`copycat/neardup.py`): a 6x6x6 colour-histogram prefilter (intersection >= 0.62) then a normalised
  cross-correlation of the grey thumbnails' centres at five scales, both ways (>= 0.86).  Finds nr_1154 / nr_2401, nr_1069 / nr_0702,
  nr_0940 / nr_1788, nr_2410 / nr_1444 / nr_2412 (and every `ns_` edit with its source frame); pair scores cached in
  `build/copycat/neardup_cache.json`.  The mapper adds these pairs to its near-duplicate rule (never within `NEAR_GAP` shots) when
  `_config.near_dup_crops` is true, or by default for `"beast"` scripts in whitelist mode (`"auto"`); off for every other project.
* **Punch-zoom freeze**: shots with camera `impact_punch_zoom` longer than the cap get `shots[].punch_cap_s` (beast scripts: 2.75 s, or
  `_config.punch_cap_s`); `compositor.camera_path(..., cap)` then keeps the drift after the punch at the rate of a 3 s shot (+0.03 zoom per
  2.75 s, linear) instead of stretching it over the whole shot (which read as frozen video at the end).  The punch itself is unchanged.
* **Render slots**: `python -m copycat.renders [--count]` lists the projects rendering now, one line each (`<project>  <processes>`, or `none`):
  only real Python `-m copycat.compositor <project>` processes (not `--plan`; pool workers share the line) and ffmpeg writing into
  `build/copycat/<project>/video/`; shell wait loops that mention the module are not counted.

## 28. Part 3 scaffolding
`copycat/projects/naruto-1000y-p3-s{1..4}/` and `naruto-sharingan-p3-s{1..4}/`: `shot_overrides.json` (only `_config`), `README.md`, `plan/`
(`plan.py`, `uses.py` as in Part 2; `crops.py` = Part 2 gen_s1.py's window-centre crop helper as a module (`crop_of(w, h, (cx, cy, zoom))`,
`Crops(whitelist).crop(asset, c)`); `gen.py` = cfg_base.json + `plan_<sN>.py` -> shot_overrides.json with `pin / duo / grid / g / cn`;
`cfg_base.json`).  Tuning of the matching Part 2 segment (section 21's rules), `era: "shippuden"`, `avg_by_chapter` keyed by the new scripts'
chapter ids (by position).
* 100,000 YEARS: `{"start_years": 10000 | 12500 | 15800 | 48700, "label": "YEARS TRAINED", "style": "gold", "gold_from_start": true,
  "progress": {"from": 10000, "to": 100000}, "moment_years": 100000, "moment_text": "100,000 YEARS", "align": "landing", "align_moment": true}`,
  s1 `"preview": 100000`.
* 1,000 IZANAGI: s1 `{"start_years": 3400, "label": "JUTSU COPIED", "style": "gold", "gold_from_start": true, "moment_years": null,
  "preview": {"years": 1, "label": "IZANAGI LEFT", "style": "blood", "mode": "down"}, ...}` (the flip is the script's counter beat);
  s2-s4 `{"start_years": 990 | 760 | 400, "label": "IZANAGI LEFT", "mode": "down", "style": "blood", "moment_years": null, "moment_text": "1 LEFT"}`,
  s4 `"moment_beat": "TODO"` (the owner sets the value-1 beat; the mapper and the audio build stop until then).
* `fade_in_s` 0.4 on s1, 0 elsewhere; `fade_out_s` 0 everywhere (s4 ends on its end scene, `_config.end_scene` `{"layout": "side", ...}`).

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


---------------------------------------------------------------------------------------------------------------------
# Production performance layer (PROJECT OVERDRIVE, 2026-12) — default for every project

## 32. Render driver, cache, resume (`compositor.render_project`, `render_farm.py`, `render_cache.py`)
* Picture segments are stored content-addressed in `build/copycat/<id>/video/seg/<key>.mp4` + `<key>.json` (frames, bytes, QA findings).
  The key hashes: the shot (minus absolute paths), the CONTENT of every image it reads (still, insert backdrop, grid/duo panels, `sc_` scene
  spec + its frames + matte listing), captions on screen, the dissolve neighbour, scoreboard signature + badge modes, flash-forward spans,
  fades only for shots they reach, frame range, W/H/fps, encoder (crf, preset), env knobs (`COPYCAT_GRAIN`, `COPYCAT_NOGRAIN`,
  `COPYCAT_PRESET`, `COPYCAT_WHITELIST`), speaker colours, and the content of the renderer's import closure + `assets/fonts/copycat`.
  No mtimes: a fresh clone or re-downloaded images reuse a byte-identical cache.
* `video/picture_render_report.json` is rewritten by every driver run, the all-reused mux pass included; the scheduler's render stage
  copies a report that rendered frames to `video/picture_render_report_last.json` (`pipeline.last_render_report`), which ETAs
  and `produce status` read.
* A segment is published atomically (packet count == frames, rename, then sidecar). Interrupted runs resume: verified segments are kept,
  `.part` files ignored. Failed jobs retry twice (a crashed / OOM-killed worker rebuilds the pool). `--workers auto` (default) = CPU budget
  (affinity + cgroup quota) divided by the other renders running (`copycat.renders`), capped by memory.
* Scene-builder shots (`sc_*`, `camera: parallax`) render in 30-frame chunks, ordinary shots > 450 frames in ~300-frame chunks (cards and
  inserts never: card state is per-shot). Chunks are bit-identical to whole-shot frames (`produce selftest`); boundaries are re-checked.
* Every new segment gets frame-integrity checks (`frame_qa.py`): frozen, blank, black_rect, chunk boundary. Findings are printed as
  `QA WARNING` and listed in `picture_render_report.json`.
* Each render writes `<picture>_manifest.json` (segment keys in programme order; the previous one is kept as `.prev.json`) and
  `<picture>_render_report.json`. `--gc` deletes segments neither manifest uses. `--legacy` = the old driver (`segments/` + `.hash`).
* Crowd layers (`scene.CrowdLayer`) skip pixels a nearer member covers with alpha exactly 1.0 (bit-identical output).
* Kinetic captions always use the legacy speaker table (`build_jobs` passes it explicitly): that is what every accepted master was
  rendered with under `python -m copycat.compositor` (see PERFORMANCE.md "Known issues"); importing callers (`produce`, `storyboard`)
  now render the same picture and the same keys. `frame_qa.py` is outside the key closure (it only reads finished segments).

## 33. `copycat.produce` (one command; see CLAUDE.md for the policy)
`setup` (vault images via `vault_fetch`), `status`, `frames` (Mode A), `preview` (Mode B: `--changed | --shots | --chapter | --range`,
`--audio-only`, `--full-res`), default = final (Modes C/D: plan check -> render -> captions.srt -> mux -> qa_verify -> production report
`build/copycat/<id>/production_report.json`), `selftest`. Audio is never re-synthesised unless `--audio`.

## 34. Shot timebase (opt-in: `_config.timebase: "shot"`; `mapper.py`, `compositor.py`, `render_cache.py`, `audio_drama.py`, `words.py`)
Purpose: after a one-line dialogue edit only the shots under the edited beat (and the few that really depend on it) are mapped, aligned
and rendered again; everything else is reused from cache.  Proof on a project: `python -m copycat.shift_test <project>`.
* **Switch**: `_config.timebase` = `"shot"` | `"absolute"` (default; any other value is an error).  Read in one place,
  `mapper.project_timebase(pid)` (= `timebase_switch.project_timebase`; the audio engine imports `timebase_switch` directly so its
  stage fingerprint does not include the mapper and the renderer; it reads shot_overrides.json/curation.json, and falls back to
  `plan/cfg_base.json` `_config` when gen.py has not written shot_overrides.json yet, so a switch set before voicing is honoured):
  the audio engine and the mapper call it, the mapper copies it to edit.json `"timebase": "shot"`, the
  compositor reads only that.  Without the key nothing changes: old edits keep their keys and their pixels bit for bit
  (`tests/test_timebase.py` holds recorded keys; `bench verify --tol 0` the golden frames).
* **Grid**: `render_cache.Timebase(fps)`: integer units of 1/U s, U = lcm(1000, fps) (30 fps: U = 3000, a frame = 100 units, a ms = 3).
  A time in a shot-timebase edit.json is a whole number of units written as 6-decimal seconds, cut downwards (`seconds()`: frame 2 is
  0.066666, so a time on a frame boundary acts on that frame); readers recover the integer with `units()`.  Not ms: a frame is
  33.333 ms, so ms-rounded seconds of a programme moved by K frames differ by 1 ms from place to place.  Nearest frame of a time =
  ties up, everywhere.  Six decimals carry a unit only while U <= 500,000: `Timebase` refuses any other rate (ValueError; every
  integer rate up to 500 fps passes).
* **Audio** (`audio_drama.build_timeline(snap_fps=)`): every beat start and card start is padded UP to the next frame boundary (1,600
  samples at 48 kHz / 30 fps; < 1 frame of extra silence per start, nothing shortened); an `end` = ms-rounded start + ms-rounded clip
  length; timing.json carries `"snap_fps": 30`.  A longer line moves everything after it by whole frames.  Off = the timeline as before.
* **Words** (`words.py`): the cache key of a beat is its text + clip length in ms, not its place; a cached row is re-timed from its
  whole-ms offsets to the beat start (`_reuse`).  A row is the timing of ONE take: it carries the take's file name (`clip`) and the
  content digest of that file (`clip_sha`), and `same_take` reuses it only for that take (digest against digest; the name alone only
  when the file is gone, i.e. a cleaned Fish cache).  A re-voiced take of the same length, also one written over the same file name,
  is aligned again.  A row whose take is unknown (written before the digest existed, or no beats export for this audio build) is
  never read as "the same": it is aligned again as soon as its clip is on disk (once per project: about 1 s per beat, same result),
  and kept with a WARNING, not replaced by an estimate, while there is nothing to align it with.  Rows with the old key (text, start,
  end) stay valid for the text / length test; VERSION is unchanged.  After a one-beat edit one beat is aligned again.  (This replaces
  "key = version, text, start, end" in section 31.)
* **Mapper**: `exact_timing` reads timing.json structurally (a start = its frame, refused when timing.json has no matching `snap_fps`;
  every other time = whole ms after the start it belongs to), so K frames later is exactly the same numbers + K frames.  Inside the
  mapper those values carry a relative bias of 1e-9 (`TIE`) so a duration that lands exactly on a threshold (3.4 s, a half frame ...)
  falls the same way wherever the beat sits; `_rt` removes it on the way out.  `snap_slots` puts every cut on a frame.  edit.json gets
  `"timebase": "shot"`, `"anchors"` (0.0 + every beat and card start, sorted; all frame boundaries), a `key` (`beat#cut[.sub]`) on
  every non-card shot and `"script_sig"` (`{key: 10 hex}`, `mapper.slot_sig`: what the script said the cut shows when it was mapped;
  top level, not a render input, so not in any segment key).  An estimated timing is snapped the same way (`snap_timing`).  The
  clone-grid plan is seeded by project, beat and cut, not by the positional id.
* **Sticky assignments**: `python -m copycat.mapper <id> [--previous <edit.json> | --fresh]` (default: the project's own edit.json).  A
  slot is UNCHANGED when its `key` is in the previous edit with the same kind of shot, the same length in frames and the same script
  content: `slot_sig` = the beat's text, speaker, visuals, camera and emotion, the beats the cut absorbed or covers, a designed
  insert's own spec, compared with the previous edit's `script_sig`.  (A previous edit without `script_sig`: a real-frame cut is
  still a candidate, its frame being checked against the cut's current visuals below; an insert backdrop and a clone grid have no
  such check and are solved again once.)  An unchanged slot is kept as if pinned: its frame is held for the solver (after the explicit
  pins and the `prefer` lists) and crop / layout / focus / grade / camera / insert backdrop / grid panels are carried over; a field
  an override sets explicitly, and everything derived from script, config or beat timing, is fresh.  A frame is held only where a
  fresh map could put it: still in the approved set, still a candidate of this cut (`Assigner.base`: `acceptable()` for the cut's
  visuals and the frame's current tags), allowed by the lock; otherwise the cut is solved again with a WARNING and the reason in
  `detail` ("no longer fits the cut: ...").  `transition_in` and `vfx` are NEVER carried: they follow from the neighbours and from
  programme-wide ranks and caps (dissolve after a card, whips, embers), so `finish_shots` decides them for every shot of every map
  and a kept shot whose neighbour changed gets what a fresh map gives it.  Every other slot is solved again.  `mapper_report.json`
  `sticky` = `{previous, kept, resolved, detail:[{key, shot, why}]}`, judged on the result (the shot equals the previous one apart
  from its place).  Kept means kept: to let the solver reconsider a kept shot, pin it or run `--fresh`.  End-scene shots are always
  solved again.
* **Compositor**: `build_jobs` keeps jobs in programme form (`f0`/`f1`, positional ids: `--shots`, labels, manifests, reports and
  `frame_qa` are unchanged) and adds `timebase`, `skey` (stable key: the shot's `key`, `card#<chapter>`, else `<beat>@<n>`), `pskey`.
  `localise(job)` rebases a job to its shot: `f0 = 0`, shot `id` = stable key (every seed follows it; positional id in `_sid`, outside
  the key), `start = 0`, captions switch on whole local frames, kinetic word times / stamp time / insert beat times local, grain
  phase = `seed_of(key, "grain") % 8` + local frame, scoreboard and flash-forward rebased (below), `abs_f0` = the programme frame.  It
  is called in exactly two places, `segment_jobs` (the key) and `SegmentContext` (the pixels): equal keys are equal pixels by
  construction.  The dissolve's previous-shot frame is drawn in the current shot's local time (frame -1).  Fades read `abs_f0` / `total`;
  the key carries them only for shots a fade reaches (as before).  Chunked == whole shot and keys independent of the worker count hold
  as in section 32.
* **Captions** (`exact_captions`): pages are planned per caption / per beat in local time by the same functions as the absolute path
  and placed in units; words.json times = whole ms after the beat's frame (a beat off the grid is refused).  The two kinetic rules that
  look across beats (hand-over within 0.6 s, snap to a picture cut) are restated in units; a test holds them to `captions_kinetic`.
* **Scoreboard** (`rebase_scoreboard`): the painter gets the spec in shot-local seconds and draws at local time (the breathing glow
  restarts at each cut).  Events and preview edges older than `SETTLE_S` = 32 s move to -33 s, -34 s ... (most recent first: order,
  ties and values kept, which is all a settled event contributes); those more than 1 s after the shot's last frame move to rank-spaced
  times after it.  The rebased spec replaces `signature()` in the key.  32 s, not 5: the finite animations end 4.5 s after an event, but
  the tick glow is exp(-tau / 0.75) and is absorbed exactly (float64) only from 30.3 s; `tests/test_timebase.py` proves pixel equality
  at tau = SETTLE vs SETTLE + 500 s for every event kind.  Cost: a shot that starts within 32 s after a counter event which sits before
  the edit keeps the distance in its key and renders again.
* **Flash-forward**: spans rebased; a span that cannot reach the shot (0.25 s margin) is dropped, an edge more than 1 s outside the shot
  is written as exactly 1 s outside (the look is flat 0.2 s inside an edge).  The flicker phase runs on local time.
* **What still follows an edit** (each listed by `shift_test` with its reason): shots under the edited beat; a shot that dissolves out of
  a changed shot; shots within SETTLE of a scoreboard event (or preview edge) on the other side of the edit; shots a fade reaches when
  the programme end moves relative to them; a flash-forward span whose near edge moved.
* **`python -m copycat.shift_test <project> [--beat b0NN] [--delta 0.6] [--min-reuse 0.95] [--keep]`**: no audio; a temporary copy of
  the project (removed afterwards) mapped twice, the second time with one beat longer and `--previous`; reports kept / re-solved shots,
  reusable segments and frames with every miss put down to a reason, and compares frames of matching shots rendered from both job lists
  bit for bit.  Report: `build/copycat/vnext/shift_test_<project>.json`.  Exit 0 = reuse above the floor, every miss explained, pixels equal.
* **Turning it on for a project**: set the key, re-assemble the audio (`audio_drama`, cached clips: the timeline moves by < 1 frame per
  beat), `words`, `mapper`.  The first shot-timebase render is a full render (other seeds, other keys than the absolute edit).

## 35. Camera profile "living" (opt-in: `_config.camera_profile: "living"`; `mapper.living_profile`, `compositor.cam_ease`, `living_amp`)
* **Config**: `_config.camera_profile: "living"` and optional `_config.camera_profile_min_s` (default 6.0).  Absent = off; off is bit-identical
  to the engine before this section (golden 567/567, `--tol 0`).
* **Mapper**: after the sticky pass, every still shot with `end - start > camera_profile_min_s` gets `cam_profile: "living"` unless its camera is
  `impact_punch_zoom` or `parallax`, its asset is an `sc_` composite (rendered by `scene.py`), or the shot already carries `cam_profile`.
  `shot_overrides.json` does not carry the field; to keep one long hold off the profile, give it `"camera": "parallax"` or raise the threshold.
* **Compositor**: a shot with `cam_profile: "living"` multiplies its camera amplitude by `clamp(0.7 + 0.1 x dur_s, 0.7, 1.5)` and replaces
  `ease_io` with `0.55 p + 0.45 c`, where `c = p^2` for `slow_pull_out` (eases in, still moving at the cut) and `c = 1 - (1 - p)^2` for every
  other move (eases out, already moving at the first frame).  Punch zoom ignores the profile.
* **Cache**: `cam_profile` is shot data, so it is part of the segment key; switching the profile on re-renders exactly the marked shots.
* **Status**: creative proposal 3 in `docs/CREATIVE_REVIEW.md`; not enabled on any released or in-production project.
