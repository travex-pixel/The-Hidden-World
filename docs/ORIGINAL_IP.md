# Engine for original IP: coupling map, separation plan, rights

Method: reading `copycat/*.py` (31.7 k lines) and `config/`; counts are case-insensitive hits of Naruto-family names per module. Not legal advice.

## 1. Where "Naruto" lives

| Module | Class | Coupling points |
|---|---|---|
| `compositor`, `duo`, `vfx_motion`, `words`, `captions_kinetic`, `render_farm`, `render_cache`, `produce`, `qa_verify` | **general** | speaker colours already come from the franchise JSON (`SPEAKER_COLORS` reload); only `qa_verify.OK_DOMAINS` and a `NARUTO_RGB` default in the clone-grid hook name the show |
| `franchise.py`, `domain_gate.py` | general mechanism, hard-coded default | `DEFAULT = "black-clover"`, `ALLOWED` domain table, `{"anime_naruto": "naruto"}` |
| `mapper.py` (31 hits) | **mixed** | `configure()`: `if fr_id == "naruto"` gates general features (whitelist mode, `cut_n`, `grid_plan`, merge knobs); `NARUTO_ALIASES`, `NARUTO_NONCHAR`, `NARUTO_SPEAKERS`, `YOUNG`, `SCARCE`, `era_agnostic` are franchise data living in code; Black Clover constants are the base profile `P` |
| `whitelist.py` (46) | mixed | `CHAR_KEYS`, `EXTRA_CHAR_KEYS`, mention regexes: the engine (frame-level casting, reuse caps) is general, the lists are data |
| `scene.py` (6) | general | `FRANCHISE = "naruto"`, `VAULT`, `IMG_DIR` constants; `sc_` ids, matting, layers are generic |
| `vfx.py` | mixed | `POWER_KINDS`: `impact`, `surge`, `memory`, `seal`, `dim` general; `rasengan`, `eyes`, `eye_open`, `izanagi` are show props |
| `sharingan_edit.py` (34) | **franchise** | paints one eye design into real frames; the idea (a "feature edit" registered in the vault with provenance) is general |
| `inserts.py` (25) / `inserts_s1.py` (64) | engine general / pack franchise | `Doc`/`InsertScene` engine vs the Naruto paper props (patrol report, ledger) |
| `clone_grid.py` (21) | mixed | curated `nr_NNNN` face table, `NARUTO_RGB`; grid layout is general |
| `thumbnail_*.py` (6 files, ~100 hits) | **franchise, per film** | hard-coded `nr_` ids and layouts; `thumbnail.py` is the general base |
| `scoreboard.py` (5) | general | demo scenarios use `nr_0792`; label "YEARS TRAINED" is script data |
| `beast.py`, `registers.py`, `tells.py` | general policy / franchise lists | beast = retention rules (general); `tells.FORMAL` and the opener regex `Naruto|Then|He` are show style; `registers` reads `config/naruto-cast.json` |
| `audio_profile.py`, `pronunciation*.py`, `voicecast`, `cast_director` (48) | mixed | `PROFILES` has two entries; `pronunciation_naruto` map is empty; `cast_director` search words and per-role `want` tables are franchise |
| `music.py`, `score_jp.py`, `sound_design.py` | general engine, show-flavoured palette | `music.py` Naruto cue names (`kurama_cavernous`); `score_jp` has no names but Japanese idiom |
| `visuals/` (`narutopedia` 85, `harvester` 34, `pool`, `vault_fetch`) | **franchise** | harvests a fan wiki into the vault; `facecrop`, `imgutil`, `tagger` are general |
| `preflight.py` | mixed | `fr.get("id") != "naruto"` skips the tells checker; scaffold text names the franchise |

Hit counts: `narutopedia` 85, `inserts_s1` 64, `audition` 48, `whitelist` 46, `harvester` 34, `sharingan_edit` 34, `mapper` 31, rest under 30.

**Three couplings that matter most**
1. `mapper.configure()` gates general features behind `fr_id == "naruto"`; an original series gets none of them.
2. Vocabulary in code, not JSON: `NARUTO_NONCHAR/SPEAKERS/ALIASES`, `YOUNG`, `whitelist.CHAR_KEYS`, `era_agnostic`.
3. The asset model assumes a harvested vault of third-party stills (`vault.json`, `nr_` ids, `source_url` of a wiki, `domain_gate`).

## 2. Minimal separation plan (each step backward compatible, no rewrite)

