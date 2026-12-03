# Part 3 strategy — two films, built the MrBeast way (written 2026-12-03; NOT started: wait for the owner's "go")

Planner: Fable. Executor after "go": Opus agents. Read `docs/PART2_PLAN.md` section 5 and section 9 below before touching picture.

**Thesis.** Parts 1 and 2 are good stories told at a novelist's pace. Part 3 keeps the stories and rebuilds the *delivery*
around the only three numbers YouTube pays for: click-through rate, average view duration, average view percentage. Every
decision below is there to move one of those three. Two films:

- **Film A — "What If Naruto Trained For 100,000 YEARS? (100,000 Clones vs PAIN)"**
- **Film B — "What If Naruto Had 1,000 IZANAGI? (He Can't Die)"**

---

## 1. Diagnosis: what Parts 1–2 get wrong by this standard (measured in our own files)

| Problem | Evidence | Costs us |
|---|---|---|
| The promise in the title does not pay inside the first minute | Part 2's counter first ticks at **4:40** (10,000 YEARS) and **5:10** (SHARINGAN); the first sentence alone lasts 6–8 s | first-minute drop-off, the biggest loss on any video |
| Titles need the viewer to have seen the earlier part | both Part 2 titles are the Part 1 title plus "(Part 2)" | click-through from everyone who is not already a fan |
| Too few spikes | 2–4 counter ticks per 17-minute segment: one every ~5 minutes | mid-video sag |
| Captions are static two-line blocks | `CaptionPainter` draws whole lines | attention on phones, where most views are |
| Music is a numpy synthesiser | `copycat/music.py`: "procedural underscore, numpy only" | the film sounds cheaper than it looks |
| Stand-in frames at the biggest moments | Chidori vs Rasengan was two statues and a glow; no Sasuke standing over Naruto; no rooftop clones | the payoff shot is the one that gets clipped and shared |
| The ending fades to black | no end-screen scene, no next-video hand-off | session time, the Part N+1 click |
| No Shorts, no feedback loop | `copycat/shorts.py` exists and is unused for these films; no analytics have come back to the plan | free reach; flying blind |

## 2. The Beast spec (ten rules; a validator enforces the countable ones before any audio is voiced)

The structure follows the leaked MrBeast production handbook as reported (first minute; minutes 1–3; 3–6; the back half;
the three metrics). It is an unverified leak; the rules stand on their own logic.

1. **Packaging first.** Title and thumbnail are chosen BEFORE the script. If the idea cannot be said in eight words and
   drawn in one image, the idea changes, not the title.
2. **0:00–0:05 matches the click.** The first shot is the thumbnail image itself; the first sentence is the title as a
   statement, 12 words or fewer.
3. **0:05–0:30 is a flash-forward.** The single most insane 15 seconds of the film, shown first, with the counter already
   at its final value, then "…but first".
4. **0:30–1:00 is the ladder.** Three promises, smallest to biggest, the last one being what the thumbnail shows. The
   counter ticks for the first time before **1:15**.
5. **Minutes 1–3: progression.** At least six different places or beats, a cut every 2.5 s or faster, the first win by 2:00.
6. **A spike every three minutes, no exceptions.** A spike is a counter tick, a reveal, a fight starting, a death averted
   or a line someone will quote. The validator builds a spike map and fails any 3:30 window without one. At least six
   ticks per segment.
7. **Two loops always open.** A written ledger of questions asked and where each is answered. Never fewer than two
   unanswered. The end payoff is re-teased three times in the body.
8. **The midpoint is the second-biggest moment of the film** (minute 33–37), not a breather.
9. **End on the payoff.** The last payoff lands inside the final 90 seconds; the next-part hook is one line; the last 15
   seconds are a designed end scene with room for two end-screen cards. No fade to nothing.
10. **Simple words.** Average sentence 12 words or fewer, a ten-year-old can follow every line, no recap, no "previously".
    Chapter names are hooks too ("He Counted 259,200 Seconds", not "Seventy-Two Hours"): they show on the scrub bar and in search.

House style from Part 2 still applies (no "canon", the tells checker, registers, three viewer addresses).

## 3. Packaging (done first; the owner picks)

**Titles must stand alone.** The part number moves to the end or into the thumbnail corner. Opus generates 20 titles per
film and scores them on: one absolute claim, one number, eight words or fewer, readable by a non-fan, true to the film.
Starting shortlist:

Film A
1. **What If Naruto Trained For 100,000 YEARS? (100,000 Clones vs PAIN)** ← recommended
2. 100,000 Narutos vs PAIN
3. Naruto Had 100,000 Years To Prepare For Pain. Nobody Died.
4. What If Naruto Saved Jiraiya AND Itachi? (100,000 Years Trained)

