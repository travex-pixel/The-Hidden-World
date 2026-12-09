# Preflight and handover (operator page)

One command finds the narrative and the technical problems of a segment before audio, before the mapper and before a render.
It never edits a script; it calls the project's own validators (`script_tools` with `registers` and `beast`, `tells`, `beast` film mode,
`qa_verify.provenance`, `franchise`) and adds the cross-file checks. Read-only, except `--remediate` (writes under `build/copycat/<p>/preflight/`).

```
python -m copycat.preflight <project> [--json] [--film <prefix>] [--remediate] [--stage script|audio|picture|all]
python -m copycat.preflight --film naruto-1000y-p3          # every segment of a film, one report
```
Python: `from copycat.preflight import run; run(pid, stage="all", film=None) -> {project, ok, counts{errors,warnings,info,skipped}, findings, skipped}`.
Exit code 1 on any error. Last line: `PREFLIGHT <PASS|FAIL> errors=N warnings=N skipped=N`.

A finding is `{code, severity: error|warning|info, stage, where: {file, beat|shot|chapter [, beats]}, message, rule, fix}`: the message names the beat or
shot and quotes the value, `rule` says which rule and where it is written, `fix` is an action. `where.beats` lists every beat of an aggregated finding.
A check whose input does not exist yet (no `timing.json`, no `edit.json`, no brief ledger, no sibling segment) goes to `skipped` with the reason; it is never a pass.

## Stages and finding codes

