"""Restore exact tracked reference copies into missing vault image slots."""

import shutil
from PIL import Image
from factory.common import ROOT, read
from copycat.visuals.imgutil import dhash


def restore():
    assets = {
        a["id"]: a for a in read(ROOT / "assets/cache/naruto/vault.json")["assets"]
    }
    count = 0
    for source in sorted(
        ROOT.glob("handoff/chatgpt-part4/reference_stills/*__nr_*.jpg")
    ):
        key = source.stem.split("__")[-1]
        a = assets[key]
        with Image.open(source) as im:
            if im.size != (a["width"], a["height"]) or dhash(im) != a["dhash"]:
                raise ValueError(f"{key} does not match the vault")
        dest = ROOT / "assets/cache/naruto/images" / (key + ".jpg")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            continue
        with dest.open("xb") as out, source.open("rb") as src:
            shutil.copyfileobj(src, out)
        count += 1
    return count


if __name__ == "__main__":
    print(restore(), "reference stills restored")
