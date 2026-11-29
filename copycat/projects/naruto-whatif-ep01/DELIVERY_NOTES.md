# Delivery notes for script writers (Naruto cast, Fish `s2.1-pro-free`)

Measured on the nine pinned voices, about 430 synthesised clips, pitch/loudness/pace instruments only. Nobody has heard these
numbers yet: the owner's ears decide (`build/copycat/naruto-auditions/energy/energy_before_after.mp3`). Be realistic: cues and
punctuation move pitch range by roughly +1 semitone on average and the effect is close to run-to-run noise. Pace, loudness
contrast and writing short, stressed lines are the levers that are real.

## Cues (the `direction` field, one short bracket cue, lead only)

| Cue | Result |
|---|---|
| excited, shouting, angry, serious, sad, softly, in awe, gasping, whispering | Safe. Never spoken (checked on all nine voices, incl. the Portuguese and Spanish ones). Small nudge to pitch and pace. |
| laughing, laugh | Safe, and adds about 1 s of non-speech sound. Use on purpose, and ALSO write `Ha!` / `Ha ha ha!` in the text. |
| sigh, pause | Adds 0.4-1 s, unpredictable (once shortened the line). Avoid as a default. |
| Long free text, 6-9 words ("excited and shouting at the top of his lungs") | Not read aloud either (added 0.0-0.3 s, speaking it would add ~3 s), but gave no extra effect. Keep to 1-3 words; the code caps at 6. |
| whispering / softly | Does NOT make the clip quieter (-1 dB at most). The pipeline adds the loudness contrast; just choose the cue. |
| Cues inside the `text` | Never: captions show them. Use `direction`, and `direction2` for a second cue at the half-way point. |

Do not stack cues; stage business in a cue ("over his shoulder, to Mizuki") is wasted words.
Flat directions (`flat, deadpan, even, factual, steady`) are replaced by the role's default cue when the role has one.
Narrator, Naruto, Iruka and Sakura carry a default `excited`; Kakashi, Hiruzen, Sasuke, Kurama and Mizuki have none: write theirs.

## Writing a line so it performs

- 8-16 words per sentence. Split anything longer; long sentences flatten to a drone.
- One CAPS word per sentence at most, on the word you would lean on ("A THOUSAND clones", "Three YEARS"). Naruto-series words that the
  pronunciation map respells (Naruto, Hokage, jonin) are spelt normally; do not capitalise them.
- `!` and `?!` for peaks, `...` or ` — ` for a beat. Every ellipsis costs ~0.3 s, which is why crafted lines run ~5 wpm slower: budget for it.
- Open with an interjection when the character would (`Ha!`, `Tch.`, `Maa, maa.`, `Hm.`). Not on every line.
- Stretch with repetition and full stops ("Every. Single. Day."); stretched spellings ("Noooo") were not tested.
- Loud/soft is made at the mix: shout/yell/angry/furious and `!` lines get up to +4 dB, whisper/quiet/soft/sad get down to -3 dB.
  Alternate loud and soft lines on purpose; two shouts in a row cancel out.

## Per role

| Role | Do | Don't |
|---|---|---|
| NARRATOR | Staccato fragments, one stressed word, `excited` default; 165-178 wpm | Long clauses; `[whispering]` hoping it gets quiet |
| NARUTO / CLONE | `!`, `?!`, `Ha!`, shout cue on peaks, `sad` for the quiet beat | Cue and ellipsis stacks (pace drops to ~130 wpm) |
| KAKASHI | `Maa, maa.`, dry short lines, `laughing` for amusement | Shouting; he is dry by design |
| HIRUZEN (PT model) | Warm `Ha ha ha!`, ellipsis beats, plain punctuation | Relying on English cues (ignored); speed above 1.0 (pitch movement drops) |
| IRUKA (ES model) | CAPS shout (`Get AWAY`), `softly` for the gentle turn | Speed above 1.0: pitch register jumps up |
| SASUKE | `Tch.`, `...`, 6-10 word lines | Exclamation chains; energy defaults |
| SAKURA | `?!`, CAPS on the insult, `in awe` | Pauses inside lines (voice leaves 1 s gaps; the mix trims them) |
| KURAMA (PT model) | Short threats, `...` beats, CAPS roar, `whispering` | Echo/growl chains (owner likes the raw voice) |
| MIZUKI | `Ha!` then a cold finish, `laughing`, `angry` for the snap | Long rants |

## Ten rewrites (flat -> performs)

| # | Flat | Performs (`direction` / text) |
|---|---|---|
| 1 | NARRATOR: He trained for three years in one day. | `[excited]` One clone. One day of training. A THOUSAND clones? Three YEARS of training. Every. Single. Day! |
| 2 | NARRATOR: Naruto learned the seal quickly. | `[excited]` Pop. And he knows the seal. Not read it. KNOWS it! |
| 3 | NARUTO: I learned all the jutsu. | `[shouting]` I did it! I ACTUALLY did it! A thousand of me, do you know what I can do with a thousand of me?! Ha! |
| 4 | NARUTO: Nobody ever stayed with me. | `[sad]` Nobody ever stayed... Not once. ...Why did you? |
| 5 | KAKASHI: You passed the test. | `[laughing]` Ha! You actually took the bells TOGETHER? Now that... is a surprise. |
| 6 | HIRUZEN: You surprised me, Naruto. | `[laughing]` Ha ha ha! Well, well! Thirty years, and a boy can STILL surprise this old man! |
| 7 | IRUKA: Stop. He is my student. | `[shouting]` Get AWAY from him! He is my student, and nobody touches him while I am alive! |
| 8 | SAKURA: That is the Hokage's scroll. | `[shouting]` Naruto, you IDIOT! What did you DO?! That's the Hokage's scroll, are you out of your mind?! |
| 9 | KURAMA: Your clones are weak. | `[shouting]` FOOLISH brat! A thousand of you, and not ONE has the courage to look me in the eye! |
| 10 | MIZUKI: You believed me. | `[laughing]` Ha! You really believed it, didn't you? The demon brat thinks he's a NINJA! |

Check a line before you commit it: `python -c "from copycat import delivery as D; print(D.lint_line('...'))"`.
