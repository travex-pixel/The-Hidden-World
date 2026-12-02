# 10,000 YEARS — a Naruto What-If · Part 2 bible (v1)

**Title:** What If Naruto Trained For 10,000 YEARS With Shadow Clones? (Part 2)
**Format:** one ~70-minute video from four segments (`naruto-1000y-p2-s1` … `s4`, ~17 min each), full-cast audio drama over
real anime stills. Franchise `naruto`. It CONTINUES the finished film "What If Naruto Trained For 1,000 YEARS" (projects
`naruto-1000y-s1..s4`; its bible is `copycat/projects/naruto-1000y-s1/brief.md`, read it first: the engine of the story, the
rules and the scoreboard all carry over). Format and quality reference: `copycat/projects/naruto-1000y-s4/script.json`.

## Where Part 1 left him (state at frame one)

Twelve years old, eight months after the night of the scroll. **1,000 years of training.** He has known since month one who
his parents were (Minato, the Fourth; Kushina, the host before him). The fox is a PARTNER, not a prisoner: the deal is that
the fox takes the backlash of every mass dispel, sees the world through a thousand pairs of eyes, and has a voice in the
decisions; Naruto calls him Kurama. He has his father's Rasengan (three days, not three years). He wrote the plan that saved
the Leaf during the invasion: the Third Hokage is ALIVE (stitched shoulder, strong opinions about hospital soup), Orochimaru
escaped with both arms, Zabuza and Haku are alive and "square", the village chanted his name. Sasuke was NEVER bitten;
he and Naruto are rivals who train together ("Again. Faster this time."). Jiraiya came home for the invasion and has seen
the Rasengan ("Minato needed three years"). In the hospital the Third gave him his father's three-pronged kunai: "The
Flying Thunder God. He needed years." At the gate at dusk: two black cloaks with red clouds. Itachi: "A jinchūriki with
a thousand years of training." Kisame: "Then we are already late."

## The premise of Part 2 in one breath

A thousand years made him the best twelve-year-old who ever lived. It does not make him a match for the people who are
coming for the fox. So he does what he always does, with more of himself: four thousand clones a day, nearly eleven years
of training every single day, for two and a half years. Part 2 is the climb from 1,000 to **10,000 years**, and the first
time the training meets enemies who have trained longer than the Leaf has existed.

## The scoreboard (unchanged engine: field `"counter": {"years": N}`, label "YEARS TRAINED", moment "10,000 YEARS")

Starts at 1,000 (shown from frame 0). Honest arithmetic, use exactly these values, one beat each, in order:

| Segment | Clones training per day | Counter beats |
|---|---|---|
| s1 (week one after the invasion) | 2,000 (5.5 years a day) | **1,016** → **1,027** → **1,038** |
| s2 (months 1–2: the search for Tsunade) | 3,000 (8 years a day) | **1,150** → **1,320** → **1,500** |
| s3 (the two-year journey; in year 1 half his clones are out watching the world, so only 2,000 train; in year 2, 4,000) | 2,000 then 4,000 | **2,400** → **3,500** → **5,000** → **7,500** |
| s4 (months 25–31) | 4,000 (11 years a day) | **8,600** → **9,470** → **10,000** (the moment, mid-battle) → **10,000** again in the aftermath (not a tick) |

Say numbers as story ("Eleven years. Every day. For two years."). Never mention the counter or the screen.

