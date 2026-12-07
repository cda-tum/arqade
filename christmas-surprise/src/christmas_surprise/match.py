"""Screen flow. Pure (no pygame): one FrameInput per frame in, events out.

  title -> Robert's letter -> HOW TO PLAY -> "NIGHT n" -> play (Start pauses: resume / quit to title)
        -> cleared -> "NIGHT n+1" ...    a dawn with lives left replays the night
        -> game over -> initials (if it's a high score) -> high scores -> title

The title's rows are PLAYERS (left/right: 1 or 2), START and QUIT. A or Start picks the row, and on
QUIT quits at once; on PLAYERS, Start begins too.
"""

from __future__ import annotations

import random

from arqade_common import web

from christmas_surprise import config
from christmas_surprise.ai import SantaBot
from christmas_surprise.controls import FrameInput, PadInput
from christmas_surprise.hiscores import Hiscores
from christmas_surprise.letter import Letter
from christmas_surprise.night import CLEARED as N_CLEARED
from christmas_surprise.night import DAWN, OVER, PLAY as N_PLAY, Night
from christmas_surprise.tutorial import Demo

__all__ = ["FrameInput", "PadInput", "Match", "NameEntry", "LETTERS"]

TITLE, LETTER, TUTORIAL, INTRO, PLAY = "title", "letter", "tutorial", "intro", "play"
CLEARED, GAME_OVER, NAME_ENTRY, HISCORES = "cleared", "game_over", "name_entry", "hiscores"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
PAUSE_ITEMS = ("RESUME", "QUIT TO TITLE")
TITLE_ROWS = ("PLAYERS", "START", "QUIT")
ROW_PLAYERS, ROW_START, ROW_QUIT = 0, 1, 2


def _clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, v))


class NameEntry:
    """Three initials: the stick changes the letter (up = next) and moves the
    cursor, A moves on and finishes on the last letter, B steps back."""

    def __init__(self) -> None:
        self.letters = [0, 0, 0]
        self.pos = 0
        self.done = False

    @property
    def name(self) -> str:
        return "".join(LETTERS[i] for i in self.letters)

    def update(self, dx: int, dy: int, confirm: bool, back: bool) -> bool:
        if dy:
            self.letters[self.pos] = (self.letters[self.pos] - dy) % len(LETTERS)
        if dx:
            self.pos = _clamp(self.pos + dx, 0, 2)
        if confirm:
            if self.pos < 2:
                self.pos += 1
            else:
                self.done = True
        if back:
            self.pos = max(0, self.pos - 1)
        return bool(dx or dy or confirm or back)


