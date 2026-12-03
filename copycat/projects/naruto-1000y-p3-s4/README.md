# naruto-1000y-p3-s4: picture scaffolding (Part 3, 100,000 YEARS)

`shot_overrides.json` holds only `_config`: the tuning of `naruto-1000y-p2-s4` (without its grid_plan, windows, extra_inserts, chapters, beat
ranges, frame lists, cut_n and pins; `era` is `shippuden`, `avg_by_chapter` renamed to this script's chapter ids by position when the
script existed at scaffolding time), and the Counter 2.0 scoreboard ("YEARS TRAINED", gold, start 48,700, progress bar 10,000 -> 100,000, the 100,000 moment).
End scene: the last beats carry `"end_scene": true`; `_config.end_scene` = layout / darken / ramp / push; `fade_out_s` 0.
`plan/`: `plan.py` (dry-run shot list), `uses.py` (frame uses / repeated crops), `crops.py` (window-centre crops, from Part 2's
gen_s1.py), `gen.py` (cfg_base.json + plan_s4.py -> shot_overrides.json), `cfg_base.json` (this starting config).
Keys: `copycat/CONTRACT.md` sections 9, 17, 20, 21, 23-27.  Before voicing: `python -m copycat.beast check naruto-1000y-p3-s4`.
