"""This distribution exposes only the offline provider."""

import tomllib
from factory.common import FACTORY, ROOT, read
from .budget import Ledger


class Manual:
    def cost_estimate(self):
        return 0

    def generate_text(self, answer, run="manual", operation="generate_text"):
        cfg = tomllib.loads((FACTORY / "providers.toml").read_text())["manual"]
        if not cfg["enabled"] or cfg["price_per_unit"] != 0:
            raise ValueError("Manual provider must be enabled at zero cost")
        ledger = Ledger(ROOT / ".cache/factory/costs.sqlite")
        token = ledger.reserve("manual", run, self.cost_estimate(), cfg)
        result = read(answer)
        ledger.settle(token, 0)
        return result, dict(
            provider="manual", operation=operation, units=1, cost_actual=0
        )

    def tag_image(self, answer):
        return self.generate_text(answer, operation="tag_image")

    def generate_image(self, *args):
        raise ValueError("Image generation disabled")
