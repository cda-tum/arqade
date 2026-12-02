"""One skier: carving, the air, tricks, rails and falling, and the two quantum
states a skier can be in (split into two branches by an H kicker, or a
wave tunnelling through trees). Pure (no pygame).

What a skier runs into is the race's business (race.py): it moves the skier
with update(), then checks the slope around it and calls launch(), land(),
mount(), crash(), collapse() and the like.

Landing is a measurement. A spin is square every half turn (forwards or
switch) and a flip every whole turn; anything in between lands with
probability cos^2(spin off) * cos^2(flip off / 2), the qubit's own odds, and
the race draws the outcome. Hold A to spin and B to flip; let go and the
rotation finishes the half turn (or the flip) by itself, if there is air
left for it.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from shredinger import config

RIDE, AIR, RAIL, CRASH = "ride", "air", "rail", "crash"


@dataclass(frozen=True)
class Controls:
    """What a skier is told to do this frame: by a person's pad or by the AI."""

    steer: float = 0.0     # -1 left .. 1 right
    lean: float = 0.0      # -1 back (brake) .. 1 forward (tuck)
    spin: bool = False     # A, held: a hop on the snow, a spin in the air
    flip: bool = False     # B, held
    grab: bool = False     # X, held
    tunnel: bool = False   # Y, held


IDLE = Controls()


def off_square(spin: float, flip: float) -> tuple[float, float]:
    """How far (deg) a rotation is from a clean landing: the spin from the
    nearest half turn (0..90), the flip from the nearest whole turn (0..180)."""
    s = abs(spin) % 180.0
    s = min(s, 180.0 - s)
    f = abs(flip) % 360.0
    f = min(f, 360.0 - f)
    return (0.0 if s <= config.CLEAN_SPIN else s), (0.0 if f <= config.CLEAN_FLIP else f)


def landing_probability(spin: float, flip: float) -> float:
    """Born's rule for a landing: 1 when square, 0 when sideways or upside down."""
    s, f = off_square(spin, flip)
    return math.cos(math.radians(s)) ** 2 * math.cos(math.radians(f) / 2) ** 2


def rotations(spin: float, flip: float) -> tuple[int, int]:
    """Half turns and whole flips, counted at the nearest square landing: a lucky landing
    measures the skier into that state, so a crooked 170 that holds is a 180."""
    return round(abs(spin) / 180.0), round(abs(flip) / 360.0)


SPIN_NAMES = {1: "180", 2: "360", 3: "540", 4: "720", 5: "900", 6: "1080", 7: "1260"}
FLIP_NAMES = {1: "BACKFLIP", 2: "DOUBLE BACK", 3: "TRIPLE BACK"}


def trick_name(half_turns: int, flips: int, grab: bool) -> str:
    parts = []
    if half_turns:
        parts.append(SPIN_NAMES.get(half_turns, f"{180 * half_turns}"))
    if flips:
        parts.append(FLIP_NAMES.get(flips, f"{flips}X BACK"))
    if grab:
        parts.append("GRAB")
    return " ".join(parts) if parts else "AIR"


def trick_points(half_turns: int, flips: int, grab_time: float, air_time: float, big_air: bool) -> int:
    spin = config.SPIN_POINTS[min(half_turns, len(config.SPIN_POINTS) - 1)]
    flip = config.FLIP_POINTS[min(flips, len(config.FLIP_POINTS) - 1)]
    points = spin + flip
    if grab_time >= config.GRAB_MIN:
        points += config.GRAB_POINTS_PER_S * grab_time
    if big_air:
        points += config.AIR_POINTS_PER_S * air_time
    if half_turns and flips:
        points *= config.BOTH_AXES_BONUS
    return int(round(points / 10.0)) * 10


@dataclass
class Measurement:
    """A landing that could have gone either way, for the ghost the renderer shows."""

    p: float
    landed: bool
    spin: float
    flip: float
    x: float
    y: float
    t: float = 0.0


