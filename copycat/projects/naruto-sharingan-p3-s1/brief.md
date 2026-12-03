# 1,000 IZANAGI — a Naruto What-If · Part 3 bible (v1)

**Title:** What If Naruto Had 1,000 IZANAGI? (He Can't Die)
**Format:** one ~70-minute video from four segments (`naruto-sharingan-p3-s1` … `s4`, ~17 min each). It continues "What If
Naruto Had 1,000 SHARINGAN?" Parts 1–2 (projects `naruto-sharingan-s*`, `naruto-sharingan-p2-s*`; bibles
`copycat/projects/naruto-sharingan-s1/brief.md` and `copycat/projects/naruto-sharingan-p2-s1/brief.md`: read both, their
rules carry over). Format reference: `copycat/projects/naruto-sharingan-p2-s4/script.json`. It is NOT the 100,000 YEARS
film: no years, no fox deal, no Flying Thunder God, no Sage Mode, no Pain arc.

## Where Part 2 left him, and the jump

Part 2 ended with Naruto, twelve, leaving the Leaf with Jiraiya: 2,000 jutsu copied; Shisui's eye in his left socket; its
Mangekyo spent on Kotoamatsukami (to give Kakashi his own mind back from Danzo) and dark for ten years, so it is a plain
three-tomoe Sharingan; Danzo exposed and stripped of Root by the Third (who is alive); Sasuke gone to Orochimaru by his own
choice (two tomoe, then three); Itachi on a ridge: "Shisui chose well."
**Part 3 opens two and a half years later.** Naruto is fifteen. Two and a half years on the road with Jiraiya: **3,400
jutsu copied.** He comes home. (Shippuden-era frames of him from here on: sharp, plentiful.)

## The new engine: IZANAGI (state it in segment 1, then never break it)

1. Izanagi turns the user's death or wound into a dream for a few seconds; reality is rewritten in his favour. The price:
   the eye that casts it goes blind for good. It needs an Uchiha eye in a body with Senju-line strength; Danzo needed the
   First Hokage's cells for that. An Uzumaki is the Senju's cousin clan: Naruto's body can do it by nature.
2. Danzo comes for Shisui's eye with ten Sharingan in his arm and uses Izanagi ten times in one fight, in front of an eye
   that copies any technique it sees performed. Naruto copies it.
3. The twist: Shisui's eye has lived for seven years in Naruto's chakra. It does not go blind in one use. It burns slowly:
   **one thousandth of its light per use.** After a thousand uses it is white forever and its Mangekyo can never return.
4. Only the real Naruto can spend it (a clone that dies just pops). So it is spent when the REAL body would die: when he
   uses Substitution to swap himself into a death meant for someone else; against curses that follow the blood (Hidan);
   against eyes that can see which Naruto is real (Itachi, the masked man).
5. Each use is one tick DOWN. **The badge flips** in segment 1 from "JUTSU COPIED" to **"IZANAGI LEFT: 1,000"**, and from then
   on it only counts down. Every death denied is a visible price. The eye dims on screen as the count falls.
6. Itachi knows the other half: Izanami, the technique made to punish those who use Izanagi too freely.

## The scoreboard (label "JUTSU COPIED", gold, starts at 3,400; flips to "IZANAGI LEFT" counting down)

Values in order, one beat each (`"counter": {"years": N}` + `"spike": "tick"`). The FLIP beat carries
`"counter": {"years": 1000, "flip": {"label": "IZANAGI LEFT", "mode": "down"}}`.

| Segment | Counter beats |
|---|---|
| s1 | 3,460 → 3,520 → 3,600 (the tenth Izanagi watched: copied) → FLIP 1,000 → 999 (the first use) → 990 |
| s2 | 960 → 920 → 880 → 840 → 800 → 760 |
| s3 | 700 → 640 → 580 → 520 → 460 → 400 |
| s4 | 300 → 200 → 100 → 10 → **1** (the moment, tag "1 LEFT") → **0** (the last, the eye goes white) |

