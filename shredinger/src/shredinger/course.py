"""The slope: everything on it, and the generator that lays a run out from a seed.

Pure (no pygame). A Course is a list of Things sorted by their top edge, so
`between(y0, y1)` finds what is near a skier, or on screen, with a bisect.

A run is a string of sections (a forest, a kicker line, a cliff to drop,
a rail garden, a mogul field, an H kicker) separated by short gaps, harder
further down. Sections keep their landing zones and a corridor clear, so
there is always a way through without tunnelling.
"""

from __future__ import annotations

import math
import random
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field

from shredinger import config

TREE, ROCK, KICKER, DROP, RAIL, MOGUL, POWDER, ICE, ORB, BANNER = (
    "tree", "rock", "kicker", "drop", "rail", "mogul", "powder", "ice", "orb", "banner")
OBSTACLES = (TREE, ROCK)
GROUND = (POWDER, ICE, MOGUL)   # flat: painted under the ski tracks

TREE_RADIUS = (5.0, 6.0, 7.0)
ROCK_RADIUS = (6.0, 9.0)


@dataclass(eq=False)
class Thing:
    kind: str
    x: float
    y: float
    size: int = 0
    w: float = 0.0          # width (kickers, drops, patches)
    h: float = 0.0          # kicker ramp length, drop height, patch height
    x1: float = 0.0         # rails: the far end
    y1: float = 0.0
    quantum: bool = False   # an H kicker
    decor: bool = False     # the forest beside the slope: drawn, never hit
    taken: bool = False     # an orb somebody collected
    text: str = ""
    uid: int = field(default=0, compare=False)

    # --- extents ---------------------------------------------------------------------------
    @property
    def radius(self) -> float:
        if self.kind == TREE:
            return TREE_RADIUS[self.size]
        if self.kind == ROCK:
            return ROCK_RADIUS[self.size]
        if self.kind == MOGUL:
            return float(self.size)
        if self.kind == ORB:
            return 6.0
        return 0.0

    @property
    def height(self) -> float:
        """How high above the snow it reaches: a skier lower than this hits it."""
        if self.kind == TREE:
            return config.TREE_HEIGHT
        if self.kind == ROCK:
            return config.ROCK_HEIGHT + 3 * self.size
        return 0.0

    @property
    def top(self) -> float:
        if self.kind == KICKER:
            return self.y - self.h
        if self.kind == RAIL:
            return min(self.y, self.y1)
        if self.kind in (POWDER, ICE):
            return self.y - self.h / 2
        if self.kind == DROP:
            return self.y
        if self.kind == BANNER:
            return self.y - 30
        return self.y - self.radius

    @property
    def bottom(self) -> float:
        if self.kind == KICKER:
            return self.y
        if self.kind == RAIL:
            return max(self.y, self.y1)
        if self.kind in (POWDER, ICE):
            return self.y + self.h / 2
        if self.kind == DROP:
            return self.y + self.face
        if self.kind == BANNER:
            return self.y + 4
        return self.y + self.radius

    @property
    def left(self) -> float:
        if self.kind in (KICKER, POWDER, ICE):
            return self.x - self.w / 2
        if self.kind == RAIL:
            return min(self.x, self.x1)
        if self.kind == DROP:
            return self.x
        if self.kind == BANNER:
            return config.SLOPE_LEFT
        return self.x - self.radius

    @property
    def right(self) -> float:
        if self.kind in (KICKER, POWDER, ICE):
            return self.x + self.w / 2
        if self.kind == RAIL:
            return max(self.x, self.x1)
        if self.kind == DROP:
            return self.x + self.w
        if self.kind == BANNER:
            return config.SLOPE_RIGHT
        return self.x + self.radius

    @property
    def face(self) -> float:
        """A cliff's rock face, as drawn below its edge (px on screen)."""
        return round(self.h * 0.45)

    # --- shapes ----------------------------------------------------------------------------
    def spans(self, x: float) -> bool:
        """Kickers and cliffs: is x within its width?"""
        return self.left <= x <= self.right

    def inside_patch(self, x: float, y: float) -> bool:
        rx, ry = self.w / 2, self.h / 2
        return ((x - self.x) / rx) ** 2 + ((y - self.y) / ry) ** 2 <= 1.0

    def rail_point(self, x: float, y: float) -> tuple[float, float]:
        """(t along the rail 0..1, distance from its line) for a point."""
        dx, dy = self.x1 - self.x, self.y1 - self.y
        length2 = dx * dx + dy * dy
        t = ((x - self.x) * dx + (y - self.y) * dy) / length2
        px, py = self.x + t * dx, self.y + t * dy
        return t, math.hypot(x - px, y - py)

    @property
    def rail_length(self) -> float:
        return math.hypot(self.x1 - self.x, self.y1 - self.y)

    @property
    def rail_angle(self) -> float:
        """Its direction in degrees from straight downhill, positive to the right."""
        return math.degrees(math.atan2(self.x1 - self.x, self.y1 - self.y))


