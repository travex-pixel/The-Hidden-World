# naruto-1000y-p4-s4: writer notes (finale, chapters XIII-XVI)

Sources: `brief.md` (Part 4 bible v2, copied unchanged from S3), S1-S3 `script.json`, S3 `handover.json`, CONTRACT sections 1, 23, 26, 34 and 35.
Counter 775,000 -> 1,000,000. 214 beats, 2,697 words, narrator 64 % (after the review fixes below; one beat was inserted at b129, so every beat from the old b129 on is one number higher). Times below are the `beast` estimate at 165 wpm. No audio exists yet; S3's real voices ran about 4 % faster than its estimate.

## Project set-up
- `plan/cfg_base.json` is S3's file with one change: `scoreboard.start_years` 775000. The finale settings were already in S3's config, unchanged: `moment_years` 1000000, `moment_text` "1,000,000 YEARS", `align_moment`, `progress` 100,000 -> 1,000,000, `style` gold. `timebase: "shot"`, `camera_profile: "living"`, `captions: "kinetic"` and `fade_out_s: 0` are also unchanged. The `slam` and `drop` hits are beat fields in the script (`music_hit`), not config keys: `drop` is on b194 and `slam` is on the final tick, b195.
- `"revision": 2`. The task said revision 1, but `script_tools` and preflight (REVISION_MARKER) require 2, and every shipped script uses 2. The preflight message itself notes that the Stage 3 prompt and the engine disagree on this.
- Cast: NARRATOR, NARUTO, CLONE, KURAMA, SASUKE, SAKURA, KAKASHI, MINATO, KUSHINA, MADARA, HAGOROMO. Every key is on the bible's approved list and has a pinned Fish voice in `config/naruto-cast.json`. Black Zetsu has no voice: it is shown and narrated only. Kaguya is named but never on screen and never speaks. No visual query asks for her.

## Chapters
| Chapter | Beats | Music | Est. start | Ticks | Loops | Ends on |
|---|---|---|---|---|---|---|
| XIII HE FINDS THE MISSING BEAT | b001-b058 (58) | shamisen_chase | 0:02 | b010 806,900 (0:45), b050 839,900 (3:59) | none | b058 "Will Sasuke read the same opening when it comes?" (quote, drop) |
| XIV THE MAN BEHIND THE MOON | b059-b124 (66) | temple_dread | 4:53 | b088 874,000 (7:20), b114 912,400 (9:21) | opens `black_escape` b076 | b124 "Can they seal Madara before the creature reaches him?" (quote, drop) |
| XV DINNER'S GETTING COLD | b125-b177 (53) | koto_grief -> temple_dread at b176 | 10:20 | b154 953,200 (12:47) | closes `dream_family` b173 | b177 "Can he let the last of them go home?" (quote) |
| XVI ONE MILLION YEARS | b178-b214 (37) | temple_dread -> taiko_war b196 (slam) -> festival_triumph b209 -> shakuhachi_mist b212 | 14:37 | b196 1,000,000 (16:00, 86.3 s before the end) | opens `six_worlds` b184; closes `relay`, `million`, `anchor` b206 and `moon_trap` b209 | end scene b212-b214 (18.7 s), the sequel question |

Cold open: Kurama steadies him at b003 (0:13), and Naruto chooses Sakura's real hand at b004 (0:18). That answers S3's last question ("Can he bear the last memories and still move in time?"). The fresh question is the unfixed jump, b006-b007 (0:32-0:36).

Tick gaps are 3:13 / 3:21 / 2:00 / 3:25 / 3:13 (estimate after the review fixes), all inside the 4:00 limit. Every chapter has a tick. Ticks are spoken in natural numbers and match the bible's S4 rows: 2,200 x 14.5 = 31,900; 2,200 x 15 = 33,000; 2,200 x 15.5 = 34,100; 2,400 x 16 = 38,400; 2,400 x 17 = 40,800; 2,600 x 18 = 46,800. Clones still dreaming: 5,000 after 16 s (b131) and 2,600 after 17 s (b177).