Film B
1. **What If Naruto Had 1,000 IZANAGI? (He Can't Die)** ← recommended
2. Naruto Copied IZANAGI With 1,000 Sharingan
3. Naruto Can Die 1,000 Times. Watch Him Spend Them.
4. What If Naruto Stole Danzo's Sharingan Arm?

**Thumbnails.** Five concepts per film, three built, tested three at a time in Test & Compare. Rules: one face at 40 % of
the frame or more with an extreme expression, four words or fewer, one number, one glowing focal point, and the counter
badge in the corner as the series mark. Concepts:
- A1 a sea of Narutos facing six black silhouettes with ringed eyes: "100,000 vs PAIN". A2 Jiraiya alive, Naruto's hand on his
  shoulder, Pain behind: "HE SAVED HIM". A3 the gold badge "100,000" over a crater with a tiny Naruto: "NOBODY DIED".
- B1 Naruto's red eye cracking to white, a big countdown "1 LEFT". B2 Danzo's arm of ten Sharingan against Naruto's eye: "HE
  COPIED IZANAGI". B3 Naruto run through and grinning: "DIES 1,000 TIMES".

Re-title Part 2 the same way if it is not yet published, or as a title test if it is (section 7).

## 4. Film A — 100,000 YEARS

**Promise ladder (spoken at 0:30):** Jiraiya walks out of the Rain alive. Pain flattens the Leaf and nobody dies. Itachi comes
home. And a hundred thousand Narutos take the field.

**The number is honest.** Sage Mode refills chakra and, from segment 3, the fox gives everything (in the show that is enough
to cloak an army of eighty thousand).

| Segment | Story time | Clones a day | Years a day | Counter |
|---|---|---|---|---|
| s1 | 3 months | 10,000 | 27 | 10,000 → 12,500 |
| s2 | 2 months | 20,000 | 55 | 12,500 → 15,800 |
| s3 | 4 months | 100,000 | 274 | 15,800 → 48,700 |
| s4 | 6 months | 100,000 | 274 | 48,700 → **100,000** (the moment, on the first day of the war) |

Six or more ticks per segment; a thin progress bar under the badge fills toward 100,000 for the whole film.

- **s1 — THE MAN WITH SIX BODIES.** Opens on the thumbnail: a hundred thousand Narutos and six figures on a hill, then back
  to "Then I will go myself." Jiraiya goes into the Rain, as in the show, where he dies. Here two thousand clones are
  already in the pipes. They crack the trick the show takes a death to learn (six bodies, one man in a tower) and Naruto
  pulls his teacher out on a Flying Thunder God mark hidden in his sandal. *Averted: Jiraiya lives.* Cliffhanger: Pain: "He marked
  the toad sage. Good. Now I know where the Leaf is listening." He marches.
- **s2 — ZERO.** A marked kunai on every doorframe in the village. Six Paths, six prepared answers (each one a 60-second
  win with a reaction). The Almighty Push still happens: the Leaf becomes a crater, and the roll call is zero, because
  twenty thousand clones jumped twenty thousand people out one second earlier. Naruto against the Deva Path, then the
  walk to Nagato and the question about peace, answered by someone who has lived fifteen thousand years. **Midpoint spike.**
  Cliffhanger: Nagato's last gift is a name: "The man in the mask calls himself Madara. He is lying."
- **s3 — THE BROTHERS.** The network finally finds what the village buried: why the Uchiha died and who gave the order (the
  guard-rail from Parts 1–2 is lifted here on purpose; this is the reveal). Naruto tells Sasuke the truth BEFORE the
  brothers fight. Itachi planned to die by Sasuke's hand; a hundred medical clones and Tsunade say no. *Averted: Itachi comes
  home.* The fox gives everything: a hundred thousand clones a day, 274 years every day. Cliffhanger: the masked man, watching:
  "Itachi lives. Then the plan changes."
- **s4 — ONE HUNDRED THOUSAND.** Running joke that pays off here: sixty thousand years of training, official rank: genin. The
  Five Kage Summit with the Third still in his chair, the masked man's declaration of war, a hundred thousand White Zetsu
  against a hundred thousand Narutos, and the counter landing on 100,000 as the armies meet. End scene / Part 4 hook, the
  masked man: "A hundred thousand years, all of it awake. I am going to give the whole world a dream. In a dream a second
  can last forever. How long could you train in there?" (Part 4: 1,000,000 YEARS, inside the Infinite Tsukuyomi.)

New voices: Nagato, Konan, the masked man, Sai is not needed. Frames: the Pain arc and the summit are among the best
covered arcs on the wiki; scout first (section 6, item 4 covers the gaps).

## 5. Film B — 1,000 IZANAGI

**The absurd, plausible engine.** Izanagi rewrites the user's own death as a dream; the price is that the eye goes blind.
It needs an Uchiha eye in a Senju-line body, which is why Danzo needed the First Hokage's cells. Naruto is the one person
alive with both by nature: an Uzumaki, with Shisui's eye. Danzo uses Izanagi ten times in one fight in front of an eye
that copies anything it sees. And a shadow clone's eye is a copy: a clone can cast Izanagi, burn out its copy, and pop.

**The cost that makes it a film.** Every Izanagi a clone casts takes a thousandth of the light out of the REAL eye. After a
thousand, Shisui's eye is blind for good, and its Mangekyo never comes back. So the on-screen device flips: the "JUTSU
COPIED" badge turns over at the Danzo fight (by minute 10) into **IZANAGI LEFT: 1,000**, and it only counts DOWN. A countdown
with a hero spending his own eye is the retention engine: every death averted is a visible price.

**The combo.** Substitution was the second jutsu he ever copied. Swap places with the person about to die, take the death,
deny it. He can die for anyone, a thousand times.

**Promise ladder:** He copies the one jutsu that cheats death. He dies for people who were supposed to die. He learns the
truth about Itachi in time. And he has one left when it matters.

- **s1 — TEN SHARINGAN.** Opens on the thumbnail (the eye cracking, "1 LEFT"), then the story picks up two and a half years after Part 2: he is
  fifteen (Shippuden-era frames: far more sharp close-ups, so the eye library is rebuilt in HD). Danzo, stripped of Root
  in Part 2, comes for Shisui's eye himself with ten Sharingan in his arm. He dies ten times and gets up ten times.
  Naruto's clones watch all ten. The badge flips. Danzo's dying confession plants the truth about Itachi. Naruto takes
  Shisui's other eye and does not put it in. Cliffhanger: Kakashi: "You know what that costs?" "Yeah. Everything, a thousandth at a time."
- **s2 — HE CAN'T DIE.** Hidan, the man who cannot die, against the boy who dies and says no. In the show Asuma dies here.
  *Averted: Asuma lives.* The first big spends, the count falling in tens, and the first time he feels the eye dim.
  Midpoint: Sasuke kills Orochimaru and goes hunting his brother; Naruto has to choose between the count and the chase.
- **s3 — THE TRUTH ABOUT ITACHI.** He reaches the brothers in time to say it out loud. Itachi explains Izanagi's real price and
  its answer, Izanami. This is the one death Izanagi cannot take: the illness is not a wound. Itachi dies as a brother, in
  Sasuke's arms, not by his hand. Sasuke's Mangekyo wakes from grief instead of hate. The count: about 400.
- **s4 — ONE LEFT.** The masked man comes for both of Shisui's eyes. He knows Izanagi too. Naruto and Sasuke fight side by
  side for the first time since the bridge, and the count burns from 400 to 1. The last Izanagi is spent swapping into a
  death meant for Sasuke. Zero. The eye goes white. End scene, the masked man: "An Uzumaki who burned out an Uchiha eye a
  thousand times. Do you know what grows back?" Nagato's ringed eyes, for one frame. (Part 4: the Rinnegan, the owner's
  very first question.)

