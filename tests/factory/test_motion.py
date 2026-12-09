from PIL import Image
from factory.checks.motion import encoded_probe


def test_encoded_x264_detects_static_hold(tmp_path):
    source = tmp_path / "flat.png"
    Image.new("RGB", (1920, 1080), "gray").save(source)
    sample = encoded_probe(dict(id="s164", start=0, end=1, cam_amp=0.3), source)
    assert sample["frozen"] and sample["sample_frames"] == 30