Never mention the counter or the screen; say the number as story ("Nine hundred and sixty. His eye is a little darker.").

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


## Outline (sixteen chapters I–XVI; titles are hooks)

**Loop ids shared across the film:** `danzo` (Danzo wants the eye: how far will he go?), `izanagi` (what does it cost?),
`count` (how many will he have left when it matters?), `asuma` (in the show Asuma dies to Hidan: will he?), `itachi`
(the truth about Itachi), `brothers` (will the brothers kill each other?), `masked` (what does the masked man want?),
`part4` (opened in the end scene).

### Segment 1 — `naruto-sharingan-p3-s1` — TEN SHARINGAN (starts at 3,400)
- **Cold open.** Title statement (verbatim, 0:00): NARRATOR: "Naruto Uzumaki can die a thousand times. Watch him spend them."
  FLASH-FORWARD (verbatim, `flash_forward`): NARRATOR (drive): "A blade goes through Naruto Uzumaki's heart." / NARRATOR (low):
  "He blinks. He's three steps back, and the blade is going through empty air." / MASKED_MAN (low): "Izanagi. How many do you
  have left, boy?" / NARUTO (low): "One." / NARRATOR (low): "A thousand deaths, and he spent every one on someone else. But
  to get there, he had to watch a man die ten times." PROMISE LADDER (to the viewer): he copies the one jutsu that cheats
  death; he dies for people who were supposed to die; he learns the truth about Itachi in time; and he has one left when it
  matters most. First tick (3,460) before 1:15.
- **I. Home At Fifteen.** Two and a half years, 3,400 jutsu, and the eye still dark at its deepest shape. The village; Sakura;
  Kakashi; Tsunade. Danzo is watching. Open `danzo`.
- **II. Ten Eyes.** Danzo comes for Shisui's eye himself (no Root left; he does not need it): the bandage comes off his arm and
  ten Sharingan open. He dies. He stands up. Ten times. Naruto's clones watch every one.
- **III. Copied.** The tenth Izanagi, and the eye copies it (3,600). Danzo dies for real. His last words point at the truth
  ("Ask your Hokage why the Uchiha died. I gave the order he could not."). Naruto takes Shisui's other eye from Danzo's
  bandage and does not put it in. Close `danzo`, open `itachi`.
- **IV. One Thousandth.** The test: the FLIP (1,000), the first use (999: he dies on purpose to prove it, and gets up), and
  what it costs (the eye a shade darker). Open `izanagi`, `count`. **Cliffhanger:** KAKASHI: "You know what that costs?"
  NARUTO: "Everything. One thousandth at a time." Then news: Asuma's team has gone after two Akatsuki who cannot die. Open `asuma`.

### Segment 2 — `naruto-sharingan-p3-s2` — HE CAN'T DIE (starts at 990)
- **V. Two Immortals.** Hidan (cannot die) and Kakuzu (five hearts). Asuma, Shikamaru, and the rest.
- **VI. The Curse.** Hidan's ritual: whoever's blood he tastes dies with him. In the show Asuma dies here. Naruto swaps his
  own blood in (Substitution into the cut). Hidan stabs himself. Naruto dies. Izanagi. Hidan laughs and stabs again. The count
  falls in tens (960, 920), and Hidan will not stop because he cannot die. Make this horrifying and funny at once.
- **VII. Shikamaru's Plan.** Shikamaru's trap with Naruto's clones as the pieces; Kakuzu's hearts against copied techniques;
  Hidan buried. `averted`: Asuma lives. Close `asuma`. The viewer breath goes here or in VI. The eye is visibly dimmer.
- **VIII. The Choice.** MIDPOINT spike: Sasuke kills Orochimaru and goes hunting his brother (as in the show). Naruto, with
  800-something left, has to choose between saving his count and chasing the brothers. He chooses. Open `brothers`.
  **Cliffhanger:** the Third, asked at last: "Sit down, Naruto. It is time you knew why the Uchiha died."