## The relay: setup, failure, correction, payoff
| Step | Where |
|---|---|
| Setup: two kunai, the split, the finger signal, Hagoromo's seals | S1 b077-b078, b081-b084 (`relay` opens at b081) |
| Real failure: jumps on the finger before the shadow commits; a second Limbo shadow knocks him away | S1 b085-b088; recalled in S3 b055-b064 |
| Failure in the drills | S2 b061, b069-b070 (jumped as the finger rose), b086 (swap limit); S3 b097 (lands before Sasuke), b178-b181 (copy chases and the shadow gets loose) |
| Correction learned | S3 b085-b091, b185, b191 (wait for the commit, hold it with a copy) |
| S4 replay of the failure, almost word for word | b015-b018 (kunai right and left, "WATCH MY FINGER!", the cloak brush, the second shadow) |
| S4 missing beat: wait for the commit, pin it, watch the finger, then jump | b026-b034 (b034 is the reveal), b037; the waiting second shadow gets its own copy b044-b048 |
| Stakes: Sasuke has one swap left | b097-b101 |
| Ignoring a second threat (sets up letting Black Zetsu go) | b080-b086 |
| Final cohort's correction, last drill | b158-b163 (XV), carried home b196 "Wait for it to commit." |
| Payoff: same kunai and split (b199), three shadows pinned (b199), the fourth waits while his feet stay still (b200), the shadow commits and is pinned (b202), Sasuke's eye and finger (b203), Naruto's mark and Sasuke's swap (b204), both palms land with no gap (b205) | b199-b205; picture: RELAY mirror SCENE (first visual on b199) and the bible's A08 with sun and moon palm inserts (b205) |

## The final 90 seconds (estimate: tick at -84.5 s)
b194 `drop` -> b195 tick, 1,000,000, `slam` ("The last memories come home. One million years.", the S1 flash-forward line) -> b196 the final correction -> b197 "Sasuke. Let's wake everyone up." -> b198 "Same signal." -> relay b199-b205 (-75 s to -50 s) -> b206 Madara sealed and the beasts torn free -> b207 Kurama whole again (the halves reunite only after the beasts are free) -> b208 the joint rat sign, nine beasts' chakra and the Rinnegan, the moon goes dark (`moon_trap` closes, -37 s) -> b209 Neji wakes, Obito breathes under Sakura's care -> b210 "The world is awake." plus the one short viewer address -> end scene b211-b213: Black Zetsu free, Kaguya threat, six worlds, the bible's final question word for word. Three `end_scene` beats, 18.7 s, no fade.

Black Zetsu escapes before containment: it drops off Madara at b180-b181, before the seals land. `six_worlds` opens at b183, before `million`, `anchor`, `relay` and `moon_trap` close. The segment ends with `black_escape` and `six_worlds` open.

The S1 flash-forward lines recur in order: b177, b188, b189, b192, b195, b197.

Other bible items: in XV, Neji, Jiraiya, Itachi and the Third are seen asleep (b125-b128). Kushina's line "Naruto! Dinner's getting cold." is b166. Naruto thanks his parents and leaves at b169-b172, with no moralising speech. The A07 SCENE is on b168. Madara speaks at b061, b091, b093, b119 and b179. Hagoromo's warning is recalled at b073-b074.

## Validation of the first draft (superseded: see "Checks on the final file" at the end)
- `python -m copycat.script_tools naruto-1000y-p4-s4`: exit 0, OK. 2,672 words, 213 beats, narrator 64 %, 39 sfx, 5 punch zooms, 13 reveal pauses, directions on 85 % of beats, 3 of 262 visuals non_canon.
- `python -m copycat.registers check naruto-1000y-p4-s4`: exit 0, OK. Totals: whisper 19, low 61, level 61, drive 35, shout 20, break 17.
- `python -m copycat.beast check naruto-1000y-p4-s4`: exit 0, OK. 401 sentences, 6.6 words on average.
- `python -m copycat.tells naruto-1000y-p4-s4`: exit 0. Every cap is 0, flow 47 % (minimum 30 %), opener share 11 % (maximum 45 %).
- `python -m copycat.preflight naruto-1000y-p4-s4 --stage script --json`: exit 0. ok: true, 0 errors, 0 warnings, 8 info, 0 waived. HANDOVER_COUNTER_OK reports 775,000 -> 775,000.
- Film level, `python -m copycat.beast check --film naruto-1000y-p4`: the midpoint spikes are at 33:08-36:20, the end scene is fine, and the tick gaps across the joins are fine. There is one breach, in released S1 and not caused by this segment: its flash-forward runs from 4.2 s to 31.2 s against a 5-30 s window. Accepted segments are not edited.

## Waivers
None. The script meets every pause_class, visual-speaker and reveal target by construction, so this project has no `preflight_waivers.json`, and S3's PAUSE_CLASS, SEGMENT_TARGET and VISUAL_SPEAKER waivers were not needed.

