# extra labels merged by wl_s1.py: close Naruto faces that pass in a night grid / night beat under the night grade
EXTRA = {k: {"ok_as_night": True} for k in ("nr_2534", "nr_1749", "nr_1183", "nr_3026", "nr_2992", "nr_2789", "nr_3022", "nr_3034", "nr_2794", "nr_3023", "nr_2513")}
# tearful / bandaged faces: only where the line wants them (keeps them out of the clone grids)
EXTRA["nr_3034"].update(only=["b044", "b135"])
EXTRA["nr_2789"].update(only=["b136", "b190..b191"])
EXTRA["nr_2860"] = {"only": ["b141..b142", "b180..b181"]}
