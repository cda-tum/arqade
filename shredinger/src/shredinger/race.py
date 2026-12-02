"""One run down one course: everyone on one shared screen. Pure (no pygame).

The view scrolls down at least at the course's pace, faster when the
leading person gets too far down the screen. Whoever falls off the top (a
crash, a slow line) is pulled back in at the top edge and loses their combo;
nobody gets further down than the bottom edge. People set the view; with no
people on the slope (the title's demo), the bots do.

Each frame: every skier moves (skier.py), then the race checks the slope
around it: trees and rocks, kickers, cliffs, moguls, rails, orbs, powder,
ice, the finish. Measurements draw from the race's own rng, so a seed
replays the same run.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from shredinger import config
from shredinger.course import DROP, ICE, KICKER, MOGUL, OBSTACLES, ORB, POWDER, RAIL, Course
from shredinger.skier import AIR, CRASH, IDLE, RIDE, Controls, Skier

COUNTDOWN, RUN, DONE = "countdown", "run", "done"


@dataclass(frozen=True)
class Entrant:
    sid: str          # "p1", "p2", "cpu1", ...
    label: str        # what the screen calls them
    color: tuple[int, int, int]
    human: bool
    level: str = ""   # bots: EASY, TOUGH or BRUTAL


def lineup(people: int, bots: int, level: str) -> list[Entrant]:
    """People first (P1 blue, P2 red), then the bots in neutral colours."""
    field = [Entrant(f"p{i + 1}", f"P{i + 1}", config.PEOPLE_COLORS[f"p{i + 1}"], True) for i in range(people)]
    field += [Entrant(f"cpu{i + 1}", f"CPU{i + 1}", config.BOT_COLORS[i % len(config.BOT_COLORS)], False, level)
              for i in range(bots)]
    return field


class Race:
    def __init__(self, course: Course, entrants: list[Entrant], seed: int = 0,
                 view_h: int = config.INTERNAL_HEIGHT, countdown: bool = True) -> None:
        self.course = course
        self.entrants = {e.sid: e for e in entrants}
        self.rng = random.Random(seed)
        self.view_h = view_h
        self.skiers: list[Skier] = []
        n = len(entrants)
        spacing = min(90.0, (config.SLOPE_RIGHT - config.SLOPE_LEFT - 120) / max(1, n - 1)) if n > 1 else 0.0
        for i, e in enumerate(entrants):
            x = 320 + (i - (n - 1) / 2) * spacing
            skier = Skier(e.sid, e.label, e.color, e.human, x, course.start_y - 12)
            skier.speed = config.START_SPEED
            self.skiers.append(skier)
        self.by_id = {s.id: s for s in self.skiers}
        self.cam = course.start_y - view_h * 0.35
        self.state = COUNTDOWN if countdown else RUN
        self.t = 0.0
        self.count = int(config.COUNTDOWN) + 1
        self.places: list[str] = []
        self.first_finish_t: float | None = None
        self.done_t = 0.0

    # --- queries -----------------------------------------------------------------------------

    @property
    def people(self) -> list[Skier]:
        return [s for s in self.skiers if s.human]

    @property
    def progress(self) -> float:
        span = self.course.finish_y - self.course.start_y
        return min(1.0, max(0.0, (self.cam + self.view_h * config.FINISH_VIEW - self.course.start_y) / span))

    @property
    def pace(self) -> float:
        return config.PACE_START + (config.PACE_END - config.PACE_START) * self.progress

    @property
    def cam_stop(self) -> float:
        return self.course.finish_y - self.view_h * config.FINISH_VIEW

    def standings(self) -> list[Skier]:
        """Best score first; a tie goes to whoever finished first."""
        order = {sid: i for i, sid in enumerate(self.places)}
        return sorted(self.skiers, key=lambda s: (-s.score, order.get(s.id, 99)))

    # --- the frame ---------------------------------------------------------------------------

    def update(self, dt: float, controls: dict[str, Controls]) -> list[tuple]:
        events: list[tuple] = []
        self.t += dt
        if self.state == COUNTDOWN:
            left = config.COUNTDOWN - self.t
            if left <= 0:
                self.state, self.t = RUN, 0.0
                events.append(("go",))
            elif math.ceil(left) < self.count:
                self.count = math.ceil(left)
                events.append(("count", self.count))
            return events

        for skier in self.skiers:
            c = controls.get(skier.id, IDLE)
            if skier.finished is not None:
                c = Controls(lean=-1.0 if skier.y > self.course.finish_y + 60 else 0.0)
            self._ground(skier)
            skier.update(dt, c)
            self._interact(skier)
            if skier.finished is not None and skier.y > self.course.finish_y + 150:
                skier.y = self.course.finish_y + 150
                skier.speed = config.MIN_SPEED
        self._camera(dt)
        for skier in self.skiers:
            self._keep_on_screen(skier)
            self._finish(skier, events)
        for skier in self.skiers:   # every skier's event ends with whether a person is skiing
            events.extend(e + (skier.human,) for e in skier.events)
            skier.events.clear()

        if self.state == RUN:
            everyone = all(s.finished is not None for s in self.skiers)
            late = self.first_finish_t is not None and self.t - self.first_finish_t > config.FINISH_GRACE
            if everyone or late:
                self.state, self.done_t = DONE, self.t
                events.append(("done",))
        return events

    def _ground(self, skier: Skier) -> None:
        """What is under the skis: powder, ice, a kicker's ramp (where A doesn't hop)."""
        skier.on_powder = skier.on_ice = skier.on_ramp = False
        if skier.state != RIDE:
            return
        for thing in self.course.between(skier.y - 2, skier.y + 2):
            if thing.kind == POWDER and thing.inside_patch(skier.x, skier.y):
                skier.on_powder = True
            elif thing.kind == ICE and thing.inside_patch(skier.x, skier.y):
                skier.on_ice = True
            elif thing.kind == KICKER and thing.spans(skier.x) and thing.top - 8 <= skier.y <= thing.y:
                skier.on_ramp = True

    def _interact(self, s: Skier) -> None:
        if s.state == CRASH:
            return
        if s.finished is not None:   # past the line nothing is in the way; just come down
            if s.state == AIR and s.z <= 0 and s.vz < 0:
                s.land(self.rng)
            return
        # Keep inside the slope (the two branches too).
        lo, hi = config.SLOPE_LEFT + s.split, config.SLOPE_RIGHT - s.split
        if s.x < lo or s.x > hi:
            s.x = min(max(s.x, lo), hi)
            if s.state == RIDE:
                s.heading *= 0.5
            elif s.state == AIR:
                s.vx = 0.0

        near = self.course.between(min(s.prev_y, s.y) - 12, s.y + 12)
        for thing in near:
            if thing.decor:
                continue
            kind = thing.kind
            if kind in OBSTACLES:
                if self._obstacle(s, thing):
                    return
            elif kind == KICKER and s.state == RIDE:
                self._kicker(s, thing)
            elif kind == DROP and s.prev_y < thing.y <= s.y:
                self._drop(s, thing)
            elif kind == MOGUL and s.state == RIDE:
                self._mogul(s, thing)
            elif kind == ORB and not thing.taken and s.z < 30:
                if any(math.hypot(x - thing.x, s.y - thing.y) < thing.radius + 5 for x in s.branches):
                    thing.taken = True
                    s.charges = min(config.TUNNEL_MAX, s.charges + 1)
                    s.score += config.PICKUP_POINTS
                    s.events.append(("orb", s.id))

        if s.state in (RIDE, AIR):
            for thing in near:
                if thing.kind == RAIL and thing.uid != s.last_rail and self._rail(s, thing):
                    return
        if s.state == AIR and s.z <= 0 and s.vz < 0:
            s.land(self.rng)
        if s.state == RIDE and s.state_t > 0.5:   # off a rail for a while: it may be ridden again
            s.last_rail = -1

    def _obstacle(self, s: Skier, thing) -> bool:
        """True if the skier crashed into it."""
        if s.z >= thing.height or abs(s.y - thing.y) > thing.radius + config.SKIER_RADIUS + 4:
            return False
        reach = thing.radius + config.SKIER_RADIUS
        hits = [math.hypot(x - thing.x, s.y - thing.y) < reach for x in s.branches]
        if not any(hits):
            return False
        if s.tunnel_t > 0:
            s.tunnel_through(thing.uid)
            return False
        if s.safe_t > 0:
            return False
        if s.superposed and not all(hits):
            s.collapse(hits.index(False), "hit")
            s.saved()
            return False
        s.crash("hit")
        return True

    def _kicker(self, s: Skier, kicker) -> None:
        crossed = s.prev_y < kicker.y <= s.y
        if not crossed:
            return
        on = [kicker.spans(x) for x in s.branches]
        if not any(on):
            return
        if s.superposed and not all(on):
            s.collapse(on.index(True), "kicker")
        pop = config.KICKER_VZ[kicker.size] * min(1.25, max(0.75, s.speed / config.KICKER_SPEED_REF))
        s.launch(pop, "kicker")
        if kicker.quantum:
            s.split_up()

    def _drop(self, s: Skier, cliff) -> None:
        on = [cliff.spans(x) for x in s.branches]
        if not any(on):
            return
        if s.superposed and not all(on):
            s.collapse(on.index(True), "drop")
        if s.state == RIDE:
            s.launch(config.DROP_POP, "drop")
        elif s.state == AIR and s.takeoff in ("kicker", "hop", "bump", "rail"):
            s.takeoff = "drop"
        if s.state == AIR:
            s.z += cliff.h

    def _mogul(self, s: Skier, mogul) -> None:
        if mogul.uid == s.last_mogul or s.speed < config.MOGUL_MIN_SPEED:
            return
        if s.prev_y < mogul.y <= s.y and abs(s.x - mogul.x) < mogul.radius:
            s.last_mogul = mogul.uid
            s.launch(config.MOGUL_POP * s.speed / 200.0, "bump")

    def _rail(self, s: Skier, rail) -> bool:
        if s.state == AIR and (s.vz > 0 or s.z > config.RAIL_HEIGHT + 10):
            return False
        angle = abs(s.moving_angle - rail.rail_angle)
        if angle > config.RAIL_ANGLE:
            return False
        for i, x in enumerate(s.branches):
            t, dist = rail.rail_point(x, s.y)
            if 0.0 <= t <= 0.85 and dist <= config.RAIL_REACH:
                if s.superposed:
                    s.collapse(i, "rail")
                if s.state == AIR:   # landing on it is a landing like any other
                    s.z = 0.0
                    if not s.land(self.rng):
                        return True
                s.mount(rail)
                return True
        return False

    def _camera(self, dt: float) -> None:
        if self.state != RUN:
            return
        targets = [s for s in self.people] or self.skiers
        lead = max(s.y for s in targets)
        self.cam += self.pace * dt
        want = lead - self.view_h * config.LEAD_LINE
        if want > self.cam:
            self.cam += (want - self.cam) * min(1.0, config.CAMERA_CATCH * dt)
        self.cam = min(self.cam, self.cam_stop)

    def _keep_on_screen(self, s: Skier) -> None:
        if s.finished is not None:
            return
        if s.y - self.cam < -10:
            self._pull_in(s)
            return
        bottom = self.cam + self.view_h - config.BOTTOM_ROOM
        if s.y > bottom and self.cam < self.cam_stop:
            s.y = bottom
            if s.state == AIR:
                s.vy = min(s.vy, self.pace)
            elif s.state == RIDE:
                s.speed = min(s.speed, self.pace / max(0.3, math.cos(math.radians(s.heading))))

    def _pull_in(self, s: Skier) -> None:
        y = self.cam + config.PULL_IN_Y
        x = s.x
        for dx in (0, 30, -30, 60, -60, 90, -90, 120, -120):
            cx = min(max(s.x + dx, config.SLOPE_LEFT + 10), config.SLOPE_RIGHT - 10)
            clear = all(math.hypot(cx - t.x, y - t.y) > 24 for t in self.course.between(y - 30, y + 30)
                        if t.kind in OBSTACLES and not t.decor)
            if clear:
                x = cx
                break
        s.pull_in(x, y)

    def _finish(self, s: Skier, events: list) -> None:
        if s.finished is not None or s.y < self.course.finish_y:
            return
        if s.superposed:
            s.collapse(0 if s.x > 320 else 1, "finish")
        self.places.append(s.id)
        place = len(self.places)
        s.finished = place
        bonus = config.PLACE_BONUS[place - 1] if place <= len(config.PLACE_BONUS) else 0
        s.score += bonus
        events.append(("finish", s.id, place, bonus, s.human))
        if s.human or not self.people:
            if self.first_finish_t is None:
                self.first_finish_t = self.t