class Course:
    def __init__(self, things: list[Thing], seed: int = 0, length: float = config.COURSE_LENGTH) -> None:
        for uid, thing in enumerate(things):
            thing.uid = uid
        self.things = sorted(things, key=lambda t: t.top)
        self._tops = [t.top for t in self.things]
        self.max_span = max((t.bottom - t.top for t in self.things), default=0.0)
        self.seed = seed
        self.start_y = config.START_Y
        self.finish_y = config.START_Y + length

    def between(self, y0: float, y1: float) -> list[Thing]:
        """Everything that overlaps the band y0..y1."""
        i = bisect_left(self._tops, y0 - self.max_span)
        j = bisect_right(self._tops, y1)
        return [t for t in self.things[i:j] if t.bottom >= y0]

    def reset(self) -> None:
        """Put collected orbs back (a restart on the same run)."""
        for thing in self.things:
            thing.taken = False


# --- Generation ------------------------------------------------------------------------------

OPENING = ("kickers", "forest", "rails", "quantum", "drop")
BAG = ("forest", "forest", "kickers", "kickers", "rails", "quantum", "drop", "moguls")


class _Builder:
    """Places things without overlaps and out of the zones kept clear."""

    def __init__(self, rng: random.Random) -> None:
        self.rng = rng
        self.things: list[Thing] = []
        self.solid: list[Thing] = []          # what new obstacles must keep away from
        self.clear: list[tuple[float, float, float, float]] = []   # (left, top, right, bottom)

    def keep_clear(self, left: float, top: float, right: float, bottom: float) -> None:
        self.clear.append((left, top, right, bottom))

    def add(self, thing: Thing) -> Thing:
        self.things.append(thing)
        if thing.kind not in (POWDER, ICE, BANNER):
            self.solid.append(thing)
        return thing

    def free(self, left: float, top: float, right: float, bottom: float, gap: float = 8.0,
             zones: bool = True) -> bool:
        if left < config.SLOPE_LEFT - 4 or right > config.SLOPE_RIGHT + 4:
            return False
        if zones:
            for cl, ct, cr, cb in self.clear[-40:]:
                if left < cr and right > cl and top < cb and bottom > ct:
                    return False
        for t in self.solid[-80:]:
            if (left - gap < t.right and right + gap > t.left
                    and top - gap < t.bottom and bottom + gap > t.top):
                return False
        return True

    def try_obstacle(self, x: float, y: float, kind: str | None = None) -> bool:
        rng = self.rng
        kind = kind or (TREE if rng.random() < 0.72 else ROCK)
        size = rng.randrange(3) if kind == TREE else rng.randrange(2)
        thing = Thing(kind, x, y, size)
        if not self.free(thing.left, thing.top, thing.right, thing.bottom, gap=10.0):
            return False
        self.add(thing)
        return True

    def scatter(self, top: float, bottom: float, count: int) -> None:
        rng = self.rng
        for _ in range(count * 4):
            if count <= 0:
                return
            x = rng.uniform(config.SLOPE_LEFT + 8, config.SLOPE_RIGHT - 8)
            y = rng.uniform(top, bottom)
            if self.try_obstacle(x, y):
                count -= 1

    def orb(self, x: float, y: float) -> None:
        if self.free(x - 6, y - 6, x + 6, y + 6, gap=10.0, zones=False):
            self.add(Thing(ORB, x, y))

    def patch(self, kind: str, x: float, y: float, w: float, h: float) -> None:
        self.add(Thing(kind, x, y, w=w, h=h))

    # --- sections: each lays out the band starting at y and returns its height ---------------

    def forest(self, y: float, d: float) -> float:
        rng = self.rng
        height = rng.uniform(380, 520)
        # A meandering corridor that stays clear, so the forest always has a way through.
        centre = rng.uniform(180, 460)
        amp = rng.uniform(60, 150)
        period = rng.uniform(300, 500)
        phase = rng.uniform(0, math.tau)
        half = max(26.0, 38.0 - 14.0 * d)
        for step in range(0, int(height) + 30, 30):
            cx = centre + amp * math.sin(phase + math.tau * step / period)
            cx = min(max(cx, config.SLOPE_LEFT + half), config.SLOPE_RIGHT - half)
            self.keep_clear(cx - half, y + step - 15, cx + half, y + step + 15)
            if step % 150 == 60 and rng.random() < 0.5:
                self.orb(cx, y + step)
        self.scatter(y, y + height, int(height / 100 * (5 + 7 * d)))
        if rng.random() < 0.6:
            side = rng.choice((config.SLOPE_LEFT + 50, config.SLOPE_RIGHT - 50))
            self.patch(POWDER, side, y + height * rng.uniform(0.3, 0.7), rng.uniform(80, 130), rng.uniform(90, 160))
        if rng.random() < 0.4:
            self.patch(ICE, rng.uniform(150, 490), y + height * rng.uniform(0.2, 0.8), rng.uniform(50, 90), rng.uniform(30, 50))
        return height

    def kicker_at(self, x: float, lip: float, size: int, quantum: bool = False) -> Thing:
        w, length = config.KICKER_SIZE[size]
        kicker = self.add(Thing(KICKER, x, lip, size, w=w, h=length, quantum=quantum))
        self.keep_clear(x - w / 2 - 14, lip - length - 90, x + w / 2 + 14, lip)      # the run-in
        reach = 110 + 70 * size
        self.keep_clear(x - 64, lip, x + 64, lip + reach + 60)                      # the landing
        return kicker

    def kickers(self, y: float, d: float) -> float:
        rng = self.rng
        count = rng.choice((2, 3))
        lip = y + 70
        x = rng.uniform(160, 480)
        for i in range(count):
            size = rng.choices((1, 2, 3), weights=(4 - 2 * d, 4, 1 + 4 * d))[0]
            self.kicker_at(x, lip, size, quantum=(rng.random() < 0.18))
            if rng.random() < 0.6:
                self.orb(x, lip + 60 + 30 * size)
            lip += rng.uniform(220, 280) + 30 * size
            x = min(max(x + rng.choice((-1, 1)) * rng.uniform(90, 200), 120), 520)
        height = lip - y
        self.scatter(y, y + height, int(height / 100 * (2 + 3 * d)))
        return height

    def quantum(self, y: float, d: float) -> float:
        rng = self.rng
        x = rng.uniform(220, 420)
        lip = y + 80
        self.kicker_at(x, lip, 2, quantum=True)
        # Below the landing, rows of trees 1.5 x SPLIT apart: one skier slips between two
        # trunks, but two branches 2 x SPLIT apart seldom both do, so one of them is
        # measured on a trunk and the other skis on.
        row_y = lip + 300
        for _ in range(3):
            offset = rng.uniform(-20, 20)
            for k in range(-6, 7):
                tx = x + offset + k * 1.5 * config.SPLIT + rng.uniform(-3, 3)
                if config.SLOPE_LEFT + 10 < tx < config.SLOPE_RIGHT - 10 and rng.random() < 0.8:
                    self.try_obstacle(tx, row_y + rng.uniform(-6, 6), TREE)
            row_y += rng.uniform(150, 190)
        for i in range(3):
            self.orb(x + rng.uniform(-80, 80), lip + 140 + 60 * i)
        height = row_y - y + 40
        self.scatter(y, y + height, int(height / 100 * (1 + 2 * d)))
        return height

    def drop(self, y: float, d: float) -> float:
        rng = self.rng
        ledge = y + 90
        drop_height = rng.uniform(55, 80) + 40 * d
        if rng.random() < 0.5:   # across nearly everything, a way round at one side
            gap = rng.uniform(70, 100)
            if rng.random() < 0.5:
                left, right = config.SLOPE_LEFT + gap, config.SLOPE_RIGHT + 20
            else:
                left, right = config.SLOPE_LEFT - 20, config.SLOPE_RIGHT - gap
        else:                    # a cliff band in the middle
            width = rng.uniform(220, 380)
            left = rng.uniform(config.SLOPE_LEFT + 40, config.SLOPE_RIGHT - 40 - width)
            right = left + width
        cliff = Thing(DROP, left, ledge, w=right - left, h=drop_height)
        self.add(cliff)
        self.keep_clear(left - 10, ledge - 100, right + 10, ledge + cliff.face + 300)
        if rng.random() < 0.35 + 0.3 * d:  # a kicker on the edge: a big one
            kx = rng.uniform(max(left, config.SLOPE_LEFT) + 40, min(right, config.SLOPE_RIGHT) - 40)
            w, length = config.KICKER_SIZE[1]
            self.add(Thing(KICKER, kx, ledge - 2, 1, w=w, h=length))
        for i in range(2):
            self.orb(rng.uniform(max(left, config.SLOPE_LEFT) + 30, min(right, config.SLOPE_RIGHT) - 30),
                     ledge + cliff.face + 120 + 70 * i)
        height = 90 + cliff.face + 330
        self.scatter(y + height - 60, y + height, 2)
        return height

    def rails(self, y: float, d: float) -> float:
        rng = self.rng
        count = rng.choice((2, 3))
        top = y + 50
        x = rng.uniform(160, 480)
        for _ in range(count):
            length = rng.uniform(100, 180)
            angle = math.radians(rng.uniform(-14, 14))
            x1, y1 = x + length * math.sin(angle), top + length * math.cos(angle)
            self.add(Thing(RAIL, x, top, x1=x1, y1=y1))
            self.keep_clear(x - 26, top - 90, x + 26, top)
            self.keep_clear(min(x, x1) - 30, top, max(x, x1) + 30, y1 + 170)
            top = y1 + rng.uniform(120, 170)
            x = min(max(x1 + rng.choice((-1, 1)) * rng.uniform(60, 180), 120), 520)
        height = top - y
        self.scatter(y, y + height, int(height / 100 * (2 + 2 * d)))
        return height

    def moguls(self, y: float, d: float) -> float:
        rng = self.rng
        height = rng.uniform(300, 380)
        row = 0
        for my in range(int(y + 30), int(y + height - 20), 34):
            shift = 20 if row % 2 else 0
            for mx in range(config.SLOPE_LEFT + 30 + shift, config.SLOPE_RIGHT - 20, 40):
                if rng.random() < 0.7:
                    size = rng.randrange(9, 13)
                    x, yy = mx + rng.uniform(-5, 5), my + rng.uniform(-4, 4)
                    if self.free(x - size, yy - size, x + size, yy + size, gap=2.0):
                        self.add(Thing(MOGUL, x, yy, size))
            row += 1
        self.scatter(y, y + height, int(2 + 3 * d))
        self.orb(rng.uniform(150, 490), y + height / 2)
        return height


