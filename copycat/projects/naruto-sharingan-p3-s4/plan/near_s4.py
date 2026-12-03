"""near-duplicate map for this whitelist (same rule as the mapper: dHash <= NEAR_DUP, + neardup.pairs) -> plan/near_s4.json"""
import json, sys
from pathlib import Path
P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
sys.path.insert(0, str(ROOT))
from copycat import neardup
from copycat.mapper import NEAR_DUP
wl = json.load(open(P / "whitelist.json"))
V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
assets = [V[a] for a in wl if not a.startswith("_")]
hs = {a["id"]: int(a["dhash"], 16) for a in assets if a.get("dhash")}
near = {aid: {b for b, hb in hs.items() if b != aid and bin(h ^ hb).count("1") <= NEAR_DUP} for aid, h in hs.items()}
for aid, same in neardup.pairs(assets).items():
    near.setdefault(aid, set()).update(same)
near = {a: sorted(b) for a, b in near.items() if b}
json.dump(near, open(P / "plan/near_s4.json", "w"), indent=0)
print(len(near), "frames with near-duplicates")
for a, b in sorted(near.items()):
    print(a, b)