class Skier:
    def __init__(self, sid: str, label: str, color: tuple[int, int, int], human: bool,
                 x: float, y: float) -> None:
        self.id, self.label, self.color, self.human = sid, label, color, human
        self.x, self.y = x, y
        self.prev_y = y
        self.heading = 0.0          # deg from straight downhill, positive to the right
        self.speed = 0.0
        self.z = 0.0                # height above the snow
        self.vz = 0.0
        self.vx = self.vy = 0.0     # in the air
        self.state = RIDE
        self.state_t = 0.0
        # tricks
        self.spin = 0.0
        self.spin_dir = 1
        self.spinning = False
        self.spin_lock = False      # the A that hopped doesn't spin until it is let go
        self.flip = 0.0
        self.flipping = False
        self.grab_t = 0.0
        self.grabbing = False
        self.air_t = 0.0
        self.takeoff = ""
        self.facing = 0.0           # drawn yaw on top of the heading (a switch landing turns back)
        self.tumble = 0.0
        # scoring
        self.score = 0
        self.combo = 0
        self.combo_t = 0.0
        self.tricks = 0
        # falling
        self.crash_t = 0.0
        self.safe_t = 0.0
        self.crashes = 0
        # rails
        self.rail = None
        self.rail_t = 0.0
        self.rail_px = 0.0
        self.last_rail = -1
        self.last_mogul = -1
        # quantum
        self.superposed = False
        self.split = 0.0
        self.super_t = 0.0
        self.tunnel_t = 0.0
        self.charges = config.TUNNEL_START
        self.tunnelled: set[int] = set()
        self.measure: Measurement | None = None
        # the slope under the skis, set by the race before each update
        self.on_ramp = False
        self.on_powder = False
        self.on_ice = False
        self.finished: int | None = None
        self.prev = IDLE
        self.events: list[tuple] = []

    # --- queries -------------------------------------------------------------------------------

    @property
    def branches(self) -> tuple[float, ...]:
        if self.superposed:
            return (self.x - self.split, self.x + self.split)
        return (self.x,)

    @property
    def moving_angle(self) -> float:
        if self.state == AIR:
            return math.degrees(math.atan2(self.vx, self.vy))
        return self.heading

    @property
    def down_speed(self) -> float:
        if self.state == AIR:
            return self.vy
        return self.speed * math.cos(math.radians(self.heading))

    def time_to_land(self) -> float:
        """Seconds until the snow, if nothing changes."""
        if self.state != AIR:
            return 0.0
        g = config.AIR_GRAVITY
        return (self.vz + math.sqrt(max(0.0, self.vz * self.vz + 2 * g * max(self.z, 0.0)))) / g

    def landing_p(self) -> float:
        return landing_probability(self.spin, self.flip)

    # --- the frame -----------------------------------------------------------------------------

    def update(self, dt: float, c: Controls) -> None:
        self.prev_y = self.y
        pressed = _Pressed(c, self.prev)
        self.state_t += dt
        self.safe_t = max(0.0, self.safe_t - dt)
        if self.combo:
            self.combo_t -= dt
            if self.combo_t <= 0:
                self.combo = 0
        if self.measure is not None:
            self.measure.t += dt
            if self.measure.t > 0.9:
                self.measure = None

        if pressed.tunnel and self.charges > 0 and self.tunnel_t <= 0 and self.state != CRASH:
            self.charges -= 1
            self.tunnel_t = config.TUNNEL_TIME
            self.tunnelled = set()
            self.events.append(("tunnel", self.id))
        self.tunnel_t = max(0.0, self.tunnel_t - dt)

        if self.superposed:
            self.split = min(config.SPLIT, self.split + config.SPLIT / config.SPLIT_TIME * dt)
            if self.state != AIR:
                self.super_t -= dt
                if self.super_t <= 0:
                    self.collapse(random.Random(int(self.y * 7 + self.x)).randrange(2), "time")

        if self.state == RIDE:
            self._ride(dt, c, pressed)
        elif self.state == AIR:
            self._air(dt, c, pressed)
        elif self.state == RAIL:
            self._grind(dt, c, pressed)
        elif self.state == CRASH:
            self._crashed(dt)
        self.prev = c

    def _ride(self, dt: float, c: Controls, pressed) -> None:
        target = max(-1.0, min(1.0, c.steer)) * config.MAX_HEADING
        rate = config.TURN_RATE * (config.ICE_TURN if self.on_ice else 1.0)
        self.heading = _approach(self.heading, target, rate * dt)
        self.facing = _approach(self.facing, _nearest_turn(self.facing), 540.0 * dt)
        lean = max(-1.0, min(1.0, c.lean))
        if lean >= 0:
            drag = config.DRAG + (config.TUCK_DRAG - config.DRAG) * lean
        else:
            drag = config.DRAG + (config.BRAKE_DRAG - config.DRAG) * -lean
        if self.on_powder:
            drag *= config.POWDER_DRAG / config.DRAG
        h = math.radians(self.heading)
        pull = config.CARVE_HOLD + (1.0 - config.CARVE_HOLD) * math.cos(h)
        self.speed += (config.GRAVITY * pull - drag * self.speed) * dt
        self.speed = max(config.MIN_SPEED, self.speed)
        self.x += self.speed * math.sin(h) * dt
        self.y += self.speed * math.cos(h) * dt
        if pressed.spin and not self.on_ramp:
            self.launch(config.HOP_VZ, "hop", lock_spin=True)

    def _air(self, dt: float, c: Controls, pressed) -> None:
        self.air_t += dt
        limit = max(60.0, abs(self.vy) * 0.9)
        self.vx = max(-limit, min(limit, self.vx + c.steer * config.AIR_STEER * dt))
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vz -= config.AIR_GRAVITY * dt
        self.z += self.vz * dt

        if self.spin_lock and not c.spin:
            self.spin_lock = False
        if c.spin and not self.spin_lock:
            if self.spin == 0.0 and not self.spinning:
                if abs(c.steer) > 0.3:
                    self.spin_dir = 1 if c.steer > 0 else -1
                self.events.append(("spin", self.id))
            self.spinning = True
            self.spin += self.spin_dir * config.SPIN_RATE * dt
        else:
            self.spinning = False
            m = self.spin * self.spin_dir
            goal = math.ceil(m / 180.0 - 1e-9) * 180.0
            self.spin = min(goal, m + config.SPIN_RATE * dt) * self.spin_dir

        if c.flip:
            if self.flip == 0.0 and not self.flipping:
                self.events.append(("flip", self.id))
            self.flipping = True
            self.flip += config.FLIP_RATE * dt
        else:
            self.flipping = False
            goal = math.ceil(self.flip / 360.0 - 1e-9) * 360.0
            self.flip = min(goal, self.flip + config.FLIP_RATE * dt)

        self.grabbing = c.grab
        if c.grab:
            self.grab_t += dt

    def _grind(self, dt: float, c: Controls, pressed) -> None:
        rail = self.rail
        self.speed = max(self.speed, 110.0)
        step = self.speed * dt
        self.rail_px += step
        self.rail_t += step / rail.rail_length
        t = min(self.rail_t, 1.0)
        self.x = rail.x + (rail.x1 - rail.x) * t
        self.y = rail.y + (rail.y1 - rail.y) * t
        self.heading = rail.rail_angle
        self.z = config.RAIL_HEIGHT
        if self.rail_t >= 1.0 or pressed.spin:
            self._leave_rail(lock_spin=pressed.spin)

    def _leave_rail(self, lock_spin: bool) -> None:
        points = int(self.rail_px * config.RAIL_POINTS_PER_PX / 10) * 10
        if points:
            self._bank(points, "RAIL", 1.0)
        self.last_rail = self.rail.uid
        self.rail = None
        self.launch(config.RAIL_POP, "rail", lock_spin=lock_spin)

    def _crashed(self, dt: float) -> None:
        self.crash_t -= dt
        self.speed = max(0.0, self.speed - 260.0 * dt)
        h = math.radians(self.heading)
        self.x += self.speed * math.sin(h) * dt
        self.y += self.speed * math.cos(h) * dt
        self.tumble += 1000.0 * dt * max(0.2, self.crash_t / config.CRASH_TIME)
        if self.crash_t <= 0:
            self.state, self.state_t = RIDE, 0.0
            self.speed = config.GETUP_SPEED
            self.heading = 0.0
            self.facing = 0.0
            self.safe_t = config.SAFE_TIME

    # --- what the race does to a skier ---------------------------------------------------------

    def launch(self, vz: float, kind: str, lock_spin: bool = False) -> None:
        if self.state == RIDE or self.state == RAIL:
            h = math.radians(self.heading)
            self.vx, self.vy = self.speed * math.sin(h), self.speed * math.cos(h)
        self.state, self.state_t = AIR, 0.0
        self.vz = vz
        self.spin = self.flip = 0.0
        self.spinning = self.flipping = self.grabbing = False
        self.spin_lock = lock_spin
        self.grab_t = self.air_t = 0.0
        self.takeoff = kind
        self.events.append(("launch", self.id, kind))

    def split_up(self) -> None:
        """An H kicker: the skier goes on as two branches, |left> + |right>."""
        self.superposed = True
        self.split = 0.0
        self.super_t = config.SUPER_TIME
        self.events.append(("split", self.id))

    def collapse(self, keep: int, reason: str) -> None:
        """Measured: the skier is now only the branch `keep` (0 left, 1 right)."""
        if not self.superposed:
            return
        self.x = self.branches[keep]
        self.superposed = False
        self.split = 0.0
        self.events.append(("collapse", self.id, reason, keep))

    def land(self, rng: random.Random) -> bool:
        """Touch down, measuring the landing. True if it held."""
        p = self.landing_p()
        if self.superposed:
            # Each branch is measured on its own; the skier stays where one landed.
            outcomes = [p >= 1.0 or rng.random() < p for _ in range(2)]
            landed = any(outcomes)
            if landed and not all(outcomes):
                self.collapse(outcomes.index(True), "landing")
        else:
            landed = p >= 1.0 or rng.random() < p
        if p < 1.0:
            self.measure = Measurement(p, landed, self.spin, self.flip, self.x, self.y)
            self.events.append(("measure", self.id, p, landed))
        if not landed:
            self.crash("landing")
            return False
        half_turns, flips = rotations(self.spin, self.flip)
        big = self.takeoff in ("kicker", "drop", "rail")
        points = trick_points(half_turns, flips, self.grab_t, self.air_t, big)
        if points and (half_turns or flips or self.grab_t >= config.GRAB_MIN or self.air_t > 0.5):
            lucky = (2.0 - p) if p < config.LUCKY_FROM else 1.0
            self._bank(points, trick_name(half_turns, flips, self.grab_t >= config.GRAB_MIN), lucky)
        self.state, self.state_t = RIDE, 0.0
        self.z = self.vz = 0.0
        self.speed = math.hypot(self.vx, self.vy) * 0.95
        self.heading = max(-config.MAX_HEADING, min(config.MAX_HEADING, self.moving_angle))
        self.facing = _wrap(self.spin)
        self.spin = self.flip = 0.0
        self.spinning = self.flipping = self.grabbing = False
        self.events.append(("land", self.id))
        return True

    def mount(self, rail) -> None:
        if self.state == AIR:
            self.speed = math.hypot(self.vx, self.vy)
        self.state, self.state_t = RAIL, 0.0
        self.rail = rail
        t, _ = rail.rail_point(self.x, self.y)
        self.rail_t = max(0.0, t)
        self.rail_px = 0.0
        self.z = config.RAIL_HEIGHT
        self.vz = 0.0
        self.facing = 0.0
        self.events.append(("rail", self.id))

    def crash(self, reason: str) -> None:
        if self.superposed:
            self.superposed = False
            self.split = 0.0
        if self.state == AIR:   # tumble on the way it was flying
            self.heading = max(-config.MAX_HEADING, min(config.MAX_HEADING, self.moving_angle))
            self.speed = math.hypot(self.vx, self.vy)
        self.state, self.state_t = CRASH, 0.0
        self.crash_t = config.CRASH_TIME
        self.crashes += 1
        self.speed *= 0.35 if reason == "hit" else 0.6
        self.z = self.vz = 0.0
        self.rail = None
        self.combo = 0
        self.tunnel_t = 0.0
        self.spin = self.flip = 0.0
        self.spinning = self.flipping = self.grabbing = False
        self.tumble = 0.0
        self.events.append(("crash", self.id, reason))

    def tunnel_through(self, uid: int) -> None:
        if uid not in self.tunnelled:
            self.tunnelled.add(uid)
            self.score += config.TUNNEL_POINTS
            self.events.append(("tunnelled", self.id, config.TUNNEL_POINTS))

    def saved(self) -> None:
        """A branch was measured on a trunk and the other skis on."""
        self.score += config.COLLAPSE_SAVE_POINTS
        self.events.append(("saved", self.id, config.COLLAPSE_SAVE_POINTS))

    def pull_in(self, x: float, y: float) -> None:
        """Fell off the top of the screen: back in, a little behind everyone."""
        self.x, self.y, self.prev_y = x, y, y
        self.state, self.state_t = RIDE, 0.0
        self.z = self.vz = 0.0
        self.speed = max(self.speed, 160.0)
        self.heading = 0.0
        self.facing = 0.0
        self.rail = None
        self.superposed = False
        self.split = 0.0
        self.combo = 0
        self.spin = self.flip = 0.0
        self.safe_t = config.SAFE_TIME
        self.events.append(("pulled", self.id))

    def _bank(self, points: int, name: str, lucky: float) -> None:
        self.combo = min(self.combo + 1, config.COMBO_MAX)
        self.combo_t = config.COMBO_TIME
        total = int(round(points * lucky * self.combo / 10.0)) * 10
        self.score += total
        self.tricks += 1
        self.events.append(("trick", self.id, name, total, self.combo, lucky))


class _Pressed:
    """Which controls went down this frame."""

    def __init__(self, c: Controls, prev: Controls) -> None:
        self.spin = c.spin and not prev.spin
        self.flip = c.flip and not prev.flip
        self.grab = c.grab and not prev.grab
        self.tunnel = c.tunnel and not prev.tunnel


def _approach(value: float, target: float, step: float) -> float:
    if value < target:
        return min(target, value + step)
    return max(target, value - step)


def _wrap(angle: float) -> float:
    """-180..180."""
    return (angle + 180.0) % 360.0 - 180.0


def _nearest_turn(angle: float) -> float:
    return round(angle / 360.0) * 360.0
