"""The one Santa bot: the title demo, the attract reel and the tests. It sees what a player sees:
Robert's face (his state), its own Santa and the room. Never the schedule."""

from __future__ import annotations

import random

from christmas_surprise import room
from christmas_surprise.controls import PadInput
from christmas_surprise.robert import ASLEEP, GLANCE

ARRIVE = 4.0  # px: close enough to a goal's centre


class SantaBot:
    def __init__(self, player: str, rng: random.Random) -> None:
        self.player, self.rng = player, rng
        self.seen = ASLEEP        # Robert's state as the bot has noticed it
        self.pending = ASLEEP
        self.delay = 0.0
        self.pressed_last = False

    def controls(self, night, dt: float) -> PadInput:
        santa = night.santas[self.player]
        actual = night.robert.state
        if actual != self.pending:
            self.pending, self.delay = actual, self.rng.uniform(0.12, 0.22)
        if self.pending != self.seen:
            self.delay -= dt
            if self.delay <= 0:
                self.seen = self.pending
        if self.seen != ASLEEP or not santa.in_room or santa.hidden_in is not None:
            self.pressed_last = False
        if not santa.in_room:
            return PadInput()
        if self.seen == GLANCE:
            return PadInput()
        if self.seen != ASLEEP:            # a warning, a look or a fake: get behind something
            if santa.hidden_in is not None:
                return PadInput()
            spot = room.nearest_hiding(santa.x)
            if spot.contains(santa.x):
                return PadInput(up=True)
            return PadInput(dx=1 if spot.center > santa.x else -1)
        goal_spot = room.DELIVERY[santa.carrying] if santa.carrying else room.SACK
        if santa.hidden_in is not None:
            return PadInput(dx=1 if goal_spot.center > santa.x else -1)
        if abs(goal_spot.center - santa.x) > ARRIVE:
            self.pressed_last = False   # a step is 2.5 px, so it settles within ARRIVE
            return PadInput(dx=1 if goal_spot.center > santa.x else -1)
        press = not self.pressed_last
        self.pressed_last = press
        return PadInput(a=press)
