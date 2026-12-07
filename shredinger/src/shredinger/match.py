"""Screen flow. Pure (no pygame): one FrameInput per frame in, events out.

  title -> HOW TO PLAY -> the run (3-2-1-GO; Start pauses: resume / restart / quit to title)
        -> results -> initials (each person with a high score) -> high scores -> title

The title's rows are PLAYERS (people, 1-2), BOTS (0-3), LEVEL (EASY, TOUGH,
BRUTAL), START and QUIT. A changes a row's value, starts on START and quits
at once on QUIT. Start acts as A on START and QUIT, and begins from the value
rows too. Behind the menu, three bots ski a demo run.
"""

from __future__ import annotations

import random

from arqade_common import web

from shredinger import config
from shredinger.ai import Driver
from shredinger.controls import FrameInput
from shredinger.course import Course, generate
from shredinger.hiscores import Hiscores
from shredinger.race import DONE, Entrant, Race, lineup
from shredinger.tutorial import Demo

GAME_ID = "shredinger"
TITLE, TUTORIAL, PLAY, RESULTS, NAME_ENTRY, HISCORES = (
    "title", "tutorial", "play", "results", "name_entry", "hiscores")
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
PAUSE_ITEMS = ("RESUME", "RESTART", "QUIT TO TITLE")
TITLE_ROWS = ("PLAYERS", "BOTS", "LEVEL", "START", "QUIT")
ROW_PLAYERS, ROW_BOTS, ROW_LEVEL, ROW_START, ROW_QUIT = range(5)
RESULTS_HOLD = 1.5   # the finished run stays on screen this long before the results
DEMO_PREROLL = 2.5   # seconds the title's demo run has already skied when it appears


def _clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, v))


