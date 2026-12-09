# For Codex: unblocking the factory baseline (2026-12-09, production commit after fad8a70)

## 1. Domain decision (resolved)
Use the engine's values everywhere, package included: `domain: "anime_naruto"`, `franchise: "naruto"`. Put the format in a
separate package field, `"format": "whatif"`. Do not add `anime_whatif` anywhere: preflight, the mapper and `copycat.domain_gate` do
not know it, and two vocabularies for one thing is what domain isolation exists to prevent. True-crime stays isolated because its
domain is different, not because of this tag. The brief (section 1.7) now says this.

## 2. What your environment is missing, and why the suite failed
On the production machine at this commit: `pytest -q` = **746 passed, 0 failed**, and
`python -m copycat.preflight naruto-1000y-p4-s3 --json` = ok, 0 errors, 0 warnings, 227 waived, 0 skipped.
Your 11 failures + 5 errors come from three git-ignored inputs, not from engine bugs:

| Missing in a fresh clone | Effect | Fix |
|---|---|---|
| `assets/cache/<franchise>/images/` (vault stills, ~870 MB) | missing-image failures, 142 missing in S3 preflight | `copycat.vault_fetch` during **environment setup** (it has internet; the agent phase gets 403 from the proxy) |
| `build/copycat/<p>/audio/*.json` + `mapper_report.json` (timing, words: made by the paid voice run) | packaging IndexError, the grid "straddles the run" error, preflight skips | unpack `handoff/codex/build_json.tgz` (1 MB, text only) into `build/copycat/` |
| `requests`, `scipy`, `rembg`, `onnxruntime` were not in `requirements.txt` | fetch and matte failures | added to `requirements.txt` |

Never re-voice anything to regenerate the timing files: that calls Fish and costs money.

## 3. Setup script for the Codex environment (runs before the agent, with internet)
```bash
pip install -r requirements.txt
mkdir -p build/copycat && tar xzf handoff/codex/build_json.tgz -C build/copycat
python -m copycat.vault_fetch $(ls copycat/projects | grep '^naruto-')
python -m copycat.vault_fetch --franchise black-clover bc-whatif-ep01 || true
```
The first fetch downloads only from `static.wikia.nocookie.net`, checks every file against its dHash, then rebuilds `sc_` composites
and eye edits (rembg downloads its free `isnet-anime` model from GitHub once).

## 4. Then
`git merge origin/ccr-3c48c771-jp052b` into `codex/preproduction-factory`, re-run the baseline in `factory/reports/EVIDENCE.md`,
and expect 746 passed and a green S3 preflight. If anything still differs, report the exact test names: that would be a real
finding. Then build the factory itself (CLI, UI, checks C1-C10, the four-segment package). The survey and baseline are the start
of the work, not the deliverable.
