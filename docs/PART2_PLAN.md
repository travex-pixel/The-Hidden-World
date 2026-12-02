# Part 2 plan — two films (written 2026-12-02; NOT started: wait for the owner's "go")

Two finished Part 1 films exist: `releases/copycat/naruto-1000y-part1/` (69:11) and
`releases/copycat/naruto-sharingan-part1/` (69:45). Each gets a Part 2 of the same shape: four ~17-minute
segments joined into one ~70-minute video, same engine (`copycat/CONTRACT.md` sections 7–20), same house style
(`copycat/projects/naruto-sharingan-s1/brief.md`: "Voice of the script" and "House style — no AI tells").
Owner's one new requirement for Part 2: **more voice tone variation** (section 3).

## 1. Film A — What If Naruto Trained For 10,000 YEARS With Shadow Clones? (Part 2)

Projects `naruto-1000y-p2-s1..s4`. Counter "YEARS TRAINED", starts at 1,000 (gold), lands on **10,000**.
Arithmetic: 4,000 clones a day is 11 years a day; 9,000 more years takes about 820 days, which is the two and a half
years before the story's time-skip ends. So Part 2 covers the invasion's aftermath to the day Akatsuki moves.

State at the start (from Part 1): 1,000 years; the fox is a partner (the deal); he knows his parents; the Third is
alive; Zabuza and Haku are alive and owe him; Sasuke was never bitten; the Third gave him a three-pronged kunai; two
cloaked men are at the gate ("Then we are already late.").

- **s1 — The Men in the Cloaks (1,000 → 1,400).** Itachi and Kisame. Itachi puts him in Tsukuyomi for seventy-two
  hours; a mind that has lived a thousand years in eight months trains through it. Kisame's sword eats chakra and
  finds a jinchūriki with a fox who is on his side. Sasuke runs at Itachi anyway and is broken in one move.
  Cliffhanger: Jiraiya arrives, looks at the kunai, and says whose it was.
- **s2 — His Father's Jutsu (1,400 → 3,000).** Jiraiya and the search for Tsunade (to heal Lee; the Third is alive, so
  nobody needs a Fifth yet). The Flying Thunder God formula read by four thousand clones; the first jump. Orochimaru
  cannot use a bitten Sasuke, so he makes the offer in person; Sasuke, with forty sparring partners and a brother who
  ignored him, has to choose. Tragedy averted: Sasuke stays, on his own terms. Cliffhanger: Orochimaru takes someone else.
- **s3 — Sage (3,000 → 7,200).** Mount Myoboku. Clones gathering nature energy is how he fights Pain in the show; here
  he starts years early and a thousand clones sit still at once. A network of clones in every village finds the other
  jinchūriki; he warns Gaara himself. Cliffhanger: Akatsuki's list, and one name crossed out that should not be.
- **s4 — Ten Thousand (7,200 → 10,000).** Deidara and Sasori come for Gaara and find the Sand ready. The counter lands
  on 10,000 mid-battle. The village that ignored him sends for him. Cliffhanger: a man with ringed eyes: "Then I will go myself."

## 2. Film B — What If Naruto Had 1,000 SHARINGAN? (Part 2): The Mangekyo

Projects `naruto-sharingan-p2-s1..s4`. Counter "JUTSU COPIED", starts at 1,000 (gold), climbs to about 2,500; the big
on-screen moment is not a number this time but the eye changing shape (moment text "MANGEKYO").

State at the start (from Part 1): 1,000 jutsu copied; the eye is Shisui's, put there by Itachi; everyone has seen it;
Danzo has the other eye and wants this one; the fox lent chakra once, when asked instead of ordered; Sasuke was never
bitten and said "Teach me the Water Dragon"; Itachi at the gate: "Then I take it back."; the eye "has one more shape".

- **s1 — What He Did With It.** Itachi tests the boy he chose: genjutsu against the one eye that can answer it. He does
  not take it back ("Not yet."). Sasuke attacks and is broken while Naruto watches with an eye that records everything.
  Cliffhanger: Danzo, to the council: the eye has been used in front of the whole village; it is a village asset now.
- **s2 — The One Thing He Cannot Copy.** Jiraiya, the road, the search for Tsunade. The Rasengan has no hand seals: the
  first jutsu he has to EARN, and he nearly quits. Kabuto and Orochimaru; the eye copies a Sannin's fight and pays for it.
  Orochimaru's offer to Sasuke: "I can give you eyes he cannot copy."
- **s3 — That One's Yours.** Sasuke leaves. The Valley of the End. Naruto promised to keep the eye shut around the
  Chidori, and he keeps the promise while it is aimed at him. He loses his friend, and the eye changes shape.
- **s4 — Kotoamatsukami.** Shisui's Mangekyo can rewrite a mind. He could make Sasuke come home; he could make the fox
  kneel; Danzo knows exactly what it does and comes for the pair. Same spine as Part 1: he refuses, every time, and it
  costs him. The Third against Danzo for the last time. Ending: Sasuke gone by his own choice, Naruto leaving with
  Jiraiya, Itachi watching from a ridge: "He could have kept his friend. He did not. Shisui chose well."

