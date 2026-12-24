# Fish Audio as the narrator: what was checked, the options, the cost (2 December 2026)

The owner's note: Fish Audio "worked really well for my other vids", the Naruto series in this repository; can the
true-crime channel use it, and which narrators? Short answer: yes, on the same free model the Naruto series runs on,
at no API charge, with word timings for the captions. Seven clips are on the blind-test page, including the Naruto
narrator. Two things need the owner: the ears (which voice), and a choice between slightly longer Reels and slightly
shorter scripts, because every Fish voice reads slower than the current narrator.

## What the Naruto series already settled (branch `ccr-3c48c771-jp052b`, read, not merged)

| item | there |
|---|---|
| Client | `copycat/fish_audio.py`: `POST /v1/tts`, MP3, content-addressed cache |
| Model | `s2.1-pro-free` (falls back to it on a 402 from a paid model) |
| Narrator | **"alex"**, voice id `1d52151a55eb4878a997bd06e816b5f6`, picked by the owner in the Voice Casting Booth (29 Nov 2026), speed 1.0, temperature 0.7, no post-effects |
| Sampling | temperature 0.7, top_p 0.7, repetition_penalty 1.2, normalize on, language en |
| Pace | prosody speed 0.94–1.08 only: **1.12 flattens the pitch** (measured in Part 1) |
| Cues | one short bracket cue ahead of the line (`[excited]` is the narrator's default); measured as never spoken; effect on pitch about +1 semitone, close to noise |
| Writing | 8–16 words a sentence, staccato fragments, one stressed word; long sentences flatten to a drone |

This evaluation adopts all of it: `pipeline/tts_fish.py` defaults to the free model, the same sampling and the same
pace limits. The first pass of this test (paid model, clips sped up to 1.25×) broke the pace rule and was discarded.

## What was checked against the live service

A key for `api.fish.audio` is saved on the cloud environment as a network secret (the proxy attaches it; it never
enters this repo, a log or this process).

| question | finding |
|---|---|
| Word timings for captions? | Yes, on the free model too: `POST /v1/tts/with-timestamp` returns `alignment: [{"text", "start", "end"}]` per word. Captions stay word-anchored with no aligner. A bracket cue comes back as a zero-length token and is dropped. |
| Output for the mix | 44.1 kHz 16-bit mono WAV on request (Kokoro gives 24 kHz). |
| Cost | `s2.1-pro-free`: the API credit did not move across about 300 lines. Paid models (`s2.1-pro`, `s2-pro`): listed at US$15 per million bytes, about one cent a Reel; the discarded first pass cost $0.15 of the account's $1.00. |
| Speed of rendering | The free model is slow: about two minutes per 20-line clip (one Reel is about 11 lines, so about a minute). |
| Repeatable renders? | No seed: the same line can come back read slightly differently. Clips are cached by content hash, so a render repeats only while its cache is kept. Kokoro is deterministic; this is a real trade. |
| The account | Free plan, no top-up. |

Not checked: Fish's own documentation and terms pages are not reachable from this environment's network, so the
licence note below comes from search results, not the pages themselves.

## Narrator options

| voice | what it is | id |
|---|---|---|
| **alex** | the Naruto narrator; a community voice (calm, clear, storytelling), origin of its reference audio unknown | `1d52151a55eb4878a997bd06e816b5f6` |
| Mason | Fish's own designed voice: young American, brisk, confident | `02e950ce577d4f008a2dfb4782789a3a` |
| Sawyer | designed: natural American, narration and conversation | `fa4c9eb3dccc4806b382b40d61c6b10a` |
| Adrian | designed: deep, slow, serious storyteller (Fish's most used narrator) | `bf322df2096a46f18c579d0baa36f41d` |
| Richard | designed: British storyteller | `fbc1029c018041d4b17f2c1e57222dff` |

Set aside after the first pass (flattest and slowest by measurement): Ethan (documentary) and Gareth (Australian).
Not candidates: the library's clones of real people and of other shows' characters. The Naruto series uses character
voices because it is a Naruto series; a true-crime narrator has no such reason.

## The test

`python3 -m pipeline.voice_test --fish` renders the October passage (Case Files 98 and 97, twenty lines) line by
line, as production would send it, with the directed plan's tempo and pauses and the production voice chain, next to
the current narrator (Kokoro `am_fenrir`, directed). alex appears twice: with the `[excited]` cue he carries in the
Naruto series, and plain. Clips are blinded A–G in `out/voice_test_fish/review.html`; the key is in `KEY.json`.

Each Fish clip is paced toward the current narrator's length, capped at 1.08×. All hit the cap.

Measured, not listened (`out/voice_test_fish/stats.json`). Pitch spread is the 10th-to-90th-percentile range of the
voice's fundamental; WER is the small speech recogniser's word error rate on the clip (lower is clearer).

| narrator | pitch spread (semitones) | length at 1.08× | against current | a 30-s Reel becomes | recogniser WER |
|---|---|---|---|---|---|
| Fish Richard | 13.1 | 72.9 s | +27 % | about 38 s | 0.10 |
| Kokoro `am_fenrir` (current) | 12.3 | 57.5 s | – | 30 s | 0.17 |
| Fish Sawyer | 10.6 | 65.0 s | +13 % | about 34 s | 0.08 |
| Fish Mason | 9.9 | 60.7 s | +6 % | about 32 s | 0.08 |
| Fish alex, `[excited]` (as in Naruto) | 8.6 | 68.4 s | +19 % | about 35.5 s | 0.09 |
| Fish alex, plain | 7.7 | 68.1 s | +18 % | about 35.5 s | 0.06 |
| Fish Adrian | 7.4 | 74.5 s | +29 % | about 39 s | 0.08 |

Reading: every Fish clip is clearer to the recogniser than the current narrator (the current voice drops "duvets"
and "pallets", which are not in its lexicon). On pitch range only Richard beats the current narrator; the cue adds
about a semitone to alex, as the Naruto notes predicted. The numbers do not measure what the owner heard in the Naruto
videos, timbre and naturalness; that is what the blind page is for.

**The length is the real cost.** The engine caps a Reel at 35.5 s and the best completion has come from 28–30 s cuts.
With alex, today's 63–72 word scripts land on the cap; to stay near 30 s a script drops to about 55–60 words. Mason is
the only voice that fits today's scripts as they are.

(That estimate came from this test's reading passage. In the engine the cost turned out smaller, 63–69 words for
29–32 s; see "What was built on that verdict" below, which is the figure to write to.)

## The licence note

Both series would run on the Free plan. Search results on Fish's terms conflict (review sites quote "internal,
personal and non-commercial" for unpaid users; the plan page is reported to list commercial use on the free card), and
the official pages could not be read from here. It is the same position the Naruto series is already in; worth one
read of fish.audio's terms by the owner. Instagram's AI label applies either way.

## The owner's blind verdict (2 December 2026)

**Clip B: alex with the `[excited]` cue**, the Naruto narrator exactly as that series uses him. It is the Case Files
narrator from here on.

## Correction, 3 December 2026: the current narrator's clip in this test was faulty

The Kokoro clip in the blind test (clip D) and its row in the table (57.5 s, 17 % word errors) were made on a rebuilt
container that had installed sherpa-onnx 2.0.3, which silently skips every word missing from Kokoro's lexicon
("smugglers", "arrested", "comments"). So clip D had words missing and its figures are too short and too error-prone;
the Fish clips were not affected. The engine is now pinned to 1.13.8 (`requirements.txt`; `pipeline/kokoro.py` refuses
2.x), which reproduces the posted Reels' lengths exactly. The owner's pick was by ear between Fish voices and a faulty
Kokoro clip, so the comparison against Kokoro should be re-listened before it is treated as settled.

## What was built on that verdict

`--tts fish` on `pipeline.build` and `produce.py`, and `"provider": "fish"` in a slate's narrator profile
(`docs/TTS_PROVIDERS.md` has the details): alex on the free model, pace held inside 0.94–1.08, captions from Fish's
word timings repaired against the audio, and a best-of-three hook chosen by masked hearability. In the engine, with
its tighter pauses, the length cost is smaller than this test predicted: the same scripts run 6–12 % longer, not
18 %. Measured on Case Files 107, 108 and 109 (72, 68 and 70 words in 33.1, 31.7 and 32.4 s) alex reads
2.16 words a second with the engine's pauses, so a 29–32 s Reel wants about 65 words (63–69).

Sample: Case File 109 rebuilt with `--tts fish` (for the owner's ears only; the posted version keeps its record and
the sample is not a release). What the gate said about it:

| Check | Result |
|---|---|
| Picture, sound and file (media) | pass |
| Loudness | pass: −14.0 LUFS, true peak −2.0 dB |
| Words heard back from the finished mix | pass: 4.2 % word errors |
| Captions against the voice | on the word in the five frames checked |
| Length | 32.4 s (the posted version is 30.3 s) |
| `hook_line_done_by_2_6s` | **fail**: the hook ends at 2.75 s |
| `headline_gotcha_by_9s` | **fail**: the turn starts at 9.76 s |
| `person_turn_by_12s` | **fail**: the person beat starts at 13.86 s |

The three failures are one cause: the script was written to the old narrator's pace, and alex reads it about 7 %
slower, so every beat lands later. The voice is not the fault and the gates should not move. A script for alex needs:

- about 65 words in total (63–69), against the 68–72 these three used;
- a hook of 7 words or fewer, so it ends by 2.6 s (109's has 8 and ends at 2.75 s);
- no more than 18 words before the gotcha line (109 has 21) and no more than 24 before the person beat (109 has 28).

These limits are worked out from this one render's timings, not yet proven by a passing build.

Case File 108's hook fails the hearability check in this voice and 107 runs 33.1 s. Both are the same lesson: the
word budget and the hook check are per voice.

The Naruto branch has its own client (`copycat/fish_audio.py`); if the branches are ever merged, one should go.
