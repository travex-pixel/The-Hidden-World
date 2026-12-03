# naruto-sharingan-p3-s4: picture scaffolding (Part 3, 1,000 IZANAGI)

`shot_overrides.json` holds only `_config`: the tuning of `naruto-sharingan-p2-s4` (without its grid_plan, windows, extra_inserts, chapters, beat
ranges, frame lists, cut_n and pins; `era` is `shippuden`, `avg_by_chapter` renamed to this script's chapter ids by position when the
script existed at scaffolding time), and the Counter 2.0 scoreboard ("IZANAGI LEFT", blood-red, counting down from 400).
End scene: the last beats carry `"end_scene": true`; `_config.end_scene` = layout / darken / ramp / push; `fade_out_s` 0.

## TODO (the owner fills it; the mapper and the audio build stop with a clear error until then)

| key | set to |
|---|---|
| `_config.scoreboard.moment_beat` | `"TODO"` -> the id of the counter beat with `"years": 1` (the "1 LEFT" moment; set it in `plan/cfg_base.json` too) |

`plan/`: `plan.py` (dry-run shot list), `uses.py` (frame uses / repeated crops), `crops.py` (window-centre crops, from Part 2's
gen_s1.py), `gen.py` (cfg_base.json + plan_s4.py -> shot_overrides.json), `cfg_base.json` (this starting config).
Keys: `copycat/CONTRACT.md` sections 9, 17, 20, 21, 23-27.  Before voicing: `python -m copycat.beast check naruto-sharingan-p3-s4`.
