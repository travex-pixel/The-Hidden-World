"""Rebuild offline review images from the recorded source files."""

from PIL import Image, ImageDraw, ImageFont, ImageOps
from copycat.thumbnail import word_layer
from factory.common import ROOT, sha, read


def render(package, out):
    out.mkdir(parents=True, exist_ok=True)
    assets = read(package / "assets/manifest.json")["assets"]

    def source(key):
        path = ROOT / assets[key]["path"]
        if sha(path) != assets[key]["sha256"]:
            raise ValueError(f"{key}: source hash mismatch")
        with Image.open(path) as image:
            return image.convert("RGB")

    font = ImageFont.truetype("DejaVuSans.ttf", 17)
    paths = []
    for seg in sorted((package / "segments").iterdir()):
        shots = read(seg / "picture_plan.json")
        sheet = Image.new("RGB", (900, ((len(shots) + 1) // 2) * 340), "#141719")
        draw = ImageDraw.Draw(sheet)
        import textwrap

        for i, s in enumerate(shots):
            x, y = (i % 2) * 450, (i // 2) * 340
            tile = ImageOps.fit(source(s.get("listener", s["id"])), (442, 210))
            if s.get("listener"):
                tile.paste(ImageOps.fit(source(s["id"]), (132, 77)), (291, 15))
            elif isinstance(s.get("crop"), dict):
                crop = s["crop"]
                im = source(s["id"])
                w, h = im.size
                z = crop["zoom"]
                im = im.crop(
                    ((1 - 1 / z) * w / 2, (1 - 1 / z) * h, (1 + 1 / z) * w / 2, h)
                )
                tile = ImageOps.fit(im, (442, 210))
            sheet.paste(tile, (x, y))
            draw.multiline_text(
                (x + 4, y + 215),
                s["beat"]
                + "   "
                + s["id"]
                + "\n"
                + "\n".join(textwrap.wrap(s["text"], 47)),
                font=font,
            )
        path = out / (seg.name + ".jpg")
        sheet.save(path, quality=87)
        paths.append(path)
    for i, c in enumerate(read(package / "packaging/titles.json")["concepts"], 1):
        image = Image.new("RGB", (1280, 720), "#171b23")
        # The image and words occupy disjoint columns for face-safe typography.
        image.paste(ImageOps.fit(source(c["asset"]), (750, 720)), (530, 0))
        layer, _ = word_layer(c["text"], 86, "white", width=425)
        image.paste(layer, ((530 - layer.width) // 2, (720 - layer.height) // 2), layer)
        for ext in ("jpg", "png"):
            path = out / f"thumbnail-{i}.{ext}"
            image.save(path)
            if path.stat().st_size >= 2_000_000:
                raise ValueError(f"Thumbnail too large: {path}")
            paths.append(path)
    return {p.name: sha(p) for p in paths}