New picture work: an HD eye library for fifteen-year-old Naruto, a "dimming" series of the eye (ten steps from red to
white), and the Izanagi effect itself: the shot rewinds, drains of colour and snaps back, with the count ticking down.
New voices: Sai, Hidan, Kakuzu, Asuma, Shikamaru (cast), the masked man.

The two films share no arc: A is Pain, the summit and the war; B is Danzo, the immortals and the Uchiha. They can be
released a week apart without eating each other.

## 6. Engine upgrades, in order of retention bought per hour of work

1. **Hook builder and spike-map validator** (rules 2–8 as code: `python -m copycat.beast check <project>`). Fails a script
   before it is voiced. Cheap, and it is the whole strategy.
2. **Counter 2.0.** Six or more ticks per segment, a progress bar under the badge, a "next: 20,000" label, and for film B
   a count-down mode with the badge flip. Each tick gets a riser and a hit.
3. **Kinetic captions.** Word-by-word highlight with a pop on CAPS words and the speaker's colour, timed from a speech
   aligner run on each clip (a Whisper build already works in this environment). Biggest single change to how the
   picture feels on a phone.
4. **Scene builder: real parts, new shots.** Cut real characters out of real frames (an anime matting model, or by hand as
   the thumbnails do) and stage them over real backgrounds with rain, dusk and light: Sasuke standing over Naruto, a
   hundred thousand clones on a plain, Naruto holding Jiraiya. Target: the 12–15 hero shots per film that were stand-ins.
   Still "edits of real images"; each one is labelled in the edit list.
