# 1,000 YEARS — a Naruto What-If · Part 1 bible (v3: rebuilt for the audience)

**Title:** What If Naruto Trained For 1,000 YEARS With Shadow Clones? (Part 1)
**Format:** one ~65-minute video built from four segments (`naruto-1000y-s1` … `s4`, ~16 min each),
full-cast audio drama over anime stills. Franchise `naruto`.

## Why v3 exists (read this first)

The first version of this story ("ONE MORE LINE") was a slow, wry paperwork comedy: one week of
story per 20 minutes, a rule that the hero never gets stronger, clone-bickering skits, an ironic
narrator. The channel owner's verdict: **not engaging.** The field data agrees (196 narrated Naruto
what-ifs scraped from YouTube search, Nov 2026): every top performer promises MORE — more power,
more knowledge, a relationship payoff — and states an absolute advantage in the title ("ALL their
memories", "1000 years", "every Mangekyo"). Time-dilation / massive-training premises and Kurama
partnerships both perform; 40–75 minute parts do best; numbered parts beat one-offs.

So v3 keeps the same true-to-the-show engine (every shadow clone returns its memories) and plays it the
way the audience wants it played: as an **earned power fantasy with a scoreboard.**

## The premise in one breath

In the show, a shadow clone returns everything it learned when it pops. Naruto is not told until he is
sixteen. One clone, one day of training = one extra day. A thousand clones = almost three YEARS of
training, every single day. On the night he steals the scroll, twelve-year-old Naruto reads the
warning under the hand seals — and starts counting.

## The scoreboard (signature device — it lives on screen, never in the narration)

A running on-screen odometer: **TOTAL TRAINING: N YEARS.** It ticks at the end of every chapter and
at big moments. It is the promise in the title, the proof of progress and the retention hook: the
viewer stays to watch it reach 1,000. Beat field: `"counter": {"years": N}` (the picture team
renders it; the sound team adds a rolling tick). Honest arithmetic — use exactly these numbers:

| Story time | Clones per day | Running total |
|---|---|---|
| Night one | 1, then 10 | 0 → first hours |
| Week 1 | 50 | **1 year** |
| Month 1 | 200 | **13 years** |
| Month 3 (after the deal with the fox) | 1,000 | **178 years** |
| Month 7 | 2,000 | **835 years** |
| Day of the Chunin final (month 8) | 2,000 | **1,000 years** — it rolls over DURING the invasion |

Rule that keeps tension alive: **the knowing comes back, the muscles do not.** He has centuries of
skill, chakra control and knowledge in a twelve-year-old body. He can out-think and out-technique
almost anyone; he cannot out-muscle a jonin, and every mass dispel costs him (the fox carries that
cost after the deal — which is why the deal matters). He wins by skill, preparation and numbers.
There are no on-screen stamps. A fact viewers might doubt is just stated as a fact, or compared once with "in the original story" (see House style below). The counter is drawn on screen from the `counter` field; the narrator never mentions it. Say the number as story ("Thirteen years of training. In one month.").

## What the audience came for (deliver every one, on purpose)

1. **Progression you can count.** A new capability, reveal or win at least every 60–90 seconds.
   Name it, show it used, move on. Never spend three minutes on one joke or one room.
2. **Reactions.** Every win is seen by someone whose opinion matters: Iruka, the Third, Kakashi,
   Sasuke, Zabuza, Neji, the crowd, the fox. Give them one stunned line or one beat of silence.
3. **Acknowledgement.** The boy the village ignored becomes the one it cannot ignore. Pay this off
   small (a shopkeeper who finally serves him) and huge (two thousand Narutos on the rooftops while
   the village is saved).
4. **Tragedies averted.** Zabuza and Haku live. Sasuke is never bitten. The Third survives.
   Each one is set up early and paid off loudly.
5. **Secrets early.** He learns who his parents were in the first quarter-hour and meets the fox
   as a partner, not a prisoner, by minute twenty.
6. **Momentum.** Eight months of story in sixty-five minutes. Skip travel, skip repetition, skip
   anything the viewer can assume.

## Voice of the script

- Third person, present tense, short declarative sentences a voice can hit: subject, verb, punch.
- Narrator carries ~65–70% of the words and drives; characters get the lines people will quote.
  No "he said". One speaker per beat.
- Sincere and propulsive. Awe, stakes, heart. Humour is seasoning: a line, never a skit. NO
  clone-bickering routines, no ironic asides about paperwork, no winking at the audience.
- Talk to the viewer exactly three times: the opening promise ("By the end of this, he'll have…"), one
  mid-video breath ("If you're still here at 178 years, you know what to do"), and the final tease.
- Numbers are the spice: days, clones, years, seconds. Specific beats vague every time.
- Every chapter ends on a hook line and a counter tick (silent: the number is said as story, the tick is drawn). Every segment ends on a cliffhanger.
- Performance: these voices come alive on exclamation marks, a single CAPS word for stress, short
  sentences, interjections, and bracket cues in the `direction` field. Follow
  `copycat/projects/naruto-whatif-ep01/DELIVERY_NOTES.md` if it exists when you write. Write lines
  to be ACTED — shouting, laughing, whispering, breaking — not read.
- Pace target ~165–175 spoken words per minute.

## House style — no AI tells

The channel owner's note on the first voiced segment: "Don't use words like Canon please. Sounds AI."
Write like one person who loves this series, telling it to a friend out loud, with energy: plain words,
concrete verbs, what happened and how people reacted. Never comment on the telling. Check every script with
`python -m copycat.tells <project> ...` (it exits non-zero over any cap below) and `python -m copycat.script_tools`.

- **Banned:** the word "canon" in any form, and any `stamp` field (the on-screen stamp says CANON). Say it as
  a fact, or at most twice per segment "in the original story" / "in the show", only where the comparison is
  the point ("In the show, the Third dies on that roof.").
- **Don't narrate the screen.** No "the counter in the corner", "rolls to", "on screen". The scoreboard is
  drawn from the `counter` field; say the number as story. At most one spoken "the count" per segment. No
  "this video", "Part One", "Part Two". The narrator talks to the viewer only in the segment 1 cold open, the
  one mid-story breath in segment 2, and the last tease in segment 4 ("next time").
- **Caps per segment:** "for the first time" 1; "nobody" 4 (keep the lonely ones); contrast pairs ("He doesn't
  X. He Ys.") 2; "Not X. Y." fragments 1; similes ("like a", "as if") 2, never the same image twice in the
  video; intensifiers (simply, exactly, actually, truly, quite, genuinely, very) 2; "a boy who" framing 1, use
  his name; aphorism or button closers ("That is the whole offer.", "Nobody has to.") 1, end scenes on an
  action or a line; lists of three fragments 1; "a very long time" 1 in the whole video.
- **No coy indirection.** Say "Sasuke looks at him differently", not "his face holds something that isn't
  contempt"; say "the fox opens one eye", not "something very large opens its eye".
- **Contract.** Narrator, Naruto, Iruka, Kakashi, Sakura, Sasuke, Tazuna, Anko, Jiraiya, Zabuza and the rest
  always contract (it's, doesn't, can't, he's). Only Kurama, Orochimaru, Hiruzen, Haku, Gaara and Kabuto may
  speak formally, uncontracted, as characterisation. Narration: at most 3 uncontracted forms per segment,
  each a deliberate hammer.
- **Rhythm.** Keep the punches, but let about a third of narrator beats run as one or two longer, flowing
  sentences. Vary how beats open (not all "Naruto", "Then", "He"); don't repeat a sentence shape in
  consecutive beats.
- **Avoid in narration:** in that moment, little did, what happens next, the truth is, it's worth, testament,
  somehow, of course, beat of silence, everything changes.
- **Insert hooks.** Paper-prop inserts reveal on phrases of the beat text ("Above it, Uzuki", "Exactly one name
  fits", "October tenth", "Authorized by the Fourth Hokage", ledger and report phrases). If a beat with an
  `insert` is reworded, keep those phrases or update the hook; the checker flags any that no longer appear.

## Part 1 outline (four segments)

### Segment 1 — `naruto-1000y-s1` — THE FIRST THIRTEEN YEARS (~16 min, 2,650–2,900 words)
- **Cold open (≤ 40 s).** The maths as a hook: one clone, one day. A thousand clones, three years.
  The fact that this is how the jutsu really works, and that he usually doesn't find out until he's
  sixteen. The question, then the promise: by the end he'll have mastered his father's jutsu, made a
  deal with the Nine-Tails, saved two people who were supposed to die, faced Orochimaru, and have a
  thousand years of training. Counter appears: 0 (drawn, never narrated).
- **Ch1 NIGHT ONE.** Forest, the scroll, the clone that trips, the scraped knee, the line he was
  about to skip. Experiment → ten clones reading the scroll at once. Mizuki, Iruka's shield, "He's
  Naruto Uzumaki of the Hidden Leaf", a thousand clones — and a thousand memories of the first
  person who ever chose him. Headband. He does not sleep; he trains. Hook: by sunrise he has done
  a week of work. (Reuse the best lines from the old Episode 1; cut the comedy.)
- **Ch2 YEAR ONE.** Week one, fifty clones a day. The cost (first mass dispel knocks him out for
  nineteen hours → batches of ten). What a year buys the dead last: perfect chakra control (leaf,
  tree, water), every Academy text, the taijutsu forms done ten thousand times. First reaction:
  Iruka at Ichiraku, stunned. First acknowledgement: small. **Counter: 1 year.**
- **Ch3 THIRTEEN YEARS.** Month one, two hundred a day. He empties the public library. The Third
  watches in the crystal ball and does the arithmetic; instead of stopping him he opens the
  Hokage's archive (keep it to a few beats — it is a door, not a setting). Sealing: the Uzumaki
  gift wakes up (storage seals, explosive tags, reading formulae like sheet music). In the archive
  he finds the roster with one name inked out between Uzuki and Yakushi, leave ending October
  tenth, authorised by the Fourth (keep this deduction — it is the best scene we have). He asks
  the Third in front of a thousand witnesses. The Third tells the truth, and hands over two
  things: his mother's sealing scrolls and his father's notes on a jutsu that took the Fourth
  three years. Naruto: "Three years? …Give me three days." Rasengan montage with a thousand hands:
  day one water, day two rubber, day three — a sphere. The Third's face. **Counter: 13 years.**
- **Ch4 THE BELL TEST.** Kakashi, three hours late. This Naruto takes a bell in the first ninety
  seconds — skill, not power (substitution, a clone as a shuriken, hands that have done this ten
  thousand times) — then hands BOTH bells to Sasuke and Sakura because he read the test's real
  answer. Kakashi's eye. "Who taught you that?" — "A lot of me." Sasuke's first look of something
  that is not contempt. Segment cliffhanger: that night, under the seal, an eye opens: "Thirteen
  years in a month, brat. You're going to break. …Unless you make me an offer."
### Segment 2 — `naruto-1000y-s2` — THE DEAL AND THE BRIDGE (~16 min)
The fox's offer and Naruto's counter-offer (the fox takes the backlash of a thousand minds; in
return he gets the world through a thousand pairs of eyes, a voice in the decisions, and a promise
written into the seal). A thousand clones a day; the counter races. Land of Waves: the puddle, the
Demon Brothers in seconds, Tazuna's lie, Zabuza (Naruto holds a water clone alone, frees Kakashi),
"Real hunter-nin burn the body", the bridge built in six days, Haku in the woods, Gato's ledger,
the ice mirrors broken by a thousand eyes and one Rasengan, Zabuza reads the ledger, both live —
and owe him. **Counter: 178 years.** Cliffhanger: a stack of Chunin exam forms, and one applicant
who has failed seven times on purpose.
### Segment 3 — `naruto-1000y-s3` — THE EXAM (~16 min)
Two thousand a day. Wind nature mastered the way he does it in the show (a thousand leaves cut at once). Kabuto
exposed. The written exam. Forest of Death: scout clones find Orochimaru; Naruto buys ninety
seconds against a Sannin with seals and numbers so Anko and the ANBU can arrive — Sasuke is never
bitten, and Orochimaru leaves fascinated by the wrong boy. Sasuke's jealousy answered with forty
sparring partners and every Sharingan report. Gaara on the rooftop: a thousand clones keep watch
so one boy can sleep. **Counter: 835 years.** Cliffhanger: a letter from the Kazekage, and the
signature is wrong.
### Segment 4 — `naruto-1000y-s4` — ONE THOUSAND (~17 min)
The signature (the Kazekage is already dead), nobody believes a genin but the Third, "Why are YOU
the one sitting in that chair?". The final: Neji beaten in under a minute and told the truth about
fate by a boy who has lived a thousand years in eight months. The invasion: the barrier closes on
a clone of the Third; two thousand Narutos on every rooftop; Zabuza and Haku at the gate paying
their debt; Orochimaru caged in his own barrier; the Third lives; not one civilian dies — and the
village that looked through him cannot look away. **The counter on screen rolls to 1,000 years.** Aftermath:
the Third's gift — a three-pronged kunai. "Your father needed years." Cliffhanger: two men in
black cloaks at the gate. "A jinchūriki with a thousand years of training." — "Then we are
already late."

## Cast
NARRATOR, NARUTO, CLONE (sparingly), IRUKA, MIZUKI, HIRUZEN, KAKASHI, SASUKE, SAKURA, KURAMA; later
ZABUZA, HAKU, TAZUNA, GATO, KABUTO, IBIKI, ANKO, OROCHIMARU, GAARA, NEJI, JIRAIYA, ITACHI.

## Story guard-rails
No invented facts about the original story. Techniques he gains must be ones this Naruto could
reach by training and reading (chakra control, Academy and genin jutsu, taijutsu forms, sealing
theory, wind nature, the Rasengan from his father's notes). No Sage Mode, no Flying Thunder God in
Part 1 (it is the Part 2 tease), no red-cloak rampages.
Facts to get right (state them plainly, no stamps): clones return memories; clone fatigue returns too; the
Second Hokage invented the jutsu; the Fourth took three years on the Rasengan; wind training with clones is
how he learns it in the show; Kushina was the previous host; a real hunter-nin destroys the body; Gato never
meant to pay; Orochimaru killed the Fourth Kazekage; the Third can use shadow clones.