def generate(seed: int, length: float = config.COURSE_LENGTH) -> Course:
    """A whole run, the same for the same seed."""
    rng = random.Random(seed)
    b = _Builder(rng)
    start, finish = config.START_Y, config.START_Y + length

    # The forest beside the slope, top to bottom.
    for side_left, side_right in ((2, config.SLOPE_LEFT - 8), (config.SLOPE_RIGHT + 8, 638)):
        y = -260.0
        while y < finish + 700:
            b.things.append(Thing(TREE, rng.uniform(side_left, side_right), y, rng.randrange(3), decor=True))
            y += rng.uniform(12, 22)

    b.add(Thing(BANNER, 320, start, text="START"))
    b.add(Thing(BANNER, 320, finish, text="FINISH"))
    b.keep_clear(config.SLOPE_LEFT, start - 120, config.SLOPE_RIGHT, start + 220)
    b.keep_clear(config.SLOPE_LEFT, finish - 300, config.SLOPE_RIGHT, finish + 600)

    order = list(OPENING)
    y = start + 230
    last = None
    while y < finish - 900:
        if not order:
            order = list(BAG)
            rng.shuffle(order)
            if order[0] == last:
                order.append(order.pop(0))
        kind = order.pop(0)
        d = min(1.0, max(0.0, (y - start) / length))
        y += getattr(b, kind)(y, d) + rng.uniform(40, 90)
        last = kind
    # A last open stretch to the finish, some trees at the edges.
    for _ in range(10):
        b.try_obstacle(rng.choice((rng.uniform(40, 120), rng.uniform(520, 600))), rng.uniform(y, finish - 320))
    return Course(b.things, seed, length)
