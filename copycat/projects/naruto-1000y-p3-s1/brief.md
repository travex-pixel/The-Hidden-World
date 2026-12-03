# 100,000 YEARS — a Naruto What-If · Part 3 bible (v1)

**Title:** What If Naruto Trained For 100,000 YEARS? (100,000 Clones vs PAIN)
**Format:** one ~70-minute video from four segments (`naruto-1000y-p3-s1` … `s4`, ~17 min each). It continues
"What If Naruto Trained For 10,000 YEARS" (projects `naruto-1000y-p2-s1..s4`; bible `copycat/projects/naruto-1000y-p2-s1/brief.md`,
read it). Format reference: `copycat/projects/naruto-1000y-p2-s4/script.json`. Packaging was chosen first; the film must
deliver its title: a hundred thousand Narutos, Pain, and nobody dies.

## Where Part 2 left him (state at frame one)

Fifteen. **10,000 years of training** (4,000 clones a day, 11 years a day). Sage Mode gathered by clones; the Flying Thunder
God at full speed (marked kunai buried in many places); wind nature; a clone spy network in five nations. Partner fox: Kurama
said his name for the first time ("Go to sleep, Naruto."). Team Seven intact at fifteen: Sasuke never left the Leaf (he
chose it in Part 2), Sakura trained under Tsunade, Kakashi. The Third Hokage is alive and wants Naruto on the council;
Tsunade is the village's healer. Jiraiya is alive and taught three kids in the Rain long ago; one had ringed eyes. Gaara is
Kazekage and alive; Chiyo lived. Deidara escaped in pieces; Sasori is gone. Kabuto hunts Naruto for Orochimaru ("the boy who
taught him"). Itachi trapped Naruto in Tsukuyomi in Part 2 and saw him walk out ("Before he grows."). Last line of Part 2,
Pain in the Rain: "Ten thousand years. Then I will go myself."

## The engine, scaled

Same rule as ever: every clone that pops brings its whole day home; the knowing comes back, the body grows on its own clock;
the fox carries the backlash of mass dispels. Part 3 scales twice, both earned on screen: Sage Mode lets clones refill from
nature energy (20,000 a day from segment 2), and in segment 3 the fox gives EVERYTHING (in the show his chakra later cloaks
an army of eighty thousand): **100,000 clones a day, 274 years every day.**

## The scoreboard (label "YEARS TRAINED", gold, starts at 10,000; a progress bar under the badge fills toward 100,000)

Use exactly these values, in order, one beat each (`"counter": {"years": N}` plus `"spike": "tick"`):

| Segment | Clones a day | Counter beats |
|---|---|---|
| s1 (3 months) | 10,000 (27 years a day) | 10,110 → 10,410 → 10,820 → 11,370 → 11,920 → 12,500 |
| s2 (2 months) | 20,000 (55 a day) | 12,940 → 13,490 → 14,040 → 14,590 → 15,140 → 15,800 |
| s3 (4 months) | 100,000 from chapter X (274 a day) | 18,540 → 23,000 → 28,500 → 34,000 → 41,200 → 48,700 |
| s4 (6 months) | 100,000 | 56,900 → 65,100 → 73,400 → 82,000 → 91,000 → 99,999 → **100,000** (the moment, as the armies meet) → 100,000 restated in the end scene (not a tick) |

Never mention the counter or the screen; say numbers as story ("Two hundred and seventy-four years. Every day.").
**Running joke (pays off in s4):** at sixty thousand years of training his official rank is still genin.

## THE BEAST SPEC (new for Part 3; it overrides anything below it). Read `docs/PART3_STRATEGY.md` sections 1–2 for the why.

The channel's job is three numbers: click-through, average view duration, average view percentage. Parts 1–2 told good
stories at a novelist's pace: their counter first ticked at 4:40 and 5:10. Part 3 tells good stories at MrBeast pace.

**Beat fields (new):**
- `"spike": "<kind>"` on every beat that is a spike: `tick` (the counter moves), `reveal` (a secret or twist lands),
  `fight` (a fight starts or a blow lands that changes it), `averted` (a death in the original story does not happen),
  `quote` (a line people will repeat), `turn` (a plan fails or a choice is made). A checker estimates time at 165 wpm plus
  pauses: **there must be a spike in EVERY 3:00 window**, and at least 6 counter ticks per segment.
- `"loop_open": "<id>"` / `"loop_close": "<id>"`: questions the viewer is holding. At every point of the film at least TWO
  loops are open (segment 1's first loop opens in the first 30 seconds; the last one closes on the final cliffhanger only
  by opening the Part 4 loop). Ids are shared across the four segments: use the ids given in the outline, add your own
  freely, and list in your report which you leave open.
- `"flash_forward": true` on cold-open beats that show the future (segment 1 only).
- `"end_scene": true` on the last 3–5 beats of segment 4 (the picture team stages a designed end scene with space for
  two end-screen cards; keep those beats short and visual).

**Structure, segment 1 (the first minute is the most important minute of the film):**
- **0:00–0:05**: one beat, the title as a statement (given in the outline, verbatim), over the thumbnail image.
- **0:05–0:30**: the FLASH-FORWARD: the lines given in the outline, verbatim (segment 4 contains them for real, also
  verbatim), marked `flash_forward`, ending on the narrator's "…but to get there" line.
- **0:30–1:00**: the PROMISE LADDER: three promises, smallest to biggest, the last one the thumbnail's image. Spoken by the
  narrator to the viewer (this is one of the three viewer addresses).
- **First counter tick before 1:15.** First fight or win before 2:00. Minutes 1–3: at least six places or beats, fast.
**Every segment:** the first 20 seconds re-hook (answer the previous cliffhanger in one line and open a new question; never a
recap); at least 6 counter ticks, spaced through the segment, never more than 4 minutes apart; a spike every 3:00; the
segment ends on a cliffhanger that is a QUESTION the viewer needs answered. Segment 2's last chapter holds the film's
MIDPOINT, the second-biggest moment of the film (it lands 33–37 minutes in).
**Language:** average sentence 12 words or fewer; a ten-year-old can follow every line; concrete numbers; no recap; no
"previously"; no explaining a joke. Long flowing sentences are rare and earned. Lines are written to be quoted.
**Chapter titles are hooks** (they show on the YouTube scrub bar): "He Counted 259,200 Seconds", not "Seventy-Two Hours".
**Music:** each chapter's `music` key is one of the new score cues: `shakuhachi_mist` (lonely, wind, mountains, grief),
`koto_grief` (loss, tenderness), `shamisen_chase` (running, plans clicking, montage), `taiko_war` (battles, armies),
`temple_dread` (villains, dread, the masked man), `festival_triumph` (wins, the moment), or `silence` (deliberate: use it
for one chapter's opening at most). A beat may carry `"music_hit": "drop"` (the music cuts out under this beat, for the
line before a payoff) or `"music_hit": "slam"` (a taiko hit lands on this beat).

## Voice registers (NEW for Part 2: the owner's note on Part 1 was "needs more voice tone variation")

Every beat carries a `"register"` field, one of: `"whisper"`, `"low"`, `"level"`, `"drive"`, `"shout"`, `"break"`.
- `whisper` — barely voiced, close to the mic (secrets, the dying, Itachi's quietest lines).
- `low` — quiet, slow, heavy (dread, grief, tenderness, the narrator's hushed moments).
- `level` — conversational.
- `drive` — fast, propulsive, rising (action narration, arguments, excitement).
- `shout` — full voice (battle cries, fury, triumph). Characters only.
- `break` — the voice cracks (tears, laughter breaking through, exhaustion, disbelief). Characters only.
The NARRATOR uses only `low`, `level`, `drive`. The audio engine turns each register into pace, expressiveness,
loudness and a cue; keep the `direction` cue consistent with the register (e.g. `shout` → "[shouting]").

Contrast rules (a checker will enforce them; check yourself before you finish):
1. Never three consecutive beats in the same register.
2. In every chapter at least 20 % of beats are `whisper` or `low`, and at least 14 % are `shout` or `break`.
3. At least six `whisper` beats and at least six `break` beats per segment, and at least one sustained quiet passage
   per chapter (three or more consecutive beats that are all `whisper`/`low`/`level`, none `drive`/`shout`).
4. Up to eight deliberate non-speech sounds per segment, placed in `direction` as one of "[laughing]", "[sigh]",
   "[gasping]" (they add about a second of sound: use them where they land, never as decoration).
5. Write the line to match its register: a `whisper` is short and plain; a `shout` is short and punches; a `break`
   stops and restarts ("I— I didn't— He's okay. He's okay."). Long flowing sentences belong to `low` and `drive`.


**Viewer address**: exactly three times in the film: the segment 1 promise ladder, one breath in segment 2 (written for THIS
story), one closing line in segment 4 before the end scene. "The count" may be spoken at most once per segment.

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


## Outline (sixteen chapters I–XVI; titles are hooks; keep them or improve them, never make them flatter)

**Loop ids shared across the film:** `jiraiya` (does Jiraiya die in the Rain like in the show?), `pain_secret` (how do you
beat a man with six bodies?), `zero` (can the Leaf survive Pain with nobody dead?), `madara` (who is the masked man?),
`itachi` (why did Itachi do it, and will the brothers kill each other?), `hundred_k` (a hundred thousand clones, how?),
`genin` (will anyone ever promote him?), `part4` (opened in the end scene).

### Segment 1 — `naruto-1000y-p3-s1` — THE MAN WITH SIX BODIES (starts at 10,000)
- **Cold open.** Title statement (verbatim, 0:00): NARRATOR: "Naruto Uzumaki is about to train for a hundred thousand years."
  FLASH-FORWARD (verbatim, `flash_forward`): NARRATOR (drive): "The first day of the war. A hundred thousand white faces come
  over the hill, and the hill is already full." / MASKED MAN (low): "One boy against the whole world." / NARUTO (shout):
  "Count again." / NARRATOR (drive): "A hundred thousand Narutos open their eyes at once." / NARRATOR (low): "But to get
  there, he has to do something nobody has ever done. Beat Pain, and lose no one." PROMISE LADDER (to the viewer): Jiraiya
  walks out of the Rain alive; Pain flattens the Leaf and the death count is zero; the Uchiha brothers both come home; and a
  hundred thousand Narutos take the field. First tick (10,110) before 1:15.
- **I. Jiraiya Goes Alone.** Jiraiya leaves for the Rain to find his old student, the way he does in the show, where he
  does not come back. Naruto is ordered to stay. Two thousand clones are already in the Rain's pipes. Loops `jiraiya`, `pain_secret`.
- **II. Six Bodies, One Man.** Jiraiya against Pain in the Rain; clones in the pipes, on the towers, under the water. They
  count the bodies, map the chakra receivers, and find the paper woman (Konan) and the tower. Jiraiya is struck down the way
  he is in the show.
- **III. The Sandal.** He is not dead: a Flying Thunder God mark Naruto drew inside Jiraiya's sandal months ago. Naruto
  jumps into the Rain for one second and out with his teacher. `averted`: Jiraiya lives. The toad Fukasaku's reaction.
  Close `jiraiya`.
- **IV. He Is Coming.** The secret, brought home by clones: six corpses, one man in a tower, rods that carry his chakra.
  The training to answer each Path. **Cliffhanger:** PAIN: "He marked the toad sage. Good. Now I know where the Leaf is
  listening." The six walk toward the Leaf. Question: can a village survive a god?

### Segment 2 — `naruto-1000y-p3-s2` — ZERO (starts at 12,500)
- **V. A Kunai On Every Door.** Twenty thousand clones a day; a marked kunai on every doorframe in the Leaf; every family
  with a clone at its door. The village thinks it is a prank. The Third does not. Loop `zero` (stated as a question).
- **VI. Six Paths, Six Answers.** Pain arrives. Each Path meets an answer Naruto has trained for (Animal, Preta, Human,
  Asura, Naraka, Deva): six fast wins or holds, 60–90 seconds each, each with a reaction (Kakashi, Tsunade, Sakura, Sasuke,
  the Third). The one viewer breath goes here or in VII.
- **VII. Almighty Push.** The Leaf becomes a crater, as in the show. A second before, twenty thousand clones jump twenty
  thousand people out. Silence. The roll call. **Zero.** `averted` (in the show many die, and Kakashi among them). This is
  the MIDPOINT spike: build to it, let the silence sit (`music_hit: drop`), then the number.
- **VIII. The Man in the Tower.** Naruto against the Deva Path; then the walk to Nagato and the question about peace and
  pain, answered by someone who has lived fifteen thousand years. Nagato's choice (in the show he gives his life to revive
  the dead; here no one is dead, so his choice is different: decide it, keep it true to him). Close `zero`, `pain_secret`.
  **Cliffhanger:** NAGATO: "The man in the mask calls himself Madara. He is lying." Open `madara`.

### Segment 3 — `naruto-1000y-p3-s3` — THE BROTHERS (starts at 15,800)
- **IX. What The Village Buried.** The network finds what the Leaf hid: why the Uchiha died and who gave the order. The
  Third confirms it himself (he is alive in this story, and it should cost him to say it). Lift of the old rule, on purpose:
  this is the reveal (the order came from the village's elders and Danzo; Itachi chose to carry it to save his little
  brother and the village). Open `itachi`.
- **X. Everything.** Naruto asks the fox for everything, and the fox gives it: a hundred thousand clones a day. Close
  `hundred_k`. Training montage with numbers; counter races.
- **XI. Tell Him First.** Itachi comes for Sasuke, as in the show he waits for Sasuke to come to him: this time to the
  Uchiha hideout. Naruto reaches Sasuke BEFORE the brothers fight and tells him the truth. The fight happens anyway, and
  changes shape.
- **XII. Nobody Dies Today.** Itachi planned to die by his brother's hand; he is also dying of an illness. A hundred medical
  clones (Tsunade's techniques, learned over years) and Tsunade herself. `averted`: Itachi lives, and comes home with his
  brother. Close `itachi`. **Cliffhanger:** the masked man, watching: "Itachi lives. Then the plan changes."

### Segment 4 — `naruto-1000y-p3-s4` — ONE HUNDRED THOUSAND (starts at 48,700)
- **XIII. Rank: Genin.** The running joke pays off: sixty-some thousand years of training, still a genin; the Third's answer.
  The Five Kage Summit, with the Third in his chair, Gaara, the Raikage, the Mizukage, the Tsuchikage. Close `genin`.
- **XIV. War.** The masked man declares war in front of the Kage, as in the show, and announces his plan. Open `part4`
  softly (the dream). The allied forces form.
- **XV. Count Again.** The first day of the war: a hundred thousand White Zetsu over the hill; the hill already full of
  Narutos. The flash-forward lines, verbatim. The counter lands on **100,000** as the armies meet (`spike: tick`, the
  moment; `music_hit: slam`). Victory on the first day.
- **XVI. The Gift Of A Dream.** The aftermath; the Third, Jiraiya, Itachi and Sasuke, Kurama. The one closing line to the
  viewer. END SCENE (`end_scene`), the masked man: "A hundred thousand years, all of it awake. I am going to give the whole
  world a dream. In a dream, one second can last forever. How long could you train in there?" (Part 4: 1,000,000 YEARS.)

## Cast
Established voices: NARRATOR, NARUTO, CLONE (sparingly), KURAMA, JIRAIYA, KAKASHI, SASUKE, SAKURA, HIRUZEN, TSUNADE, ITACHI,
KISAME, PAIN, FUKASAKU, GAARA. New: KONAN, NAGATO, MASKED_MAN (the masked man; never name him beyond "the man in the mask who
calls himself Madara"), RAIKAGE. Narrate everyone else. Formal, uncontracted speech only for: Kurama, Hiruzen, Itachi, Pain,
Nagato, Konan, Gaara, the masked man. Everyone else contracts.

## Guard-rails
One change still drives everything (the clone loophole found on night one). Facts to get right: Jiraiya goes alone into the
Rain and fights Pain; the Six Paths and their powers; Konan and the paper; Nagato in the tower, the receivers; the
Almighty Push and the crater; Fukasaku and Shima; the Uchiha massacre was ordered by the village leadership (Danzo and the
elders) and Itachi carried it out to save Sasuke and prevent a coup; Itachi is ill; the Uchiha hideout fight; the Five Kage
Summit; the masked man's declaration of war and the Infinite Tsukuyomi plan; the White Zetsu army. Do NOT reveal who the masked
man really is. No Six Paths powers for Naruto, no Kurama mode war-arc forms beyond "the fox's chakra", no deaths of named
characters unless the outline says so.