1. **Ungate**: in `configure()` replace `if fr_id == "naruto"` by `if fr.get("profile") != "legacy"`; Black Clover keeps `"profile": "legacy"` in its JSON. Naruto output byte-identical (compare `edit.json` of two finished segments).
2. **Move vocabulary to data**: `config/franchises/<id>.json` gains `mapper: {nonchar, speakers, aliases, young, scarce, era_agnostic, ember_subjects}`; `configure()` reads it with the current Python constants as fallback; then delete the constants from `mapper.py`/`whitelist.py`.
3. **Parameterise paths**: `scene.py` and `scoreboard.py` demos take `franchise.for_project()`; remove `FRANCHISE`/`VAULT` constants.
4. **Open `domain_gate`**: `ALLOWED` becomes `franchise.domain` plus `compatible_domains` in the JSON.
5. **Plug-in package** `franchises/<id>/` for show-specific code: `props.py` (what `inserts_s1`, `sharingan_edit`, `rasengan` become), `thumbnails/`, `pronunciation.py`, `house_style.py` (tells lists). Registered by `franchise.json "plugin": "<module>"`; the engine imports on demand. `vfx.POWER_KINDS` accepts plug-in kinds.
6. **Generic asset source**: define `vault.json` `source: "local"` entries with `rights: {holder, licence, evidence}` fields (already supports `source: local`); `visuals/harvester` becomes one optional importer.
7. **Template**: `python -m copycat.new_series <id>` scaffolds JSON + empty plug-in.

## 3. Serving other formats

| Format | Reuses as is | Engine lacks today |
|---|---|---|
| **Original-character series** (own art) | whole pipeline: script, TTS, timing, captions, duo, scene builder (matting is easier from layered source), scoreboard, beast rules | **Asset model:** per-character art kit instead of a vault: layered PSD/PNG parts (`body`, `head`, `eyes`, `mouth`), expression sheet (`neutral`, `shout`, `smile`...), poses, backgrounds on their own layer. **Pose/lip variants:** a `pose` key on a beat and a 2-4 mouth-shape cycle from `words.json` (the aligner already gives word times). **Cast file** replacing `config/<id>-cast.json` titles with owned voices |
| **Comedy sketches** | duo/trio (reactions), kinetic captions, SFX, `registers` | **Timing model:** beat-based comic timing: sub-second pauses, `hold` for a reaction, "smash cut" and `rimshot` primitives, explicit `beat_length` rather than speech-driven cuts; character-in-frame consistency; laugh-safe loudness (no ducking over punchlines); caption gag cards |
| **Explainer / motion-comic** (chosen) | cards, inserts (`Doc` engine is already an explainer prop system), kinetic captions, `scene` parallax, counter badge as a progress marker | **Diagram layer:** shot type `chart/diagram` with animated build steps tied to word times; panel-to-panel pan on one comic page (`camera: panel_follow` over a list of rects); caption conventions for definitions (term chips, on-screen source lines); narration-only timing model (no speaker colours, one voice, chapters as lists) |

## 4. Rights considerations (not legal advice)

**Nothing in this repository establishes permission for commercial exploitation of third-party characters, music or voices.** `config/franchises/naruto.json` records only the rights holders ("Masashi Kishimoto, Shueisha, Studio Pierrot and TV Tokyo") and `docs/CREDITS.md` covers fonts and one TTS voice, not the anime material. The engine's value for original IP does not depend on any of these assets.

| Asset class in current productions | Why it is a risk when monetised | Unknown: owner to check with a qualified adviser | Original IP must instead own / license |
|---|---|---|---|
| Anime stills harvested from a fan wiki (`vault.json source_url`, `fandom`), recoloured, cropped, composited (`sc_`), eye-edited (`ns_`) | Frames are copyrighted; edits and compositing are derivative works; "real frames, never generated" does not reduce that | Whether any licence, fair-use / fair-dealing argument or fan-content policy applies in the owner's jurisdiction; whether the wiki's own terms permit reuse | Own art, commissioned art with written assignment, or licensed assets with the licence stored in the vault entry |
| Character names, designs, catchphrases, jutsu names ("Naruto", "Rasengan", "Sharingan"), titles "What If Naruto..." | Trademark and character-rights; title and thumbnail use the likeness for click-through, which is the commercial use most likely to be challenged | Trademark scope and enforcement stance of the holders; platform rules on confusingly similar branding | Invented names cleared by a trademark search; own character design |
| Voices: Fish Audio models chosen "by character name" (`name_match`, voices titled `naruto`, `Kakashi Hatake`, `Danzo Shimura`; one `Terceiro Hokage Sarutobi` model) | Personality / voice likeness of the original voice actors, and whether the uploader of each voice model had consent or rights; the cast file's search deliberately targets a known character's sound | Fish Audio's terms for commercial use of community models; consent status of each underlying speaker; local personality-right law | Voices you cast and have consent for in writing, or the platform's licensed stock voices with commercial terms; keep the licence per role |
| Generated score "in the style of" a Japanese orchestral soundtrack (`score_jp.py`, numpy synthesis, nothing sampled) | Lowest risk of the set: no sample, no copied composition. Style alone is generally not protected, but a close imitation of a specific recognised cue is a claim risk and Content ID can still false-match | Whether any passage resembles a known theme; platform stance on synthetic music | Own composition, commissioned score, or licensed library with a commercial licence on record |
| Platform policy: reused-content / "inauthentic" rules, Content ID on frames and audio | Demonetisation or claims even where copyright is arguable; channel-level strikes | Current partner programme rules; whether narration, commentary and edits count as transformative under the platform's own review | Original material end to end, with a documented creation log (the engine's provenance fields already record sources) |

For original IP the engine's provenance model is a feature: add a `rights` object to every vault entry and to the cast file, and make `preflight` fail a render for monetised projects when a vault asset or voice lacks one.
