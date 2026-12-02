"""The game's pixel art, drawn in code (no image files): the snow, trees,
rocks, kickers, cliffs and the skiers themselves. The logo
(batocera/logos/logo_shredinger.py) draws with these too.

Everything is seen from above and a little from the uphill side: things
stand up the screen from their base, which is where they touch the snow.
"""

from __future__ import annotations

import math
import random
from functools import lru_cache

import pygame

# --- Palette -------------------------------------------------------------------------------
SNOW = (236, 242, 250)
SNOW_SPECK = (222, 231, 245)
DRIFT = (226, 234, 248)
SNOW_GLINT = (252, 253, 255)
TRACK = (204, 215, 236)
SHADOW = (178, 192, 222)
POWDER = (247, 250, 255)
POWDER_SPARK = (210, 228, 252)
ICE = (190, 222, 244)
ICE_LIGHT = (222, 240, 252)
TREE_DARK = (18, 62, 48)
TREE = (30, 92, 66)
TREE_LIGHT = (58, 128, 88)
TRUNK = (92, 62, 40)
ROCK_DARK = (74, 77, 92)
ROCK = (108, 111, 126)
ROCK_LIGHT = (150, 153, 168)
KICKER_SIDE = (200, 212, 234)
KICKER_TOP = (246, 249, 255)
KICKER_LIP = (150, 168, 204)
POLE = (34, 40, 60)
POLE_FLAG = (240, 200, 30)
QUANTUM = (150, 80, 240)
QUANTUM_LIGHT = (205, 170, 255)
ORB = (40, 210, 225)
ORB_LIGHT = (190, 250, 255)
RAIL_METAL = (182, 188, 204)
RAIL_LIGHT = (240, 244, 252)
RAIL_DARK = (56, 62, 80)
CLIFF = (88, 90, 104)
CLIFF_DARK = (56, 58, 72)
CLIFF_LIGHT = (126, 128, 142)
NAVY = (16, 24, 48)
INK = (20, 28, 56)
WHITE = (255, 255, 255)
SKI = (30, 32, 44)
SKIN = (238, 196, 160)

TILE_H = 96


