from factory.common import FACTORY, ROOT, read
from copycat.domain_gate import AssetDomainGate


def dry_run():
    current = {
        a["id"]: a for a in read(ROOT / "assets/cache/naruto/vault.json")["assets"]
    }
    additions = read(FACTORY / "assets/vault_additions.json")["assets"]
    gate = AssetDomainGate("anime_naruto", "naruto")
    for key, row in additions.items():
        if key in current:
            raise ValueError(f"{key} already exists")
        gate.require(row)
        missing = (
            set("source_url dhash sha256 w h tags provenance".split()) - row.keys()
        )
        if missing:
            raise ValueError(f"{key}: missing {sorted(missing)}")
        if row["provenance"].get("generated"):
            raise ValueError(f"{key}: generated source")
    return dict(existing=len(current), would_add=sorted(additions))
