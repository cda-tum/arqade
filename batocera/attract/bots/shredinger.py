"""Shredinger: two people's skiers and two CPU skiers down one shared slope.

Built on the game's own AI (shredinger/src/shredinger/ai.py), like Qarrera's
bot: the same Driver that skis the in-game CPU skiers and the title's demo
run sits in P1's seat at BRUTAL and in P2's at TOUGH, and its Controls become
what a person's pad gives: the stick for steering and leaning (tuck down,
brake up), A held to spin, B held to flip, X held to grab and Y to tunnel.
P2 at TOUGH lands crooked now and then, so the reel shows the landing
measured as well as clean tricks. See "AI opponents" in ../../../AGENTS.md.

On the title it sets 2 players, 2 bots and TOUGH and goes on with Start
(never A, which changes a row's value; it never moves onto QUIT); on the HOW TO PLAY card it presses A
after a moment; after the run it goes through the results and types AAA for
each new high score, and the next run starts from the title.
"""

from shredinger import config
from shredinger.ai import Driver
from shredinger.match import (
    HISCORES, NAME_ENTRY, PLAY, RESULTS, ROW_BOTS, ROW_LEVEL, ROW_PLAYERS, TITLE, TUTORIAL,
)

SECONDS = 95.0
SKIP = 5.0
DT = 1 / 60
SEATS = {"p1": (0, "BRUTAL"), "p2": (1, "TOUGH")}   # each person's pad and the level that skis it
WANT = {ROW_PLAYERS: 2, ROW_BOTS: 2, ROW_LEVEL: config.LEVELS.index("TOUGH")}
BUTTONS = (("a", "spin"), ("b", "flip"), ("x", "grab"), ("y", "tunnel"))


def current(match, row):
    return {ROW_PLAYERS: match.people, ROW_BOTS: match.bots, ROW_LEVEL: match.level}[row]


def stick_value(v: float) -> float:
    """The stick position whose reading, after the game's deadzone, is `v`."""
    if v == 0:
        return 0.0
    d = config.STEER_DEADZONE
    return (1 if v > 0 else -1) * (d + min(1.0, abs(v)) * (1 - d))


class Bot:
    def __init__(self, pads, rng):
        self.pads, self.rng = pads, rng
        self.race = None
        self.drivers = {}
        self.last_press = -10.0

    def update(self, t):
        match = self.pads.loop.get("match")
        if match is None:
            return
        if match.state == PLAY and not match.paused:
            self.ski(match)
            return
        self.hands_off()
        if match.paused:   # never meant to happen; B resumes
            self.press(0, "b", t)
        elif match.state == TITLE:
            self.title(match, t)
        elif match.state == TUTORIAL and match.t > 0.8:
            self.press(0, "a", t)   # any button goes on
        elif match.state == RESULTS and match.t > config.RESULTS_LOCK + 1.5:
            self.press(0, "a", t)
        elif match.state == NAME_ENTRY and match.name_entry is not None:
            pad = SEATS[match.name_entry.player][0]
            self.press(pad, "a", t, gap=0.3)   # AAA: each A takes a letter
        elif match.state == HISCORES and match.t > 2.5:
            self.press(0, "a", t)

    def press(self, pad, button, t, gap=0.5):
        if t - self.last_press > gap:
            self.pads.tap(pad, button)
            self.last_press = t

    def hands_off(self):
        for pad, _level in SEATS.values():
            self.pads.stick(pad, 0.0, 0.0)
            for button, _what in BUTTONS:
                self.pads.release(pad, button)

    def title(self, match, t):
        wrong = [row for row in WANT if current(match, row) != WANT[row]]
        if not wrong:
            self.press(0, "start", t)   # Start starts from any row but QUIT, which the bot never visits
            return
        if self.pads.frame % 2:   # every push needs a let-go before the next
            self.pads.stick(0, 0.0, 0.0)
            return
        target = wrong[0]
        if match.row != target:
            self.pads.stick(0, 0.0, 1.0 if target > match.row else -1.0)
        else:
            self.pads.stick(0, 1.0 if WANT[target] > current(match, target) else -1.0, 0.0)

    def ski(self, match):
        if match.race is not self.race:
            self.race = match.race
            self.drivers = {p: Driver(p, level, self.rng) for p, (_pad, level) in SEATS.items()}
        for player, (pad, _level) in SEATS.items():
            c = self.drivers[player].controls(match.race, DT)
            self.pads.stick(pad, stick_value(c.steer), stick_value(c.lean))
            for button, what in BUTTONS:
                self.pads.hold(pad, button, getattr(c, what))
