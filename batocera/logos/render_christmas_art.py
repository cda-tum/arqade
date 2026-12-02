"""Rasterize Robert's Christmas Surprise's hero art at logo size, for logo_christmas_surprise.py.

    cd christmas-surprise && uv run python ../batocera/logos/render_christmas_art.py

The game's own sprites are 90-160 px wide, too small to scale up to a 1024 logo without going soft,
so this renders the same SVG sources (christmas-surprise/art/) large, once, into
christmas_surprise_art/. It needs pygame-ce's `load_sized_svg`, so it runs with the game's own
environment, not the launcher's pygame 2.5.2. generate_logos.py then only loads the PNGs, and scales
them down. Santa's bobble placeholder becomes P1's blue, as tools/render_art.py does it.
"""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1] / "christmas-surprise" / "art"
OUT = HERE / "christmas_surprise_art"
BOBBLE_FILL, P1_BOBBLE = "#B0BB1E", "#4d9bff"  # tools/render_art.py: BOBBLE_FILL, BOBBLES["p1"]
SANTA_K = 600 / 90  # Santa ~600 px wide; his present at the same scale, so it stays in proportion
# name: (source svg, scale over game size)
HEROES = {
    "robert_glance": ("robert_glance", 700 / 160),
    "santa_frozen_p1": ("santa_frozen", SANTA_K),
    "present_gold": ("present_gold", SANTA_K),
}


def main() -> None:
    if not hasattr(pygame.image, "load_sized_svg"):
        raise SystemExit("needs pygame-ce: run it from christmas-surprise/ with `uv run python ...`")
    pygame.init()
    OUT.mkdir(exist_ok=True)
    for name, (src, k) in HEROES.items():
        svg = (ART / f"{src}.svg").read_text().replace(BOBBLE_FILL, P1_BOBBLE)
        w = int(re.search(r'<svg[^>]*\bwidth="(\d+)"', svg).group(1))
        h = int(re.search(r'<svg[^>]*\bheight="(\d+)"', svg).group(1))
        size = (round(w * k), round(h * k))
        with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as f:
            f.write(svg)
        try:
            surf = pygame.image.load_sized_svg(f.name, size)
        finally:
            os.unlink(f.name)
        pygame.image.save(surf, str(OUT / f"{name}.png"))
        print(f"wrote christmas_surprise_art/{name}.png {size[0]}x{size[1]}")


if __name__ == "__main__":
    main()