Rules that keep tension alive (Part 1's, extended):
1. **The knowing comes back, the body grows on its own clock.** At twelve he cannot out-muscle a jonin. By fifteen (s4) he
   has a fifteen-year-old's body with ten thousand years of skill in it: fast, precise, still not a giant.
2. **Mass dispels cost.** The fox carries the backlash of thousands of minds, and four thousand a day is near his limit:
   when it goes wrong (Tsukuyomi, Samehada) the fox feels it first.
3. **Clones are chakra.** Anything that eats chakra (Kisame's sword) eats clones. Anything that sees chakra sees through them.
4. **Skill is not a cheat code against people who were already monsters.** Itachi, Kisame, Deidara and Sasori are
   older, cleverer and willing to kill. He wins by preparation, numbers and nerve, and he does not win everything.

## What the audience came for (deliver every one, on purpose)

1. **Progression you can count.** A new capability, reveal or win every 60–90 seconds. New this part: the Flying
   Thunder God (his father's jutsu, earned), Sage Mode (gathered by a thousand clones sitting still), a clone
   intelligence network across five nations, wind-style mastery, a body that finally catches up.
2. **Reactions from people who matter:** Itachi (once, small, devastating), Kisame, Jiraiya, Tsunade, Kakashi, Sasuke,
   Fukasaku, Gaara, Deidara, Sasori, Pain.
3. **Tragedies averted:** Kakashi and Sasuke wake (Tsunade comes home), Sasuke does NOT leave the village, Gaara is never
   taken and never dies, so Chiyo never has to give her life.
4. **Sasuke.** The heart of the middle of the film: Itachi breaks him, Orochimaru offers him everything, and he chooses
   the Leaf and the rival who never left him behind. Earned, not given: it costs Naruto something to offer.
5. **Jiraiya and his father.** The man who taught Minato teaches Minato's son the one jutsu Minato is famous for.
6. **The world gets bigger.** Akatsuki, the other jinchūriki, the Rain village, the man with ringed eyes.
7. **Momentum.** Two and a half years in seventy minutes. Skip travel, compress the skip into montage with numbers.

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

**Notes for the sections below (copied from Part 1's bible):** the scoreboard is YEARS TRAINED and the counter values are
the ones in the table above; the narrator talks to the viewer only in the segment 1 cold open, one mid-story breath in
segment 2 (written for THIS story), and one closing line in segment 4; "the count" may be spoken at most once per segment.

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

## Outline (four segments, sixteen chapters; numerals continue I–XVI across Part 2)

### Segment 1 — `naruto-1000y-p2-s1` — THE MEN IN THE CLOAKS (starts at 1,000; 2,650–2,900 words)
- **Cold open (≤ 40 s).** The promise to the viewer, in numbers: a thousand years in eight months. Now four thousand
  clones a day, eleven years every day, for two and a half years. By the end: his father's jutsu, a sage's eyes, five
  nations watched by his clones, the strongest people alive come for him, and ten thousand years. Counter shows 1,000.
- **I. Two Cloaks.** The morning after the gate. Clone sentries on the walls saw the two cloaks come in; Naruto knows
  before anyone. Kakashi, Asuma and Kurenai meet them by the river (Kakashi's Sharingan against Itachi's; Tsukuyomi;
  Kakashi falls). Kisame's sword, Samehada, eats a clone and then thirty more; it tastes the fox through them and LIKES it.
  Counter **1,016**.
- **II. Seventy-Two Hours.** Itachi finds the real Naruto. Tsukuyomi: seventy-two hours of being cut, in one second.
  Itachi expects him to break. Naruto has lived a thousand years in eight months and spent most of them failing at
  things; he endures it, counting, and walks out on his feet. Itachi's one reaction. Sasuke arrives, screaming his
  brother's name, and is broken in one move (as in the show). Jiraiya arrives; the Toad Mouth; black flames; the two
  cloaks are gone. Counter **1,027**.
- **III. Asleep.** Kakashi and Sasuke will not wake. The Third Hokage can run a village from a hospital bed, but he cannot
  heal a Tsukuyomi. Only one person can: his old student Tsunade, who left the Leaf twenty years ago and swore never
  to come back. Sasuke in a bed beside Kakashi's; Naruto sits with him through the night (the boy who was left alone
  with no one beside the bed, now sitting beside one). Counter **1,038**.
- **IV. The Kunai.** Jiraiya sees the three-pronged kunai: "Where did you get that?" He was Minato's teacher; he knows
  the formula is the one thing in the world that cannot be learned from a book, only from a seal written by the man
  who wrote it. "Pack a bag. We're going to find a woman who'll punch you through a wall. On the way, I'll show you
  what your father did with that." **Cliffhanger:** in a cave far away, nine silhouettes on the fingers of a great
  statue; Itachi reports. A voice with ringed eyes: "Then we wait until he is older. Let him train. It will not help him."

### Segment 2 — `naruto-1000y-p2-s2` — HIS FATHER'S JUTSU (starts at 1,038)
- **V. The Pervy Sage.** The road with Jiraiya (one short comic beat at most, it is seasoning). Three thousand clones
  training a day. The Flying Thunder God: a seal that is a doorway, and a jump that has to be calculated in the time it
  takes to blink. Four thousand failures in a day, and the fox carries every one. Counter **1,150**.
- **VI. Tanzaku Town.** Tsunade, Shizune, a gambling hall, a woman who will not be impressed. Orochimaru and Kabuto
  reach her first with an offer (her dead brother and her dead love, back, in exchange for his healed hands; in this
  version his arms are fine, so his offer is something else she wants: decide in the script, keep it true to her).
  The bet: if he masters a jutsu in a week, she gives him her necklace. He has had it for ten months. He shows her the
  Rasengan in three seconds; she loses the bet before it is made. The fight on the castle ruins: Tsunade's fear of blood,
  Kabuto, Orochimaru. Naruto's FIRST real jump: a kunai thrown, a flash, and he is behind Kabuto. Counter **1,320**.
- **VII. She Comes Home.** Tsunade wakes Kakashi and Sasuke. Sasuke wakes up having lost to his brother in one move, while
  the dead last was away learning their teacher's teacher's secrets. Counter (in passing, middle) none.
- **VIII. The Offer.** Orochimaru comes to Sasuke in person at night (no cursed seal to call him: he has to ASK). He
  offers power, his brother, revenge. Naruto knows he is there (clones). He does not stop him by force. He offers the
  only thing he has: "I trained a thousand years with no one. You don't have to." Forty sparring partners every day, every
  scroll he has read, and the truth that he cannot beat Itachi either, yet. Sasuke chooses the Leaf, on his own terms
  ("I'm not staying for you. I'm staying because you're the only one who can keep up."). Counter **1,500**.
  **Cliffhanger:** Jiraiya at the gate: "Two and a half years. Out there, with me." And in the dark, Orochimaru to Kabuto:
  "If I cannot have the Uchiha, I will have something better. The boy who taught him."

### Segment 3 — `naruto-1000y-p2-s3` — SAGE (starts at 1,500)
- **IX. Two Thousand Eyes.** The journey begins. Half the clones go out into the world in disguise (Transformation,
  copied road accents): the Sand, the Mist, the Cloud, the Stone, the Rain. They train nothing; they watch. Every
  night they pop and he knows what five nations did today. The first time a network of children knows more than every
  spy master alive. Counter **2,400**.
- **X. Mount Myoboku.** The toads. Fukasaku, the old sage, who taught Jiraiya. Nature energy: the one thing he cannot do
  by working harder, because it needs you to be perfectly still, and Naruto has never been still in his life. The
  trick that the original story only finds years later: a clone gathering nature energy hands it home when it pops.
  A thousand clones sitting still on a mountain at once. Fukasaku's face. Counter **3,500**.
- **XI. The Year His Body Caught Up.** Year two, four thousand a day. Wind nature (a waterfall cut in half by a
  thousand leaves at once), the Flying Thunder God at full speed, Sage Mode held for minutes. He turns fourteen,
  then fifteen. His clones in the Sand watch Gaara become Kazekage; Naruto sends him a letter in his own hand. Counter **5,000**.
- **XII. The List.** A clone in the Rain village sees what nobody is supposed to see: a man with ringed eyes reading a
  list of nine names. Two are crossed out. The next one is Gaara's. The clone is seen, and dies before it can pop... then
  the memory comes home anyway, because a clone that is killed still disperses. Naruto wakes up on Myoboku with the
  list in his head. Counter **7,500**. **Cliffhanger:** "Pack up, kid," Jiraiya says. "We're going home." Two and a
  half years. Naruto Uzumaki walks back through the gate of the Leaf, fifteen years old.

### Segment 4 — `naruto-1000y-p2-s4` — TEN THOUSAND (starts at 7,500)
- **XIII. Home.** The village at fifteen: Sakura (Tsunade's student now, and she punches through a wall), Sasuke
  (Chidori sharpened, a real smile, "You're late, dead last."), Kakashi (an old bell test, two bells, and this time
  Naruto and Sasuke take both together). Counter **8,600**.
- **XIV. The Sand.** Deidara and Sasori come for Gaara, exactly as the list said. The Sand is ready because Naruto
  warned Gaara a year ago: Gaara holds the sky above his village, and Deidara's clay birds meet clones in the clouds.
  Team Seven runs for the Sand (Naruto jumps ahead on his father's kunai, planted by his clones months ago). Counter **9,470**.
- **XV. Ten Thousand.** Deidara's explosions against four thousand clones; Sasori's poison and puppets against Sakura and
  Sasuke's Sharingan (Sakura and Sasuke take Sasori, a real team fight). Gaara is never taken. In the middle of the
  battle a clone pops at home and the number tips over: **10,000** (the moment). Sage Mode, the Flying Thunder God,
  and a Rasengan that has had ten thousand years. Deidara escapes in pieces; Sasori does not escape at all.
- **XVI. The Gift.** Gaara, Kazekage, salutes him in front of the whole Sand. The Leaf that ignored him sends for him
  (the Third wants him on the council at fifteen; "I am old. I would like a successor who can do the paperwork with
  four thousand hands."). Kurama, quietly: something he has never said. Counter **10,000** restated. The one closing
  line to the viewer. **Cliffhanger:** in the Rain, the man with ringed eyes looks at the list. "Ten thousand years. Then
  I will go myself."

## Cast
Established voices: NARRATOR, NARUTO, CLONE (sparingly), KURAMA, KAKASHI, SASUKE, SAKURA, HIRUZEN, IRUKA, JIRAIYA, ITACHI,
KISAME, OROCHIMARU, KABUTO, GAARA. New voices this part: TSUNADE, FUKASAKU, DEIDARA, SASORI, PAIN. Narrate everyone
else (Asuma, Kurenai, Shizune, Chiyo, Kankuro, the Sand council). Formal, uncontracted speech only for: Kurama, Orochimaru,
Hiruzen, Gaara, Kabuto, Itachi, Pain, Sasori. Everyone else contracts.

## Story guard-rails
One change still drives everything: he found the shadow clone rule on night one. Everything else follows from it.
Facts to get right, stated plainly: Itachi and Kisame come for the Nine-Tails right after the invasion; Tsukuyomi is
seventy-two hours inside a single moment; Samehada eats chakra; Jiraiya taught Minato; the Toad Mouth Trap and Itachi's
black flames (Amaterasu); Tsunade is the Third's student and Jiraiya's teammate, afraid of blood, and the Slug Princess;
Shizune and Tonton; Kabuto is Orochimaru's right hand; the Flying Thunder God uses a seal as a marker to jump to;
Fukasaku is the toad sage who taught Jiraiya, on Mount Myoboku; a clone that gathers nature energy passes it on when
it disperses (how Naruto fights Pain in the show); Gaara becomes Kazekage during the time-skip; Deidara (clay, "art is
an explosion") and Sasori (puppets, poison, of the Sand) come for him; Akatsuki's leader has the Rinnegan and lives in
the Rain. Do NOT name or explain the masked man, do NOT explain why the Uchiha died, do NOT give Naruto the Mangekyo,
Kurama's full power or anything from the war. Itachi says very little and every line is a blade.
