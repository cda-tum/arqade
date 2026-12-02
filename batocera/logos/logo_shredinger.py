"""SHREDINGER: one skier's tracks passing both sides of a pine.

The hero is the game's quantum move. Seen from above, as the game is, one
ski track comes down the fresh snow from the upper left, forks in two the way
the game's own trails split off an H kicker, and runs past the pine on both
sides at once: the game's tree sprite (tree(2)) between the branches, SPLIT
apart. Below it, bending away to the right, is P1 in superposition, drawn as
the game draws it: two see-through copies of draw_skier joined by the purple
wave.

The look is fresh powder and nothing else, which no other icon has: the
game's own snow (snow_tile, its blue drifts and glints) running out to every
edge, pixel art scaled up by whole numbers, cold and nearly white. The title
is SHREDINGER in Press Start 2P (the game's font), solid navy over a purple
copy of itself, the way the title screen's wordmark has its purple ghosts.
"""

from __future__ import annotations

import math
import sys

import kit
import pygame

sys.path.insert(0, str(kit.ROOT / "shredinger/src"))
from shredinger import config, sprites  # noqa: E402

ROM = "shredinger"
K = 7                                   # the scene's pixel size in the square logo
BLUE = config.PEOPLE_COLORS["p1"]
HALF = config.SPLIT / 2                 # each branch's distance from the line
IN, OUT = math.tan(math.radians(30)), math.tan(math.radians(22))   # the line's slant above / below
FORK, FORK_LEN = -66, 36                # where the line forks (above the pine's foot) and over how long
SKIER = 26                              # the skier, below the pine's foot


# --- the scene ------------------------------------------------------------------------------


def snow(w: int, h: int) -> pygame.Surface:
    s = pygame.Surface((w, h))
    tile = sprites.snow_tile(w)
    for y in range(0, h, sprites.TILE_H):
        s.blit(tile, (0, y))
    return s


def _bend(v: float, length: float, slope: float) -> float:
    """Straight, then easing into `slope` over `length` (a smooth corner)."""
    if v <= 0:
        return 0.0
    if v < length:
        return slope * v * v / (2 * length)
    return slope * (v - length / 2)


def offset(u: float) -> float:
    """The line's x against the pine's, `u` scene px below the pine's foot: in from the upper
    left, straight down past the pine, then away to the right."""
    return -_bend(-45 - u, 20, IN) + _bend(u - 5, 15, OUT)


def spread(u: float) -> float:
    """Half the distance between the branches: 0 above the fork, HALF once it has opened."""
    k = min(1.0, max(0.0, (u - FORK) / FORK_LEN))
    return HALF * (3 * k * k - 2 * k * k * k)


def tracks(s: pygame.Surface, tx: float, ty: float, end: float) -> None:
    """The ski tracks, two thin lines each, cut as the game's SlopeView._tracks cuts them."""
    prev = None
    for y in range(-2, round(ty + end)):
        u = y - ty
        x = tx + offset(u)
        a = math.atan(offset(u + 1) - offset(u))
        ox, oy = math.cos(a) * 2, -math.sin(a) * 2
        d = spread(u)
        now = [(x - d, y), (x + d, y)] if d > 0.3 else [(x, y)]
        if prev is not None:
            starts = prev if len(prev) == len(now) else prev * len(now)
            for (lx, ly), (nx, ny) in zip(starts, now):
                for side in (-1, 1):
                    pygame.draw.line(s, sprites.TRACK, (lx + side * ox, ly + side * oy),
                                     (nx + side * ox, ny + side * oy))
        prev = now


def skier(s: pygame.Surface, x: float, y: float, yaw: float) -> None:
    tmp = pygame.Surface((48, 48), pygame.SRCALPHA)
    sprites.draw_skier(tmp, 24, 24, yaw, 0, BLUE, 1.25, "ride", sprites.WHITE)
    tmp.set_alpha(205)
    s.blit(tmp, (round(x - 24), round(y - 24)))


def scene(w: int, h: int, tx: float, ty: float) -> pygame.Surface:
    """The snow, the forking tracks, the pine between them and the skier below, in scene
    pixels, the pine's foot at (tx, ty)."""
    s = snow(w, h)
    tracks(s, tx, ty, SKIER - 5)
    pine = sprites.tree(2)
    pw, ph = pine.get_size()
    s.blit(sprites.shadow(pw + 4, 7), (round(tx - pw / 2 + 1), round(ty - 4)))
    s.blit(pine, (round(tx - pw / 2), round(ty - ph + 1)))
    # P1 in superposition: the wave, then both see-through branches
    cx, cy = tx + offset(SKIER), ty + SKIER
    xs = (cx - HALF, cx + HALF)
    for i in range(25):
        k = i / 24
        s.set_at((round(xs[0] + (xs[1] - xs[0]) * k), round(cy + math.sin(k * math.pi * 3) * 2)),
                 sprites.QUANTUM)
    for bx in xs:
        skier(s, bx, cy, math.degrees(math.atan(OUT)))
    return s


def blow_up(small: pygame.Surface, k: int, size: tuple[int, int]) -> pygame.Surface:
    """Nearest-neighbour by k, cut to `size`."""
    out = pygame.Surface(size)
    out.blit(kit.nearest(small, k), (0, 0))
    return out


# --- the lettering ----------------------------------------------------------------------


def title(width: int) -> pygame.Surface:
    """SHREDINGER in navy over its purple other self, a whole pixel down and to the right."""
    k = max(1, width // 84)                  # whole pixels: 10 letters of 8, and room for the ghost
    shape = kit.text_shape("SHREDINGER", kit.PIXEL_FONT, 8 * k)
    body = kit.pad(shape, 3 * k)
    out = pygame.Surface(body.get_size(), pygame.SRCALPHA)
    out.blit(kit.dilate(body, k // 2, sprites.WHITE, square=True), (k, k))
    out.blit(kit.tint(body, sprites.QUANTUM), (k, k))
    out.blit(kit.tint(body, sprites.INK), (0, 0))
    return kit.trim(out)


# --- the three layouts --------------------------------------------------------------------


def art(size: int, pad: int = 0) -> pygame.Surface:
    """The square logo, `size` px; with `pad`, on a canvas `pad` px bigger on every side,
    the snow running on out to the new edges."""
    full = size + 2 * pad
    n = math.ceil(full / K)
    o, unit = pad / K, size / K                  # the square's own scene: its corner and side
    small = scene(n, n, o + unit * 0.48, o + unit * 0.70)
    out = blow_up(small, K, (full, full))
    kit.blit_center(out, title(round(size * 0.88)), (pad + size * 0.5, pad + size * 0.15))
    return out


def wide(width: int, height: int) -> pygame.Surface:
    k = 4
    n = (math.ceil(width / k), math.ceil(height / k))
    small = scene(*n, n[0] * 0.28, n[1] * 0.66)
    out = blow_up(small, k, (width, height))
    kit.blit_center(out, title(round(width * 0.62)), (width * 0.655, height * 0.5))
    return out


def marquee() -> pygame.Surface:
    return title(1400)