5. **Motion.** Parallax on hero shots (foreground cut-out moving against its background), shake and flash on impacts,
   speed lines, a fractal zoom-out from one face to a hundred thousand for film A, the rewind effect for film B.
6. **Sound.** Replace the synthesiser score. Decision for the owner (section 10): licensed-free tracks dropped into a
   folder, or a rebuilt drum-and-brass engine. Either way: silence before every payoff, a riser into every tick.
7. **End scene** with end-screen safe zones, and **four Shorts per film** from `copycat/shorts.py` with the new captions:
   the flash-forward, the midpoint, one death averted, the cliffhanger.
8. Fixes found in Part 2 (section 9).

## 7. Launch plan

- One film per week. Shorts: one a day for four days starting the day before the film, each ending on "full movie on the channel".
- Thumbnail Test & Compare with three variants from hour zero; swap the title to the runner-up after 48 hours if click-through is under the channel's median.
- Playlists per series, Part N−1 on the end screen and in the first description line, a pinned question in the comments.
- After Part 3: a "FULL MOVIE" supercut per series (Parts 1–3 joined, about 3.5 hours). Joining is nearly free and long
  sessions are what the audience for this genre searches for.
- Later lever: Spanish and Portuguese dubs. The script, timing and voice pipeline make a dub mostly a re-voice; this genre is
  large in both languages. Not in Part 3's scope.

## 8. Production order and the owner's gates

1. **Gate 0 (now):** owner answers section 10 and says go.
2. Engine upgrades 1–3 and the mux fix, in parallel with: packaging sets for both films, both story bibles, frame scout for
   the new arcs, HD eye library, voice casting reel for new roles.
3. **Gate 1:** owner picks a title and a lead thumbnail concept per film (or says "you pick").
4. Scripts (four writers per film) → beast validator → continuity editor per film → registers and tells checks.
5. **Gate 2, the hook reel:** the first 90 seconds of each film fully rendered and sent. Nothing else is voiced or rendered
   until the owner says the openings hit. This is the cheapest possible test of the most expensive minute.
6. Audio → scene builder shots → picture editors (storyboard reviewed before any render) → QA → coordinator's frame check →
   join → 1080p copy → thumbnails, title, description, Shorts. Film A first, film B a step behind, as in Part 2.

## 9. Lessons from Part 2 for the executors (in addition to `docs/PART2_PLAN.md` section 5)

- Fix the mux BEFORE any render starts: the AAC encode overshoots true peak on some segments; add a limiter in
  `compositor.mux` (the file is part of the render-cache stamp, so changing it mid-run invalidates every cache).
- The mapper does not check a duo's own panels against the reuse lock, and QA's duo check ignores the exemptions it honours
  for stills; fix both or expect hand-work. Near-duplicate detection misses the same picture at two sizes.
- The punch-zoom camera freezes at the end of long shots (QA "frozen video"); cap its duration.
- `pgrep -fc copycat.compositor` counts other agents' wait loops; count distinct project names instead.
- Parallel writers contradict each other: the continuity editor per film is mandatory (it made ~40–50 fixes per film).
  `script.json` must keep `"revision": 2`.
- Work-in-progress commits by the coordinator swept up writers' drafts; agents must say when the on-disk file is final.
- Every agent uses a private scratch folder; the shared scratchpad lost files twice.
- Editors wait on renders with one blocking command and report once, with QA done and the cache kept until accepted.
- Frames that failed review this time: Orochimaru's later body (nr_1251, nr_1512), a bloodied Jiraiya used in calm scenes
  (nr_2560 and the Part 2 opening), Ebizo standing in for Gaara (nr_2464), nr_2355 mislabelled as Itachi and Kisame.
- Disk: clear each segment's cache and audio once accepted, and the previous film's per-segment masters after its join.

## 10. Decisions and inputs needed from the owner

1. **Analytics, if any of the four films are live:** click-through rate, average view duration and the retention graph for
   each. The plan above is built from the files, not from viewers; real drop-off points change the priorities.
2. **Music:** drop 8–12 licensed-free tracks into a folder (YouTube Audio Library is the safest for monetisation), or have
   the engine rebuilt. Tracks will sound better.
3. **Titles:** stand-alone titles as in section 3, or keep the "(Part N)" pattern.
4. **Gate 2 hook reels:** wanted (recommended), or run straight through.
