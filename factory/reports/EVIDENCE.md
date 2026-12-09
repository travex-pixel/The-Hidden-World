# Silent Alarm acceptance evidence

The four-segment Naruto pilot used the manual provider and spent **$0**. The recorded approvals belong to the demo operator. The package, source answers and validation reports are text in git. Review images and the ZIP can be rebuilt locally.

## Reproduction and exit codes

Run in the project Python environment from the repository root. The native baseline and scratch installs ran in isolated copies with the production-supplied timing archive unpacked into build/copycat. TARGET below is naruto-1000y-p4-s3.

| Command | Exit | Observed result |
|---|---:|---|
| git merge origin/ccr-3c48c771-jp052b | 0 | Production merge 0dbf63e |
| pytest -q on merged production baseline | 1 | 726 passed, 8 failed, 5 errors, 7 skipped |
| python -m copycat.preflight TARGET --stage script --json | 0 | 0 active script errors |
| python -m copycat.handover check TARGET | 0 | Continuity passes |
| python -m copycat.produce status TARGET | 1 | Vault incomplete |
| python -m copycat.vault_fetch --ids nr_0255 | 1 | Source request denied by environment proxy |
| python -m factory.assets_restore | 0 | Restored 16 tracked reference stills using vault identities |
| python -m copycat.preflight TARGET --json | 1 | 137 missing images after local restore, 227 waived, zero skips |
| python -m factory.release FRESH_DIR | 0 | Audit completed on 263 shipped shots. Findings below |
| python -m factory.examples.replay FRESH_PARENT/silent-alarm | 0 | Regenerated package matches the recorded approval events byte for byte |
| factory export PACKAGE | 0 | ZIP reproduced from reviewed package |
| factory install PACKAGE --as naruto-factoryaccept (scratch checkout) | 0 | Four new project IDs |
| python -m copycat.preflight ID --stage script --json and --stage all --json | 0 each | Four segments, zero errors, warnings or waivers. One script skip and eight all-stage skips per segment |
| python -m copycat.handover check ID | 0 each | Four passes, one skip per segment |
| python -m copycat.mapper ID --estimate-timing --dry-run | 0 each | No dropped pins across the four segments |
| node factory/examples/browser-check.cjs | 0 | System Chromium exercised both approvals and downloaded the approved ZIP |
| pytest -q tests/factory | 0 | 21 passed |
| pytest -q on final branch snapshot | 1 | 747 passed, 8 failed, 5 errors, 7 skipped. Same failing tests as baseline |

## Released S3

All three planted regressions were detected. The nr_1245 eye substitution raised C1, moving the chin into the caption band raised C3, and setting the s164 composite hold to cam_amp 0.3 raised C4. An independent FFmpeg test exercised freezedetect on a real x264-encoded clip. S3's six counter increments sum to 225,000 and reach 775,000. The native card times are 0:00, 4:09, 8:44 and 12:52.

The released 15-second lock has zero violations. Under the requested 45-second lock, nr_3010 occurs on s171 and s180, 33.1 seconds apart. This is a genuine C5 difference. No false errors were identified among the measured checks. Missing source pixels limit coverage for the original face positions and motion. See [round-trip measurements](s3_roundtrip.json).

## Pilot and review artifacts

Package manifest SHA-256: ac25d53a38dc8d60c7fee27b14959878aff44c4a99b344e110c2aa4a4993dedb
Export SHA-256: 857ea9db90c2137cf7103b6221a838927cbad95eb6a7026930087ef3b30fd05b

- Package and per-segment plans: factory/packages/naruto-bell/silent-alarm/
- Rendered contact sheets: .cache/factory/review/silent-alarm-3994082c378f/s1.jpg through s4.jpg
- Rendered thumbnails: same directory, thumbnail-1 and thumbnail-2, each in JPG and PNG. Visual inspection covered the four sheets and both thumbnail designs.
- Browser screenshots: factory/reports/browser/direction.png, review.png, approved.png. Start a desk on a fresh package path before running the browser script.
- Full measurements: [scratch install](scratch_install.json), [deterministic replay](replay.json), [work counts](manual_work.md). The package's reports/media_hashes.json records reproducible media digests.

## Verification limits

The production machine's 746-pass result and green full S3 preflight could not be reproduced with the partial media cache. The native fetch proxy denied the image request. Cold-start vault downloading needs verification in an environment with source access. The four-segment pilot has estimated chapter and Shorts timings. Voice synthesis, film render, final audio/picture QA, owner sign-off and full-length production labor savings remain unverified. Stock image records preserve the available upstream provenance. Missing original retrieval dates and licensing evidence require source review.

## Remaining native test failures

These tests also failed or errored before the factory changes. The clone-grid rendering and mapping depend on ignored image assets. The diagnostic suite is listed individually so a populated environment can compare its result.
- FAILED tests/test_copycat_clone_grid.py::Rendering::test_caption_zone_stays_clear
- FAILED tests/test_copycat_clone_grid.py::Rendering::test_frames_are_valid_pop_in_and_never_freeze
- FAILED tests/test_copycat_clone_grid.py::Rendering::test_highlight_uses_the_given_colour
- FAILED tests/test_copycat_clone_grid.py::Rendering::test_mosaic_zooms_out_and_fills_the_frame
- FAILED tests/test_copycat_clone_grid.py::Rendering::test_night_grade_darkens
- FAILED tests/test_copycat_part2.py::DroppedPin::test_mapper_prints_a_dropped_pin
- FAILED tests/test_copycat_season1.py::Vocabulary::test_starter_configs_dry_run
- FAILED tests/test_copycat_whitelist.py::WhitelistMode::test_ep01_only_whitelisted_and_unique_crops
- ERROR tests/test_copycat_clone_grid.py::MapperIntegration::test_grids_share_and_whitelist
- ERROR tests/test_copycat_clone_grid.py::MapperIntegration::test_introduction_windows_still_apply
- ERROR tests/test_copycat_clone_grid.py::MapperIntegration::test_iruka_run_is_all_iruka_without_shuriken_frames
- ERROR tests/test_copycat_clone_grid.py::MapperIntegration::test_reuse_rules_hold_again
- ERROR tests/test_copycat_clone_grid.py::MapperIntegration::test_shots_tile_the_timeline
