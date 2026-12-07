# Reddit Anime Comedy — production mode (`copycat.reddit_anime`)

Short vertical (1080×1920, 30 fps) anime battle-parody dramatizations of absurd Reddit stories, built from
**supplied original art** (transparent pose sprites, a room plate, key art, props) and **original voices**.
Pilot: `reddit-anime/episodes/potato-001/` (POTATO ARC, ~43 s).

This mode lives beside the Naruto What-If engine (`copycat/`) and the Hidden World pipeline (`pipeline/`). It imports
their mature parts and changes none of them: every Naruto / Black Clover / Hidden World command builds exactly as before.

## Implementation plan (written before the build, kept as the record)

1. **Ingest** the episode kit unchanged (`reddit-anime/episodes/<id>/`: README, SCRIPT.md, episode.json, rig/mouth_calibration.json,
   assets/*.png). Original files are immutable (SHA-256 recorded in `out/<id>-delivery.json` → `kit_sha256`).
2. **Mouth rig** (`rig.py`): per talking pose, verify the calibration box in source space (1086×1448), trace a tight
   mouth-only mask, inpaint the mouth from surrounding skin into a *clean base*, then save transparent, aligned
   CLOSED / HALF / WIDE overlays (`generated/rig/<pose>/`). The original mouth is reused as one state; the others are
   drawn with matching line weight and colour. Dad (beard) is attempted last; if it is not clean he speaks over
   reaction cuts instead.
3. **Voices** (`voice.py`): the Naruto engine's configured TTS — Fish Audio, **free model only** (`s2.1-pro-free`) through
   `copycat.fish_audio.FishClient` (cached, validated) — with voices that pass `copycat.cast_director.is_original_voice`
   (no character / actor / celebrity clones; the Naruto cast's character-named pins are NOT reused). Bracket cues only from
   `copycat.registers.VERIFIED_CUES`. Piper (`pipeline.voices`) is the offline fallback. Dry clips per line:
   `generated/audio/dry/s01_narrator.wav` …, plus a timing report.
4. **Timing** (`timing.py`): real clip lengths → derived render manifest (`generated/render_manifest.json`); shot
   boundaries move locally, comedic pauses are added where the script asks (potato reveal, girlfriend plea, dad's
   explosion). Target 40–47 s. `episode.json` is never edited.
5. **Mouth cues** (`mouth.py`): per-line dry PCM → 40 ms RMS → per-clip normalisation → silence gate → hysteresis
   thresholds (≈0.12 / 0.48) → ≥2-frame dwell → JSON cue array per frame. Manual overrides per line. Inner monologue,
   off-screen and listener lines never animate. Missing cues → CLOSED.
6. **Picture** (`render.py`, `fx.py`, `scenes/<id>.py`): deterministic Python/OpenCV frame compositor in the Naruto
   compositor's style, reusing `copycat.scene` (premultiplied `Sprite` warps, `defringe`, `light_wrap`, `rim_light`),
   `copycat.vfx` / `vfx_motion` ideas (flash, speed lines, shake envelope) and piping frames to FFmpeg. New: a
   `TalkingSprite` (pose + mouth overlay under one parent transform), a table-occlusion foreground, and the comedy FX
   kit (speed lines, sweat drop, anger/exclamation marks, impact frames, freeze-frame, confidence meter, phone chat,
   boss result card).
7. **Captions** (`captions.py`): word timing from the Naruto engine's forced aligner (`copycat.words`, NeMo CTC) when
   available, else syllable estimates; 2-line max phrase pages in the central safe band (away from the bottom 20 % and
   right-side controls), off-white heavy type, accent colour on the key word only. Rendered as a separate layer, so a
   clean (caption-free) version is one flag away. SRT + VTT exported.
8. **Audio** (`audio.py`): dialogue lanes + original SFX (`copycat.sfx`, `copycat.sound_design`) + sparse original
   taiko score (`copycat.score_jp`), ducked under speech, silence before dad's shout; mastered with the Naruto engine's
   `true_peak_limit` + two-pass loudnorm to −15 LUFS (inside the requested −14…−16 band), ≤ −1 dBTP.
9. **Review gate**: mouth QA clip → 540×960 draft → contact sheets and stills inspected → fixes → 1080×1920 final →
   `copycat.qa_verify`-style checks (ffprobe, decode, black frames, silence, loudness).

## What was reused vs added (Naruto What-If engine, branch `ccr-3c48c771-jp052b`, fast-forwarded into this branch)

| Need | Reused unchanged | Added in `copycat/reddit_anime/` |
|---|---|---|
| TTS | `fish_audio.FishClient` (cache, free model), `cast_director.is_original_voice`, `registers.VERIFIED_CUES`, `voicecast` (silence compression, edge trim, Piper `_tts_raw`), `pipeline.voices.APPROVED` | `voice.py` (audition → fit score → pinned cast → dry clips + report), `piper_voice.py` |
| Word timing | `words` (NeMo CTC forced aligner) | `timing.py` (real clip lengths → render manifest, comedic pauses) |
| Sprites / warps | `scene.Sprite`, `scene.defringe` | `render.py` (`Asset`, 2× hi-res upscale, `TalkingSprite`, bitten potato, opponent silhouette, parallel FFmpeg segments) |
| Mouths | — | `rig.py` (clean bases + CLOSED/HALF/WIDE overlays), `mouth.py` (RMS hysteresis cues, `CueTrack`) |
| FX | `fonts` | `fx.py` (speed lines, streaks, shake, impact frames, freeze grade, sweat/anger/marks, gloom lines, slam text, confidence meter, phone + bubbles) |
| Captions | — | `captions.py` (≤ 6-word pages, ≤ 2 lines, accent word, labels, SRT/VTT) |
| Sound | `sfx` (whoosh, bass_drop, card_boom, stamp_thunk, reverb), `score_jp` (taiko, koto, brass, strings, cues), `audio_drama` (`true_peak_limit`, `loudnorm_two_pass`, `write_wav`) | `audio.py` (crunch, pop, ding, scratch, gliss, drip, room tone, victory sting, koto pluck bed, ducking, dead air) |
| Delivery | — | `build.py` (mux + faststart, clean / preview / cover / contact sheet / SRT / VTT / QA clip, ffprobe + decode + black + silence + loudness checks, rights block) |

Nothing outside `copycat/reddit_anime/` was modified. The Naruto branch itself was only read (never pushed to).

## Episode ingestion format

```
reddit-anime/episodes/<id>/
  episode.json            # authoritative kit timeline: episodeId, title, format, source{original, repost, status}, hook,
                          #   assets{key: path}, shots[{id, start, end, speaker, line, performance, asset, sfx, ...}]
  SCRIPT.md, README.md, CLAUDE_CODE_PROMPT.md, rig/mouth_calibration.json, assets/*.png   (immutable)
  production.json         # direction added by us: labels, roles + pinned cast (voice ids), per-line spoken text / cues /
                          #   speed / post_fx, rig params per pose, timing pauses (with reasons), lipsync map, caption
                          #   accent / label / italic / y
  generated/              # derived, reproducible: rig/<pose>/{base,closed,half,wide,mask,qa}.png + rig.json,
                          #   audio/dry/<sid>_<speaker>.wav, voice_report.json, render_manifest.json, mouth_cues.json,
                          #   timing_report.md, audio/{dialogue,sfx,music,room,premaster,mix}.wav + mix_report.json
```
The kit lives under `reddit-anime/`, NOT `episodes/`, because the Hidden World pipeline auto-discovers `episodes/*/episode.json`.
Per-episode composition is a module `copycat/reddit_anime/scenes/<id with _>.py` exposing `Context(ep, manifest, assets)` and
`frame(canvas, ctx, frame_index, t)`; every beat is keyed to aligned word times, so re-voicing re-times the picture.

`mouth_cues.json`: `{fps, method, params, lines: {sid: {speaker, pose, start_frame, states: "0122110…", overrides: [{from, to,
state}]}}}` — one character per frame (0 CLOSED, 1 HALF, 2 WIDE). Anything not covered → CLOSED.

## Pilot result (potato-001)

46.33 s, 1390 frames, H.264 High yuv420p 1080×1920 30 fps + AAC 48 kHz stereo, faststart; −15.0 LUFS integrated, −1.1 dBTP;
no black frames; one deliberate 0.32 s silence (dead air before the dad's shout). Mouth rigs for boy (two poses), girl and
dad; narrator and mum are off-screen. Outputs land in `out/` (gitignored); the kit and its generated assets stay local until
the rights status allows publication.

## Run
```bash
python -m copycat.reddit_anime.rig     potato-001          # mouth rigs + QA sheet
python -m copycat.reddit_anime.voice   potato-001 synth    # dry clips (Fish free model; --piper = offline fallback)
python -m copycat.reddit_anime.timing  potato-001          # render manifest, mouth cues, timing report
python -m copycat.reddit_anime.audio   potato-001          # soundtrack only
python -m copycat.reddit_anime.build   potato-001 --qa     # 4 s mouth QA clip
python -m copycat.reddit_anime.build   potato-001 --draft  # 540x960 preview
python -m copycat.reddit_anime.build   potato-001          # 1080x1920 final + captions + deliverables
python -m pytest tests/test_reddit_anime.py
```

## V2 (potato-001-v2): from slideshow to a limited-animation episode

V1 is the baseline and is still built unchanged by `build potato-001`. Its audio path is byte-identical (the hashes of the premaster, SFX and music match). V2 is a separate episode (`episodes/potato-001-v2`) with its own scene module (`scenes/potato_001_v2.py`). It reuses the same compositor, captions, Fish free-model voices, NumPy SFX/music and FFmpeg pipeline. The engine was not rebuilt; the new behaviour lives in three additive layers.

### 1. `anim.py`: limited-animation layer (reusable)
| helper | what it does | notes |
|---|---|---|
| `held(t, n)` | quantises time to holds on twos or threes | every motion goes through it, so the cut reads as cel animation, not floaty tweening |
| `breathe(t, amp≈0.4 %, period, on=3)` | stepped torso Y-scale only | no bobbing of the whole sprite |
| `blinks(t, seed)` | deterministic blink track: half, closed, closed, half; with occasional doubles | seeded per character, so re-renders match |
| `EyeRig` / `_eyelid` | paints eyelids over the eye boxes of a base sprite | uses skin colour sampled from the eye interior, with one tapered lid line; only for sprites whose eyes are open (not on closed-eye or crying sprites) |
| `accent(t, t0)` | anticipation (squash back) → snap → settle | use on the first stressed word of a line |
| `recoil(t, t0)` | reaction push-back and tilt | for being shouted at |
| `tremble(f, amp, every=2)` | stepped embarrassment or fear shake | random offsets on every 2nd frame, never sinusoidal |
| `Puppet` / `Pose` | one call draws base, blink, mouth, breath and transforms | the pose gives scale, the face anchor and the torso line for table occlusion |
| `aura`, `glow_asset`, `eye_glow`, `embers`, `shadow_top` | villain power-up FX driven by one intensity `k` | ramp `k` per stressed word ("OUT! OF! MY! HOUSE!") |

**Rule of thumb:** characters are still between beats and move only on accents. Never add continuous sin-wave bobbing.

### 2. Mouth timing v2 (`production.mouth_method = "v2"`)
Cues still come from each line's **own dry track** (never the mix). `mouth.articulate` adds syllable closures: when the short-window RMS falls below 0.62× the neighbouring peaks inside an open run, the mouth steps down one state for one frame. `mouth_lead_frames` (default 1) then opens the mouth a frame before the sound, which is the standard animation lead. The mouth stays three-state.

### 3. Scene-owned sound design (`sound_plan(ctx, L)`)
A scene module can return `{sfx, music, rooms, dead_air}` with times taken from manifest word timings. `audio.build` then mixes from that plan; scenes without one fall back to the V1 plan. This lets comedy silence (the freeze beat, `dead_air`) and impact sounds land exactly on the words. New procedural SFX: `clink`, `wobble`, `sting`, `rumble`, `power_charge`.

### Staging vocabulary used in V2 (all from existing sprites)
VS cold open with the hook text · boss reveal · two-shot with the potato in the foreground and the table strip occluding the torsos (contact shadows) · whip pan · over-the-shoulder shots (a blurred, darkened foreground character via `blurred_pose`) · extreme eye close-up (crop at about 4–5× with a stepped punch-in) · freeze frame with the draining meter · low-angle villain with an anger mark · impact frame on the bite · pastel "food critic" backdrop · gloom lines · power-up with aura and embers · phone chat with bubbles keyed to words · result card. `zoom()` is applied before captions, so subtitles never scale.

The off-screen mother is a voice over a reaction shot. No production labels are shown (`caption_label: {}`).

### Reuse in the Naruto What-If engine
`anim.py` depends only on the `fx.Canvas`/`render.Asset` API that both modes share, so it can be copied as is. Port in this order:
1. `held`, `blinks` and `EyeRig`. These give the biggest "alive" gain for the least effort.
2. `accent` and `recoil` on shouted lines.
3. `aura`/`eye_glow` for power-ups, which suits that genre.
4. `sound_plan`, so fights get beat-locked SFX.

Do not merge into the Naruto branch; cherry-pick the file instead.

### V2 result
35.83 s (V1: 46.33 s) · 18 cuts (V1: ~8 holds) · −15.0 LUFS / −1.1 dBTP · no black segments · all Fish lines on the free model (credit unchanged).
