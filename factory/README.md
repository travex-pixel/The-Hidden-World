# What If pre-production factory

The included **Silent Alarm** pilot contains four original, unvoiced Naruto segments. Start in the repository root. Use the project Python environment with requirements.txt installed, then run `python -m pip install -e ./factory`. The engine stays in its existing checkout. Run `python -m factory.assets_restore` to restore the 16 tracked reference stills by ID and dHash. `factory images index` rebuilds the local catalog.

## Five commands from premise to installed pilot

Use a fresh package directory. Read and edit the manual provider answers before approving them. These example answers belong to the hospital-bell premise.

```sh
factory new factory/packages/naruto-bell/my-pilot --series naruto-bell --premise 'What if Naruto rang an alarm that only the birds could hear?'
factory direction factory/packages/naruto-bell/my-pilot --answer factory/examples/direction.json --approve
factory generate factory/packages/naruto-bell/my-pilot --answer factory/examples/answers.json
factory review factory/packages/naruto-bell/my-pilot --approve
factory install factory/packages/naruto-bell/my-pilot --as naruto-belltest
```

`factory check PACKAGE` returns the live validator report. `factory export PACKAGE` writes a deterministic ZIP containing the reviewed files and their SHA-256 manifest. Existing project IDs are protected. Start the interactive version with `factory serve PATH_TO_NEW_PACKAGE` and visit the loopback address on port 3027.

## Workflow

```text
premise + series continuity
  -> manual direction answer -> direction approval
  -> manual segment answers
  -> deterministic script compilation, index search, framing and packaging
  -> native script, handover, preflight and estimated mapper checks
  -> illustrated review + counter ledger + costs -> review approval
  -> checked install or reproducible ZIP
```

**Model-assisted work** consists of direction, writing, and title or hook ideation. The shipped manual provider accepts JSON supplied by an operator. **Deterministic work** covers compilation, image selection, checks, thumbnails, contact sheets, install and export. Reproducibility includes the chosen manual answers, source images, dependency versions, and recorded approval events. Fresh operator approvals have fresh timestamps.

The pilot uses a first-part, short-form profile with three chapters per segment and one counter tick per segment. Source assets, generated binaries and validation coverage are recorded in the package reports. See [operations](docs/OPERATIONS.md), [checks](docs/CHECKS.md), and [acceptance evidence](reports/EVIDENCE.md).
