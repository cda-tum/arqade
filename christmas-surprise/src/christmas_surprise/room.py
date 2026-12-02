"""Robert's bedroom as a line along the floor: where Santa can walk, hide and put presents.

Pure. Left to right: the bed (out of bounds), the nightstand, the curtain, the desk, the squeaky
board, the wardrobe, the armchair, the Christmas tree, the fireplace with the sack and the stocking.
render.py draws the furniture at these same x ranges.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Spot:
    name: str
    x0: float
    x1: float

    def contains(self, x: float) -> bool:
        return self.x0 <= x <= self.x1

    @property
    def center(self) -> float:
        return (self.x0 + self.x1) / 2


WALK_MIN, WALK_MAX = 280, 910
CHIMNEY_X = 885
SACK = Spot("sack", 860, 910)
SQUEAKY = Spot("squeaky", 495, 525)

HIDING = (
    Spot("curtain", 330, 380),
    Spot("desk", 420, 460),        # Santa ducks under it
    Spot("wardrobe", 540, 610),
    Spot("armchair", 640, 690),
    Spot("tree", 720, 790),
    Spot("fireplace", 830, 850),   # the chimney breast's corner, a narrow one
)

DELIVERY = {
    "nightstand": Spot("nightstand", 280, 310),   # right by his head: +100
    "desk": Spot("desk", 410, 470),               # +50
    "tree": Spot("tree", 720, 790),
    "stocking": Spot("stocking", 815, 850),
}
DELIVERY_ORDER = ("stocking", "tree", "desk", "nightstand")   # from safe to risky


def hiding_at(x: float) -> Spot | None:
    return next((s for s in HIDING if s.contains(x)), None)


def delivery_at(x: float) -> str | None:
    return next((name for name, s in DELIVERY.items() if s.contains(x)), None)


def nearest_hiding(x: float) -> Spot:
    return min(HIDING, key=lambda s: 0 if s.contains(x) else min(abs(x - s.x0), abs(x - s.x1)))