class NameEntry:
    """Three initials for one person: the stick changes the letter (up = next) and moves
    the cursor, A moves on and finishes on the last letter, B steps back."""

    def __init__(self, player: str, score: int) -> None:
        self.player, self.score = player, score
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
        self.people = 1
        self.bots = config.DEFAULT_BOTS
        self.level = 0
        self.row = ROW_START
        self.quit_requested = False
        self.state, self.t = TITLE, 0.0
        self.race: Race | None = None
        self.course: Course | None = None
        self.drivers: dict[str, Driver] = {}
        self.paused, self.pause_row = False, 0
        self.queue: list[NameEntry] = []
        self.name_entry: NameEntry | None = None
        self.new_ranks: dict[str, int] = {}
        self.standings: list = []
        self.tutorial = Demo()
        self._wait_release = False
        self._demo_rng = random.Random(self.rng.randrange(1 << 30))
        self.demo: Race
        self.demo_drivers: dict[str, Driver] = {}
        self._new_demo()

    @property
    def level_name(self) -> str:
        return config.LEVELS[self.level]

    # --- the state machine ---------------------------------------------------------------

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
            item = PAUSE_ITEMS[self.pause_row]
            if item == "RESUME":
                self.paused = False
            elif item == "RESTART":
                self.paused = False
                self._start_run()
                events.append(("start",))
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
        a = _a(inp)
        if dy:
            self.row = (self.row + dy) % len(TITLE_ROWS)
            events.append(("menu",))
        elif (dx or a) and self.row in (ROW_PLAYERS, ROW_BOTS, ROW_LEVEL):
            step = dx or 1
            if self._change(self.row, step, wrap=not dx):
                events.append(("menu",))
            return
        start = any(inp.starts.values())
        if (a or start) and self.row == ROW_QUIT:
            self.quit_requested = True
        elif start or (a and self.row == ROW_START):
            self.course = generate(self.rng.randrange(1 << 30))
            self.tutorial = Demo()
            self._set_state(TUTORIAL)
            events.append(("start",))

    def _change(self, row: int, step: int, wrap: bool) -> bool:
        """Move a title row's value by step: clamped on the stick, round and round on A."""
        if row == ROW_PLAYERS:
            lo, hi, old = 1, config.MAX_PEOPLE, self.people
        elif row == ROW_BOTS:
            lo, hi, old = 0, config.MAX_BOTS, self.bots
        else:
            lo, hi, old = 0, len(config.LEVELS) - 1, self.level
        new = old + step
        new = (lo + (new - lo) % (hi - lo + 1)) if wrap else _clamp(new, lo, hi)
        if row == ROW_PLAYERS:
            self.people = new
        elif row == ROW_BOTS:
            self.bots = new
        else:
            self.level = new
        return new != old

    def _on_tutorial(self, dt: float, inp: FrameInput, events: list) -> None:
        self.tutorial.update(dt)
        if self.t >= config.TUTORIAL_LOCK and inp.any_button:
            self._start_run()

    def _start_run(self) -> None:
        """A run on self.course with the title's field: a fresh start, also for RESTART."""
        self.course.reset()
        field = lineup(self.people, self.bots, self.level_name)
        self.race = Race(self.course, field, seed=self.rng.randrange(1 << 30))
        self.drivers = {e.sid: Driver(e.sid, e.level, random.Random(self.rng.randrange(1 << 30)))
                        for e in field if not e.human}
        self._set_state(PLAY)

    def _on_play(self, dt: float, inp: FrameInput, events: list) -> None:
        race = self.race
        controls = {s.id: inp.skiing.get(s.id) for s in race.people}
        for sid, driver in self.drivers.items():
            controls[sid] = driver.controls(race, dt)
        events += race.update(dt, {k: v for k, v in controls.items() if v is not None})
        if race.state == DONE and race.t - race.done_t >= RESULTS_HOLD:
            self.standings = race.standings()
            self.new_ranks = {}
            self._set_state(RESULTS)
            events.append(("results",))

    def _on_results(self, dt: float, inp: FrameInput, events: list) -> None:
        if self.t >= config.RESULTS_TIME or (self.t >= config.RESULTS_LOCK and inp.any_button):
            self.queue = [NameEntry(s.id, s.score) for s in self.standings if s.human]
            self._next_name()

    def _next_name(self) -> None:
        while self.queue:
            entry = self.queue.pop(0)
            if self.hiscores.qualifies(entry.score):
                self.name_entry = entry
                self._set_state(NAME_ENTRY)
                return
        self.name_entry = None
        self._set_state(HISCORES)

    def _on_name_entry(self, dt: float, inp: FrameInput, events: list) -> None:
        entry = self.name_entry
        p = entry.player
        dx, dy = inp.nav.get(p, (0, 0))
        if entry.update(dx, dy, inp.confirms.get(p, False), inp.backs.get(p, False)):
            events.append(("menu",))
        if entry.done:
            rank = self.hiscores.add(entry.name, entry.score)
            if rank >= 0:
                self.new_ranks[p] = rank
                web.post_score(GAME_ID, "default", entry.score, entry.name)
            self._next_name()

    def _on_hiscores(self, dt: float, inp: FrameInput, events: list) -> None:
        if self.t >= config.HISCORES_TIME or (self.t >= config.HISCORES_LOCK and inp.any_button):
            self.back_to_title()

    # --- helpers -------------------------------------------------------------------------

    def _set_state(self, state: str) -> None:
        self.state, self.t = state, 0.0

    def back_to_title(self) -> None:
        """Leave whatever is going on for the title. The title then ignores everything until the
        buttons and the stick are let go, so the A that picked QUIT TO TITLE can't start a run.
        The cursor is never left on QUIT."""
        self.state, self.t = TITLE, 0.0
        self.paused = False
        self.race = None
        self.drivers = {}
        self.name_entry = None
        self.queue = []
        self._wait_release = True
        self.row = min(self.row, ROW_START)
        self._new_demo()

    def _new_demo(self) -> None:
        rng = self._demo_rng
        levels = ("TOUGH", "BRUTAL", "TOUGH")
        field = [Entrant(f"cpu{i + 1}", f"CPU{i + 1}", config.BOT_COLORS[i], False, level)
                 for i, level in enumerate(levels)]
        self.demo = Race(generate(rng.randrange(1 << 30)), field, seed=rng.randrange(1 << 30), countdown=False)
        self.demo_drivers = {e.sid: Driver(e.sid, e.level, random.Random(rng.randrange(1 << 30))) for e in field}
        for _ in range(round(DEMO_PREROLL * config.FPS)):   # past the START banner, which would sit behind the logo
            self._run_demo(1 / config.FPS)

    def _run_demo(self, dt: float) -> None:
        if self.demo.state == DONE:
            self._new_demo()
        controls = {sid: d.controls(self.demo, dt) for sid, d in self.demo_drivers.items()}
        self.demo.update(dt, controls)


def _a(inp: FrameInput) -> bool:
    """A (or any confirm that isn't Start) on either pad."""
    return any(c and not inp.starts.get(p, False) for p, c in inp.confirms.items())