Guard-rails for both: one change per film, everything else follows; never explain the Uchiha massacre's cause or name
the masked man; no word "canon"; state facts plainly; check `python -m copycat.tells` and `script_tools`.

## 3. Voice tone variation (the owner's note: the delivery is too even)

What exists: `copycat/delivery.py` (a per-role delivery layer: cue words, temperature, loudness contrast) and
`copycat/projects/naruto-whatif-ep01/DELIVERY_NOTES.md`. It is currently OFF for these films because an earlier version
hurt the narrator's pronunciation. Tested facts: short bracket cues are not read aloud but only nudge the voice; the
dependable levers are pace, sampling temperature, line-to-line loudness, and how the line is written.

Plan:
1. **Registers.** Every beat gets one of six registers in the script (`whisper`, `low`, `level`, `drive`, `shout`,
   `break`). The audio build maps a register to a verified cue, a per-line pace (0.94–1.08), a temperature (0.7–1.0) and
   a loudness offset (up to ±4 dB). Characters get the full range. The narrator gets three registers (hushed, drive,
   awe) through pace, level and cue only: temperature stays at 0.7 and name respelling stays off, which is what kept
   his pronunciation right.
2. **Written for contrast.** Per chapter: at least a fifth of beats `whisper`/`low`, at least a seventh `shout`/`break`,
   never three beats in a row in one register, and up to eight deliberate non-speech sounds per segment (a laugh, a
   sigh, a gasp). A validator enforces it.
3. **Best of three.** For the ~60 lines per segment that carry a payoff, synthesize three takes and keep the one whose
   measured pitch range and energy best match the register (`copycat/audition.py` has the measurements).
4. **Mix.** Less compression on dialogue, deeper music ducking under whispers, so the contrast survives.
5. **Owner's ear first.** Before any film is voiced: a two-minute A/B reel, the same twelve lines in the current
   delivery and the new one (narrator, Naruto, Sasuke, Kakashi, Kurama, Itachi). Voice the films only after the owner
   says the new one is better. No agent can listen, so this gate is not optional.
6. Voices to confirm on the same reel: the name-matched ones never judged by ear (Zabuza, Haku, Danzo, Orochimaru,
   Kabuto, Neji, Gaara, Kisame, Jiraiya) and new roles (Tsunade, Deidara, Sasori, Pain; search fish.audio by name).

## 4. Production order (per film; the two films can run side by side until rendering)

1. Bible (`brief.md`) from section 1 or 2 → four segment scripts in parallel → coordinator reads all four for
   continuity (parallel writers contradicted each other three times in Part 1) → validators.
2. Delivery work of section 3, the A/B reel, **owner approval**.
3. Frame scout for the new arcs (Tsunade search, Valley of the End, Mount Myoboku, Akatsuki) BEFORE picture planning.
   The fandom wiki is the only source and was nearly exhausted for Part 1; report thin scenes early so the scripts
   can lean on what exists. Film B: extend the red-eye library (`copycat/sharingan_edit.py`) and add a Mangekyo pattern.
4. Audio per segment → picture editor per segment → storyboard review by the coordinator BEFORE the first render →
   render → QA → 16-frame check of the master → join → 1080p copy under 400 MiB → thumbnails, title, description.

## 5. Lessons from Part 1 that cost time (read before editing picture)

- Frames that must never be used: nr_2317 (Sasuke as a small child), nr_0755 / nr_0728 (Sasuke with the curse mark),
  nr_0756 and nr_1193 (later-era Sasuke), nr_1141 (Kakashi's ANBU mask as a stand-in), nr_1502, nr_2379 uncropped,
  nr_0482, nr_1616, ns_0026, ns_0017, ns_0021, ns_0010, ns_0027. Clean young Sasuke: nr_1194, nr_1376, the right half
  of nr_0220, and the profile in nr_0874 (crop x 0.10, y 0.30, zoom 2.4, camera `slow_push`, `cam_amp` 0.2).
- A shot override's crop `x`/`y` are pan fractions of the free range (0 = left/top edge), not the centre of the window.
- An `ns_` frame and its `nr_` source count as the same frame for the reuse lock; a pin that breaks the lock is
  dropped silently and replaced, so read `rep['warnings']`. QA fails when one frame is used alone more than 4 times.
- The `eyes` crowd treatment only reads on dark frames. `wl.grid_faces` must sit inside `wl`.
- Disk: one segment needs about 0.3 GB audio, 0.5 GB render cache and 0.3 GB master; the joined film 1.1 GB plus 0.4 GB
  for the copy. Render one or two segments at a time, keep a segment's cache until its master has been checked, then
  delete it. Do not run a two-pass encode (its statistics file is 0.8 GB).
- Editors must wait for their own renders with one blocking command and report once, with the master and QA done.
- The join check reports "black frames" at each join when a segment opens on a chapter card; that is the card fading in.