| stage | code | severity | what it means (source of the rule) |
|---|---|---|---|
| script | `SCRIPT_MISSING` `SCRIPT_JSON` | error | no script / invalid JSON / not a JSON object (`null`, a list) |
| script | `SCRIPT_SHAPE` | error | a value of the wrong type (chapters / beats not lists, a beat that is not an object, text or speaker not a string, a lone surrogate, a non-numeric `pause_after_ms` / `card_seconds` / `target_wpm`, a list as `franchise` or `spike`); the other checks are not run until it is fixed |
| script | `ID_MISMATCH` `PART_MISMATCH` `SEGMENT_MISMATCH` | error | `id` / `part` / `segment` disagree with the folder name (`<film>[-pN]-sK`) |
| script | `META_KEY_MISSING` `CHAPTER_KEY_MISSING` `BEAT_KEY_MISSING` | error | key missing (CONTRACT section 1 + PROMPT.md Stage 3); `part >= 2` also needs `registers`, `targets`; `part >= 3` also `beast` |
| script | `DOMAIN_MISMATCH` `FRANCHISE_UNKNOWN` | error | domain differs from `config/franchises/<f>.json` |
| script | `CHAPTER_ID_DUP` `BEAT_ID_DUP` `BEAT_ID_INVALID` | error | ids not unique / not `bNNN` |
| script | `BEAT_ID_ORDER` `BEAT_ID_GAP` | warning | ids not increasing / holes in b001.. (harmless to the build; two shipped Part 3 scripts have them) |
| script | `SPEAKER_NOT_IN_CAST` `SPEAKER_NO_COLOUR` `SPEAKER_NO_VOICE` | error | speaker not in the script `cast`, without a `speaker_colours` entry, or without a **pinned** voice in `config/<franchise>-cast.json` |
| script | `CAST_SHARED_VOICES` | info | two or more speakers resolve to one Fish voice (e.g. CLONE in NARUTO's voice); fine when intended |
| script | `LINE_LENGTH` `TTS_PUNCTUATION` `TEXT_EMPTY` `TEXT_DIGITS` `NARRATOR_ATTRIBUTION` | error | `script_tools` text rules (narrator minimum, 260 max, no `; : ( ) [ ] dash ellipsis`, no digits, no "said") |
| script | `CAMERA_REPEAT` `CAMERA_VALUE` `VFX_VALUE` `SFX_VALUE` `PAUSE_CLASS` `PAUSE_RANGE` `DIRECTION_FORMAT` `VISUAL_VALUE` `VISUAL_SPEAKER` `VISUALS_COUNT` `MUSIC_CUE` `MUSIC_HIT_VALUE` `STAMP` `STAMP_COUNT` `CAST_REQUIRED` | error | `script_tools` value sets and shape (the value is quoted, the valid set is in the fix) |
| script | `REVISION_MARKER` | error | `revision` must be 2 for `script_tools` (PROMPT.md Stage 3 says 1: the engine wins) |
| script | `SEGMENT_TARGET` | error | words / beats / sfx / narrator share / direction coverage / punch zooms outside the profile or `targets` |
| script | `REGISTER_VALUE` `REGISTER_RUN` `REGISTER_CHAPTER_MIX` `REGISTER_COUNT` `REGISTER_NONSPEECH` `REGISTER_DIRECTION` `REGISTER_RULE` | error | `registers.py` (CONTRACT section 22) |
| script | `SPIKE_VALUE` `BEAST_*` (`FLASH_FORWARD TITLE LADDER FIRST_TICK TICKS TICK_GAP SPIKE_GAP SENTENCE LOOPS MIDPOINT END_SCENE MUSIC VALUE RULE`) | error | `beast.py` (CONTRACT section 23); film-level ones with `--film` |
| script | `TELLS_CAP` | error | `tells.py` house-style cap exceeded (the beats are listed) |
| script | `COUNTER_FORMAT` `COUNTER_NOT_MONOTONIC` `COUNTER_RANGE` | error | counter beats not `{"years": n}`, moving against the film's direction (a `flip` with `mode` turns it), outside the badge `progress` range |
| script | `COUNTER_LEDGER` | error/warning | counter differs from the ledger rows in `brief.md` (`\| N \| a → b \| ... \| ticks \|` and `\| SN \| time ... \| total \|`) |
| script | `METADATA_CONFLICT` `FILM_SEGMENT_GAP` `FILM_PREFIX` | error/warning | title / part / franchise / domain differ between segments of a film |
| script | `HANDOVER_COUNTER_START` | error | segment starts its counter somewhere other than where the previous one ended |
| script | `HANDOVER_STALE` | error | `handover.json` no longer matches `script.json` (hash) |
| script | `HANDOVER_INVALID` | error | `handover.json` exists but is not valid JSON; fix the syntax by hand (`handover build` refuses to overwrite it) |
| script | `HANDOVER_DEAD_SPEAKS` | error | a speaker under `story.dead` speaks without a `flashback` / `dream` / `flash_forward` beat marker or a `story.dead_may_speak` entry |
| script | `HANDOVER_PREV_MISSING` `HANDOVER_PREV_STALE` | warning | previous segment has no handover.json / its handover is stale |
| script | `HANDOVER_MISSING` `HANDOVER_COUNTER_OK` `HANDOVER_DEAD_EXEMPT` `HANDOVER_NEW_SPEAKER` `HANDOVER_LOOPS_CARRIED` `HANDOVER_HOOK` `HANDOVER_NOT_CURATED` | info | the handover facts a writer should read (previous hook next to this opening, new speakers, loops carried) |
| audio | `TIMING_BEATS_MISMATCH` `TIMING_INVALID` `TIMING_OVERLAP` | error | `timing.json` beats differ from the script's ids / order, bad start/end, overlap over 0.5 s |
| audio | `AUDIO_STALE_TEXT` `AUDIO_STALE_SPEAKER` | error | what was voiced (timing.json, `episode1_beats.json` `captionText`) differs from the script: both texts are quoted |
| audio | `AUDIO_COUNTER` | error/warning/info | `timing.json counters` differ from the script's counter beats |
| audio | `WORDS_STALE` `WORDS_NO_ALIGNMENT` `WORDS_MISSING` | error/warning | `words.json` text differs; beats missing from it or only `estimate`d; missing with kinetic captions on |
| audio | `AUDIO_STALE_REVISION` `AUDIO_STALE_COUNTS` `AUDIO_CLIP_FLAGGED` `VOICE_CHANGED` `VOICE_FALLBACK` | warning | `voice_report.json` / voiced record say the audio is out of date or a clip was flagged |
| picture | `ASSET_UNKNOWN` `ASSET_FILE_MISSING` `ASSET_NEVER_USE` `SCENE_UNKNOWN` | error | asset not in the vault index, image not on disk (`produce setup`), on `frame_inventory.json never_use_in_this_film`, `sc_*` not in `scenes.json` |
| picture | `SCENE_MATTE_UNTRACKED` `SCENE_MATTE_MISSING` | warning | a scene the film uses is built from a cut-out matte that is not committed: present only in this working tree (`git add -f` it) or absent (`produce setup` must recompute it with rembg; isnet mattes recompute near-exactly, grabcut/`full` ones may not). A fresh container cannot rebuild such a scene otherwise |
| picture | `ASSET_OFF_DOMAIN` `SHOT_NO_ASSET` `ASSET_REUSE` `ASSET_NOT_WHITELISTED` `ASSET_OVER_CAP` `CROP_REPEAT` | error | `qa_verify.provenance` gates (8 shots / 45 s reuse lock, whitelist, cap) |
| picture | `EDIT_START` `EDIT_GAP` `EDIT_OVERLAP` `EDIT_DURATION` `EDIT_SHOT_ID_DUP` `EDIT_END_MISMATCH` `EDIT_AUDIO_MISMATCH` `EDIT_CAPTION_RANGE` `EDIT_EMPTY` | error | shots must be contiguous, positive, cover [0, duration]; last shot end == audio duration within one frame; captions inside the programme |
| picture | `EDIT_BEAT_UNKNOWN` `SHOT_TOO_LONG` | warning | edit points at a beat the script lacks (stale edit); a shot over 12 s |
| picture | `SCOREBOARD_EVENTS` `SCOREBOARD_SPEC` | error/warning | `edit.json scoreboard` events differ from the script's counter beats; `start_years` disagrees between the spec, `plan/cfg_base.json` and the edit |
| any | `VALIDATOR_CRASH` | error | a check crashed on the script's shape; the finding names the check and, when known, the beat it was processing. Never waivable; `produce run` treats a crashing validator as a failure, not a pass |

Checks use the scoreboard spec of `shot_overrides.json` `_config.scoreboard` (what the mapper reads), else `plan/cfg_base.json`.

## Remediation workflow (`--remediate`)
Writes `build/copycat/<p>/preflight/remediation.json` and `remediation.md`: every warning/error grouped by who must act.
* **writer**: script content (text, ids, speakers, values, counters, beast, tells). The ready-to-paste message lists each failing beat id with its current text,
  the rule broken and what a compliant line needs. It contains no rewritten lines, and preflight never touches `script.json`.
* **editor**: assets, shot overrides, edit timing, scoreboard spec (re-run the mapper afterwards).
* **engine**: audio rebuild (`produce <p> --audio` costs Fish calls), cast / colour registration, handover rebuild.
Loop: send the writer message, receive the new script, `python -m copycat.preflight <p>` until PASS, then audio, then the mapper.

## Handover (`copycat/handover.py`)
`python -m copycat.handover build <p>` writes `copycat/projects/<p>/handover.json` (about 2-4 KB): `auto` (mechanical: id, film, part, segment, title, duration,
beats, counter `{label,start,end,ticks,mode}`, speakers with line counts, new speakers, `last_beats` (3, verbatim), `open_loops`, chapters, `script_hash`) and
`story` (curated: `alive`, `dead`, `dead_may_speak {NAME: reason}`, `changed_from_original`, `locations`, `promises`, `running_jokes`, `notes`, `curated`).
`build` creates `story` as an empty template with `"curated": false` and never overwrites it afterwards; on a `handover.json` it cannot parse it stops with an error and leaves the file alone. Build again whenever the script changes (preflight reports `HANDOVER_STALE`).
`python -m copycat.handover check <p>` compares with the previous segment (same prefix, segment - 1; segment 1 -> the last segment of the previous part).
A dead character may speak when the beat has a truthy `flashback`, `dream` or `flash_forward` key (the shipped scripts only use `flash_forward`) or the name has a
`dead_may_speak` reason (then the finding is `info`). `python -m copycat.handover film <prefix>` writes `copycat/films/<prefix>.handover.md` and `.json`:
counter ledger per segment, who is alive, the final hook, open loops, cast with pinned voices, chapters.

## Waivers (`copycat/projects/<p>/preflight_waivers.json`)
`{"waivers": [{"code", "where": "<beat|shot|chapter>" or "*", "reason", "by", "date"}]}` (a bare list also works). `where` is required (an entry without it is a
`WAIVER_INVALID` warning and waives nothing); `SCRIPT_MISSING`, `SCRIPT_JSON`, `SCRIPT_SHAPE` and `VALIDATOR_CRASH` (nothing was validated) cannot be waived. A matching error or warning is still printed,
marked `WAIVED` with its reason, and listed under `waived` in `--json`; it does not count in `errors` / `warnings` and does not fail the exit code
(`counts.waived`, summary `waived=N`). A waiver that matches nothing is a `WAIVER_UNUSED` warning, so stale ones get cleaned up. The tool never writes waivers;
a person adds them, with the measured value against the limit in the reason.

## Voices
`SPEAKER_NO_VOICE` (error) only when the audio engine cannot voice the speaker at all (`voicecast.resolve_role`: no cast entry with a voice id, no role fallback
such as CLONE -> NARUTO, no DEFAULT). A resolvable but unpinned voice is `SPEAKER_VOICE_UNPINNED` (warning): it can change between runs.
`CAST_SHARED_VOICES` (info, script stage): two or more speakers resolve to the same Fish voice in the cast config. `qa_verify`'s
cast gate asks for min(8, distinct cast voices of the speaking roles), every role on its cast voice and no fallback voice, so a share
the cast config makes on purpose (Part 4's CLONE speaks in Naruto's voice) passes QA. Reported so an unintended share is seen before voicing.

## Dead speakers (decision)
A speaker under `story.dead` may speak only in beats carrying a truthy `flashback`, `dream` or `flash_forward` key, or when `story.dead_may_speak` names them with a reason (then `info`).
