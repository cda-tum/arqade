"""One night: presents from the sack to their spots before dawn, past Robert's looks. Pure."""

from __future__ import annotations

import random

from christmas_surprise import config, room
from christmas_surprise.controls import PadInput
from christmas_surprise.robert import GLANCE, LOOK, Robert
from christmas_surprise.santa import Santa

PLAY, CAUGHT, CLEARED, DAWN, OVER = "play", "caught", "cleared", "dawn", "over"
STEP_EVERY = 0.25


def presents_for(night: int, rng: random.Random) -> list[str]:
    """NIGHT1_PRESENTS + (night - 1) presents, every spot used before any repeats."""
    count = config.NIGHT1_PRESENTS + night - 1
    out: list[str] = []
    while len(out) < count:
        batch = list(room.DELIVERY_ORDER)
        rng.shuffle(batch)
        out += batch
    return out[:count]


def time_for(night: int) -> float:
    return config.NIGHT1_TIME + (night - 1) * config.NIGHT_TIME_STEP


class Night:
    def __init__(self, number: int, players: tuple[str, ...], rng: random.Random,
                 lives: int, score: int) -> None:
        self.number = number
        self.rng = rng
        self.sack = presents_for(number, rng)
        self.delivered: list[str] = []
        self.santas = {p: Santa(p, room.SACK.center - 30 * i) for i, p in enumerate(players)}
        self.robert = Robert(number, rng)
        self.total_time = self.time_left = time_for(number)
        self.lives, self.score = lives, score
        self.state, self.t = PLAY, 0.0
        self.caught_by: list[str] = []
        self.time_bonus = self.risk_bonus = 0
        self.squeaky_on = number >= config.SQUEAKY_FROM_NIGHT
        self._step_timer = {p: 0.0 for p in players}

    @property
    def presents_left(self) -> int:
        return len(self.sack) + sum(1 for s in self.santas.values() if s.carrying)

    def update(self, dt: float, controls: dict[str, PadInput]) -> list[tuple]:
        self.t += dt
        if self.state == CAUGHT:
            return self._caught(dt)
        if self.state != PLAY:
            return []
        events: list[tuple] = []
        self.time_left -= dt
        if self.time_left <= 0:
            self.time_left = 0.0
            self.lives -= 1
            self._enter(OVER if self.lives <= 0 else DAWN)
            return [("over",) if self.state == OVER else ("dawn",)]
        events += [("robert", e) for e in self.robert.update(dt)]
        for p, santa in self.santas.items():
            c = controls.get(p, PadInput())
            was_on_board = room.SQUEAKY.contains(santa.x)
            for e in santa.update(dt, c):
                events.append((e, p))
            if santa.in_room and santa.hidden_in is None and c.a:
                events += self._press_a(p, santa)
            if santa.walking:
                self._step_timer[p] += dt
                if self._step_timer[p] >= STEP_EVERY:
                    self._step_timer[p] -= STEP_EVERY
                    events.append(("step", p))
                if self.squeaky_on and not was_on_board and room.SQUEAKY.contains(santa.x):
                    events.append(("squeak",))
                    if self.robert.wake():
                        events.append(("robert", "stir"))
        if not self.sack and not any(s.carrying for s in self.santas.values()):
            self.time_bonus = config.TIME_BONUS_PER_SECOND * int(self.time_left)
            self.score += self.time_bonus
            self._enter(CLEARED)
            return events + [("cleared",)]
        if self.robert.catching:
            caught = [p for p, s in self.santas.items() if s.in_room and (
                (self.robert.state == GLANCE and s.moved)
                or (self.robert.state == LOOK and s.hidden_in is None))]
            if caught:
                self.caught_by = caught
                self.lives -= len(caught)
                self._enter(CAUGHT)
                events += [("caught", p) for p in caught]
        return events

    def _press_a(self, p: str, santa: Santa) -> list[tuple]:
        if room.SACK.contains(santa.x):
            if santa.carrying:
                self.sack.insert(0, santa.carrying)
                santa.carrying = None
                return [("putback", p)]
            if self.sack:
                santa.carrying = self.sack.pop(0)
                return [("pickup", p)]
            return []
        if santa.carrying and room.DELIVERY[santa.carrying].contains(santa.x):
            spot, santa.carrying = santa.carrying, None
            self.delivered.append(spot)
            bonus = config.RISK_BONUS.get(spot, 0)
            self.risk_bonus += bonus
            self.score += config.PRESENT_POINTS + bonus
            return [("deliver", p, spot)]
        return []

    def _caught(self, dt: float) -> list[tuple]:
        if self.t < config.CAUGHT_PANEL:
            return []
        events: list[tuple] = []
        for p in self.caught_by:
            santa = self.santas[p]
            if santa.carrying:
                self.sack.insert(0, santa.carrying)
            santa.send_up_chimney()
            events.append(("chimney", p))
        self.caught_by = []
        self.robert.sleep()
        if self.lives <= 0:
            self.lives = 0
            self._enter(OVER)
            return events + [("over",)]
        self._enter(PLAY)
        return events

    def _enter(self, state: str) -> None:
        self.state, self.t = state, 0.0
