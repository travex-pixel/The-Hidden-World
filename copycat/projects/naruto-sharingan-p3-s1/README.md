# naruto-sharingan-p3-s1: picture scaffolding (Part 3, 1,000 IZANAGI)

`shot_overrides.json` holds only `_config`: the tuning of `naruto-sharingan-p2-s1` (without its grid_plan, windows, extra_inserts, chapters, beat
ranges, frame lists, cut_n and pins; `era` is `shippuden`, `avg_by_chapter` renamed to this script's chapter ids by position when the
script existed at scaffolding time), and the Counter 2.0 scoreboard ("JUTSU COPIED", gold, start 3,400; the FLIP to IZANAGI LEFT is a counter beat's `flip`; during the flash-forward the badge previews "1" in the IZANAGI LEFT style).
`plan/`: `plan.py` (dry-run shot list), `uses.py` (frame uses / repeated crops), `crops.py` (window-centre crops, from Part 2's
gen_s1.py), `gen.py` (cfg_base.json + plan_s1.py -> shot_overrides.json), `cfg_base.json` (this starting config).
Keys: `copycat/CONTRACT.md` sections 9, 17, 20, 21, 23-28.  Before voicing: `python -m copycat.beast check naruto-sharingan-p3-s1`.
