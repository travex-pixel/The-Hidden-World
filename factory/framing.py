"""Use source measurements with native crop maths and the built-in reaction inset."""

from copycat.compositor import fill_window
from copycat.duo import geometry

# Conservative chin bounds measured on the tracked handoff reference images.
CHIN = {
    "nr_2794": 0.96,
    "nr_3023": 0.67,
    "nr_2649": 0.85,
    "nr_2665": 0.99,
    "nr_3009": 0.84,
    "nr_2424": 1.0,
}


def framing(asset, aspect, label=None, speaker=None):
    label = label or {}
    box = label.get("face_boxes", {}).get((speaker or "").lower())
    chin = label.get("chin_y", CHIN.get(asset))
    if isinstance(box, (tuple, list)) and len(box) == 4:
        chin = box[3] if box[3] <= 1 else box[3] / label["h"]
    if chin is None:
        return None
    for zoom in (1.0, 1.12, 1.25, 1.4, 1.55, 1.75):
        cam = dict(z=1.0, px=0.0, py=0.0, amp=1.0)
        _, top, _, height = fill_window(
            aspect, 16 / 9, (0.5, 1.0), cam, "slow_push_in", base_zoom=zoom
        )
        if (chin - top) / height * 1080 < 775:
            return dict(
                crop=dict(x=0.5, y=1.0, zoom=zoom),
                chin_y=chin,
                crop_top=top,
                crop_height=height,
                composition="Bottom-anchored push keeps the speaker above the caption band.",
            )
    # This panel never reaches the caption band, including its entrance overshoot.
    panel = geometry("inset", 2, 0, 1920, 1080)[1]
    bottom = max(y for _, y in panel) * 1.2
    return dict(
        inset=True,
        chin_y=bottom / 1080,
        crop_top=0,
        crop_height=1,
        composition="Speaker in upper reaction inset; listener holds the full frame.",
    )
