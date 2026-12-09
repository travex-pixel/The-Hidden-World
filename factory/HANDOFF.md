# Handoff

## Repository survey and native baseline

See docs/SURVEY.md for integration points and reports/EVIDENCE.md for commands and outcomes. Run the four native checks there from the repository root using the requirements.txt dependencies. The script and continuity baselines passed. Full picture validation requires the missing source images. Resolve the domain contract before freezing the package schema. No package is ready for production.

## Labor and suite baseline

See reports/manual_work.md for the S2/S3 override counts and their limits. Run pytest -q in a disposable checkout with the vault restored to compare against reports/EVIDENCE.md. The missing media and engine domain contract remain open.

## Production refresh

Merged the production branch and adopted its engine domain anime_naruto, franchise naruto, format whatif. Ran baseline tests in a disposable checkout with the supplied timing archive so fixtures cannot alter production. Use tracked handoff stills as explicitly identified reference copies where the vault is offline.

## Factory implementation and S3 milestone

The offline provider uses structured human answers. New serials use compact three-chapter segments so the independent pilot can be reviewed without voice synthesis. Native checks run in a disposable checkout. The read-only S3 round-trip copies the project into .cache/factory and records seed outcomes and actual findings, including differences between the requested reuse rules and the shipped cut. Reproduce with python -m factory.release /tmp/new-audit-directory.

## Pilot production decisions

Chosen premise: Naruto hears a hospital alarm that only birds respond to. The four short chapters of the serial each open one seal. Manual answers are authored in examples/. Both approval events in the example are demonstration operator actions. Sixteen tracked reference stills matched their vault dimensions and dHashes exactly. Restore them with python -m factory.assets_restore. Portrait chin measurements drive crop selection; tight portraits use the native upper inset. Use the production S3 four-shot lock and a 45-second minimum so estimated native mapping agrees with the picture plan.

## Browser acceptance

System Chromium and Playwright exercised both approval forms on a fresh local package. Screenshots are in factory/reports/browser/ and are intentionally local binaries. Rebuild them with node factory/examples/browser-check.cjs against a fresh factory serve directory. The review desk binds loopback and verifies a per-process form token.
