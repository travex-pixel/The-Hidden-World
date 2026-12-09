"""This distribution exposes only the offline provider."""
import tomllib
from factory.common import FACTORY, read


class Manual:
    def cost_estimate(self):
        return 0

    def generate_text(self, answer):
        cfg = tomllib.loads((FACTORY / "providers.toml").read_text())["manual"]
        if not cfg["enabled"] or cfg["price_per_unit"] != 0:
            raise ValueError("Manual provider must be enabled at zero cost")
        result = read(answer)
        return result, dict(provider="manual", operation="generate_text", units=1, cost_actual=0)

    def tag_image(self, answer):
        return self.generate_text(answer)

    def generate_image(self, *args):
        raise ValueError("Image generation disabled")
