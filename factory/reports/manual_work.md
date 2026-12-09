# Production labor baseline

Source revision fad8a70. Counts below describe observable editing outputs. An override can come from an editor's generator, so counting overrides alone would overstate the number of individual human actions.

| Measure | Part 4 S2 | Part 4 S3 |
|---|---:|---:|
| Shot override entries excluding _config | 242 | 253 |
| Entries that pin asset_id | 226 | 237 |
| Entries specifying crop | 225 | 234 |
| Duo entries | 16 | 16 |

Reproduce by loading each project's shot_overrides.json, removing _config, then counting entries containing each key. The checkpoint documents a lead review of changed S2 shots and an independent S3 review followed by a fix pass. Commit 3eedd5d records 26 changed S3 shots. The freeze first appears in f770aea and passes in 7928c5b. Commits de05c6e and 54c38f9 separately document metadata and thumbnail edits. These are observable revisions. The record does not give exact human touch-point counts, packaging labor minutes or elapsed review labor for either episode. Commit timestamps include unattended rendering.

Factory savings remain unmeasured until a comparable four-segment run completes both approvals. No labor reduction is claimed.
