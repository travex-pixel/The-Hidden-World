# Handoff

## Repository survey and native baseline

See docs/SURVEY.md for integration points and reports/EVIDENCE.md for commands and outcomes. Run the four native checks there from the repository root using the requirements.txt dependencies. The script and continuity baselines passed. Full picture validation requires the missing source images. Resolve the domain contract before freezing the package schema. No package is ready for production.

## Labor and suite baseline

See reports/manual_work.md for the S2/S3 override counts and their limits. Run pytest -q in a disposable checkout with the vault restored to compare against reports/EVIDENCE.md. The missing media and engine domain contract remain open.

## Production refresh

Merged the production branch and adopted its engine domain anime_naruto, franchise naruto, format whatif. Ran baseline tests in a disposable checkout with the supplied timing archive so fixtures cannot alter production. Use tracked handoff stills as explicitly identified reference copies where the vault is offline.
