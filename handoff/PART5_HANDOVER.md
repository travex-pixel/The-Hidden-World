# Part 5 continuity handover: "What If Naruto Trained For 10,000,000 YEARS?" 

Status: checked 2026-12-10 against the final S4 script (`copycat/projects/naruto-1000y-p4-s4/script.json`, rev 2, 214 beats) and the
approved Part 4 bible v2. Regenerate the machine version with
`python -m copycat.handover film naruto-1000y-p4` once S4 is released. That command rewrites `copycat/films/naruto-1000y-p4.handover.{md,json}`.

## Where Part 4 ends (bible XVI, the finale's contract)
- **Counter:** YEARS TRAINED reaches **1,000,000** in the final 90 seconds. The ledger (S4 b178): 18 real seconds, 94,000 distinct clones (the last 2,600 come home at b196), one subjective year per real second per clone. There is no extra training after the ledger.
- **The ZERO-GAP SEAL RELAY lands:**
  - the same kunai, the same split approach, the same shadow attack;
  - the four-shadow drill fails once (b111); the final cohort's correction is "Stand still. Make it move first." (wait for the shadow to
    commit, pin it, jump, signal);
  - Sasuke's seal lands at the same moment.
- **Madara** is sealed and contained, and the beasts are released. Separately, Naruto (chakra from all nine beasts) and Sasuke (Rinnegan) form the joint rat sign, which ends the Infinite Tsukuyomi. The world is unambiguously awake.
- **Neji wakes. Obito survives under care.** No new named deaths.
- **Black Zetsu escapes** before containment. It has no voice in Part 4.
- **The dream family:** Kushina's "Dinner's getting cold." (b167); the last clone says "Mom. Dad. Thank you for every dinner." (b170) and walks away with the light still on. The real parents remain dead; the dream was not resurrection.

## Open loops carried into Part 5 (the only two)
- `black_escape`: Black Zetsu is free and seeking Kaguya's return.
- `six_worlds`: Kaguya's power could scatter the rescued people across six dimensions.

## The hook, exactly
One of her six worlds runs on a **different clock**, so the next training target is **ten million years (10,000,000)**, *conditional on reaching that world*.

Final question: **"If one of her six worlds runs on a different clock, could Naruto train for ten million years before Black Zetsu brings her back?"**

This is a conditional threat. Kaguya has **not** returned at the end of Part 4.

## State rules Part 5 must keep
- **Alive:** Naruto (about 16, Sage Mode, Six Paths chakra, Flying Thunder God), Sasuke, Itachi (illness managed), Neji, Jiraiya (one-handed), Hiruzen (Hokage), Obito (in care), Sakura, Kakashi, Gaara.
- **Dead:** Minato and Kushina (real). Dream versions don't count.
- **Sasuke's eyes:** his own Mangekyo plus the Rinnegan (S1 b064 / b077). **Never** the Eternal Mangekyo while Itachi lives.
- **The engine's rule** is the same divergence: physical clones remember dream training when dispelled. Don't introduce a second divergence. Extrapolated mechanics are never claimed as manga fact.
- **Packaging continuity:** gold YEARS TRAINED plate. Part 5's progress runs 1,000,000 → 10,000,000. Episode titles follow "What If Naruto Trained For 10,000,000 YEARS? (HOOK) | Episode N".

## Production setup for Part 5 segments
- New projects get `"timebase": "shot"` and `"camera_profile": "living"` in `plan/cfg_base.json`. Set `scoreboard.start_years` to 1,000,000 and `progress.to` to 10,000,000.
- Run each segment with `python -m copycat.ship <p> --audio` (checklist: `docs/PRODUCTION_CHECKLIST.md`). If a package comes from the pre-production factory, run `copycat.intake check`/`install` first (`docs/FACTORY_INTEGRATION.md`).