class Match:
    def __init__(self, rng: random.Random | None = None, hiscores: Hiscores | None = None) -> None:
        self.rng = rng or random.Random()
        self.hiscores = hiscores if hiscores is not None else Hiscores(None)
        self.players = 1
        self.row = ROW_PLAYERS
        self.quit_requested = False
        self.state, self.t = TITLE, 0.0
        self.night: Night | None = None
        self.number, self.lives, self.score = 1, config.LIVES, 0
        self.paused, self.pause_row = False, 0
        self.name_entry: NameEntry | None = None
        self.new_rank: int | None = None
        self.letter = Letter()
        self.tutorial = Demo()
        self.demo: Night
        self.demo_bots: dict[str, SantaBot] = {}
        self._wait_release = False
        self._demo_rng = random.Random(self.rng.randrange(1 << 30))  # the demo never moves the nights' rng
        self._new_demo()

    # --- the state machine ------------------------------------------------------------------

    def update(self, dt: float, inp: FrameInput) -> list[tuple]:
        events: list[tuple] = []
        if self.state == PLAY and (self.paused or any(inp.pauses.values())):
            self._on_pause(inp, events)
            return events
        self.t += dt
        getattr(self, f"_on_{self.state}")(dt, inp, events)
        return events

    def _on_pause(self, inp: FrameInput, events: list) -> None:
        """Start pauses; in the menu the stick moves, A picks, Start or B resumes."""
        if not self.paused:
            self.paused, self.pause_row = True, 0
            events.append(("pause",))
            return
        if any(inp.pauses.values()) or any(inp.backs.values()):
            self.paused = False
            events.append(("menu",))
            return
        dy = next((d[1] for d in inp.nav.values() if d[1]), 0)
        if dy:
            self.pause_row = (self.pause_row + dy) % len(PAUSE_ITEMS)
            events.append(("menu",))
        if _a(inp):
            events.append(("menu",))
            if PAUSE_ITEMS[self.pause_row] == "RESUME":
                self.paused = False
            else:
                self.back_to_title()

    def _on_title(self, dt: float, inp: FrameInput, events: list) -> None:
        self._run_demo(dt)
        if self._wait_release:
            if not inp.any_button and not inp.activity:
                self._wait_release = False
            return
        dx = next((d[0] for d in inp.nav.values() if d[0]), 0)
        dy = next((d[1] for d in inp.nav.values() if d[1]), 0)
        if dy:
            self.row = (self.row + dy) % len(TITLE_ROWS)
            events.append(("menu",))
        elif dx and self.row == ROW_PLAYERS:
            players = 2 if dx > 0 else 1
            if players != self.players:
                self.players = players
                events.append(("menu",))
        a = _a(inp)
        start = any(inp.starts.values())
        if (a or start) and self.row == ROW_QUIT:
            self.quit_requested = True
        elif start or (a and self.row == ROW_START):
            self.letter = Letter()
            self._set_state(LETTER)
            events.append(("start",))

    def _on_letter(self, dt: float, inp: FrameInput, events: list) -> None:
        """After the lock, a press shows the rest of the letter, the next one goes on, and so does
        the hold once it is all there."""
        self.letter.update(dt)
        if self.t >= config.LETTER_LOCK and inp.any_button:
            if self.letter.complete:
                self._open_tutorial()
            else:
                self.letter.finish()
                events.append(("menu",))
        elif self.letter.done:
            self._open_tutorial()

    def _open_tutorial(self) -> None:
        self.tutorial = Demo()
        self._set_state(TUTORIAL)

    def _on_tutorial(self, dt: float, inp: FrameInput, events: list) -> None:
        events += self.tutorial.update(dt)
        if self.t >= config.TUTORIAL_LOCK and inp.any_button:
            self.number, self.lives, self.score = 1, config.LIVES, 0
            self._set_state(INTRO)

    def _on_intro(self, dt: float, inp: FrameInput, events: list) -> None:
        if self.t >= config.INTRO_TIME:
            players = ("p1", "p2")[: self.players]
            self.night = Night(self.number, players, self.rng, self.lives, self.score)
            self._set_state(PLAY)

    def _on_play(self, dt: float, inp: FrameInput, events: list) -> None:
        night = self.night
        controls = {p: inp.players.get(p, PadInput()) for p in night.santas}
        events += night.update(dt, controls)
        if night.state == N_PLAY or night.state not in (N_CLEARED, DAWN, OVER):
            return
        self.score, self.lives = night.score, max(0, night.lives)
        self._set_state({N_CLEARED: CLEARED, DAWN: INTRO, OVER: GAME_OVER}[night.state])

    def _on_cleared(self, dt: float, inp: FrameInput, events: list) -> None:
        if self.t >= config.CLEARED_TIME:
            self.number += 1
            self._set_state(INTRO)

    def _on_game_over(self, dt: float, inp: FrameInput, events: list) -> None:
        if self.t >= config.GAME_OVER_LOCK and inp.any_button:
            if self.hiscores.qualifies(self.score):
                self.name_entry = NameEntry()
                self._set_state(NAME_ENTRY)
            else:
                self.new_rank = None
                self._set_state(HISCORES)

    def _on_name_entry(self, dt: float, inp: FrameInput, events: list) -> None:
        dx = next((d[0] for d in inp.nav.values() if d[0]), 0)
        dy = next((d[1] for d in inp.nav.values() if d[1]), 0)
        if self.name_entry.update(dx, dy, any(inp.confirms.values()), any(inp.backs.values())):
            events.append(("menu",))
        if self.name_entry.done:
            name = self.name_entry.name
            rank = self.hiscores.add(name, self.score, self.number)
            self.new_rank = rank if rank >= 0 else None
            if rank >= 0:
                web.post_score("christmas-surprise", "default", self.score, name)
            self.name_entry = None
            self._set_state(HISCORES)

    def _on_hiscores(self, dt: float, inp: FrameInput, events: list) -> None:
        if self.t >= config.HISCORES_TIME or (self.t >= config.HISCORES_LOCK and inp.any_button):
            self.back_to_title()

    # --- helpers ----------------------------------------------------------------------------

    def _set_state(self, state: str) -> None:
        self.state, self.t = state, 0.0

    def back_to_title(self) -> None:
        """Leave whatever is going on for the title. The title then ignores confirms until the
        buttons and the stick are let go, so the A that picked QUIT TO TITLE can't start a match.
        The cursor stays on its row, except that it is never left on QUIT (min(row, START))."""
        self.state, self.t = TITLE, 0.0
        self.paused = False
        self.night = None
        self.name_entry = None
        self._wait_release = True
        self.row = min(self.row, ROW_START)  # never back onto QUIT
        self._new_demo()

    def _new_demo(self) -> None:
        self.demo = Night(1, ("p1",), self._demo_rng, lives=99, score=0)
        self.demo_bots = {"p1": SantaBot("p1", self._demo_rng)}

    def _run_demo(self, dt: float) -> None:
        if self.demo.state != N_PLAY:
            self._new_demo()
        controls = {p: bot.controls(self.demo, dt) for p, bot in self.demo_bots.items()}
        self.demo.update(dt, controls)


def _a(inp: FrameInput) -> bool:
    """A (or any confirm that isn't Start) on either pad."""
    return any(c and not inp.starts.get(p, False) for p, c in inp.confirms.items())
