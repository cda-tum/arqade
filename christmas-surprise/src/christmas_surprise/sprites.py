"""The cartoon sprites: PNGs rasterized from art/*.svg by tools/render_art.py.

The SVGs are written by tools/draw_art.py, which keeps the shared heads and bodies in one place.

Every size is in internal pixels (960x540), so sprites are drawn unscaled. Characters face right
(the renderer flips them for left), except `santa_peek`, which looks left, toward the bed, from
behind a hiding spot. Santa's sprites, except `santa_puff`, come as `_p1` (blue bobble) and `_p2`
(red bobble).

The scene the art was drawn for (bottom-centre anchors unless noted):

- `room` at (0, 0); its window opening is x 380-500, y 90-260. `window_frame` at (370, 80), over the
  sky; the room repeats the frame's outer edge, so it may go before or after the room.
- `bed_back` and `bed_front` at (135, 470). Robert's poses at (102, 432): his head lies on the pillow,
  and bed_front's duvet covers him to the shoulders. `robert_look` brings its own duvet fold, so it
  goes over `bed_front`. EYE gives his open eye, where the beams start, from the pose's anchor.
- `nightstand` at (295, 470), the lamp on its top at (296, 390).
- The furniture at its room.py spot's centre on FLOOR_Y; `curtain` at (355, 470) meets the room's
  painted upper curtain at its tie-back.
- `beam_*` anchor at their left middle, the apex, at Robert's eyes. Their colour fades to black as
  their alpha does, so they work blended with BLEND_ADD (which ignores alpha) as well as normally.
"""

from __future__ import annotations

from pathlib import Path

import pygame

DIR = Path(__file__).parent / "assets" / "sprites"

_BASE: dict[str, tuple[int, int]] = {
    "room": (960, 540),
    "window_frame": (140, 190),
    "bed_back": (260, 200),
    "bed_front": (260, 90),
    "nightstand": (60, 80),
    "lamp_off": (40, 50),
    "lamp_on": (40, 50),
    "curtain": (70, 260),
    "desk": (110, 110),
    "wardrobe": (90, 230),
    "armchair": (80, 110),
    "tree": (120, 250),
    "fireplace": (140, 200),
    "stocking": (30, 50),
    "sack": (60, 60),
    "robert_asleep_0": (160, 120),
    "robert_asleep_1": (160, 120),
    "robert_stir": (160, 120),
    "robert_glance": (160, 120),
    "robert_look": (160, 160),
    "robert_look_blink": (160, 160),
    "robert_caught": (220, 200),
    "robert_gameover": (220, 200),
    "santa_puff": (120, 120),
    "present_green": (30, 28),
    "present_blue": (30, 28),
    "present_gold": (30, 28),
    "present_red": (30, 28),
    "tag_nightstand": (36, 36),
    "tag_desk": (36, 36),
    "tag_tree": (36, 36),
    "tag_stocking": (36, 36),
    "icon_mug": (36, 36),
    "icon_qubit": (36, 36),
    "icon_fridge": (36, 36),
    "icon_scarf": (36, 36),
    "hat_life": (34, 30),
    "burst": (260, 90),
    "beam_glance": (700, 300),
    "beam_look": (700, 300),
}
_SANTA: dict[str, tuple[int, int]] = {
    "santa_idle": (90, 110),
    **{f"santa_walk_{i}": (90, 110) for i in range(4)},
    "santa_frozen": (90, 110),
    "santa_peek": (50, 50),
}

SPRITES: dict[str, tuple[int, int]] = {
    **_BASE,
    **{f"{name}_{p}": size for name, size in _SANTA.items() for p in ("p1", "p2")},
}

# Robert's open eye relative to his pose's anchor (bottom centre): the apex of the beams.
EYE = {"robert_glance": (-7, -73), "robert_look": (14, -111)}

_TOP_LEFT = ("room", "window_frame", "burst")
_cache: dict[str, pygame.Surface] = {}


def load() -> dict[str, pygame.Surface]:
    """Every sprite by name, loaded once and converted for the display if there is one."""
    if not _cache:
        convert = pygame.display.get_surface() is not None
        for name in SPRITES:
            surf = pygame.image.load(str(DIR / f"{name}.png"))
            _cache[name] = surf.convert_alpha() if convert else surf
    return _cache


def anchor(name: str) -> tuple[int, int]:
    """The point of the sprite that is drawn at the given position."""
    w, h = SPRITES[name]
    if name.startswith("beam_"):
        return 0, h // 2
    if name in _TOP_LEFT:
        return 0, 0
    return w // 2, h
