# Fish Audio as the narrator: what was checked, the options, the cost (2 December 2026)

The owner's note: Fish Audio "worked really well for my other vids"; can the channel use it, and which narrators?
Short answer: yes, it plugs in cleanly, it costs about one US cent a Reel, and six candidate narrators are rendered
on the blind-test page. Two things need the owner: the ears (which voice), and the licence (the account behind the
key is on the Free plan).

## What was checked against the live service

A key for `api.fish.audio` is saved on the cloud environment as a network secret (the proxy attaches it; it never
enters this repo, a log or this process). With it:

| question | finding |
|---|---|
| Does the API work from here? | Yes. `POST /v1/tts` and `POST /v1/tts/with-timestamp` both answer on models `s2.1-pro` and `s2-pro`. |
| Word timings for captions? | Yes: `/v1/tts/with-timestamp` returns `alignment: [{"text", "start", "end"}]` per word, in seconds. Captions can be word-anchored as they are now, with no aligner. |
| Output quality for the mix | 44.1 kHz 16-bit mono WAV on request (Kokoro gives 24 kHz). |
| Pace control | `prosody.speed` 0.5–2.0 per request, so the engine's per-line tempo carries over. |
| Emotion control | The S2 family takes square-bracket cues in the text (`[excited]`, `[whisper]`), per Fish's docs as reported by search; not tested here, and not needed for the test below. |
| Repeatable renders? | No seed: the same line can come back read slightly differently. Clips are cached by content hash, so a render repeats only while its cache is kept. Kokoro is deterministic; this is a real trade. |
| The account | Free plan, US$1.00 of API credit, no top-up yet. |

Not checked: Fish's own documentation and terms pages (`docs.fish.audio`, `fish.audio`) are not reachable from this
environment's network, so pricing and licence statements below come from search results, not the pages themselves.

## Narrator options

Fish's public library is mostly clones of real people and characters (game announcers, YouTubers, public figures).
None of those are candidates: the channel does not copy another creator's or a real person's voice. The candidates are
Fish's own **designed** voices (author "Fish Official", `source: voice_design`), English, male:

| voice | Fish's description | id |
|---|---|---|
| Mason | young American, brisk, confident, clear | `02e950ce577d4f008a2dfb4782789a3a` |
| Sawyer | natural American, narration and conversation | `fa4c9eb3dccc4806b382b40d61c6b10a` |
| Adrian | deep, slow, measured, serious, storytelling (Fish's most used narrator) | `bf322df2096a46f18c579d0baa36f41d` |
| Ethan | clear, calm, authoritative, documentary | `536d3a5e000945adb7038665781a4aca` |
| Richard | British, storytelling and narration | `fbc1029c018041d4b17f2c1e57222dff` |
| Gareth | Australian, deep, authoritative, storytelling | `e58a6b7e06f048d0b83836d55d226b90` |

Others on file if none of these lands: Caleb and Waylon (warm American storytellers), Horror Narrator (gravelly),
George (older American narrator), James (young British).

## The test

`python3 -m pipeline.voice_test --fish` renders the same passage as the October test (Case Files 98 and 97, twenty
lines) line by line, as production would send it, with the directed plan's tempo and pauses and the production voice
chain, next to the current narrator (Kokoro `am_fenrir`, directed). Clips are blinded A–G in
`out/voice_test_fish/review.html`; the key is in `KEY.json`, which the page does not load.

**Fish voices read slower.** At natural pace the passage runs 64–80 s against 57.5 s for the current narrator, which
would turn a 30-second Reel into 34–42 s. The clips on the page are therefore sped up to match the current length,
capped at 1.25× (past that a voice sounds hurried). Mason needs 1.15×; the rest hit the cap and three still run long.

Measured, not listened (`out/voice_test_fish/stats.json`). Pitch spread is the 10th-to-90th-percentile range of the
voice's fundamental; WER is the small speech recogniser's word error rate on the clip (lower is clearer).

| narrator | pitch spread (semitones) | rate variation | natural length | pace used | length on the page | recogniser WER |
|---|---|---|---|---|---|---|
| Fish Richard | 13.0 | 0.24 | 77.6 s | 1.25× | 65.4 s | 0.07 |
| Kokoro `am_fenrir` (current) | 12.3 | 0.19 | 57.5 s | – | 57.5 s | 0.17 |
| Fish Mason | 9.6 | 0.19 | 64.1 s | 1.15× | 58.1 s | 0.06 |
| Fish Sawyer | 9.6 | 0.21 | 70.7 s | 1.25× | 58.8 s | 0.11 |
| Fish Adrian | 7.5 | 0.27 | 79.6 s | 1.25× | 67.2 s | 0.08 |
| Fish Ethan | 6.2 | 0.21 | 69.5 s | 1.25× | 58.7 s | 0.08 |
| Fish Gareth | 5.5 | 0.23 | 75.4 s | 1.25× | 63.8 s | 0.08 |

Reading: every Fish voice is clearer to the recogniser than the current narrator (0.06–0.11 against 0.17; the
current voice drops "duvets" and "pallets", which are not in its lexicon). On pitch range, the proxy that separated
the voices in October, only Richard beats the current narrator; Mason and Sawyer sit in the conversational band;
Adrian, Ethan and Gareth are deep and flat by this measure, which is what "measured" narrators are. The numbers do not
measure what the owner heard in the other videos: timbre and naturalness. That is what the blind page is for.

**Measured pick: Mason** (the least speed-up, the clearest, a young American voice for an audience that is men
18–34, US first). **Richard** if a British read suits the UK cases, at the cost of a longer Reel or a tighter script.

## Cost

Billed per UTF-8 byte of text sent; the listed price is US$15 per million bytes for the S2 family. A Reel is about
700 bytes, so **about one cent a Reel**, about 30 cents a month at one a day. This test: 2 runs × 6 voices × 813 bytes
plus a few probe lines moved the balance from $1.00 to $0.87. Edits re-send only changed lines.

## The licence question (the owner's call before a Fish-voiced Reel is posted)

The account is on the **Free** plan. Search results on Fish's terms conflict: review sites quote the terms as
limiting unpaid users to "internal, personal and non-commercial" use, while the plan page is reported to list
commercial use on the free card. The official pages could not be read from here. A monetised or brand channel should
not rest on that: read fish.audio's terms, or move to a paid plan (reported at about US$11 a month for Plus, with
commercial rights) or confirm that topped-up API credit carries them. Instagram's AI label applies either way.

## What is built, and what is not

Built: `pipeline/tts_fish.py` (client: speech with word timings, voice list, credit balance, content-hash cache,
clear errors; key from `FISH_API_KEY` or the environment's proxy only), the `--fish` mode of
`pipeline/voice_test.py`, and `tests/test_tts_fish.py`.

Not built until a voice is chosen: the `fish` provider in `pipeline/narrate.py` (captions from Fish's word timings, a
per-voice pace, `--tts fish` on `produce.py`), about an hour's work, and a decision on script length: either keep the
1.15–1.25× pace or cut scripts by about 10 % so the voice can breathe.
