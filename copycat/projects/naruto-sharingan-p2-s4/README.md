# naruto-sharingan-p2-s4: picture scaffolding (script not written yet)

`shot_overrides.json` holds only `_config`: the tuning of `naruto-sharingan-s4` (without its grid_plan, windows, extra_inserts,
chapters, beat ranges, frame lists and pins), the scoreboard ("JUTSU COPIED", gold from frame 0, no number milestone:
`moment_years: null`), `fade_in_s` 0.4 on s1 only, `fade_out_s` 1.5 on s4 only.  `plan/` = the generic helpers (`plan.py`,
`uses.py`; `cfg_base.json` = this starting config).  Keys: `copycat/CONTRACT.md` sections 9, 17, 20, 21.

## TODO once the scripts exist (the mapper stops with a clear error while a placeholder is left)

| Segment | `_config.scoreboard` key | Set to |
|---|---|---|
| s1 | `start_years` | 1000 (set) |
| s2 | `start_years` | `"TODO"` -> s1's last counter value |
| s3 | `start_years` | `"TODO"` -> s2's last counter value |
| s3 | `moment_beat` | `"TODO"` -> id of the counter beat where the eye changes shape (the "MANGEKYO" moment, plan section 2). If the script puts it in another segment, move `moment_beat` there. |
| s4 | `start_years` | `"TODO"` -> s3's last counter value |

Also: `avg_by_chapter` still uses Part 1's chapter ids; rename the keys to the new script's chapter ids.
