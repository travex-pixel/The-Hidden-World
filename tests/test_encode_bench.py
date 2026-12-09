from copycat.encode_bench import window_zones


def test_whole_file_keeps_the_zones():
    assert window_zones("0,1200,b=3.0", None, None) == "0,1200,b=3.0"
    assert window_zones("0,1200,b=3.0", 0.0, 40) == "0,1200,b=3.0"


def test_windows_shift_and_clip_programme_zones():
    assert window_zones("0,1200,b=3.0", 20, 40) == "0,600,b=3.0"
    assert window_zones("0,1200,b=3.0", 500, 40) is None
    assert window_zones("0,1200,b=3.0/13700,14500,b=3.0", 450, 40) == "200,1000,b=3.0"
    assert window_zones("0,1200,b=3.0/13700,14500,b=3.0", 470, 40) == "0,400,b=3.0"