@lru_cache(maxsize=None)
def snow_tile(width: int) -> pygame.Surface:
    """Packed snow with a little texture; tiles downwards every TILE_H rows."""
    tile = pygame.Surface((width, TILE_H))
    tile.fill(SNOW)
    rng = random.Random(5)
    for _ in range(width // 70):   # soft drifts, a shade bluer, running across the slope
        w, h = rng.randrange(60, 160), rng.randrange(8, 18)
        x, y = rng.randrange(-40, width), rng.randrange(4, TILE_H - h - 4)
        pygame.draw.ellipse(tile, DRIFT, (x, y, w, h))
        pygame.draw.ellipse(tile, SNOW, (x + 6, y - 3, w - 10, h - 2))
    for _ in range(width * TILE_H // 90):
        x, y = rng.randrange(width), rng.randrange(TILE_H)
        tile.set_at((x, y), SNOW_SPECK)
        if rng.random() < 0.3:
            tile.set_at(((x + 1) % width, y), SNOW_SPECK)
    for _ in range(width * TILE_H // 700):
        tile.set_at((rng.randrange(width), rng.randrange(TILE_H)), SNOW_GLINT)
    return tile


@lru_cache(maxsize=None)
def tree(size: int) -> pygame.Surface:
    """A snowy pine. Its base (the trunk's foot) is the bottom middle."""
    w, h = (18, 22, 26)[size], (27, 33, 39)[size]
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    cx = w / 2
    trunk_h = 4
    pygame.draw.rect(surf, TRUNK, (cx - 1.5, h - trunk_h, 3, trunk_h))
    tiers = 3
    for i in range(tiers):
        top = (h - trunk_h) * i / (tiers + 0.6)
        bottom = (h - trunk_h) * (i + 1.6) / (tiers + 0.6)
        half = w / 2 * (0.55 + 0.45 * (i + 1) / tiers)
        pygame.draw.polygon(surf, TREE_DARK, [(cx, top), (cx - half, bottom), (cx + half, bottom)])
        pygame.draw.polygon(surf, TREE, [(cx, top + 1), (cx - half + 2, bottom - 1), (cx + 1, bottom - 1)])
        pygame.draw.polygon(surf, TREE_LIGHT, [(cx, top + 2), (cx + half - 3, bottom - 2), (cx + 1, bottom - 2)])
        # snow along the tier's edge, more on the left (the light comes from up-left)
        for k in range(int(half)):
            if (k * 7 + i * 3) % 5 < 3:
                y = bottom - 1 - (k % 2)
                surf.set_at((int(cx - half + 1 + k), int(y)), SNOW_GLINT)
        pygame.draw.line(surf, WHITE, (cx, top), (cx - half * 0.5, top + (bottom - top) * 0.5))
    return surf


@lru_cache(maxsize=None)
def rock(size: int) -> pygame.Surface:
    w, h = (14, 20)[size], (10, 14)[size]
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    pts = [(1, h - 2), (2, h * 0.4), (w * 0.3, 1), (w * 0.7, 2), (w - 1, h * 0.45), (w - 2, h - 1)]
    pygame.draw.polygon(surf, ROCK_DARK, pts)
    pygame.draw.polygon(surf, ROCK, [(2, h - 3), (3, h * 0.42), (w * 0.3, 2), (w * 0.62, 3), (w * 0.62, h - 3)])
    pygame.draw.polygon(surf, ROCK_LIGHT, [(3, h * 0.42), (w * 0.3, 2), (w * 0.45, h * 0.35)])
    pygame.draw.polygon(surf, SNOW_GLINT, [(w * 0.22, 3), (w * 0.3, 1), (w * 0.7, 2), (w * 0.62, 4), (w * 0.35, 5)])
    return surf


def shadow(width: int, height: int) -> pygame.Surface:
    return _shadow(max(2, width), max(1, height))


@lru_cache(maxsize=256)
def _shadow(width: int, height: int) -> pygame.Surface:
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, SHADOW + (200,), (0, 0, width, height))
    return surf


@lru_cache(maxsize=None)
def kicker(size: int, quantum: bool) -> pygame.Surface:
    """A snow kicker from above: the ramp rises towards the lip at the bottom.
    The surface is the kicker's footprint plus room for its lip shadow and poles."""
    from shredinger.config import KICKER_SIZE

    w, length = KICKER_SIZE[size]
    pad = 4
    surf = pygame.Surface((w + 2 * pad, length + pad + 6), pygame.SRCALPHA)
    for row in range(length):
        k = row / max(1, length - 1)            # 0 at the foot, 1 at the lip
        inset = 4 * (1 - k)
        top = tuple(int(a + (b - a) * k) for a, b in zip(DRIFT, KICKER_TOP))
        left, right = pad + inset, pad + w - 1 - inset
        pygame.draw.line(surf, top, (left, pad + row), (right, pad + row))
        wall = max(1, round(3 * k))             # the side walls get taller towards the lip
        pygame.draw.line(surf, KICKER_SIDE, (left, pad + row), (left + wall - 1, pad + row))
        pygame.draw.line(surf, KICKER_LIP, (right - wall + 1, pad + row), (right, pad + row))
    lip = pad + length
    pygame.draw.rect(surf, KICKER_LIP, (pad, lip - 2, w, 2))
    pygame.draw.rect(surf, WHITE, (pad + 2, lip - 3, w - 4, 1))
    for i in range(5):                           # the drop off the lip throws a shadow
        pygame.draw.line(surf, SHADOW + (210 - 40 * i,), (pad + 1, lip + i), (pad + w - 2, lip + i))
    edge = QUANTUM if quantum else POLE
    flag = QUANTUM_LIGHT if quantum else POLE_FLAG
    for px in (pad - 1, pad + w):
        pygame.draw.line(surf, edge, (px, lip - 7), (px, lip))
        pygame.draw.rect(surf, flag, (px - (2 if px < pad else 0), lip - 7, 3, 2))
    if quantum:
        pygame.draw.rect(surf, QUANTUM, (pad, pad + 2, w, length - 2), 1)
        cx, top, bottom = pad + w // 2, pad + 6, pad + length - 5
        for dx in (-5, 4):
            pygame.draw.rect(surf, QUANTUM, (cx + dx, top, 2, bottom - top))
        pygame.draw.rect(surf, QUANTUM, (cx - 5, (top + bottom) // 2 - 1, 11, 2))
    return surf


@lru_cache(maxsize=64)
def cliff(width: int, face: int) -> pygame.Surface:
    """A cliff band: the snow's edge (a cornice), the rock face below, and the
    shadow it throws on the snow underneath. Its ledge is the top row."""
    shadow_h = 8
    surf = pygame.Surface((width, face + shadow_h), pygame.SRCALPHA)
    rng = random.Random(width * 31 + face)
    pygame.draw.rect(surf, CLIFF, (0, 2, width, face - 2))
    for _ in range(width // 4):
        x = rng.randrange(width)
        y = rng.randrange(3, max(4, face - 2))
        pygame.draw.line(surf, CLIFF_DARK, (x, y), (x + rng.randrange(-2, 3), min(face - 1, y + rng.randrange(3, 9))))
    for _ in range(width // 6):
        x = rng.randrange(width)
        y = rng.randrange(3, max(4, face - 3))
        pygame.draw.line(surf, CLIFF_LIGHT, (x, y), (x + 2, y))
    for x in range(0, width, 3):   # snow streaks running down the face
        if rng.random() < 0.35:
            pygame.draw.line(surf, SNOW_SPECK, (x, 2), (x, 2 + rng.randrange(2, max(3, face // 2))))
    for x in range(width):          # the cornice: a lumpy white lip
        lip = 2 + (1 if (x * 13) % 7 < 3 else 0)
        pygame.draw.line(surf, SNOW_GLINT, (x, 0), (x, lip))
    for y in range(shadow_h):
        alpha = int(160 * (1 - y / shadow_h))
        pygame.draw.line(surf, SHADOW + (alpha,), (0, face + y), (width - 1, face + y))
    pygame.draw.line(surf, CLIFF_DARK, (0, face - 1), (width - 1, face - 1))
    return surf


@lru_cache(maxsize=128)
def patch(kind: str, w: int, h: int) -> pygame.Surface:
    """Powder (deep, sparkly) or ice (glossy): flat, painted under the tracks."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    rng = random.Random(w * 7 + h)
    if kind == "powder":
        pygame.draw.ellipse(surf, POWDER, (0, 0, w, h))
        for _ in range(w * h // 60):
            x, y = rng.randrange(w), rng.randrange(h)
            if ((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2 < 0.85:
                surf.set_at((x, y), POWDER_SPARK)
    else:
        pygame.draw.ellipse(surf, ICE, (0, 0, w, h))
        pygame.draw.ellipse(surf, ICE_LIGHT, (w * 0.15, h * 0.15, w * 0.5, h * 0.35))
        for _ in range(w // 8):
            x = rng.randrange(int(w * 0.2), int(w * 0.8))
            y = rng.randrange(int(h * 0.3), int(h * 0.8))
            pygame.draw.line(surf, ICE_LIGHT, (x, y), (x + rng.randrange(4, 9), y - 1))
    return surf


@lru_cache(maxsize=32)
def mogul(radius: int) -> pygame.Surface:
    """A bump: lit on its uphill side, shaded below."""
    d = radius * 2
    surf = pygame.Surface((d, d), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, SHADOW + (110,), (1, radius * 0.6, d - 2, radius * 1.4))
    pygame.draw.ellipse(surf, SNOW_GLINT + (230,), (2, 1, d - 4, radius * 1.2))
    return surf


def orb(t: float) -> pygame.Surface:
    return _orb(int(t * 8) % 8)


@lru_cache(maxsize=None)
def _orb(frame: int) -> pygame.Surface:
    from shredinger.fonts import load_font

    surf = pygame.Surface((17, 17), pygame.SRCALPHA)
    glow = 7 + (1 if frame in (2, 3, 4) else 0)
    pygame.draw.circle(surf, ORB + (70,), (8, 8), glow + 1)
    pygame.draw.circle(surf, ORB, (8, 8), 6)
    pygame.draw.circle(surf, ORB_LIGHT, (6, 6), 2)
    psi = load_font(8).render("ψ", False, INK)
    surf.blit(psi, (8 - psi.get_width() // 2 + 1, 8 - psi.get_height() // 2 + 1))
    return surf


def shade(color, k: float) -> tuple[int, int, int]:
    """Lighter (k > 0) or darker (k < 0)."""
    if k >= 0:
        return tuple(int(c + (255 - c) * k) for c in color)
    return tuple(int(c * (1 + k)) for c in color)


def draw_skier(surf: pygame.Surface, x: float, y: float, yaw: float, flip: float,
               color, scale: float = 1.0, pose: str = "ride", outline=None) -> None:
    """A skier seen from above, centred on (x, y), facing `yaw` degrees from
    straight down the screen (positive turns to the right), `flip` degrees
    through a backflip. Poses: ride, tuck, grab, crash."""
    a = math.radians(yaw)
    fx, fy = math.sin(a), math.cos(a)        # forward: towards the ski tips
    px, py = math.cos(a), -math.sin(a)       # to the skier's left as seen from above
    fl = math.cos(math.radians(flip))        # a flip shortens the skier along forward
    upside_down = fl < 0

    def at(along: float, side: float) -> tuple[float, float]:
        return (x + (fx * along * fl + px * side) * scale, y + (fy * along * fl + py * side) * scale)

    ski_color = SKI
    base = shade(color, 0.5)

    def skis() -> None:
        for side in (-2.2, 2.2):
            if pose == "crash":
                continue
            tail, tip = at(-7.5, side), at(8.5, side * (0.8 if pose == "tuck" else 1.0))
            pygame.draw.line(surf, base if upside_down else ski_color, tail, tip, max(1, round(1.4 * scale)))
            surf.set_at((int(tip[0]), int(tip[1])), shade(color, 0.3))

    def body() -> None:
        lean = 1.5 if pose == "tuck" else 0.0
        r = (3.2 if pose in ("tuck", "grab") else 3.8) * scale
        cx, cy = at(-0.5 + lean, 0)
        for side in (-1, 1):   # poles
            hand = at(0.5 + lean, side * 4.2)
            pygame.draw.line(surf, POLE, hand, at(-6.5, side * 5.0), 1)
        pygame.draw.circle(surf, outline or shade(color, -0.45), (cx, cy), r + 1)
        pygame.draw.circle(surf, color, (cx, cy), r)
        pygame.draw.circle(surf, shade(color, 0.35), (cx - 1 * scale, cy - 1 * scale), max(1, r * 0.35))
        hx, hy = at(1.8 + lean, 0)
        pygame.draw.circle(surf, shade(color, -0.55), (hx, hy), 2.4 * scale)
        pygame.draw.circle(surf, shade(color, -0.2), (hx - 0.6, hy - 0.6), 1.1 * scale)
        if pose == "grab":
            gx, gy = at(5.5, -2.2)
            pygame.draw.line(surf, color, (cx, cy), (gx, gy), max(1, round(1.5 * scale)))
            pygame.draw.circle(surf, SKIN, (gx, gy), 1.2 * scale)

    if pose == "crash":
        for side, twist in ((-1, 0.8), (1, -1.1)):
            b = a + twist
            sx, sy = x + side * 5 * scale * math.cos(a), y - side * 5 * scale * math.sin(a)
            pygame.draw.line(surf, ski_color, (sx - 7 * scale * math.sin(b), sy - 7 * scale * math.cos(b)),
                             (sx + 7 * scale * math.sin(b), sy + 7 * scale * math.cos(b)), max(1, round(1.4 * scale)))
        pygame.draw.circle(surf, outline or shade(color, -0.45), (x, y), 4.4 * scale)
        pygame.draw.circle(surf, color, (x, y), 3.6 * scale)
        pygame.draw.circle(surf, shade(color, -0.55), (x + fx * 3 * scale, y + fy * 3 * scale), 2.2 * scale)
        return
    if upside_down:
        body()
        skis()
    else:
        skis()
        body()
