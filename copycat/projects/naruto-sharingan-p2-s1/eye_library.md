# Naruto's eye: the `ns_` library (Part 2)

Edited real frames with Naruto's ONE Sharingan in his LEFT eye (viewer's right), made by `copycat/sharingan_edit.py`
(spec `copycat/projects/naruto-sharingan-s1/sharingan_frames.json`, CONTRACT.md section 18). Rebuild the images with
`python -m copycat.sharingan_edit build`; catalogue `build/copycat/naruto-sharingan/eye_review/catalogue.jpg`
(`python -m copycat.sharingan_edit catalogue`), review sheets `eye_review/*.jpg` (`sheet [ids] --name NAME`).

* **Patterns.** `tomoe` = the normal Sharingan (Part 1 and Part 2 up to the end of s3, and after the Mangekyo goes
  dark in s4). `Mangekyo` = Shisui's four-bladed pinwheel (`MANGEKYO-EDIT` beats: end of s3 through most of s4).
* **Reuse lock.** An `ns_` frame and its `nr_` source count as the same frame, and so do the tomoe and Mangekyo twins of one
  source (same picture, different eye): use one of a pair per segment if the lock complains.
* **Shot sizes** by iris radius at 1080p: ECU >= 35 px, CU 18-35, MCU 10-18, MS 6-10, WS < 6. Below about 9 px the
  pattern is simplified (tomoe: pupil + ring; Mangekyo: dark centre + four stubby blades) and reads as "a red eye".
* **Light.** Almost every close-up is a day frame; the only dark close-up is `ns_0006` / `ns_0033`. Night beats need a
  grade in the edit or a dark frame from the new harvest.
* **Clean** = Naruto alone in the frame (his own clones count as alone). Not clean = crop or pan past the other person.

## Mangekyo (9)

| id | pattern | shot | expression | light | clean (Naruto alone) | source |
|---|---|---|---|---|---|---|
| `ns_0029` | Mangekyo (twin of `ns_0004`) | ECU | serious | day | yes | `nr_1187` |
| `ns_0036` | Mangekyo (twin of `ns_0040`) | ECU | calm smirk, lying on his side | day | yes (filler episode 137) | `nr_0447` |
| `ns_0030` | Mangekyo (twin of `ns_0024`) | CU | calm smile | day (indoor) | yes | `nr_0389` |
| `ns_0031` | Mangekyo (twin of `ns_0012`) | CU | gritting teeth | indoor | no: examinees at the top edges | `nr_0073` |
| `ns_0032` | Mangekyo (twin of `ns_0001`) | CU | furious | day (forest) | no: Sakura beside him; shirtless | `nr_0094` |
| `ns_0033` | Mangekyo (twin of `ns_0006`) | CU | shocked, teeth bared | dark | no: Demon Brothers at the frame edges | `nr_1480` |
| `ns_0034` | Mangekyo (twin of `ns_0003`) | CU | shouting, eye half covered by the lid | day | yes | `nr_1186` |
| `ns_0035` | Mangekyo (twin of `ns_0023`) | CU | foreground face among clones | day | clones only | `nr_0065` |
| `ns_0038` | Mangekyo (twin of `ns_0007`) | CU | shouting | cold light (snow) | yes (movie frame) | `nr_1791` |

## Tomoe (25)