### Segment 3 — `naruto-sharingan-p3-s3` — THE TRUTH ABOUT ITACHI (starts at 760)
- **IX. What The Third Carried.** The truth, from the Third (it costs him): the order, the coup that was coming, Itachi's
  choice to save his brother and the village. Close `itachi` (for Naruto; Sasuke does not know yet).
- **X. The Uchiha Hideout.** Sasuke against Itachi, as in the show: Amaterasu, Susanoo, the lightning. Naruto arrives and
  swaps into blows meant for Sasuke (Itachi's eyes can see which Naruto is real): the count falls in sixties.
- **XI. Izanami.** Itachi, who knows Izanagi's price better than anyone, stops the fight to show Naruto Izanami (the loop that
  punishes those who lie to death too often) and tells him what the count is doing to his eye. Naruto says the truth to
  Sasuke out loud.
- **XII. A Brother's Death.** Itachi's illness is the one death Izanagi cannot take: it is not a wound, it is time. He dies
  as a brother, in Sasuke's arms, not by his hand (in the show he dies by Sasuke's hand, smiling). Sasuke's Mangekyo wakes
  from grief, not hate. Close `brothers`. Count at 400. **Cliffhanger:** the masked man steps out of the air: "Itachi's eyes.
  Shisui's eyes. All in one family now. I will take them all." Open `masked`.

### Segment 4 — `naruto-sharingan-p3-s4` — ONE LEFT (starts at 400)
- **XIII. The Masked Man.** He wants every Uchiha eye, and he knows Izanagi too. He can pass through anything. He can see
  which Naruto is real.
- **XIV. Side By Side.** Naruto and Sasuke fight together for the first time since the bridge: Sasuke's new Mangekyo, Naruto's
  thousand copied techniques, a count burning in hundreds (300, 200, 100).
- **XV. One.** The flash-forward lines, verbatim. The count at 10, then **1** (the moment, "1 LEFT"): the masked man's
  question and Naruto's answer. The last one is spent swapping into a death meant for Sasuke. **0.** The eye goes white.
  Close `count`.
- **XVI. What Grows Back.** Sasuke carries him home. Kakashi, Sakura, Tsunade, the Third, Jiraiya. A blind eye and a thousand
  lives' worth of people standing around his bed. The one closing line to the viewer. END SCENE (`end_scene`), the masked man:
  "An Uzumaki who burned out an Uchiha eye a thousand times. Do you know what grows back?" One frame of ringed eyes. (Part 4:
  the Rinnegan.) Open `part4`.

## Cast
Established: NARRATOR, NARUTO, CLONE (sparingly), KURAMA, KAKASHI, SASUKE, SAKURA, HIRUZEN, TSUNADE, JIRAIYA, ITACHI, KISAME,
DANZO, OROCHIMARU (one or two lines), SHIKAMARU. New: HIDAN, KAKUZU, ASUMA, MASKED_MAN (never name him beyond "the man in the
mask"). Narrate everyone else. Formal speech only for: Kurama, Hiruzen, Itachi, Danzo, Orochimaru, Kakuzu, the masked man.

## Guard-rails
Facts to get right: Danzo's right arm hides Sharingan and his Izanagi needs the First Hokage's cells; Izanagi blinds the
eye that uses it; Izanami; Hidan's ritual (the circle, the blood, his immortality from Jashin); Kakuzu's hearts and threads;
Asuma's team (Shikamaru, Ino, Choji, Kotetsu, Izumo); Shikamaru's plan and burying Hidan; Sasuke kills Orochimaru; the
Uchiha hideout fight (Amaterasu, Susanoo, Kirin); Itachi's illness; the truth about the massacre (village order, Danzo,
the coup, Sasuke spared); the masked man's intangibility and his hunger for Uchiha eyes. Do NOT reveal who the masked man
really is. No Rinnegan for Naruto in this film (only the last frame's tease). Kotoamatsukami is not usable (ten years).
