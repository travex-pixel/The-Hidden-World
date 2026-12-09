# Measured production work

| Measure | Released Part 4 S2 | Released Part 4 S3 | Silent Alarm pilot (four compact segments) |
|---|---:|---:|---|
| Shot override entries | 242 | 253 | 24 generated beat placements |
| Explicit still pins | 226 | 237 | 0 pins entered individually |
| Entries specifying a crop | 225 | 234 | 24 framing decisions compiled |
| Duo compositions | 16 | 16 | 5 |
| Owner touch-points | Unknown | Unknown | 0 during demo, 2 operator approvals |
| Review rounds | Lead review documented | Independent review and fix pass documented | 1 final approval in the recorded replay |
| Hand-authored packaging | Exact count unavailable | Metadata and thumbnail revisions documented | 3 title ideas, 2 thumbnail concepts, 1 description, 1 pinned question, plus hooks and direction |
| Minutes of human effort | Unrecorded | Unrecorded | Unrecorded |

Production counts come from each segment's shot_overrides.json after excluding _config. Count entries containing asset_id, crop, and duo respectively. Compare handoff/CHECKPOINT.md and commits 3eedd5d (26 changed S3 shots), f770aea and 7928c5b (freeze correction), de05c6e and 54c38f9 (packaging revisions).

The pilot compiler placed all 24 beats, made four sheets and two thumbnail designs, and compiled eight Shorts. Its author supplied per-beat visual subjects, six reusable chin measurements and one deliberate subject revision for S4 b003. Each of the 24 placements could be reviewed without entering a shot pin. The historical pin counts establish scale. The pilot has fewer shots and cannot establish a per-episode saving of 226 or 237 edits.

Wall-clock generation took 0.131 minutes, approval-time review checks took 0.134 minutes, and full replay took 0.308 minutes. The timer measured machine execution. The source history has no itemized labor timer from which to calculate human minutes saved. See replay.json for raw seconds.
