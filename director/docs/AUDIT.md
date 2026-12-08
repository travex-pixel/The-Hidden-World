# Repository audit (2026-12-08)

Read-only audit of all 15 remote branches of `travex-pixel/The-Hidden-World`.
The base of this branch is `ccr-e2ef3d09-tm9f6h`.

| Format | Branch(es) | Works | Reusable | Needs integration | Unavailable |
|---|---|---|---|---|---|
| Hidden World edu-mystery shorts | base; 3D ep005–010 on `ccr-81b3ca7d-1urwqs` | ✓ pipeline + ep001–003. **Connected as adapter `hidden-world`** | schema, verify, workflows, YouTube upload | merging the 3D kit | – |
| Psychology thrillers | base (FIVE MESSAGES, ep004); `ccr-b0b9b5f2-0dry92` (Quiet Game shorts, diverged); `claude/quiet-game-long-form-episode-x1sy0a`; `claude/psychology-shorts-engine-3ltv9q` | ✓ (ep004 is the DIRECTOR test fixture) | cast rig, series QA | b0b9 diverges and has a conflicting YouTube workflow | – |
| True crime shorts / documentaries | `ccr-67645e21-nwgkaq` (diverged fork, 122 episodes, richer QA); `claude/true-crime-documentary-vwz6m8` (16:9 films) | ✓ on their branches | QA modules (audio, motion, safety, engage, caption-safe) | separate pipeline fork | – |
| Naruto alternate-universe (COPYCAT) | **`ccr-3c48c771-jp052b` (confirmed)**; COPYCAT plus Reddit mode on `ccr-ead63442-mk1n11` | ✓ 4 masters, shorts, metadata | compositor, qa_verify, packaging | visuals are harvested official anime stills (gitignored), which is a **rights review** issue; optional Fish Audio is paid | – |
| Reddit-inspired animated stories | `ccr-ead63442-mk1n11` (`copycat/reddit_anime`) | engine only | render/build | needs episodes; not tested end to end | no finished video |
| History / What-If, PURGE choice stories, storyforge | `claude/cinematic-historical-docs-ugi8ux`, `ccr-21716fbe-03vmof`, `ccr-7be0a165-arls1n` | ✓ | – | – | – |
| **BREAKPOINT** simulation entertainment | – | – | PURGE branching HTML is the nearest analogue | – | **not found on any branch** |

## Measured in this session

- `python -m pipeline.schema ep003-metronome-bridge` → OK.
- ep004 preview render (540×960, 15 fps, 45.5 s) through DIRECTOR's runner: **74 s**,
  12/12 stock verify checks pass.
- The repo pins `playwright@1.56.1`, whose browser build is not preinstalled in
  cloud sessions. DIRECTOR injects the preinstalled Chromium at runtime
  (`adapters/hidden-world/pw-preload.mjs`) without modifying `pipeline/render.mjs`.
- Stock `pipeline/verify.py` does **not** detect a blank or frozen scene: a seeded
  blank scene passed all 12 checks. DIRECTOR's extra QA (ffmpeg
  `freezedetect`/`blackdetect`) caught it as a 4.1 s freeze in `s08_frozen`.
