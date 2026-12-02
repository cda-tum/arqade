"""The one AI that skis without a person: the race's bots, the title's demo
and the attract reel's bot (batocera/attract/bots/shredinger.py) all use it.

Pure. It reads the race the way a person reads the screen and returns the
same Controls a person's pad becomes (skier.Controls), so it plays by the
same rules. A level is a handful of numbers (Skill), not separate code:

- EASY reads little of the slope, aims loosely, spins at most a 360 and now
  and then holds a spin a half turn too long (and has to be lucky).
- TOUGH reads further, goes for kickers, rails and orbs, spins and flips
  with some air to spare, and tunnels when a tree is unavoidable.
- BRUTAL reads everything in reach every few frames, rides every feature,
  wants the H kickers, spins and flips down to a few hundredths of a second
  of spare air, and grabs the rest of the time.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from shredinger import config
from shredinger.course import DROP, KICKER, OBSTACLES, ORB, POWDER, RAIL
from shredinger.skier import AIR, CRASH, RAIL as ON_RAIL, Controls

LEVELS = config.LEVELS


@dataclass(frozen=True)
class Skill:
    think: float          # seconds between looks at the slope
    look: float           # px of slope ahead it reads
    aim_noise: float      # px it misjudges its line by
    margin: float         # seconds of air it keeps spare when rotating
    max_half_turns: int   # its biggest spin
    flips: bool
    grabs: bool
    features: float       # how much it wants kickers, rails, cliffs and orbs (0..1)
    quantum: bool         # aims for H kickers and tunnels when stuck
    tuck: float           # how hard it tucks to keep up (0..1)
    overcommit: float     # chance per jump of holding a spin a half turn too long
    keep_at: float        # where on the screen it likes to be (fraction of the height)


SKILLS = {
    "EASY": Skill(think=0.25, look=170, aim_noise=12, margin=0.22, max_half_turns=2, flips=False,
                  grabs=False, features=0.25, quantum=False, tuck=0.3, overcommit=0.15, keep_at=0.38),
    "TOUGH": Skill(think=0.14, look=200, aim_noise=8, margin=0.1, max_half_turns=4, flips=True,
                   grabs=False, features=0.7, quantum=True, tuck=0.7, overcommit=0.04, keep_at=0.45),
    "BRUTAL": Skill(think=0.05, look=240, aim_noise=0, margin=0.035, max_half_turns=7, flips=True,
                    grabs=True, features=1.0, quantum=True, tuck=1.0, overcommit=0.0, keep_at=0.5),
}

LANE_STEP = 10
REACH = 1.1     # px of sideways travel per px down the slope, roughly what carving gives


class Driver:
    def __init__(self, sid: str, level: str, rng: random.Random) -> None:
        self.sid = sid
        self.level = level
        self.skill = SKILLS[level]
        self.rng = rng
        self.target_x: float | None = None
        self.think_t = 0.0
        self.stuck = False
        self.extra = 0.0          # this jump's overcommitment, in seconds
        self.jump = None          # the jump being planned for (its takeoff time)

    def controls(self, race, dt: float) -> Controls:
        s = race.by_id[self.sid]
        if s.state == AIR:
            return self._air(s, dt)
        self.jump = None
        if s.state in (CRASH, ON_RAIL) or s.finished is not None:
            return Controls()
        self.think_t -= dt
        if self.think_t <= 0 or self.target_x is None:
            self.target_x, self.stuck = self._choose(s, race)
            self.think_t = self.skill.think
        steer = max(-1.0, min(1.0, (self.target_x - s.x) / 45.0))
        lean = self._lean(s, race)
        tunnel = (self.skill.quantum and self.stuck and s.charges > 0 and s.tunnel_t <= 0
                  and s.safe_t <= 0 and self._trunk_ahead(s, race))
        return Controls(steer=steer, lean=lean, tunnel=tunnel)

    # --- on the snow -------------------------------------------------------------------------

    def _choose(self, s, race) -> tuple[float, bool]:
        """The line to hold: the lane with the fewest trunks and the most fun in it."""
        sk = self.skill
        things = race.course.between(s.y, s.y + sk.look)
        best_x, best_cost = s.x, math.inf
        lo, hi = config.SLOPE_LEFT + 12, config.SLOPE_RIGHT - 12
        lane = lo
        while lane <= hi:
            cost = abs(lane - s.x) * 0.12
            for t in things:
                if t.decor:
                    continue
                d = t.y - s.y
                if t.kind == RAIL:
                    d = t.top - s.y
                if d < -4:
                    continue
                reach = max(0.0, d) * REACH
                px = s.x + max(-reach, min(reach, lane - s.x))
                kind = t.kind
                if kind in OBSTACLES:
                    if abs(px - t.x) < t.radius + config.SKIER_RADIUS + 7:
                        cost += 1000.0 / (1.0 + max(0.0, d) / 50.0)
                elif kind == KICKER:
                    if abs(px - t.x) < t.w / 2 - 5:
                        want = 40 + 25 * t.size
                        if t.quantum:
                            want *= 2.0 if sk.quantum else 0.5
                        cost -= sk.features * want
                elif kind == RAIL:
                    if abs(px - t.x) < 4 and abs(t.rail_angle) < config.RAIL_ANGLE - 10:
                        cost -= sk.features * 70
                elif kind == ORB and not t.taken:
                    if abs(px - t.x) < 8:
                        cost -= sk.features * (25 if s.charges < config.TUNNEL_MAX else 8)
                elif kind == DROP:
                    if t.spans(px):
                        cost += 30 * (1 - sk.features) - 30 * sk.features
                elif kind == POWDER:
                    if t.inside_patch(px, t.y):
                        cost += 25
            if cost < best_cost:
                best_x, best_cost = lane, cost
            lane += LANE_STEP
        aim = best_x + (self.rng.gauss(0, sk.aim_noise) if sk.aim_noise else 0.0)
        return min(max(aim, lo), hi), best_cost > 400

    def _trunk_ahead(self, s, race) -> bool:
        for t in race.course.between(s.y, s.y + 40):
            if t.kind in OBSTACLES and not t.decor and t.y > s.y and abs(t.x - s.x) < t.radius + 6:
                return True
        return False

    def _lean(self, s, race) -> float:
        sk = self.skill
        sy = (s.y - race.cam) / race.view_h
        if sy > sk.keep_at + 0.2:
            return -0.6
        if sy < sk.keep_at - 0.1:
            return sk.tuck
        for t in race.course.between(s.y, s.y + 160):   # speed for a kicker's pop
            if t.kind == KICKER and t.spans(s.x):
                return sk.tuck
        return 0.0

    # --- in the air ----------------------------------------------------------------------------

    def _air(self, s, dt: float) -> Controls:
        sk = self.skill
        if self.jump is None:   # a new jump
            self.jump = s.takeoff
            self.extra = 0.25 if self.rng.random() < sk.overcommit else 0.0
        left = s.time_to_land() - sk.margin + self.extra
        spin = self._keep_turning(abs(s.spin), config.SPIN_RATE, 180.0, sk.max_half_turns * 180.0, left, dt)
        flip = sk.flips and self._keep_turning(s.flip, config.FLIP_RATE, 360.0, 720.0, left, dt)
        steer = 0.0
        if spin and s.spin == 0.0:
            steer = self.rng.choice((-1.0, 1.0))   # which way round
        grab = sk.grabs and s.time_to_land() > 0.12
        return Controls(steer=steer, spin=spin, flip=flip, grab=grab)

    @staticmethod
    def _keep_turning(angle: float, rate: float, unit: float, most: float, left: float, dt: float) -> bool:
        """Hold the button this frame? Only if the turn it commits to can still finish in time."""
        goal = math.ceil((angle + rate * dt) / unit - 1e-9) * unit
        return goal <= most and (goal - angle) / rate <= left
