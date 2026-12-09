import pytest
from factory.checks import shot_checks, counter_proof, spoken_checks, config_checks, packaging_checks

@pytest.mark.parametrize("code,changes",[
    ("C1",dict(id="nr_1245",who=["sasuke"])),("C2",dict(age="infant")),
    ("C3",dict(chin_y=.8,speaking=True)),("C4",dict(id="sc_0341",duration=6.4,cam_amp=.3)),
    ("C7",dict(who=["kaguya"])),("C9",dict(living=True,duration=4))])
def test_shot(code,changes):
    assert code in shot_checks(dict({"id":"nr_0925","start":0},**changes),dict(itachi_alive=True,retired=["kaguya"]),[])

def test_reuse():
    still=dict(id="a",start=46,dhash="0000000000000000")
    assert shot_checks(still,{},[dict(still,id="b",start=2,dhash="0000000000000001")])==["C5"]
    assert not shot_checks(still,{},[dict(still,start=1)])

def test_counter():
    assert counter_proof(550000,[225000],[775000],[775000])[1]
    assert not counter_proof(550000,[225000],[775000],[750000])[1]

def test_spoken():
    assert spoken_checks(dict(speaker="MINATO",text="The canon breaks."),dict(dead=["minato"]))==["C7","C8"]

def test_camera():
    assert config_checks(dict(timebase="absolute",camera_profile="living"))==["C9"]

def test_packaging():
    chapters=[dict(seconds=s) for s in (0,12,22)]
    assert not packaging_checks(["a","b","c"],chapters,35,"Who rang the bell?",[dict(text="THE BELL")])
    assert packaging_checks(["a"*101,"b","c"],chapters,35,"Who rang the bell?",[])==["C10"]
