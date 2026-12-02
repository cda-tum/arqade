"""The HOW TO PLAY card's demo: a scripted one-Santa night that shows a glance (freeze), then a full
look (hide), and nobody is caught. Pure; render.py draws demo.night."""

from __future__ import annotations

import random

from christmas_surprise.controls import PadInput
from christmas_surprise.night import Night
from christmas_surprise.robert import ASLEEP, GLANCE, LOOK, WARNING

HEADING = "HOW TO PLAY"
GOAL = ("DELIVER EVERY PRESENT BEFORE DAWN.", "DON'T LET ROBERT SEE YOU!")
CONTROLS = (("STICK", "WALK"), ("STICK UP", "HIDE"), ("A", "TAKE / PUT PRESENT"), ("START", "PAUSE"))
PROMPT = "PRESS ANY BUTTON TO START"
KEYBOARD_PROMPT = "PRESS ANY KEY TO START"

DEMO_LOOP = 6.4
START_X = 520
HIDE_FROM, HIDE_FOR = 3.4, 0.25
# (time, Robert's new state); the script below also moves Santa
ROBERT_SCRIPT = ((0.9, WARNING), (1.3, GLANCE), (2.6, ASLEEP), (3.2, WARNING), (3.6, LOOK), (5.6, ASLEEP))


class Demo:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.t = 0.0
        self.night = Night(1, ("p1",), random.Random(0), lives=3, score=0)
        self.night.santas["p1"].x = float(START_X)
        self.night.santas["p1"].carrying = "tree"
        self.night.robert.asleep_for = 1e9
        self._next = 0
        self._placed = self._unhid = False

    def control(self) -> str | None:
        """The stick direction to light up on the card: "right", "up" or None."""
        t = self.t
        if t < 1.3 or 2.6 <= t < 3.0:
            return "right"
        if HIDE_FROM <= t < HIDE_FROM + HIDE_FOR:
            return "up"
        return None

    def update(self, dt: float) -> list[tuple]:
        self.t += dt
        if self.t >= DEMO_LOOP:
            self.reset()
        robert, santa = self.night.robert, self.night.santas["p1"]
        while self._next < len(ROBERT_SCRIPT) and self.t >= ROBERT_SCRIPT[self._next][0]:
            robert.state, robert.t = ROBERT_SCRIPT[self._next][1], 0.0
            self._next += 1
        if self.t >= 2.6 and not self._placed:
            self._placed = True
            santa.x = 690.0
        pad = PadInput()
        ctrl = self.control()
        if ctrl == "right":
            pad = PadInput(dx=1)
        elif ctrl == "up":
            pad = PadInput(up=True)
        elif self.t >= 5.6 and not self._unhid:
            self._unhid = True
            pad = PadInput(dx=-1)
        return self.night.update(dt, {"p1": pad})
