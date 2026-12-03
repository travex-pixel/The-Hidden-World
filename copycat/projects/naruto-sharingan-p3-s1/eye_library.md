# Naruto's eye at fifteen: the Part 3 `ns_` / `da_` library (1,000 IZANAGI)

Edited real Shippuden frames: Shisui's three-tomoe Sharingan in Naruto's LEFT eye (viewer's right), made by
`copycat/sharingan_edit.py` from the Part 3 spec `copycat/projects/naruto-sharingan-p3-s1/sharingan_frames.json`
(CONTRACT.md section 18). Rebuild: `python -m copycat.sharingan_edit --spec naruto-sharingan-p3-s1 build` (Part 1-2 entries are
kept). Catalogue `build/copycat/naruto-sharingan/p3_eye_catalogue.jpg` (base frames, then one strip per dim series); review sheets
`build/copycat/naruto-sharingan/eye_review/p3_lib_NN.jpg` (before / after / 100 % / full frame) and `p3_dim_NN.jpg` (each series,
eye zoom + full frame, dim 0 -> 1).

* **Supply.** The vault holds only these Shippuden frames of Naruto with a readable left eye (every `shippuden` / HD Naruto frame
  was checked); the researcher's `frame_inventory.json` (`naruto15_eye_candidates`) had not appeared when this was built. More
  frames: `python -m copycat.sharingan_edit --spec naruto-sharingan-p3-s1 add nr_XXXX --cx .. --cy .. --r ..`, then `series ns_XXXX`.
* **Shot sizes** by iris radius at 1080p: ECU >= 35 px, CU 18-35, MCU 10-18, MS 6-10. Below about 9 px the tomoe become a pupil and
  ring and the eye reads as "a red eye"; the dimming still reads (red -> grey -> white).
* **Dimming** (`dim`, the Izanagi price): through 0.4 the eye gets darker and duller (the narration's "a little darker"), the tomoe
  soften and a milky rim creeps in; 0.6 is a dusky rose-grey with faint tomoe; 0.8 grey with a ghost of the pupil; 0.95 nearly white
  (the "1 LEFT" moment: a last trace of pupil); 1.0 a blank pale white-grey iris, no pattern, no pupil. The film is never brighter than
  the frame's own eye-white, so dark / graded frames stay dark.
* **Reuse lock.** A dim step, its base and the `nr_` source are the same picture: use one step of a series per segment, and walk the
  count across DIFFERENT bases where the lock complains.
* **Clean** = Naruto alone in the frame (his own clones count as alone). Not clean = crop or pan past the other person.
* **Bold = best** (the strongest at full frame).

## Library: 10 three-tomoe frames of Naruto at fifteen (dim 0)

| id | src | shot | expression / angle | light | clean | note |
|---|---|---|---|---|---|---|
| `ns_0201` **best** | nr_1183 | ECU | calm, small smile, front | day (forest) | yes | 4K source |
| `ns_0202` **best** | nr_1749 | CU | calm, warm smile, front | day (sky) | yes |  |
| `ns_0203` **best** | nr_2342 | CU | shocked, wide eyes, front | grey-toned on black | yes | the news of Jiraiya's death; red pops on a grey frame |
| `ns_0204` **best** | nr_2534 | CU | serious, resolved, front | day (rock wall) | yes |  |
| `ns_0205` **best** | nr_2681 | CU | serious, steady, front | day (rock wall) | yes |  |
| `ns_0206` | nr_2461 | MCU | neutral, 3/4, looking off | interior day | no (Sakura, Kakashi) | narrow 3/4 iris |
| `ns_0207` **best** | nr_2463 | ECU | fury and tears, gritted teeth, 3/4 | dark grey (gloom / night look) | yes | grey reflection bands read as brighter red low in the iris |
| `ns_0208` | nr_0932 | MS | calm, profile facing left | day (forest) | no (Sasuke) | narrow profile iris, simplified pattern; 4K source |
| `ns_0209` **best** | nr_2558 | MCU | gritted teeth, battle, Rasengan in hand, 3/4 | dusky grade | his clone in frame (counts as alone) |  |
| `ns_0210` | nr_2682 | MCU | calm, lying on his back in the grass, face turned up to a leaf, near eye only | day (waterfall rocks) | yes | sideways narrow iris (simplified pattern) |

## The dim series (10 bases)

Count -> step: 1,000 -> 0.0 (the base) · 760 -> 0.2 · 400 -> 0.6 · 100 -> 0.8 · 1 -> 0.95 · 0 -> 1.0 (any other count: the step of the nearest of these counts; 0.4 is spare, between 760 and 400).

| base (0.0) | 0.2 | 0.4 | 0.6 | 0.8 | 0.95 | 1 | shot, light |
|---|---|---|---|---|---|---|---|
| `ns_0201` | `ns_0301` | `ns_0302` | `ns_0303` | `ns_0304` | `ns_0305` | `ns_0306` | ECU, day (forest) |
| `ns_0202` | `ns_0307` | `ns_0308` | `ns_0309` | `ns_0310` | `ns_0311` | `ns_0312` | CU, day (sky) |
| `ns_0203` | `ns_0313` | `ns_0314` | `ns_0315` | `ns_0316` | `ns_0317` | `ns_0318` | CU, grey-toned on black |
| `ns_0204` | `ns_0325` | `ns_0326` | `ns_0327` | `ns_0328` | `ns_0329` | `ns_0330` | CU, day (rock wall) |
| `ns_0205` | `ns_0331` | `ns_0332` | `ns_0333` | `ns_0334` | `ns_0335` | `ns_0336` | CU, day (rock wall) |
| `ns_0206` | `ns_0337` | `ns_0338` | `ns_0339` | `ns_0340` | `ns_0341` | `ns_0342` | MCU, interior day |
| `ns_0207` | `ns_0319` | `ns_0320` | `ns_0321` | `ns_0322` | `ns_0323` | `ns_0324` | ECU, dark grey (gloom / night look) |
| `ns_0208` | `ns_0343` | `ns_0344` | `ns_0345` | `ns_0346` | `ns_0347` | `ns_0348` | MS, day (forest) |
| `ns_0209` | `ns_0349` | `ns_0350` | `ns_0351` | `ns_0352` | `ns_0353` | `ns_0354` | MCU, dusky grade |
| `ns_0210` | `ns_0355` | `ns_0356` | `ns_0357` | `ns_0358` | `ns_0359` | `ns_0360` | MCU, day (waterfall rocks) |

## Danzo's arm

* `da_0001` <- nr_2359: Danzo's right arm, medium shot, day: the five open forearm Sharingan of the real frame + five more on the upper arm (patches of the forearm eyes, rotated / scaled) = ten open red eyes. Pair with the real close-up nr_2358 (four big open eyes, no edit needed).
* `nr_2358` (real frame, no edit): close-up of the bandaged Danzo behind his raised right arm, four big open three-tomoe Sharingan. Use it for the reveal close-up, `da_0001` for the medium shot that shows all ten.
