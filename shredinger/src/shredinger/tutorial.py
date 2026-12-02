"""The HOW TO PLAY card's demo: P1 on a short slope of its own, skiing on a
script through everything the card explains, with the game's own rules
(race.py, skier.py) and drawn by the game's own renderer.

A 360 off a kicker, an H kicker that splits the skier in two (a trunk
measures one branch, the other skis on), a tunnel through a tree, a rail
and a 180 off its end. Then it starts over. `held` says which buttons the
script is holding, for the card's button cluster.
"""

from __future__ import annotations

from shredinger import config
from shredinger.course import KICKER, RAIL, TREE, Course, Thing
from shredinger.race import Entrant, Race
from shredinger.skier import AIR, Controls

VIEW_W, VIEW_H = 232, 216
LOOP_Y = 2050
TUNNEL_TREE_Y = 1500
GOAL = (
    "RACE DOWN THE SLOPE. JUMP, GRIND AND",
    "TRICK FOR POINTS. A LANDING IS A",
    "MEASUREMENT: HALF A SPIN LANDS BY LUCK.",
)


def demo_course() -> Course:
    things = [
        Thing(KICKER, 320, 330, 2, w=config.KICKER_SIZE[2][0], h=config.KICKER_SIZE[2][1]),
        Thing(KICKER, 320, 820, 2, w=config.KICKER_SIZE[2][0], h=config.KICKER_SIZE[2][1], quantum=True),
        Thing(TREE, 320 + config.SPLIT, 1150, 2),    # measures the right-hand branch
        Thing(TREE, 220, 1020, 1),
        Thing(TREE, 420, 1260, 0),
        Thing(TREE, 320, TUNNEL_TREE_Y, 2),          # tunnelled through
        Thing(RAIL, 320, 1700, x1=320, y1=1840),
        Thing(TREE, 230, 1600, 0),
        Thing(TREE, 410, 1760, 1),
    ]
    for y in range(-100, LOOP_Y + 400, 18):           # the edges of the view: forest
        things.append(Thing(TREE, 196 + (y * 7) % 9, y, (y // 18) % 3, decor=True))
        things.append(Thing(TREE, 444 - (y * 5) % 9, y + 9, (y // 18 + 1) % 3, decor=True))
    return Course(things, seed=0, length=5000)


class Demo:
    def __init__(self) -> None:
        self.course = demo_course()
        self.race = Race(self.course, [Entrant("p1", "P1", config.PEOPLE_COLORS["p1"], True)],
                         seed=7, view_h=VIEW_H, countdown=False)
        self.race.skiers[0].charges = 1
        self.held: set[str] = set()
        self.stick = 0.0
        self.t = 0.0

    @property
    def skier(self):
        return self.race.skiers[0]

    def update(self, dt: float) -> list[tuple]:
        self.t += dt
        s = self.skier
        if s.y > LOOP_Y:
            self.__init__()
            return []
        c = self._script(s)
        self.held = {name for name, on in (("a", c.spin), ("b", c.flip), ("x", c.grab), ("y", c.tunnel)) if on}
        self.stick = c.steer
        s.charges = max(s.charges, 1)
        return self.race.update(dt, {"p1": c})

    def _script(self, s) -> Controls:
        aim = s.x if 900 < s.y < 1300 else 320.0    # in superposition, and just after: hold the line
        steer = max(-1.0, min(1.0, (aim - s.x) / 30.0))
        if s.state == AIR:
            if s.y < 600:          # the first kicker: a 360
                return Controls(spin=abs(s.spin) < 190)
            if s.y < 1100:         # the H kicker: a grab while the branches part
                return Controls(grab=s.time_to_land() > 0.1)
            return Controls(spin=abs(s.spin) < 10)   # off the rail: a 180
        tunnel = TUNNEL_TREE_Y - 60 < s.y < TUNNEL_TREE_Y - 40
        return Controls(steer=steer, tunnel=tunnel)
