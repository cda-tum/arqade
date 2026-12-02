"""Robert: asleep, then a warning (the snoring stops, he stirs), then a GLANCE (freeze!), a FULL LOOK
(hide!) or a FAKE (he rolls over). Pure and seeded: the same night and seed give the same schedule.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from christmas_surprise import config

ASLEEP, WARNING, GLANCE, LOOK, FAKE = "asleep", "warning", "glance", "look", "fake"


@dataclass(frozen=True)
class NightPlan:
    warning: float
    asleep_min: float
    asleep_max: float
    look_chance: float   # of the real looks, the share that are full looks
    fake_chance: float   # of all warnings, the share that are fakes


def plan_for(night: int) -> NightPlan:
    n = night - 1
    return NightPlan(
        warning=max(config.WARNING_MIN, config.WARNING_START - config.WARNING_STEP * n),
        asleep_min=max(config.LOOK_COOLDOWN, 4.0 - 0.3 * n),
        asleep_max=max(config.LOOK_COOLDOWN + 1.5, 7.0 - 0.5 * n),
        look_chance=min(0.6, 0.25 + 0.08 * n),
        fake_chance=min(0.3, 0.1 * n),
    )


class Robert:
    def __init__(self, night: int, rng: random.Random) -> None:
        self.plan = plan_for(night)
        self.rng = rng
        self.state = ASLEEP
        self.sleep()

    def sleep(self) -> None:
        """Back to sleep (a look or glance ended, or Night after a catch). Remembers a look."""
        self.last_was_look = self.state == LOOK
        self.state = ASLEEP
        self.t = 0.0
        self.asleep_for = self.rng.uniform(self.plan.asleep_min, self.plan.asleep_max)
        self.next_kind = self._pick_kind()

    def _pick_kind(self) -> str:
        if self.rng.random() < self.plan.fake_chance:
            return FAKE
        return LOOK if self.rng.random() < self.plan.look_chance else GLANCE

    @property
    def watching(self) -> bool:
        return self.state in (GLANCE, LOOK)

    @property
    def catching(self) -> bool:
        return self.watching and self.t >= config.GRACE

    def wake(self) -> bool:
        """The squeaky board: a warning at once, if he is asleep."""
        if self.state != ASLEEP:
            return False
        if self.next_kind == LOOK and self.last_was_look and self.t < config.LOOK_COOLDOWN:
            self.next_kind = GLANCE
        self._enter(WARNING)
        return True

    def _enter(self, state: str) -> None:
        self.state, self.t = state, 0.0

    def update(self, dt: float) -> list[str]:
        self.t += dt
        if self.state == ASLEEP and self.t >= self.asleep_for:
            self._enter(WARNING)
            return ["stir"]
        if self.state == WARNING and self.t >= self.plan.warning:
            kind = self.next_kind
            self._enter(kind)
            return {GLANCE: ["glance"], LOOK: ["look"], FAKE: ["roll"]}[kind]
        done = {GLANCE: config.GLANCE_TIME, LOOK: config.LOOK_TIME, FAKE: config.FAKE_TIME}
        if self.state in done and self.t >= done[self.state]:
            self.sleep()
            return ["sleep"]
        return []