## Notes for voice and picture
- Speakers new since S3: MADARA, KAKASHI and HAGOROMO. All three have pinned voices. MINATO and KUSHINA appear only in the dream and are exempted by S3's `dead_may_speak`.
- Eye rule: Rinnegan, plain Sharingan or Sasuke's own Mangekyo only. No query asks for the Eternal Mangekyo.
- Madara visuals use the `statue` and `night_sky` anchors with descriptive queries, as S1 did. They are never tagged as Obito. Black Zetsu also uses the `statue` anchor.
- There are 3 SCENE beats, well under the limit of 10: A07 on b168, the RELAY mirror on b199 and A08 on b205.

> The tables above were written for the first draft; beat numbers from b129 on and the timings in the chapter table have been updated. The relay table and "final 90 seconds" text still use the draft's numbering: add one to every number from b129 on. The "Review fixes" section below is the current state.

## Review fixes (round 1)
Findings are quoted by the reviewers' (draft) beat ids; "now" gives the new id when it moved. The edit was applied by one script from the draft file, so every change is listed here.

### Must
| Finding | What changed |
|---|---|
| Final cohort supplies no new correction (b107-b113, b159-b163, b196) | Applied. The four-shadow drill now FAILS: b107 "a clone doubles the drill to four imagined shadows", b109 "...The fourth one never moves. The clone's feet twitch.", b110 "Now.", b111 "He jumps, and the fourth shadow has been waiting for exactly that. It turns, and his hand never reaches Madara." (impact_punch_zoom, impact_flash, bass_drop; training visuals, not the b018 knock-back still), b112 MINATO low "It was waiting for you, son. Not for Sasuke.", b113 "Then the last of us will find out how to make it move." XV (now b161-b164): "Play the one that waits. I won't move till you do." / "Minato waits until the silence aches. The clone stays still. Finally the waiting strike commits." / b163 unchanged / "YES! It was waiting for me! Stand still, and it has to move!". Old b196 (now b197) "Stand still. Make it move first." This maps onto now b201-b203 (the fourth waits, his feet stay still, it commits). |
| b202 shows the knock-back image on the success line | Applied (now b203): naruto_clones, action, "Six Paths Naruto shadow clones grabbing and holding back attackers during the battle against Madara". The knock-back still is now used only on b018. |
| b178/b199/b204 kunai continuity with S1 b090 | Applied. Now b179: "Madara's four shadows circle closer. Naruto still holds the marked kunai he picked up before the moon." Its insert is "Naruto gripping Minato's three-pronged marked kunai, close insert"; the stuck-in-dirt insert stays only on now b205, after the throw. Now b200: "Same kunai to the right, Sasuke to the left. Three shadows strike, and three copies catch them." (see the timing note below for why it is not the full word-for-word mirror). |
| cut_n for the relay payoff (b202-b205) and b209, b015, b017, b018 | Applied in `plan/cfg_base.json` with the new ids: `{"b015": 2, "b017": 2, "b018": 1, "b203": 1, "b204": 2, "b205": 2, "b206": 3, "b210": 3, "b010": 2, "b114": 2, "b154": 2}` (b203 = commit/interception, b204 = signal + Sasuke's eye, b205 = Naruto's mark + Sasuke's swap, b206 = A08 + sun palm + moon palm, b210 = cocoons + Neji + Obito; the three Kurama ticks are explained under "Ticks"). Check with `produce frames --shots` after mapping. |
| b073 "That black will serves my mother" mishears | Applied, merged with the continuity finding: "That black creature is the will of my mother, Kaguya. Don't let it bring her back." The payoff reviewer asked for no contractions ("Do not"); `copycat.tells` caps uncontracted speech at 0 for speakers outside its FORMAL list, and HAGOROMO is not on it, so "Don't" stays. Same reason for MADARA "That's mercy." in b091. |

### Should
| Finding | What changed / why not |
|---|---|
| b201 KURAMA "Wait." | Applied (now b202): NARUTO whisper "Not yet." (callback to b028), visuals Six Paths Naruto face + the training-clearing kunai still. The drill still is also the second visual on now b201. |
| b034/b007/b013 recap staged as reveal | Applied as knowing versus doing. b007 "His head has known the answer since before the moon. His feet still haven't learned it." b013 "...on a single problem. He knew the answer. Why wouldn't his feet obey it?" b034 "He's known the rule since before the moon. Wait, pin, watch the finger, jump. After fourteen years, his feet finally obey it." The continuity reviewer's b007 wording was merged with the payoff reviewer's: b005 now carries "four seconds to fix the jump that cost them Madara", so b007 does not repeat it. |
| Cold open question after 20 s | Applied. b001 "Fourteen seconds into the red moon, Naruto drops to his knees under Sasuke's shield." b005 "He picks the real world. Now he has four seconds to fix the jump that cost them Madara." (spike turn kept). b006 SASUKE "Tch. Then fix it." To reach the window I also tightened b002 ("Kurama, they're all talking at once! Which life is mine?"), b003 ("Stop sorting them, brat. Whose hand is holding yours right now?") and b004 ("Sakura's. Her fingers are on my pulse. I'm staying with that one."). Estimate: S3's question is answered at 0:16, b005 starts at 0:20.5 (real voices run about 4 % faster). |
| b184 generic "Later!" | Applied (now b185): NARUTO shout "I'm not turning! Madara first!" (echoes b085). Register break -> shout, as the technical reviewer offered, so the ch4 shout/break count is unchanged. Sasuke's now b183 drops its own "Madara first." to avoid saying it twice: "It's running. Let it go." |
| b203 silent signal; Sasuke "Tch" | b203 applied (now b204): "This time Sasuke doesn't shout. His eye finds the same opening, and his finger goes up." The optional new beat after b205 (SASUKE "Tch. Took you a million years.") was tried and removed: with it the 1,000,000 tick sat 92.7 s before the end (estimate), outside the bible's final 90 seconds. Sasuke's `Tch` is on b006 instead. |
| b193 muddy answer | Applied (now b194): "It's the last one, Kurama. Let them come home." |
| b212-b213 end visuals | Applied. Now b213: Black Zetsu sinking into the ground + "Dark night sky over the battlefield, the moon unlit after the Infinite Tsukuyomi ends". Now b214 (held frame): "Teenage Naruto at sunrise looking up at the sky with a serious, quiet face" @ sunrise. |
| b091 Madara "rest" | Applied: "Struggle if you like. In my dream, nobody loses anyone. That's mercy." (contraction: see b073). |
| b123 opaque stakes line | Applied: "If it takes his body first, we seal a puppet and lose the real enemy." |
| b099 Sasuke on break | Applied: low [softly] "Leave it. One swap left. Only one." ch2 shout/break is 18 % after all edits, so no other beat needed raising. |
| b065 Kakashi "Maa, maa" | Applied: "Maa, maa. No pressure, but those roots are eating our friends." |
| b072-b075 Kaguya's name | Applied: b072 "...and a second warning, spoken after the seals." b073 names Kaguya (above). b075 "Kaguya. So it was never working for Madara." (no ellipsis: script_tools rejects "..."). |
| six_worlds setup (b074, b183) | Applied: b074 HAGOROMO "She can carry a whole battlefield into one of her six worlds. Not all of them keep our time." Now b184 "...she could drag a whole battlefield into one of six worlds." The end question is unchanged. |
| Madara floating vs grounded | Applied: b063 "Madara drifts down onto the cracked battlefield. Behind him, the giant tree's roots tighten on the cocoons by the width of a finger." Every Madara visual from b063 on now queries "Six Paths Madara Uchiha standing on the cracked battlefield, Rinnegan eyes" (b090, b091, b093, b095, b118, b119, now b179, b180, b207). b007, b014, b056 and b061 come before the descent and keep "floating". |
| b128 Hiruzen in the Leaf | Applied: "...Far away in the Leaf, the Third Hokage dreams in his robes." |
| Obito never planted | Applied. New beat b129 NARRATOR low: "Near the shield, Obito hangs in a cocoon, grey-faced. Losing the beasts nearly killed him." (visual: "Obito with white hair after becoming the Ten-Tails jinchuriki"). Now b210: "The cocoons split. Neji wakes beside Hinata. Under Sakura's hands, Obito breathes." (shortened from the reviewer's wording for the final-90 s timing). |
| b210 viewer address is a recap | Applied (now b211): "The world is awake. Before you go, look under the roots." |
| Eye-rule risk in queries | Applied to every query: "Sasuke's purple Susanoo wings shielding Team 7 from Infinite Tsukuyomi moonlight, eyes not visible"; "Sasuke left tomoe Rinnegan, crop excludes right eye, restrained closeup during the Fourth Shinobi War". **Picture editor:** carry S3's eye rule into S4's whitelist (nr_0925 allowed as his own Mangekyo; nr_1245 Eternal Mangekyo banned) and check now b204 (the "Sasuke's eye" cut) by eye. No whitelist exists for S4 yet; that is a picture-stage file, not a script change. |
| Black Zetsu frames near Kaguya's revival | Applied: every "Black Zetsu clinging to Madara's body" query now ends "before any transformation; no swelling body, no Kaguya, no white hair or horns". Picture editor: reject any frame from the revival sequence. |
| b099 'voice breaking' cue on Sasuke | Applied (same as the payoff finding): low, [softly]. |
| b184 crying cue | Applied as shout / [shouting] (see above). |
| Ticks: punch zoom, sfx, Kurama on the battlefield | Applied in part. b010, b050, b088, b114, now b154: camera impact_punch_zoom, sfx ["bass_drop","riser"]. The 1,000,000 tick (now b196): impact_punch_zoom, ["heartbeat","riser"]. The Kurama-spoken ticks (b010, b114, now b154) no longer show "Kurama roaring with golden chakra" on the battlefield. **Why not S3's smoke-only pattern:** `script_tools` treats "first visual lacks speaker KURAMA" as a hard violation (exit 1; S3 itself fails script_tools on it and on PAUSE_CLASS, then waives them in preflight), and this task requires script_tools to be clean and allows no engine edits. So these three ticks open on Kurama's eyes inside the seal (seal_cage, where he speaks from) and cut to "Fourth War Naruto shadow clones disappearing in clouds of white smoke"; `cut_n` 2 makes both cuts appear. The narrator ticks b050 and b088 keep the smoke clones. Punch zooms went from 5 to 13. |
| b205 landing | Applied (now b206): impact_punch_zoom, vfx ["impact_flash"], sfx ["whoosh","bass_drop"]; now b207 sfx ["riser"]. |
| b197 flash-forward delivery | Applied (now b198): break, [voice breaking], as S1 b008. b177 (now b178) is narrator low [softly], as S1 b002. |
| ch3 music change at b172 | Applied: temple_dread now enters at now b176 (Kurama's "He's ready", old b175), so "Goodbye, son." and the walk away play under koto_grief. |
| b035 possessive | Applied: "...wait for Sasuke's eye." |
| b187 pulse line | Applied (now b188): "Your pulse is all over the place! Naruto, stay with me!" |
| b208 consonant pile-up | Applied a shorter fix (now b209): "Two hands, one rat sign, with all nine beasts and the Rinnegan behind it. The red moon goes dark." It removes "beasts' chakra" in fewer words than the suggested line, which the final-90 s budget needed. |
| b199 tongue-twister | Applied: "three copies catch them" (see the kunai finding for the full line). |
| b145 "Ha!" | Applied (now b146): text "Flattery gets you seconds.", level, [laughing]. 1 non-speech cue in the segment (bible maximum 8). |
| b107 "sixteen-second clones" | Applied (see the first must). |
| b147/b149/b171/b144 visuals | Applied (now b148, b150, b172, b145): dinner-table close-up at konoha_village for the two dinner lines, doorway at dusk "turning away" for the goodbye line, and "Teenage Naruto quiet closeup with tired, wet eyes" (emotional) for the break line. |

### Timing after the fixes (estimate at 165 wpm)
The 1,000,000 tick (b196) starts 86.3 s before the end (draft: 84.5 s). Lines after the tick were kept short for this: the optional Sasuke button beat was dropped and b200, b209 and b210 use shorter wording than suggested. Tick gaps 0:45 / 3:13 / 3:21 / 2:00 / 3:25 / 3:13, all under 4:00. End scene b212-b214, 18.7 s.

### Checks on the final file (repo root)
- `python -m copycat.script_tools naruto-1000y-p4-s4`: exit 0, OK. 2,697 words, 214 beats, narrator 64 %, 47 sfx, 13 punch zooms, 13 reveal pauses, directions 85 %, 3/267 visuals non_canon.
- `python -m copycat.registers check naruto-1000y-p4-s4`: exit 0, OK. whisper 19, low 63, level 60, drive 35, shout 21, break 16, non-speech 1. Shout/break per chapter 17 / 18 / 15 / 19 %.
- `python -m copycat.beast check naruto-1000y-p4-s4`: exit 0, OK. Loops open at the end: black_escape, six_worlds.
- `python -m copycat.tells naruto-1000y-p4-s4`: exit 0, OK.
- `python -m copycat.preflight naruto-1000y-p4-s4 --stage script --json`: exit 0, ok true, 0 errors, 0 warnings, 8 info, 0 waived. No `preflight_waivers.json` is needed.
- `python -m copycat.beast check --film naruto-1000y-p4`: the only breach is still released S1's flash-forward window (4.2-31.2 s), which is not edited.