| id | pattern | shot | expression | light | clean (Naruto alone) | source |
|---|---|---|---|---|---|---|
| `ns_0004` | tomoe (Mangekyo twin `ns_0029`) | ECU | serious | day | yes | `nr_1187` |
| `ns_0040` | tomoe (Mangekyo twin `ns_0036`) | ECU | calm smirk, lying on his side | day | yes (filler episode 137) | `nr_0447` |
| `ns_0001` | tomoe (Mangekyo twin `ns_0032`) | CU | furious | day (forest) | no: Sakura beside him; shirtless | `nr_0094` |
| `ns_0002` | tomoe | CU | grin, Rasengan in hand | day (grey) | yes | `nr_0402` |
| `ns_0003` | tomoe (Mangekyo twin `ns_0034`) | CU | shouting, eye half covered by the lid | day | yes | `nr_1186` |
| `ns_0006` | tomoe (Mangekyo twin `ns_0033`) | CU | shocked, teeth bared | dark | no: Demon Brothers at the frame edges | `nr_1480` |
| `ns_0007` | tomoe (Mangekyo twin `ns_0038`) | CU | shouting | cold light (snow) | yes (movie frame) | `nr_1791` |
| `ns_0008` | tomoe | CU | wink, V sign | day | no: Team 7 behind him | `nr_1863` |
| `ns_0009` | tomoe | CU | calm, determined | day | no: Sasuke on the right half | `nr_0220` |
| `ns_0012` | tomoe (Mangekyo twin `ns_0031`) | CU | gritting teeth | indoor | no: examinees at the top edges | `nr_0073` |
| `ns_0023` | tomoe (Mangekyo twin `ns_0035`) | CU | foreground face among clones | day | clones only | `nr_0065` |
| `ns_0024` | tomoe (Mangekyo twin `ns_0030`) | CU | calm smile | day (indoor) | yes | `nr_0389` |
| `ns_0013` | tomoe | MCU | shocked | day (sky) | no: Sasuke + an OVA character (OVA frame) | `nr_0111` |
| `ns_0014` | tomoe | MCU | focused, half-lidded | sunset | yes | `nr_0550` |
| `ns_0022` | tomoe | MCU | narrow, serious | day | no: Anko, Ino, Kiba; filler episode 169 | `nr_0230` |
| `ns_0037` | tomoe | MCU | bloodied, defiant, eye half in a hand's shadow | day | no: Kabuto (hand on his headband), Tsunade; HD art (later-era look) | `nr_2632` |
| `ns_0039` | tomoe | MCU | wink (right eye shut), grin | day | yes | `nr_1409` |
| `ns_0005` | tomoe | MS | calm | day (indoor) | no: Rookie Nine group | `nr_0014` |
| `ns_0015` | tomoe | MS | clenched | day | no: Team 7 photo | `nr_0906` |
| `ns_0016` | tomoe | MS | serious | day (indoor) | no: Ino, Shikamaru; academy goggles (younger look) | `nr_1056` |
| `ns_0019` | tomoe | MS | calm, looking up | day (sky) | no: Sakura, Sasuke; later-era look (Shippuden flashback) | `nr_2239` |
| `ns_0020` | tomoe | MS | profile, staring | day | no: Sasuke; academy flashback (younger, goggles) | `nr_0874` |
| `ns_0028` | tomoe | MS | grin, hand on headband | day | yes | `nr_1380` |
| `ns_0018` | tomoe | WS | calm | studio set | no: Sakura; recap episode 202 | `nr_0191` |
| `ns_0025` | tomoe | WS | calm smile | night | no: Sasuke Recovery Team | `nr_0044` |

## Never use

* `ns_0010` (`nr_0482`): never use (docs/PART2_PLAN.md 5): source nr_0482 is on the never-use list (filler, Idate arc)
* `ns_0011` (`nr_1185`): never use: filler-arc character Yota in frame (nr_1185)
* `ns_0017` (`nr_1547`): never use (docs/PART2_PLAN.md 5): filler arc (Natsuhi), motion blur
* `ns_0021` (`nr_0064`): never use (docs/PART2_PLAN.md 5): Part 1 reject
* `ns_0026` (`nr_0932`): never use (docs/PART2_PLAN.md 5): later-era Sasuke / Part 1 reject
* `ns_0027` (`nr_0507`): never use (docs/PART2_PLAN.md 5): Part 1 reject
* `ns_0041` (`nr_2631`): never use: filler character (the woman in pink the file calls Chiyo) in the frame (frame_inventory.json)
* Sources never to edit or use (docs/PART2_PLAN.md section 5): filler-arc characters (Yota, Chishima, the Onbaa, Natsuhi,
  Idate's arc), adult / Shippuden-era Naruto, Sasuke with the curse mark (nr_0755, nr_0728), later-era Sasuke (nr_0756,
  nr_1193), nr_2317, nr_1141, nr_1502, nr_2379 uncropped, nr_0482, nr_1616.

## Looked at and rejected (2026-12-02), so nobody measures them again

nr_2633 (fist raised, clean, but the headband's navy strip touches the iris and turns red), nr_0240 (winks with his LEFT
eye), nr_0436 (left eye under a seal), nr_2325 (3/4 view, iris 5 px), nr_0276 (shocked white eye, no iris), nr_0098 / nr_0460
(comic or fox eyes), nr_1709 / nr_1436 (kabuki face paint: the red eye drowns in the red paint, comic), nr_0135 (the Onbaa, filler), nr_0342 (Chishima, filler), nr_0385 (sparkles over the iris), nr_1182 /
nr_1801 (Minato and others, not Naruto), every Shippuden-era Naruto. The vault's Part 1 frames hold no more usable
Naruto close-ups, and the researcher's Tsunade-search / Sasuke-retrieval harvest (`frame_inventory.json`
`naruto_eye_candidates`, status "thin") added only nr_2631 / nr_2632 (now `ns_0041` / `ns_0037`). New candidates: `add nr_XXXX
--cx --cy --r --ry`, then `sheet ID --name NAME` and check 100 % + full frame. `ns_0041`: the woman in pink is a filler
character (the file calls her Chiyo): keep her out of the crop.
