# naruto-1000y-p4-s4: writer notes (finale, chapters XIII-XVI)

Sources: `brief.md` (Part 4 bible v2, copied unchanged from S3), S1-S3 `script.json`, S3 `handover.json`, CONTRACT sections 1, 23, 26, 34 and 35.
Counter 775,000 -> 1,000,000. 213 beats, 2,672 words, narrator 64 %. Times below are the `beast` estimate at 165 wpm. No audio exists yet; S3's real voices ran about 4 % faster than its estimate.

## Project set-up
- `plan/cfg_base.json` is S3's file with one change: `scoreboard.start_years` 775000. The finale settings were already in S3's config, unchanged: `moment_years` 1000000, `moment_text` "1,000,000 YEARS", `align_moment`, `progress` 100,000 -> 1,000,000, `style` gold. `timebase: "shot"`, `camera_profile: "living"`, `captions: "kinetic"` and `fade_out_s: 0` are also unchanged. The `slam` and `drop` hits are beat fields in the script (`music_hit`), not config keys: `drop` is on b194 and `slam` is on the final tick, b195.
- `"revision": 2`. The task said revision 1, but `script_tools` and preflight (REVISION_MARKER) require 2, and every shipped script uses 2. The preflight message itself notes that the Stage 3 prompt and the engine disagree on this.
- Cast: NARRATOR, NARUTO, CLONE, KURAMA, SASUKE, SAKURA, KAKASHI, MINATO, KUSHINA, MADARA, HAGOROMO. Every key is on the bible's approved list and has a pinned Fish voice in `config/naruto-cast.json`. Black Zetsu has no voice: it is shown and narrated only. Kaguya is named but never on screen and never speaks. No visual query asks for her.

## Chapters
| Chapter | Beats | Music | Est. start | Ticks | Loops | Ends on |
|---|---|---|---|---|---|---|
| XIII HE FINDS THE MISSING BEAT | b001-b058 (58) | shamisen_chase | 0:02 | b010 806,900 (0:53), b050 839,900 (4:04) | none | b058 "Will Sasuke read the same opening when it comes?" (quote, drop) |
| XIV THE MAN BEHIND THE MOON | b059-b124 (66) | temple_dread | 4:58 | b088 874,000 (7:20), b114 912,400 (9:22) | opens `black_escape` b076 | b124 "Can they seal Madara before the creature reaches him?" (quote, drop) |
| XV DINNER'S GETTING COLD | b125-b176 (52) | koto_grief -> temple_dread at b172 | 10:20 | b153 953,200 (12:39) | closes `dream_family` b172 | b176 "Can he let the last of them go home?" (quote) |
| XVI ONE MILLION YEARS | b177-b213 (37) | temple_dread -> taiko_war b195 (slam) -> festival_triumph b208 -> shakuhachi_mist b211 | 14:28 | b195 1,000,000 (15:52, 84.5 s before the end) | opens `six_worlds` b183; closes `relay`, `million`, `anchor` b205 and `moon_trap` b208 | end scene b211-b213 (18.7 s), the sequel question |

Cold open: Kurama steadies him at b003 (0:13), and Naruto chooses Sakura's real hand at b004 (0:18). That answers S3's last question ("Can he bear the last memories and still move in time?"). The fresh question is the unfixed jump, b006-b007 (0:32-0:36).

Tick gaps are 3:11 / 3:16 / 2:02 / 3:17 / 3:13, all inside the 4:00 limit. Every chapter has a tick. Ticks are spoken in natural numbers and match the bible's S4 rows: 2,200 x 14.5 = 31,900; 2,200 x 15 = 33,000; 2,200 x 15.5 = 34,100; 2,400 x 16 = 38,400; 2,400 x 17 = 40,800; 2,600 x 18 = 46,800. Clones still dreaming: 5,000 after 16 s (b131) and 2,600 after 17 s (b177).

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

## Validation (all run from the repo root on the final file)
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
