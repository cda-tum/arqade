"""Rasterize art/*.svg to src/christmas_surprise/assets/sprites/*.png with pygame-ce's SVG loader.

    cd christmas-surprise && uv run python tools/render_art.py

Each SVG is drawn at its own width/height. A source containing BOBBLE_FILL is written twice, as
<name>_p1.png (blue bobble) and <name>_p2.png (red bobble). The game loads only the PNGs, so it runs
on the cabinet's pygame 2.5.2, which can't read SVG.
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "art"
OUT = ROOT / "src" / "christmas_surprise" / "assets" / "sprites"
BOBBLE_FILL = "#B0BB1E"
BOBBLES = {"p1": "#4d9bff", "p2": "#ff5a5a"}


def size_of(svg: str) -> tuple[int, int]:
    w = re.search(r'<svg[^>]*\bwidth="(\d+)"', svg)
    h = re.search(r'<svg[^>]*\bheight="(\d+)"', svg)
    if not (w and h):
        raise SystemExit("every source needs integer width and height on <svg>")
    return int(w.group(1)), int(h.group(1))


def render(svg: str, out: Path) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as f:
        f.write(svg)
    try:
        surf = pygame.image.load_sized_svg(f.name, size_of(svg))
    finally:
        os.unlink(f.name)
    pygame.image.save(surf, str(out))


def main(names: list[str]) -> None:
    pygame.init()
    OUT.mkdir(parents=True, exist_ok=True)
    for src in sorted(ART.glob("*.svg")):
        if names and src.stem not in names:
            continue
        svg = src.read_text()
        if BOBBLE_FILL in svg:
            for player, color in BOBBLES.items():
                render(svg.replace(BOBBLE_FILL, color), OUT / f"{src.stem}_{player}.png")
        else:
            render(svg, OUT / f"{src.stem}.png")
        print(src.stem)


if __name__ == "__main__":
    main(sys.argv[1:])
