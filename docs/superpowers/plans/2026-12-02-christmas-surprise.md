# Robert's Christmas Surprise Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `christmas-surprise/`, a 1-2 player co-op stealth game for the ARQADE cabinet. Santa hands
out presents in Robert's bedroom and must freeze when Robert glances over, and hide when he sits up for a
full look.

**Architecture:** This follows the sibling games, with Gate Drop as the closest model.
- **Pure rules modules:** `room`, `robert`, `santa`, `night`, `ai` and `match`, with no pygame, all unit
  tested. `match.py` is the screen state machine.
- **pygame modules:** `render.py` draws from the match state, using PNG sprites rasterized from SVG
  sources by `tools/render_art.py`. `audio.py` synthesizes every sound.
- **`game.py`** runs the async 60 fps loop.
- **Shared code:** pads, the keyboard and browser events come from `common/` (`arqade_common`).

**Tech Stack:** Python 3.11, pygame-ce (PC/browser) and pygame 2.5.2 (cabinet), `arqade_common`, pytest,
uv.

**Spec:** `docs/superpowers/specs/2026-12-02-christmas-surprise-design.md`. Read it first.
**Cabinet rules:** `AGENTS.md` at the repo root. Read the Button convention, Pausing, QUIT, HOW TO PLAY,
Idle exit, Player colours, AI and Game logos sections.

## Global Constraints

**Runtime and display:**
- Python `>=3.11,<3.12`. The code must run on **pygame-ce** and on **pygame 2.5.2**, so use only APIs
  both have. In particular, no `load_sized_svg` at runtime: the game loads PNGs only.
- Internal resolution **960x540**, `SCALED` fullscreen (x2 to 1920x1080).
  `SDL_RENDER_SCALE_QUALITY` is `"linear"` (the art is smooth, not pixel art).
- Async main loop: `async def main(argv)`, and every frame loop ends with `await asyncio.sleep(0)`.

**Input and the cabinet's conventions:**
- All input goes through `arqade_common.input` and `get_events()`, never `pygame.event.poll/wait`.
- A confirms, B goes back, Start starts and pauses, Start + Select quits. The title has a QUIT row
  (A on it quits at once, Start never quits).
- The HOW TO PLAY card shows before every match started from the title. Presses in its first 0.3 s are
  ignored, then any button starts.
- The cabinet loader passes `--no-keyboard`. `main(argv)` takes `--fullscreen`, `--window-size`,
  `--no-keyboard`, `--fps`, `--input-test` and `--pad-layout`.

**Look and sound:**
- P1 is blue, P2 red: the bobble on Santa's hat, and the P1/P2 arrow.
- All text is drawn by the game with the bundled font, never inside SVGs. SVG sources use only flat
  fills, linear/radial gradients and strokes: no `<use>`, no `<text>`, no filters.
- No music. Sound effects are synthesized; there are no audio files.

**Process:**
- LF line endings everywhere.
- Commit messages are gitmoji conventional, as in `git log`. Every commit ends with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Run tests with `cd christmas-surprise && uv run pytest -q`.
- Lint with `uvx --from 'ruff==0.15.22' ruff check src tests tools` (from `christmas-surprise/`).

**Prerequisite (the controller, before Task 1):** the **Bangers** font (Google Fonts, SIL OFL) is
downloaded to `christmas-surprise/src/christmas_surprise/assets/fonts/Bangers-Regular.ttf`, with its
`OFL.txt` beside it. This needs the user's OK, because it is a download. If it is declined, `fonts.py`
falls back to pygame's bundled `freesansbold.ttf`, and every task stays the same.

---

### Task 1: Scaffold the package (config, display, fonts, input, main)

**Files:**
- Create: `christmas-surprise/pyproject.toml`
- Create: `christmas-surprise/src/christmas_surprise/__init__.py`, `__main__.py`, `config.py`,
  `controls.py`, `display.py`, `fonts.py`, `input.py`, `input_test.py`, `main.py`
- Create: `christmas-surprise/tests/conftest.py`, `tests/test_main.py`, `tests/test_input.py`

**Interfaces:**
- **Produces** `config` constants (below) and `display.make_display(fullscreen, window_size) ->
  (surface, window|None)`, `display.present(surface, window)`.
- **Produces** `fonts.load_font(size) -> pygame.font.Font`.
- **Produces** `controls.PadInput` and `controls.FrameInput`, the two dataclasses below. Every module
  imports them from `controls`, which imports nothing of ours, so there is no import cycle.
- **Produces** `input.Input` with `.handle(event)`, `.update(dt)`, `.frame_input() -> FrameInput`,
  `.quit_combo()`, `.select_held_time`.
- **Produces** `input.get_events()`, `input.start_devices()`, `input.last_device()`,
  `input.set_keyboard_enabled(bool)`, `input.set_pad_layout(layout)`.
- **Produces** `main.parse_args(argv)` and `async main.main(argv)`.

- [ ] **Step 1: Write `pyproject.toml`.** Copy `gate-drop/pyproject.toml` and change `name =
  "christmas-surprise"` and `description = "Santa sneaks presents into Robert's bedroom: freeze when he
  glances, hide when he looks"`. Keep the same dependencies (`pygame-ce>=2.5.6`, `arqade-common` as a
  path source `../common`), build backend and dev group (`pytest`).

- [ ] **Step 2: Write `config.py`** with these exact values (the spec's starting numbers):

```python
"""Every tunable number in one place. Times in seconds, distances in internal pixels (960x540)."""

from __future__ import annotations

from pathlib import Path

INTERNAL_WIDTH, INTERNAL_HEIGHT = 960, 540
FPS = 60
SHOW_FPS_DEFAULT = False
AXIS_DEADZONE = 0.5
REPEAT_DELAY = 0.3
REPEAT_INTERVAL = 0.12
BACK_HOLD_TO_QUIT = 1.0

# Santa
FLOOR_Y = 470            # where Santa's feet stand
WALK_SPEED = 150.0       # px/s, one speed
RESPAWN_TIME = 3.0       # up the chimney, then back down
LIVES = 3                # shared by both players, for the whole game

# Robert
GLANCE_TIME = 1.5
LOOK_TIME = 2.5
FAKE_TIME = 1.0          # a fake stir: the warning, then he rolls over
WARNING_START = 1.0      # night 1
WARNING_STEP = 0.1       # shorter by this each night ...
WARNING_MIN = 0.45       # ... down to this
GRACE = 0.1              # the first 6 frames of a glance or look don't catch
LOOK_COOLDOWN = 2.0      # a full look never follows another within this much sleep
CAUGHT_PANEL = 1.2       # the "NICE TRY!" freeze-frame
SQUEAKY_FROM_NIGHT = 3

# Nights
NIGHT1_PRESENTS = 3
NIGHT1_TIME = 75.0
NIGHT_TIME_STEP = 12.0   # each later night: +1 present and this many more seconds

# Score
PRESENT_POINTS = 100
RISK_BONUS = {"nightstand": 100, "desk": 50}
TIME_BONUS_PER_SECOND = 10
HISCORE_SLOTS = 10
HISCORE_FILE = Path.home() / ".christmas_surprise_hiscores.json"

# Screens
TUTORIAL_LOCK = 0.3      # presses ignored this long after the card opens
INTRO_TIME = 2.0         # "NIGHT n"
CLEARED_TIME = 3.5       # the dawn tally
GAME_OVER_LOCK = 1.5     # the game-over screen ignores buttons this long
HISCORES_TIME = 6.0

COLOR_FPS = (255, 255, 255)
```

- [ ] **Step 3: Write `display.py`.** Copy `gate-drop/src/gate_drop/display.py`, importing
  `INTERNAL_WIDTH`/`INTERNAL_HEIGHT` from `christmas_surprise.config`. In `present()` use
  `pygame.transform.smoothscale` instead of `scale` (the art is smooth).

- [ ] **Step 4: Write `fonts.py`.**

```python
"""Bangers (SIL OFL, assets/fonts/OFL.txt): the comic lettering for every text.
Falls back to pygame's bundled font if the file is missing."""

from __future__ import annotations

from pathlib import Path

import pygame

_FONT_PATH = Path(__file__).parent / "assets" / "fonts" / "Bangers-Regular.ttf"


def load_font(size: int) -> pygame.font.Font:
    if _FONT_PATH.is_file():
        return pygame.font.Font(str(_FONT_PATH), size)
    return pygame.font.Font(None, size)
```

- [ ] **Step 5: Write `input.py`.** Copy `gate-drop/src/gate_drop/input.py` with these changes:
  - Remove the `PlayerInput`/`match` imports, and import `FrameInput, PadInput` from
    `christmas_surprise.controls`.
  - Write `controls.py` (docstring: "What the players' pads ask for this frame. Pure.") with:

```python
@dataclass
class PadInput:
    """One player's controls this frame. dx is the stick held (-1, 0, 1), not auto-repeated: Santa
    walks while it is held. up/down are held too. a is a fresh press."""
    dx: int = 0
    up: bool = False
    down: bool = False
    a: bool = False


@dataclass
class FrameInput:
    players: dict[str, PadInput] = field(default_factory=dict)
    nav: dict[str, tuple[int, int]] = field(default_factory=dict)   # auto-repeated (dx, dy), menus
    confirms: dict[str, bool] = field(default_factory=dict)        # A or Start, fresh
    backs: dict[str, bool] = field(default_factory=dict)           # B, fresh
    pauses: dict[str, bool] = field(default_factory=dict)          # Start, fresh
    starts: dict[str, bool] = field(default_factory=dict)          # Start, fresh (the title starts on it)
    any_button: bool = False                                        # any button, fresh, either pad
    activity: bool = False
```

  - In `Input.update`, per player:
    - `frame.players[p] = PadInput(dx, dy < 0, dy > 0, "a" in pressed)`, where `dx`/`dy` are the raw
      held directions (stick or d-pad; stick y negative = up);
    - `frame.nav[p] = (repeat_x.update(dt, dx), repeat_y.update(dt, dy))`;
    - `confirms = pressed & {"a", "start"}`, `backs = "b" in pressed`,
      `pauses = starts = "start" in pressed`.
  - Keep `AutoRepeat`, `axis_sign`, `should_quit`, the keyboard switch, `PadSlots`, `LastDevice` and
    `get_events()` exactly as Gate Drop has them.

- [ ] **Step 6: Write `input_test.py`.** Copy Gate Drop's (it only dumps pad state), renaming the module
  references.

- [ ] **Step 7: Write `main.py`, `__main__.py`, `__init__.py`.**
  - `main.py` is Gate Drop's, with these changes:
    - `description="Robert's Christmas Surprise"`;
    - `os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "linear")`;
    - the imports come from `christmas_surprise`.
  - `main()` calls `await game.run(...)`. For this task only, create `game.py` containing:

```python
"""The main loop. Filled in by Task 11; for now it opens the display and returns."""

from __future__ import annotations

import pygame

from christmas_surprise.display import make_display


async def run(fullscreen: bool, window_size: str, show_fps: bool) -> None:
    pygame.init()
    make_display(fullscreen, window_size)
```

  - `__init__.py` is the docstring `"""Robert's Christmas Surprise: Santa sneaks presents past a
    sleeping professor."""`, and `__main__.py` is as in Gate Drop.

- [ ] **Step 8: Write the tests.**
  - `tests/conftest.py` is Gate Drop's (it sets the dummy SDL drivers).
  - `tests/test_main.py` is Gate Drop's first four tests (defaults, pad layout, cabinet flags, the
    input test screen with a 960x540 surface), with the module names changed.
  - `tests/test_input.py`:

```python
from christmas_surprise.input import AutoRepeat, axis_sign, should_quit


def test_axis_sign_has_a_deadzone():
    assert axis_sign(-0.6, 0.5) == -1 and axis_sign(0.4, 0.5) == 0 and axis_sign(0.9, 0.5) == 1


def test_start_and_select_on_one_pad_quit():
    assert should_quit(p1_start=True, p1_select=True, p2_start=False, p2_select=False)
    assert not should_quit(p1_start=True, p1_select=False, p2_start=False, p2_select=True)


def test_auto_repeat_fires_once_then_after_the_delay():
    r = AutoRepeat(delay=0.3, interval=0.1)
    assert r.update(0.016, 1) == 1
    assert r.update(0.2, 1) == 0
    assert r.update(0.11, 1) == 1
    assert r.update(0.016, 0) == 0
```

- [ ] **Step 9: Run the tests.**
  - Run `cd christmas-surprise && uv sync && uv run pytest -q`. Expected: all pass.
  - Run `uv run python -m christmas_surprise --input-test` briefly to check that a window opens. Close it.

- [ ] **Step 10: Commit.**
  `git add christmas-surprise && git commit -m "feat: :tada: Robert's Christmas Surprise: scaffold"`
  (with the Co-Authored-By line).

---

### Task 2: The room (`room.py`)

**Files:**
- Create: `christmas-surprise/src/christmas_surprise/room.py`
- Test: `christmas-surprise/tests/test_room.py`

**Interfaces:**
- **Produces** `Spot(name: str, x0: float, x1: float)` with `.contains(x) -> bool` and `.center ->
  float`.
- **Produces** the constants `WALK_MIN`, `WALK_MAX`, `CHIMNEY_X`, `SACK: Spot`, `SQUEAKY: Spot`,
  `HIDING: tuple[Spot, ...]`, `DELIVERY: dict[str, Spot]` and `DELIVERY_ORDER: tuple[str, ...]`.
- **Produces** the functions `hiding_at(x) -> Spot | None`, `delivery_at(x) -> str | None` and
  `nearest_hiding(x) -> Spot`.

All x positions are Santa's centre, in internal pixels. The bed (x < 250) is out of bounds.

- [ ] **Step 1: Write the failing test**

```python
from christmas_surprise import room


def test_the_walkable_floor_stops_at_the_bed_and_the_fireplace():
    assert room.WALK_MIN == 280 and room.WALK_MAX == 910


def test_every_hiding_spot_is_on_the_floor_and_apart():
    xs = sorted((s.x0, s.x1) for s in room.HIDING)
    for (a0, a1), (b0, b1) in zip(xs, xs[1:]):
        assert a1 < b0, "hiding spots don't overlap"
    assert all(room.WALK_MIN <= s.x0 < s.x1 <= room.WALK_MAX for s in room.HIDING)


def test_no_point_of_the_floor_is_further_than_75_px_from_a_hiding_spot():
    # 75 px is half a second of walking: night 1's warning leaves time to reach one
    for x in range(room.WALK_MIN, room.WALK_MAX + 1):
        s = room.nearest_hiding(x)
        gap = 0 if s.contains(x) else min(abs(x - s.x0), abs(x - s.x1))
        assert gap <= 75, x


def test_lookups():
    assert room.hiding_at(room.HIDING[0].center) is room.HIDING[0]
    assert room.delivery_at(room.DELIVERY["nightstand"].center) == "nightstand"
    assert room.delivery_at(room.SACK.center) is None
    assert room.SACK.contains(room.CHIMNEY_X)


def test_the_squeaky_board_is_not_a_hiding_or_delivery_spot():
    x = room.SQUEAKY.center
    assert room.hiding_at(x) is None and room.delivery_at(x) is None
```

- [ ] **Step 2: Run it to see it fail.** Run `uv run pytest tests/test_room.py -q`. Expected: FAIL
  (`ModuleNotFoundError`).

- [ ] **Step 3: Write `room.py`**

```python
"""Robert's bedroom as a line along the floor: where Santa can walk, hide and put presents.

Pure. Left to right: the bed (out of bounds), the nightstand, the curtain, the desk, the squeaky
board, the wardrobe, the armchair, the Christmas tree, the fireplace with the sack and the stocking.
render.py draws the furniture at these same x ranges.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Spot:
    name: str
    x0: float
    x1: float

    def contains(self, x: float) -> bool:
        return self.x0 <= x <= self.x1

    @property
    def center(self) -> float:
        return (self.x0 + self.x1) / 2


WALK_MIN, WALK_MAX = 280, 910
CHIMNEY_X = 885
SACK = Spot("sack", 860, 910)
SQUEAKY = Spot("squeaky", 495, 525)

HIDING = (
    Spot("curtain", 330, 380),
    Spot("desk", 420, 460),        # Santa ducks under it
    Spot("wardrobe", 540, 610),
    Spot("armchair", 640, 690),
    Spot("tree", 720, 790),
    Spot("fireplace", 830, 850),   # the chimney breast's corner, a narrow one
)

DELIVERY = {
    "nightstand": Spot("nightstand", 280, 310),   # right by his head: +100
    "desk": Spot("desk", 410, 470),               # +50
    "tree": Spot("tree", 720, 790),
    "stocking": Spot("stocking", 815, 850),
}
DELIVERY_ORDER = ("stocking", "tree", "desk", "nightstand")   # from safe to risky


def hiding_at(x: float) -> Spot | None:
    return next((s for s in HIDING if s.contains(x)), None)


def delivery_at(x: float) -> str | None:
    return next((name for name, s in DELIVERY.items() if s.contains(x)), None)


def nearest_hiding(x: float) -> Spot:
    return min(HIDING, key=lambda s: 0 if s.contains(x) else min(abs(x - s.x0), abs(x - s.x1)))
```

  The desk is both a hiding spot (Santa ducks under it) and a delivery spot, like the tree. The
  stocking spot overlaps the fireplace corner on purpose.

- [ ] **Step 4: Run the test.** Run `uv run pytest tests/test_room.py -q`. Expected: PASS. If the 75 px
  test fails, move a spot's x range so that it passes, keeping the left-to-right order. Don't loosen the
  test.

- [ ] **Step 5: Commit.** `feat: :house: Robert's Christmas Surprise: the room`.

---

### Task 3: Robert (`robert.py`)

**Files:**
- Create: `christmas-surprise/src/christmas_surprise/robert.py`
- Test: `christmas-surprise/tests/test_robert.py`

**Interfaces:**
- **Consumes** `config` (GLANCE_TIME, LOOK_TIME, FAKE_TIME, WARNING_*, GRACE, LOOK_COOLDOWN).
- **Produces** the states `ASLEEP, WARNING, GLANCE, LOOK, FAKE`.
- **Produces** `NightPlan(warning, asleep_min, asleep_max, look_chance, fake_chance)` and
  `plan_for(night: int) -> NightPlan`.
- **Produces** `Robert(night: int, rng: random.Random)` with:
  - `.state: str` and `.t: float` (seconds in this state);
  - `.next_kind: str` (GLANCE, LOOK or FAKE: what the current or next warning leads to);
  - `.update(dt) -> list[str]`, whose events are `"stir"`, `"glance"`, `"look"`, `"sleep"` and `"roll"`;
  - `.wake() -> bool` (the squeaky board) and `.sleep()` (after a catch);
  - the properties `.watching` and `.catching`.

- [ ] **Step 1: Write the failing test**

```python
import random

from christmas_surprise import config
from christmas_surprise.robert import ASLEEP, FAKE, GLANCE, LOOK, WARNING, Robert, plan_for

DT = 1 / 60


def run(robert, seconds):
    events = []
    for _ in range(round(seconds / DT)):
        events += robert.update(DT)
    return events


def test_plans_get_harder_each_night():
    p1, p3, p9 = plan_for(1), plan_for(3), plan_for(9)
    assert p1.warning == config.WARNING_START and p9.warning == config.WARNING_MIN
    assert p1.fake_chance == 0 and p3.fake_chance > 0
    assert p3.look_chance > p1.look_chance
    assert p3.asleep_max < p1.asleep_max and p9.asleep_min >= config.LOOK_COOLDOWN


def test_it_starts_asleep_and_warns_before_every_look():
    r = Robert(1, random.Random(0))
    assert r.state == ASLEEP
    events = run(r, 120)
    for i, e in enumerate(events):
        if e in ("glance", "look", "roll"):
            assert events[i - 1] == "stir"


def test_the_warning_lasts_the_nights_warning_time():
    r = Robert(1, random.Random(1))
    while r.state != WARNING:
        r.update(DT)
    t = 0.0
    while r.state == WARNING:
        r.update(DT)
        t += DT
    assert abs(t - plan_for(1).warning) < 2 * DT


def test_glance_and_look_last_their_times_then_he_sleeps():
    r = Robert(5, random.Random(2))
    seen = {}
    for _ in range(round(300 / DT)):
        before = r.state
        r.update(DT)
        if before in (GLANCE, LOOK) and r.state == ASLEEP:
            seen[before] = True
    assert seen.get(GLANCE) and seen.get(LOOK)


def test_catching_starts_after_the_grace():
    r = Robert(1, random.Random(3))
    while r.state not in (GLANCE, LOOK):
        r.update(DT)
    assert r.watching and not r.catching
    run(r, config.GRACE + DT)
    assert r.catching


def test_night_one_has_no_fakes_and_night_four_has_some():
    def kinds(night):
        r, out = Robert(night, random.Random(4)), []
        for _ in range(round(600 / DT)):
            before = r.state
            r.update(DT)
            if before == WARNING and r.state != WARNING:
                out.append(r.state)
        return out
    assert FAKE not in kinds(1)
    assert FAKE in kinds(4)


def test_a_look_never_follows_a_look_within_the_cooldown():
    r = Robert(9, random.Random(5))
    last_look_end, ok = None, True
    for _ in range(round(900 / DT)):
        before = r.state
        r.update(DT)
        if before == LOOK and r.state == ASLEEP:
            last_look_end = 0.0
        elif last_look_end is not None:
            last_look_end += DT
            if r.state == LOOK and before == WARNING and last_look_end < config.LOOK_COOLDOWN:
                ok = False
    assert ok


def test_the_squeaky_board_wakes_him_only_when_asleep():
    r = Robert(3, random.Random(6))
    assert r.wake() and r.state == WARNING
    assert not r.wake()


def test_the_same_seed_gives_the_same_night():
    a, b = Robert(2, random.Random(7)), Robert(2, random.Random(7))
    assert run(a, 60) == run(b, 60)


def test_sleep_resets_him():
    r = Robert(1, random.Random(8))
    while r.state != GLANCE and r.state != LOOK:
        r.update(DT)
    r.sleep()
    assert r.state == ASLEEP and not r.watching
```

- [ ] **Step 2: Run it to see it fail.** Expected: `ModuleNotFoundError`.

- [ ] **Step 3: Write `robert.py`**

```python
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
        self.last_was_look = False
        self.sleep()

    def sleep(self) -> None:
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
            self.last_was_look = self.state == LOOK
            self.sleep()
            return ["sleep"]
        return []
```

  `wake()` from the squeaky board must also emit `"stir"`. That is `Night`'s job (Task 5): it appends
  `"stir"` when `wake()` returns True.

- [ ] **Step 4: Run the tests.** Run `uv run pytest tests/test_robert.py -q`. Expected: PASS.

- [ ] **Step 5: Commit.** `feat: :sleeping: Robert's Christmas Surprise: Robert's looks`.

---

### Task 4: Santa (`santa.py`)

**Files:**
- Create: `christmas-surprise/src/christmas_surprise/santa.py`
- Test: `christmas-surprise/tests/test_santa.py`

**Interfaces:**
- **Consumes** `room`, `config.WALK_SPEED`/`RESPAWN_TIME`, and `controls.PadInput` (Task 1).
- **Produces** `Santa(player: str, x: float)` with:
  - the fields `.player`, `.x`, `.facing` (-1/1), `.hidden_in: str | None`, `.carrying: str | None`
    (a delivery spot name), `.away: float` (0 = in the room) and `.moved: bool`;
  - the properties `.in_room` and `.walking`;
  - the methods `.update(dt, c: PadInput) -> list[str]` and `.send_up_chimney()`.

**What "moved" means** (it decides a GLANCE catch): x changed this frame, or Santa slipped behind or came
out of a hiding spot. Putting down or picking up a present is not moving. Hiding during a GLANCE is seen,
just like moving.

- [ ] **Step 1: Write the failing test**

```python
from christmas_surprise import config, room
from christmas_surprise.controls import PadInput
from christmas_surprise.santa import Santa

DT = 1 / 60


def test_walking_moves_at_walk_speed_and_stops_at_the_walls():
    s = Santa("p1", 600)
    s.update(1.0, PadInput(dx=-1))
    assert abs(s.x - (600 - config.WALK_SPEED)) < 1e-6 and s.moved and s.facing == -1
    s.update(10.0, PadInput(dx=-1))
    assert s.x == room.WALK_MIN
    s.update(DT, PadInput())
    assert not s.moved


def test_up_at_a_hiding_spot_hides_and_down_comes_out():
    spot = room.HIDING[0]
    s = Santa("p1", spot.center)
    assert s.update(DT, PadInput(up=True)) == ["hide"] and s.hidden_in == spot.name and s.moved
    s.update(DT, PadInput(up=True))
    assert not s.moved, "staying hidden is not moving"
    s.update(DT, PadInput(dx=1))
    assert s.hidden_in is None and s.moved and s.x == spot.center, "leaving doesn't step yet"


def test_up_in_the_open_does_nothing():
    s = Santa("p1", room.SQUEAKY.center)
    assert s.update(DT, PadInput(up=True)) == [] and s.hidden_in is None and not s.moved


def test_the_chimney_takes_santa_away_and_brings_him_back():
    s = Santa("p1", 500)
    s.carrying = "desk"
    s.send_up_chimney()
    assert not s.in_room and s.carrying is None and s.x == room.CHIMNEY_X
    s.update(config.RESPAWN_TIME - DT, PadInput(dx=-1))
    assert not s.in_room and s.x == room.CHIMNEY_X
    assert s.update(2 * DT, PadInput()) == ["back"] and s.in_room
```

- [ ] **Step 2: Run it to see it fail.**

- [ ] **Step 3: Write `santa.py`**

```python
"""One Santa: walks along the floor, hides behind furniture, carries one present, and is puffed up
the chimney when caught. Pure."""

from __future__ import annotations

from christmas_surprise import config, room
from christmas_surprise.controls import PadInput


class Santa:
    def __init__(self, player: str, x: float = room.CHIMNEY_X) -> None:
        self.player = player
        self.x = float(x)
        self.facing = -1
        self.hidden_in: str | None = None
        self.carrying: str | None = None
        self.away = 0.0
        self.moved = False
        self.walking = False

    @property
    def in_room(self) -> bool:
        return self.away <= 0.0

    def send_up_chimney(self) -> None:
        self.carrying = None
        self.hidden_in = None
        self.x = float(room.CHIMNEY_X)
        self.away = config.RESPAWN_TIME
        self.moved = self.walking = False

    def update(self, dt: float, c: PadInput) -> list[str]:
        self.moved = self.walking = False
        if not self.in_room:
            self.away -= dt
            return ["back"] if self.in_room else []
        if self.hidden_in is not None:
            if c.dx or c.down:
                self.hidden_in = None
                self.moved = True
                return ["unhide"]
            return []
        if c.up:
            spot = room.hiding_at(self.x)
            if spot is not None:
                self.hidden_in = spot.name
                self.moved = True
                return ["hide"]
        if c.dx:
            self.facing = c.dx
            x = min(room.WALK_MAX, max(room.WALK_MIN, self.x + c.dx * config.WALK_SPEED * dt))
            self.moved = self.walking = x != self.x
            self.x = x
        return []
```

- [ ] **Step 4: Run the tests.** Expected: PASS.

- [ ] **Step 5: Commit.** `feat: :santa: Robert's Christmas Surprise: Santa`.

---

### Task 5: A night's rules (`night.py`)

**Files:**
- Create: `christmas-surprise/src/christmas_surprise/night.py`
- Test: `christmas-surprise/tests/test_night.py`

**Interfaces:**
- **Consumes** `Robert`, `Santa`, `room`, `config` and `PadInput`.
- **Produces** the states `PLAY, CAUGHT, CLEARED, DAWN, OVER`.
- **Produces** `presents_for(night: int, rng) -> list[str]` and `time_for(night: int) -> float`.
- **Produces** `Night(number, players, rng, lives, score)` with:
  - the fields `.number`, `.state`, `.t`, `.sack: list[str]` (the presents still to take, in order),
    `.delivered: list[str]`, `.santas: dict[str, Santa]`, `.robert`, `.time_left`, `.total_time`,
    `.lives`, `.score`, `.caught_by: list[str]`, `.time_bonus`, `.risk_bonus` and `.squeaky_on: bool`;
  - `.update(dt, controls: dict[str, PadInput]) -> list[tuple]` and the property `.presents_left: int`.
- **Events**, as tuples:
  - `("pickup", p)`, `("putback", p)`, `("deliver", p, spot)`;
  - `("caught", p)`, `("chimney", p)`, `("back", p)`;
  - `("hide", p)`, `("unhide", p)`, `("step", p)`, `("squeak",)`;
  - Robert's events as `("robert", name)`;
  - `("cleared",)`, `("dawn",)`, `("over",)`.

**The rules:**
1. **A at the sack:** if Santa carries nothing, he takes `sack[0]` (`pickup`). If he carries a present,
   it goes back to the front of the sack (`putback`).
2. **A at the carried present's spot:** delivered (`deliver`), scoring `PRESENT_POINTS` plus the
   `RISK_BONUS` for that spot. A anywhere else does nothing. A while hidden does nothing.
3. **A catch**, while `robert.catching` and only for Santas in the room:
   - in a GLANCE, a Santa with `.moved` is caught;
   - in a LOOK, a Santa with `hidden_in is None` is caught.

   Every Santa caught that frame costs a life. The state becomes CAUGHT for `CAUGHT_PANEL` seconds, with
   the world frozen (the clock too). Then those Santas `send_up_chimney()` (their presents go back to the
   front of the sack), Robert `sleep()`s, and the state returns to PLAY, or becomes OVER if `lives == 0`
   (emitting `("over",)`).
4. **Stepping onto `SQUEAKY`** (crossing into it) while `squeaky_on` (night ≥ `SQUEAKY_FROM_NIGHT`):
   emit `("squeak",)`, and if `robert.wake()`, also `("robert", "stir")`.
5. **Delivering the last present** (sack empty, nobody carrying): the state becomes CLEARED,
   `time_bonus = TIME_BONUS_PER_SECOND * int(time_left)` is added to the score, and `("cleared",)` is
   emitted.
6. **`time_left` reaching 0 in PLAY:** `lives -= 1`, the state becomes DAWN (or OVER at 0 lives), and
   `("dawn",)` (or `("over",)`) is emitted. In CLEARED, DAWN and OVER, `update` does nothing.
7. **`("step", p)`** is emitted every 0.25 s of walking, for footstep sounds.

- [ ] **Step 1: Write the failing test**

```python
import random

from christmas_surprise import config, room
from christmas_surprise.controls import PadInput
from christmas_surprise.night import CAUGHT, CLEARED, DAWN, OVER, PLAY, Night, presents_for, time_for
from christmas_surprise.robert import GLANCE, LOOK

DT = 1 / 60
IDLE = PadInput()


def night(n=1, players=("p1",), lives=3, seed=0):
    return Night(n, players, random.Random(seed), lives=lives, score=0)


def force(robert, state):
    robert.state, robert.t = state, config.GRACE


def test_presents_and_time_grow_each_night():
    assert len(presents_for(1, random.Random(0))) == 3 and len(presents_for(4, random.Random(0))) == 6
    assert time_for(1) == config.NIGHT1_TIME and time_for(2) == config.NIGHT1_TIME + config.NIGHT_TIME_STEP
    assert set(presents_for(4, random.Random(0))) == set(room.DELIVERY)


def test_pick_up_carry_and_deliver_scores():
    n = night()
    s = n.santas["p1"]
    target = n.sack[0]
    assert ("pickup", "p1") in n.update(DT, {"p1": PadInput(a=True)})
    assert s.carrying == target and n.presents_left == 3
    s.x = room.DELIVERY[target].center
    ev = n.update(DT, {"p1": PadInput(a=True)})
    assert ("deliver", "p1", target) in ev and s.carrying is None
    assert n.score == config.PRESENT_POINTS + config.RISK_BONUS.get(target, 0)


def test_a_at_the_wrong_spot_does_nothing_and_a_at_the_sack_puts_back():
    n = night()
    s = n.santas["p1"]
    n.update(DT, {"p1": PadInput(a=True)})
    first = s.carrying
    s.x = room.SQUEAKY.center
    assert n.update(DT, {"p1": PadInput(a=True)}) == [] or s.carrying == first
    s.x = room.SACK.center
    assert ("putback", "p1") in n.update(DT, {"p1": PadInput(a=True)}) and n.sack[0] == first


def test_moving_in_a_glance_is_caught_and_freezing_is_not():
    n = night()
    force(n.robert, GLANCE)
    n.update(DT, {"p1": IDLE})
    assert n.state == PLAY
    ev = n.update(DT, {"p1": PadInput(dx=-1)})
    assert ("caught", "p1") in ev and n.state == CAUGHT and n.lives == 2


def test_the_grace_frames_dont_catch():
    n = night()
    n.robert.state, n.robert.t = GLANCE, 0.0
    n.update(DT, {"p1": PadInput(dx=-1)})
    assert n.state == PLAY


def test_in_a_look_the_open_is_caught_and_hidden_is_safe():
    n = night(players=("p1", "p2"))
    a, b = n.santas["p1"], n.santas["p2"]
    a.x, b.x = room.HIDING[0].center, room.SQUEAKY.center
    n.update(DT, {"p1": PadInput(up=True), "p2": IDLE})
    force(n.robert, LOOK)
    ev = n.update(DT, {"p1": IDLE, "p2": IDLE})
    assert ("caught", "p2") in ev and ("caught", "p1") not in ev and n.lives == 2


def test_after_the_panel_santa_goes_up_the_chimney_with_his_present_back_in_the_sack():
    n = night()
    s = n.santas["p1"]
    n.update(DT, {"p1": PadInput(a=True)})
    carried = s.carrying
    force(n.robert, GLANCE)
    n.update(DT, {"p1": PadInput(dx=-1)})
    ev = []
    for _ in range(round(config.CAUGHT_PANEL / DT) + 2):
        ev += n.update(DT, {"p1": IDLE})
    assert ("chimney", "p1") in ev and n.state == PLAY and not s.in_room
    assert n.sack[0] == carried and n.robert.state == "asleep"


def test_the_last_life_ends_the_game():
    n = night(lives=1)
    force(n.robert, GLANCE)
    n.update(DT, {"p1": PadInput(dx=-1)})
    ev = []
    for _ in range(round(config.CAUGHT_PANEL / DT) + 2):
        ev += n.update(DT, {"p1": IDLE})
    assert n.state == OVER and ("over",) in ev


def test_dawn_costs_a_life():
    n = night()
    n.time_left = DT / 2
    assert ("dawn",) in n.update(DT, {"p1": IDLE}) and n.state == DAWN and n.lives == 2


def test_the_squeaky_board_wakes_robert_from_night_three():
    for number, expect in ((2, False), (3, True)):
        n = night(n=number)
        s = n.santas["p1"]
        s.x = room.SQUEAKY.x1 + 2
        ev = n.update(0.1, {"p1": PadInput(dx=-1)})
        assert (("squeak",) in ev) == expect
        assert (n.robert.state == "warning") == expect


def test_clearing_the_night_adds_the_time_bonus():
    n = night()
    s = n.santas["p1"]
    for _ in range(3):
        n.update(DT, {"p1": PadInput(a=True)})  # at the sack: pick up
        s.x = room.DELIVERY[s.carrying].center
        n.update(DT, {"p1": PadInput(a=True)})
        s.x = room.SACK.center
    assert n.state == CLEARED
    assert n.time_bonus == config.TIME_BONUS_PER_SECOND * int(n.time_left)
```

  Every Santa starts at the sack: `Santa(p, room.SACK.center)`. In 2P, P2 starts 30 px to the left of
  the sack, so the two are apart.

- [ ] **Step 2: Run it to see it fail.**

- [ ] **Step 3: Write `night.py`**

```python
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
```

  The `test_a_at_the_wrong_spot...` test asserts loosely (`== [] or`). Tighten it to `assert n.update(DT,
  {"p1": PadInput(a=True)}) == [] and s.carrying == first` once it passes.

- [ ] **Step 4: Run the tests.** Expected: PASS. Then tighten that assertion and run again.

- [ ] **Step 5: Commit.** `feat: :gift: Robert's Christmas Surprise: a night's rules`.

---

### Task 6: The Santa bot (`ai.py`)

**Files:**
- Create: `christmas-surprise/src/christmas_surprise/ai.py`
- Test: `christmas-surprise/tests/test_ai.py`

**Interfaces:**
- **Consumes** `Night`, `room`, the robert states and `PadInput`.
- **Produces** `SantaBot(player: str, rng: random.Random)` with `.controls(night: Night, dt: float) ->
  PadInput`.

It reads only what a player sees: Robert's visible state, its own Santa and the room. It does **not**
read `robert.next_kind` or `robert.asleep_for`.

**Behaviour:**
- It reacts to a change of Robert's state after a reaction delay drawn per change from
  `uniform(0.12, 0.22)` s. Until the delay is over, it keeps doing what it was doing.
- **GLANCE:** it holds still (an idle `PadInput`).
- **WARNING or LOOK:**
  - If hidden, it stays hidden.
  - Otherwise it walks to the nearest hiding spot (`room.nearest_hiding`) and pushes up once inside.
- **FAKE:** it treats it like a warning, since it can't tell them apart.
- **ASLEEP:**
  - If hidden, it comes out (`dx` toward its goal).
  - With no present: it walks to the sack centre and presses `a` when inside it.
  - With a present: it walks to that spot's centre and presses `a` when inside.
  - It never presses `a` two frames in a row (alternate frames), so each press is fresh.
- **Away up the chimney:** idle.

- [ ] **Step 1: Write the failing test**

```python
import random

from christmas_surprise.ai import SantaBot
from christmas_surprise.night import CLEARED, DAWN, OVER, PLAY, Night

DT = 1 / 60


def play_night(number, seed, players=("p1",)):
    rng = random.Random(seed)
    n = Night(number, players, rng, lives=3, score=0)
    bots = {p: SantaBot(p, random.Random(seed * 7 + i)) for i, p in enumerate(players)}
    for _ in range(round((n.total_time + 30) / DT)):
        if n.state in (CLEARED, DAWN, OVER):
            break
        n.update(DT, {p: b.controls(n, DT) for p, b in bots.items()})
    return n


def test_the_bot_clears_night_one_almost_always_without_being_caught_much():
    results = [play_night(1, s) for s in range(50)]
    cleared = sum(r.state == CLEARED for r in results)
    assert cleared >= 45, cleared


def test_the_bot_clears_night_three_more_often_than_not():
    cleared = sum(play_night(3, s).state == CLEARED for s in range(50))
    assert cleared > 25, cleared


def test_two_bots_cooperate():
    cleared = sum(play_night(2, s, ("p1", "p2")).state == CLEARED for s in range(20))
    assert cleared >= 14, cleared


def test_the_bot_never_reads_the_hidden_schedule():
    n = Night(1, ("p1",), random.Random(0), lives=3, score=0)
    bot = SantaBot("p1", random.Random(0))

    class Spy:
        def __getattr__(self, name):
            assert name not in ("next_kind", "asleep_for", "plan"), name
            return getattr(real, name)

    real = n.robert
    n.robert = Spy()
    for _ in range(600):
        bot.controls(n, DT)
    assert n.state == PLAY
```

- [ ] **Step 2: Run it to see it fail.**

- [ ] **Step 3: Write `ai.py`**

```python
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
        if abs(goal_spot.center - santa.x) > ARRIVE:   # a step is 2.5 px, so it settles within ARRIVE
            return PadInput(dx=1 if goal_spot.center > santa.x else -1)
        press = not self.pressed_last
        self.pressed_last = press
        return PadInput(a=press)
```

- [ ] **Step 4: Run the tests.** Expected: PASS.
  - If night 1 is cleared fewer than 45/50 times, check by printing where the catches happen. Fix the
    bot (e.g. it should start for cover a little earlier), not the test.
  - If the room makes a fair night impossible, report it rather than loosening the test.

- [ ] **Step 5: Commit.** `feat: :robot: Robert's Christmas Surprise: the Santa bot`.

---

### Task 7: Screens (`match.py`), high scores and the HOW TO PLAY demo

**Files:**
- Create: `christmas-surprise/src/christmas_surprise/match.py`, `hiscores.py`, `tutorial.py`
- Test: `christmas-surprise/tests/test_match.py`, `tests/test_hiscores.py`, `tests/test_tutorial.py`

**Interfaces:**
- **Produces** the screen states `TITLE, TUTORIAL, INTRO, PLAY, CLEARED, GAME_OVER, NAME_ENTRY,
  HISCORES`.
- **Produces** `Match(rng, hiscores)` with:
  - the fields `.state`, `.t`, `.players: int` (1/2), `.row` (title cursor: 0 PLAYERS, 1 START, 2 QUIT),
    `.night: Night | None`, `.number`, `.lives`, `.score`, `.paused`, `.pause_row`, `.quit_requested`,
    `.demo: Night` (the title's demo night) and `.demo_bots`, `.name_entry`, `.tutorial: tutorial.Demo`;
  - `.update(dt, inp: FrameInput) -> list[tuple]` and `.back_to_title()`.
  - `match.py` re-exports `FrameInput, PadInput` from `controls` (`from christmas_surprise.controls
    import FrameInput, PadInput`), so screen code and tests can import them from either.
  - `match.score` and `match.lives` are copied from the night whenever it leaves PLAY (CLEARED, DAWN,
    OVER), and each new `Night` starts from them.
- **Produces** `hiscores.Hiscores(path)` and `Entry(name, score, night)`: Gate Drop's class with `level`
  renamed `night`.
- **Produces** `tutorial.Demo` with `.update(dt) -> list[tuple]`, `.t`, `.control() -> str | None`
  (`"right"`, `"up"` or `None`), `.night: Night` (a scripted 1-Santa night) and the constants
  `HEADING`, `GOAL`, `CONTROLS`, `PROMPT`, `KEYBOARD_PROMPT`.

**The flow:**

| From | Input | To |
|---|---|---|
| TITLE | stick up/down moves `row`; left/right on PLAYERS sets 1/2; Start on any row, or A on START | TUTORIAL (emits `("start",)`) |
| TITLE | A on QUIT | `quit_requested = True` |
| TITLE | (always) | the demo night runs behind it with one `SantaBot`, restarting when it ends |
| TUTORIAL | `any_button` after `TUTORIAL_LOCK` | INTRO (number = 1, lives = `config.LIVES`, score = 0) |
| INTRO | after `INTRO_TIME` | PLAY: creates `Night(number, players, rng, lives, score)` |
| PLAY | night CLEARED | CLEARED |
| PLAY | night DAWN | INTRO for the same night (`lives` carried over) |
| PLAY | night OVER | GAME_OVER |
| CLEARED | after `CLEARED_TIME` | INTRO with `number += 1` |
| GAME_OVER | `any_button` after `GAME_OVER_LOCK` | NAME_ENTRY if the score qualifies, else HISCORES |
| NAME_ENTRY | done | HISCORES; adds the entry and calls `web.post_score("christmas-surprise", "default", score, name)` |
| HISCORES | after `HISCORES_TIME` or any button | TITLE |

**Pause** (only in PLAY):
- Start toggles `paused`, and nothing updates while paused.
- Rows RESUME and QUIT TO TITLE are picked with A. Start or B resumes.
- QUIT TO TITLE calls `back_to_title()`. The title then waits until no button is held: it ignores
  confirms until a frame with `any_button` False and no held stick (the `activity` flag is False).

Copy `NameEntry` and `LETTERS` from `gate-drop/src/gate_drop/match.py`.

- [ ] **Step 1: Write the failing tests.**
  - `tests/test_hiscores.py`: copy `gate-drop/tests/test_hiscores.py`, renaming `level` to `night`.
  - `tests/test_tutorial.py`:

```python
from christmas_surprise.robert import GLANCE, LOOK
from christmas_surprise.tutorial import DEMO_LOOP, Demo

DT = 1 / 60


def test_the_demo_shows_a_glance_freeze_then_a_look_and_hide_without_a_catch():
    d = Demo()
    seen, hidden_in_look = set(), False
    for _ in range(round(DEMO_LOOP / DT) - 1):
        d.update(DT)
        seen.add(d.night.robert.state)
        if d.night.robert.state == LOOK and d.night.santas["p1"].hidden_in:
            hidden_in_look = True
        assert d.night.state == "play"
    assert GLANCE in seen and LOOK in seen and hidden_in_look


def test_the_demo_loops():
    d = Demo()
    for _ in range(round(DEMO_LOOP / DT) + 5):
        d.update(DT)
    assert d.t < 1.0
```

  - `tests/test_match.py`:

```python
import random

from christmas_surprise import config
from christmas_surprise.hiscores import Hiscores
from christmas_surprise.match import (CLEARED, GAME_OVER, HISCORES, INTRO, NAME_ENTRY, PLAY, TITLE,
                                      TUTORIAL, FrameInput, Match, PadInput)
from christmas_surprise.night import OVER

DT = 1 / 60


def press(**kw):
    """One frame of input: start=, a=, b=, nav=(dx, dy), p= player."""
    p = kw.get("p", "p1")
    f = FrameInput()
    f.players = {q: PadInput() for q in ("p1", "p2")}
    f.nav = {q: (0, 0) for q in ("p1", "p2")}
    f.confirms = {q: False for q in ("p1", "p2")}
    f.backs, f.pauses, f.starts = dict(f.confirms), dict(f.confirms), dict(f.confirms)
    if kw.get("a"):
        f.confirms[p] = True
        f.players[p] = PadInput(a=True)
    if kw.get("start"):
        f.confirms[p] = f.pauses[p] = f.starts[p] = True
    if kw.get("b"):
        f.backs[p] = True
    if "nav" in kw:
        f.nav[p] = kw["nav"]
    f.any_button = bool(kw.get("a") or kw.get("start") or kw.get("b"))
    return f


def idle():
    return press()


def step(m, seconds, f=None):
    for _ in range(round(seconds / DT)):
        m.update(DT, f or idle())


def started(players=1):
    m = Match(random.Random(0), Hiscores(None))
    if players == 2:
        m.update(DT, press(nav=(1, 0)))
    m.update(DT, press(start=True))
    step(m, config.TUTORIAL_LOCK + 0.05)
    m.update(DT, press(a=True))
    return m


def test_start_from_the_title_shows_the_card_then_the_intro():
    m = Match(random.Random(0), Hiscores(None))
    assert m.state == TITLE
    m.update(DT, press(start=True))
    assert m.state == TUTORIAL
    m.update(DT, press(a=True))
    assert m.state == TUTORIAL, "presses in the first 0.3 s are ignored"
    step(m, config.TUTORIAL_LOCK)
    m.update(DT, press(b=True))
    assert m.state == INTRO and m.number == 1 and m.lives == config.LIVES


def test_quit_row_quits_and_start_never_does():
    m = Match(random.Random(0), Hiscores(None))
    m.update(DT, press(nav=(0, 1)))
    m.update(DT, press(nav=(0, 1)))
    assert m.row == 2
    m.update(DT, press(start=True))
    assert not m.quit_requested and m.state == TUTORIAL
    m = Match(random.Random(0), Hiscores(None))
    m.row = 2
    m.update(DT, press(a=True))
    assert m.quit_requested


def test_players_row_sets_two_players():
    m = started(players=2)
    step(m, config.INTRO_TIME + DT)
    assert m.state == PLAY and set(m.night.santas) == {"p1", "p2"}


def test_pause_freezes_and_quit_to_title_works():
    m = started()
    step(m, config.INTRO_TIME + DT)
    m.update(DT, press(start=True))
    assert m.paused
    t = m.night.time_left
    step(m, 1.0)
    assert m.night.time_left == t
    m.update(DT, press(nav=(0, 1)))
    m.update(DT, press(a=True))
    assert m.state == TITLE and not m.paused


def test_a_cleared_night_leads_to_the_next():
    m = started()
    step(m, config.INTRO_TIME + DT)
    m.night.sack.clear()
    step(m, DT)
    assert m.state == CLEARED
    step(m, config.CLEARED_TIME + DT)
    assert m.state == INTRO and m.number == 2


def test_game_over_then_initials_then_the_table():
    m = started()
    step(m, config.INTRO_TIME + DT)
    m.night.score = 500
    m.night.lives = 0
    m.night.state = OVER
    step(m, DT)
    assert m.state == GAME_OVER
    m.update(DT, press(a=True))
    assert m.state == GAME_OVER, "the game-over screen ignores buttons at first"
    step(m, config.GAME_OVER_LOCK)
    m.update(DT, press(a=True))
    assert m.state == NAME_ENTRY
    for _ in range(3):
        m.update(DT, press(a=True))
    assert m.state == HISCORES and m.hiscores.entries[0].score == 500
```

- [ ] **Step 2: Run them to see them fail.**

- [ ] **Step 3: Write `hiscores.py`, `tutorial.py` and `match.py`.**
  - **`hiscores.py`** is Gate Drop's, with `level` renamed `night`.
  - **`tutorial.py`:** `Demo` builds `Night(1, ("p1",), random.Random(0), lives=3, score=0)` with
    Santa at x = 520, and drives it from a script instead of a bot. It overrides Robert by setting
    `night.robert.state` at fixed times, setting `night.robert.t = 0.0` at each change. Santa carries
    a present (`santa.carrying = "tree"`), so its tag shows.
    - 0.0 s: ASLEEP, Santa at x = 520 walking right (`dx=1`);
    - 0.9 s: WARNING; Santa keeps walking;
    - 1.3 s: GLANCE, Santa idle (frozen);
    - 2.6 s: ASLEEP; Santa is placed at x = 690 and walks right;
    - 3.0 s: Santa idle (now at 750, inside the tree's 720-790);
    - 3.2 s: WARNING;
    - 3.4 s: Santa pushes up (hides behind the tree);
    - 3.6 s: LOOK;
    - 5.6 s: ASLEEP; Santa comes out (`dx=-1` for one frame).

    `DEMO_LOOP = 6.4`, after which it resets.

    Set `night.robert.asleep_for = 1e9`. No scripted state lasts long enough to end by itself (WARNING
    0.4 s < 1.0, GLANCE 1.3 s < 1.5, LOOK 2.0 s < 2.5), so Robert follows the script exactly.
    `control()` returns `"right"` while walking and `"up"` for 0.25 s from the hide.

    Constants:
    - `HEADING = "HOW TO PLAY"`;
    - `GOAL = ("DELIVER EVERY PRESENT BEFORE DAWN.", "DON'T LET ROBERT SEE YOU!")`;
    - `CONTROLS = (("STICK", "WALK"), ("STICK UP", "HIDE"), ("A", "TAKE / PUT PRESENT"), ("START",
      "PAUSE"))`;
    - `PROMPT = "PRESS ANY BUTTON TO START"`;
    - `KEYBOARD_PROMPT = "PRESS ANY KEY TO START"`.
  - **`match.py`** implements the flow table above. Structure it like Gate Drop's `match.py`: one
    `_on_<state>` method per state, dispatched from `update`.
    - The title's demo uses one `SantaBot("p1", rng)` on a `Night(1, ("p1",), rng, lives=99, score=0)`.
    - In `_on_play`, `controls = {p: inp.players.get(p, PadInput()) for p in night.santas}`, and the
      events are passed through.
    - `back_to_title()` resets `state = TITLE`, `paused = False`, `night = None`, and sets a
      `_wait_release = True` flag that ignores title confirms until a frame where `not inp.any_button
      and not inp.activity`.

- [ ] **Step 4: Run all the tests.** Run `uv run pytest -q`. Expected: PASS.

- [ ] **Step 5: Commit.** `feat: :clapper: Robert's Christmas Surprise: screens, high scores and the
  demo`.

---

### Task 8: The art (SVG sources, `tools/render_art.py`, `sprites.py`)

**Files:**
- Create: `christmas-surprise/art/*.svg` (the sources, one per sprite)
- Create: `christmas-surprise/tools/render_art.py`
- Create: `christmas-surprise/src/christmas_surprise/assets/sprites/*.png` (generated, committed)
- Create: `christmas-surprise/src/christmas_surprise/sprites.py`
- Test: `christmas-surprise/tests/test_sprites.py`

**Interfaces:**
- **Produces** `sprites.SPRITES: dict[str, tuple[int, int]]` (name to its pixel size),
  `sprites.load() -> dict[str, pygame.Surface]` (convert_alpha'd when a display exists) and
  `sprites.anchor(name) -> tuple[int, int]` (the point drawn at the given position: feet centre for
  characters, bottom centre for furniture).

**The style:** the bold cartoon from `.superpowers/brainstorm/*/content/style.html` (card C) and the
character sheet `/tmp/.../chars.html`. The controller pastes `chars.html`'s SVG into the task prompt.
- Ink outlines `#111`, 2.5-4 px at 960x540 scale, round joins.
- Two-tone cel shading: a darker flat shape on the shadow side.
- The palette: night wall `#2a1f5c`→`#4a2f7a`, floor `#7a3f2a`, wood `#c2703f`/`#a65a30`, duvet
  `#3c7be0`, tree `#2fbf5f`, gold `#ffd36b`, yellow beam `#ffef5c`, Santa red `#e62b3a`/`#b81c2a`, skin
  `#ffd2ad`/`#eba985`.
- **Robert** (match the character sheet): a blue cap `#2c6fe0` with a brim `#1d55b8` and the white TUM
  logo (three blocky letters of joined bars), side-swept blond hair `#ffd95e`, light stubble dots, a
  white polo with a grey `#d8dde6` shadow side, collar and two buttons.

**The sprite list** (name, size in px at the 960x540 scale, and what it shows):

| Name | Size | What it shows |
|---|---|---|
| `room` | 960x540 | wall with halftone dots, a garland, the floor; the window opening left fully transparent (x 380-500, y 90-260) |
| `window_frame` | 140x190 | frame, sash bars and sill, drawn over the sky |
| `bed_back` | 260x200 | headboard and mattress |
| `bed_front` | 260x90 | the duvet and the bed's foot |
| `nightstand` | 60x80 | |
| `lamp_off`, `lamp_on` | 40x50 | |
| `curtain` | 70x260 | |
| `desk` | 110x110 | with a little monitor |
| `wardrobe` | 90x230 | |
| `armchair` | 80x110 | |
| `tree` | 120x250 | ornaments and star |
| `fireplace` | 140x200 | |
| `stocking` | 30x50 | |
| `sack` | 60x60 | |
| `robert_asleep_0`, `robert_asleep_1` | 160x120 | lying on the pillow, cap askew; frame 1 rises 2 px (breath) |
| `robert_stir` | 160x120 | turned toward the room, brow furrowed |
| `robert_glance` | 160x120 | one eye cracked open under a narrowed brow |
| `robert_look`, `robert_look_blink` | 160x160 | sitting bolt upright |
| `robert_caught` | 220x200 | wink, smirk, finger-gun |
| `robert_gameover` | 220x200 | arms crossed, smirk |
| `santa_idle`, `santa_walk_0`..`santa_walk_3` | 90x110 | facing right; the renderer flips for left. Each has a `_p1` and a `_p2` variant |
| `santa_frozen` | 90x110 | wide eyes, sweat drops; `_p1`/`_p2` |
| `santa_peek` | 50x50 | the head and bobble peeking out; `_p1`/`_p2` |
| `santa_puff` | 120x120 | a cartoon smoke cloud |
| `present_green`, `present_blue`, `present_gold`, `present_red` | 30x28 | |
| `tag_nightstand`, `tag_desk`, `tag_tree`, `tag_stocking` | 36x36 | a gift tag with the spot's icon: a lamp, a monitor, a tree, a stocking |
| `icon_mug`, `icon_qubit`, `icon_fridge`, `icon_scarf` | 36x36 | the present-content icons: an MQT mug (blue mug, white "MQT"-style blocky letters drawn as rects), a qubit plushie (a round sphere plush with an arrow), a dilution fridge (gold chandelier tiers), a TUM scarf (blue-white stripes) |
| `hat_life` | 34x30 | the HUD's life icon |
| `burst` | 260x90 | the yellow comic burst behind lettering |
| `beam_glance`, `beam_look` | 700x300 | translucent yellow wedges from Robert's eyes to the right; the look's is brighter and wider |

- [ ] **Step 1: Write the failing test** `tests/test_sprites.py`

```python
from pathlib import Path

import pygame

from christmas_surprise import sprites

ART = Path(__file__).parents[1] / "art"


def test_every_sprite_has_a_png_of_its_size():
    pygame.init()
    for name, (w, h) in sprites.SPRITES.items():
        surf = sprites.load()[name]
        assert surf.get_size() == (w, h), name


def test_every_sprite_has_an_svg_source():
    variants = {n.rsplit("_p", 1)[0] if n.endswith(("_p1", "_p2")) else n for n in sprites.SPRITES}
    for base in variants:
        assert (ART / f"{base}.svg").is_file(), base


def test_svg_sources_use_only_what_nanosvg_draws():
    for svg in ART.glob("*.svg"):
        text = svg.read_text()
        for banned in ("<use", "<text", "filter=", "<filter"):
            assert banned not in text, (svg.name, banned)


def test_player_variants_differ_only_where_the_bobble_is():
    s = sprites.load()
    a, b = s["santa_idle_p1"], s["santa_idle_p2"]
    differing = sum(a.get_at((x, y)) != b.get_at((x, y)) for x in range(a.get_width()) for y in range(a.get_height()))
    assert 0 < differing < a.get_width() * a.get_height() * 0.1
```

- [ ] **Step 2: Write `tools/render_art.py`**

```python
"""Rasterize art/*.svg to src/christmas_surprise/assets/sprites/*.png with pygame-ce's SVG loader.

    cd christmas-surprise && uv run python tools/render_art.py

Each SVG is drawn at its own width/height. A source containing BOBBLE_FILL is written twice, as
<name>_p1.png (blue bobble) and <name>_p2.png (red bobble). The game loads only the PNGs, so it runs
on the cabinet's pygame 2.5.2, which can't read SVG.
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "art"
OUT = ROOT / "src" / "christmas_surprise" / "assets" / "sprites"
BOBBLE_FILL = "#B0BB1E"
BOBBLES = {"p1": "#4d9bff", "p2": "#ff5a5a"}


def size_of(svg: str) -> tuple[int, int]:
    w = re.search(r'<svg[^>]*\bwidth="(\d+)"', svg)
    h = re.search(r'<svg[^>]*\bheight="(\d+)"', svg)
    if not (w and h):
        raise SystemExit("every source needs integer width and height on <svg>")
    return int(w.group(1)), int(h.group(1))


def render(svg: str, out: Path) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as f:
        f.write(svg)
    try:
        surf = pygame.image.load_sized_svg(f.name, size_of(svg))
    finally:
        os.unlink(f.name)
    pygame.image.save(surf, str(out))


def main(names: list[str]) -> None:
    pygame.init()
    OUT.mkdir(parents=True, exist_ok=True)
    for src in sorted(ART.glob("*.svg")):
        if names and src.stem not in names:
            continue
        svg = src.read_text()
        if BOBBLE_FILL in svg:
            for player, color in BOBBLES.items():
                render(svg.replace(BOBBLE_FILL, color), OUT / f"{src.stem}_{player}.png")
        else:
            render(svg, OUT / f"{src.stem}.png")
        print(src.stem)


if __name__ == "__main__":
    main(sys.argv[1:])
```

- [ ] **Step 3: Write `sprites.py`.**
  - `SPRITES` lists every name in the table above with its size. `santa_*` (except `santa_puff`) gets
    both `_p1` and `_p2` entries.
  - `load()` caches the surfaces in a module dict and loads `assets/sprites/<name>.png` with
    `pygame.image.load`. It calls `.convert_alpha()` only if `pygame.display.get_surface()` is not None.
  - `anchor(name)` returns `(w // 2, h)` for everything except `room`, `window_frame`, `beam_*` and
    `burst`, which return `(0, 0)`. Beams anchor at their left middle: `(0, h // 2)`.

- [ ] **Step 4: Draw the SVG sources.** Draw each source as its own file, at the listed size, with
  `width`/`height` on `<svg>`. Santa's bobble uses `fill="#B0BB1E"` and nothing else does. Then run `uv
  run python tools/render_art.py`, and open the PNGs to look at every one.
  - **The quality bar:** the polish of `.superpowers/brainstorm/*/content/style.html` card C and the
    character sheet, or better. Robert must read as cool and recognisable at the game's size (the cap
    logo, the blond side sweep, the polo).
  - Make a contact sheet: `tools/render_art.py` writes `assets/sprites/` only, so make the sheet in
    `/tmp/` with a short pygame snippet. Look at it before committing.

- [ ] **Step 5: Run the tests.** Run `uv run pytest tests/test_sprites.py -q`. Expected: PASS.

- [ ] **Step 6: Commit.** Commit the art sources, the PNGs, the tool and the loader:
  `feat: :art: Robert's Christmas Surprise: the cartoon art`.

---

### Task 9: Drawing (`render.py`) and the snapshot tool

**Files:**
- Create: `christmas-surprise/src/christmas_surprise/render.py`
- Create: `christmas-surprise/tools/snapshot.py`
- Test: `christmas-surprise/tests/test_render.py`

**Interfaces:**
- **Consumes** `Match` and its states, `Night`, the robert states, `room`, `sprites`, `fonts`,
  `tutorial` and `arqade_common.input.LastDevice`.
- **Produces** `Renderer(surface, last_device)` with `.draw(match, events, dt)`.

**What it draws:**

1. **The room scene** (`draw_scene(night, t)`, used by the title, play, the tutorial demo and the
   intro). Which night it shows: `match.night` if it is not None, else `match.demo`; for the HOW TO
   PLAY card, `match.tutorial.night`. Back to front:
   1. The window sky, a gradient from `#0d1436` to `#ff9a8a` by `1 - time_left / total_time`; on the
      title, a fixed night. Then the moon and a few stars, and `window_frame`.
   2. `room`.
   3. The bed: `bed_back`, then Robert's pose for his state:
      - ASLEEP: `robert_asleep_0`/`_1`, flipping every 0.8 s;
      - WARNING and FAKE: `robert_stir`;
      - GLANCE: `robert_glance`;
      - LOOK: `robert_look`, blinking for 0.12 s every 1.7 s.
      Then `bed_front` (not in front of the LOOK pose, where he sits above it).
   4. The nightstand, then `lamp_on` in a LOOK (plus a soft additive warm circle) or `lamp_off`.
   5. Furniture at the `room.py` x ranges, bottom at `FLOOR_Y`. Santas hidden behind a spot are drawn
      **before** that spot (`santa_peek` at the spot's edge facing the bed). Santas in the open are drawn
      after all furniture.
   6. Santa: `santa_walk_n` at 8 fps while walking, `santa_frozen` while Robert is in GLANCE or LOOK and
      this Santa is in the open, otherwise `santa_idle`. Flipped when `facing == -1`. A carried present
      sits at the hand (+30 px x, -50 px y), with its `tag_<spot>` bobbing over the head. A small P1/P2
      arrow in the player's colour shows only in 2P.
   7. The beams: `beam_glance` in GLANCE and `beam_look` in LOOK, from Robert's eyes, blended with
      `BLEND_ADD` at alpha 120.
   8. The delivery spot of every carried present glows (a pulsing ellipse on the floor).
   9. "Z z z" in the font, rising from his head while asleep; a `?` burst in WARNING and FAKE.
   10. The squeaky board, when on: a thin crack line on the floor at `room.SQUEAKY`.
2. **The HUD:** lives as `hat_life` × lives (top left), presents left as a present icon × n (top
   centre), and the score (top right). A dawn bar under the window: a thin bar draining.
3. **The caught panel** (night state CAUGHT): the scene dimmed 50%, then `robert_caught` large at the
   centre-left, `burst` with "NICE TRY!" in red letters, and the caught Santa's frozen sprite at the
   right, with a small shake for 0.2 s.
4. **The screens:**
   - **TITLE:** the scene with the demo night. The logo text "ROBERT'S" / "CHRISTMAS SURPRISE" in
     Bangers with a 3 px ink outline (render the text in black at ±3 px offsets, then the colour). The
     menu rows PLAYERS < 1 >, START, QUIT, the selected one in yellow with a ► marker.
   - **TUTORIAL:** a dark card with `HEADING`, the `GOAL` lines, the demo scene scaled to 0.5 in a
     framed box, and the controls list. Draw the `L X R / Y B A` cluster as six circles with A lit, and
     the stick lit while `control()` is `"right"` or `"up"`. The prompt blinks at 2 Hz (use
     `tutorial.KEYBOARD_PROMPT` when `last_device.everyone_on("keyboard")`).
   - **INTRO:** the scene, with "NIGHT n" in a burst and "n PRESENTS" under it.
   - **CLEARED:** a dawn-pink overlay; "NIGHT n CLEARED!"; the tally lines PRESENTS, RISK BONUS and TIME
     BONUS counting up over 1.5 s; the score.
   - **GAME_OVER:** `robert_gameover` with "SEE YOU NEXT YEAR!" and the final score.
   - **NAME_ENTRY:** three big letters, with the cursor letter blinking.
   - **HISCORES:** the table of 10 (rank, name, score, NIGHT n).
   - **Pause:** the play scene dimmed, with a card holding RESUME and QUIT TO TITLE.

- [ ] **Step 1: Write the failing test** `tests/test_render.py`

```python
import random

import pygame
from arqade_common.input import LastDevice

from christmas_surprise import config
from christmas_surprise.hiscores import Hiscores
from christmas_surprise.match import (CLEARED, GAME_OVER, HISCORES, INTRO, NAME_ENTRY, PLAY, TITLE,
                                      TUTORIAL, Match)
from christmas_surprise.night import CAUGHT, Night
from christmas_surprise.render import Renderer
from christmas_surprise.robert import GLANCE, LOOK


def setup():
    pygame.init()
    surface = pygame.Surface((config.INTERNAL_WIDTH, config.INTERNAL_HEIGHT))
    m = Match(random.Random(0), Hiscores(None))
    return surface, m, Renderer(surface, LastDevice())


def test_every_screen_draws():
    surface, m, r = setup()
    for state in (TITLE, TUTORIAL, INTRO, PLAY, CLEARED, GAME_OVER, NAME_ENTRY, HISCORES):
        m.state = state
        if m.night is None:
            m.night = Night(1, ("p1", "p2"), random.Random(0), lives=3, score=0)
        r.draw(m, [], 1 / 60)
        assert surface.get_at((480, 270)) != (0, 0, 0, 255), state


def test_every_robert_state_and_the_caught_panel_draw():
    surface, m, r = setup()
    m.state = PLAY
    m.night = Night(4, ("p1",), random.Random(0), lives=3, score=0)
    for state in ("asleep", "warning", GLANCE, LOOK, "fake"):
        m.night.robert.state = state
        r.draw(m, [], 1 / 60)
    m.night.state, m.night.caught_by = CAUGHT, ["p1"]
    r.draw(m, [], 1 / 60)
    m.paused = True
    r.draw(m, [], 1 / 60)


def test_a_look_lights_the_room():
    surface, m, r = setup()
    m.state = PLAY
    m.night = Night(1, ("p1",), random.Random(0), lives=3, score=0)
    m.night.robert.state = "asleep"
    r.draw(m, [], 1 / 60)
    dark = sum(surface.get_at((x, 300))[0] for x in range(400, 700, 10))
    m.night.robert.state = LOOK
    r.draw(m, [], 1 / 60)
    lit = sum(surface.get_at((x, 300))[0] for x in range(400, 700, 10))
    assert lit > dark
```

- [ ] **Step 2: Run it to see it fail.**

- [ ] **Step 3: Write `render.py`** as described.
  - Cache every scaled or flipped sprite in a dict keyed by (name, flip, scale), so nothing is
    transformed per frame twice.
  - Text surfaces with outlines are cached by (text, size, colour).

- [ ] **Step 4: Write `tools/snapshot.py`.**
  - Usage: `cd christmas-surprise && uv run python tools/snapshot.py OUT_DIR`.
  - It writes:
    - `title.png` and `tutorial.png` (at t = 1.5 s: the glance) and `tutorial_hide.png` (t = 3.8 s);
    - `play_asleep.png`, `play_warning.png`, `play_glance.png` and `play_look.png` (2P, one Santa hidden
      and one in the open, one carrying a present);
    - `caught.png`, `intro.png`, `cleared.png`, `gameover.png`, `name_entry.png`, `hiscores.png` and
      `pause.png`;
    - `sprites_sheet.png` (every sprite, labelled).
  - Each is drawn by a real `Renderer` on a 960x540 surface, from a `Match` set into that state.

- [ ] **Step 5: Run the tests and look at the snapshots.**
  - Run `uv run pytest -q`. Expected: PASS.
  - Run `uv run python tools/snapshot.py /tmp/xmas_snap` and look at **every** PNG.
  - Fix what reads badly: overlaps, text off the screen, Santa drawn in front of the spot he hides
    behind, a beam that doesn't reach the room. Check that Robert looks cool at game size.

- [ ] **Step 6: Commit.** `feat: :lipstick: Robert's Christmas Surprise: drawing every screen`.

---

### Task 9b: Robert's letter to Santa (added at the user's request)

**Files:**
- Create: `christmas-surprise/src/christmas_surprise/letter.py`
- Modify: `christmas-surprise/src/christmas_surprise/match.py` (a new LETTER state between TITLE and
  TUTORIAL), `config.py` (the letter's timings), `render.py` (draw the letter screen),
  `tools/snapshot.py` (`letter.png` and `letter_partial.png`)
- Test: `christmas-surprise/tests/test_letter.py`, and update `tests/test_match.py` and
  `tests/test_render.py`

**Interfaces:**
- **Produces** `letter.LINES: tuple[tuple[str, str], ...]`, a list of (style, text) pairs, where
  style is one of `"heading"`, `"body"`, `"item"`, `"signature"` and `"ps"`.
- **Produces** `letter.Letter`, with `.t`, `.update(dt)`, `.shown -> int` (lines visible so far),
  `.complete -> bool`, `.finish()` (show every line at once) and `.done -> bool` (time to go on).
- **Produces** `match.LETTER`, a state. TITLE's start now goes to LETTER, and LETTER goes to
  TUTORIAL.

**The text** (exactly this; the user may tweak it later):

```python
LINES = (
    ("heading", "DEAR SANTA,"),
    ("body", "MY CHRISTMAS LIST THIS YEAR IS SHORT:"),
    ("item", "1. A MEETING WITH YOU. MONDAY, 9:00, MY OFFICE."),
    ("heading", "AGENDA:"),
    ("item", "- EFFICIENCY. ONE SLEIGH, ONE NIGHT, TWO BILLION HOMES."),
    ("item", "  STRICTLY SEQUENTIAL? WE NEED TO TALK."),
    ("item", "- ROUTING. YOUR CHIMNEY ORDER IS FAR FROM OPTIMAL."),
    ("item", "  WE HAVE TOOLS FOR THAT."),
    ("item", "- MORE PRAGMATIC APPROACHES TO DELIVERY."),
    ("body", "BEST REGARDS,"),
    ("signature", "ROBERT"),
    ("ps", "P.S. I SLEEP LIGHTLY. IF I CATCH YOU,"),
    ("ps", "WE HOLD THE MEETING RIGHT THERE."),
)
```

**Timings** (`config.py`):
- `LETTER_LINE_TIME = 0.55`: one line appears every 0.55 s.
- `LETTER_LOCK = 0.5`: presses are ignored this long after the letter opens.
- `LETTER_HOLD = 4.0`: once the last line is shown, the letter goes on by itself after this long.

**The rules:**
- LETTER opens on Start (or A on START) from the title, and emits `("start",)` as before.
- After `LETTER_LOCK`, the first `any_button` while lines are still appearing calls `finish()` (all
  lines at once) and emits `("menu",)`. The next press, or `LETTER_HOLD` seconds after the letter is
  complete, goes to TUTORIAL. The stick alone does nothing.
- Start + Select still quits, and the idle exit still applies. Both are handled outside `Match`.

**How it is drawn** (`render.py`, in the game's bold-cartoon style):
- The room scene, dimmed to 40%.
- A cream sheet of notepaper (about 700x500, slightly rotated -2° if that reads well, else
  straight): pale blue ruled lines, a red margin line, and an ink outline with a drop shadow.
- The lines in Bangers, dark navy ink: headings larger, the items indented, "ROBERT" as a big
  signature in blue, and the P.S. in red, smaller.
- In the sheet's top-right corner, Robert's cap from a sprite (crop or scale `robert_glance` or
  `robert_look`'s head, which is cheap), as a doodle sticker.
- The newest line fades in over 0.2 s.
- A blinking "PRESS ANY BUTTON" at the bottom once the letter is complete.
- Cache the sheet surface and every rendered line, so nothing is re-rendered per frame.

- [ ] **Step 1: Write the failing tests.**
  - `tests/test_letter.py`:
    - lines appear one per `LETTER_LINE_TIME`;
    - `finish()` shows every line;
    - `done` becomes true `LETTER_HOLD` after the last line;
    - every line fits the sheet: render each with `fonts.load_font` at its style's size, and assert
      the width is at most the sheet's text width.
  - `tests/test_match.py`:
    - Start on the title goes to LETTER;
    - presses inside the lock are ignored;
    - the first press finishes the letter, the second goes to TUTORIAL;
    - the stick alone does nothing;
    - the letter goes on by itself after `LETTER_HOLD`.
    - Update the existing helpers (`started()`, and any test that went straight from TITLE to
      TUTORIAL) to pass through the letter.
  - `tests/test_render.py`:
    - LETTER draws, partway and complete;
    - the sheet's cream colour is present at the screen centre.
- [ ] **Step 2: Run them to see them fail.**
- [ ] **Step 3: Implement** `letter.py`, the LETTER state in `match.py`, the timings in `config.py`,
  the screen in `render.py`, and the snapshots in `tools/snapshot.py`.
- [ ] **Step 4: Run the full suite and look at the snapshots** (`letter.png` and `letter_partial.png`).
- [ ] **Step 5: Commit.** `feat: :love_letter: Robert's Christmas Surprise: Robert's letter to Santa`.

---

### Task 10: Sound (`audio.py`)

**Files:**
- Create: `christmas-surprise/src/christmas_surprise/audio.py`
- Test: `christmas-surprise/tests/test_audio.py`

**Interfaces:**
- **Consumes** the event tuples from `Night` and `Match`.
- **Produces** `make_audio() -> Audio | SilentAudio`, `Audio.play_events(events)` and
  `Audio.set_snoring(on: bool)`. Also the pure `sounds() -> dict[str, list[int]]` (the name → 16-bit
  mono samples at 22050 Hz).

**The sounds** (generator helpers `tone`, `noise` and `envelope` adapted from
`gate-drop/src/gate_drop/audio.py`, kept short):

| Name | Plays on | How it sounds |
|---|---|---|
| `snore` | a loop while Robert is ASLEEP | 1.6 s: an inhale of low-passed noise rising, then a buzzy exhale (a 90 Hz saw, AM'd by noise, falling) |
| `stir` | `("robert","stir")` | a wood creak: a saw sliding 220→180 Hz with jittered amplitude, 0.3 s |
| `gasp` | `("robert","glance")` | a short noise breath with a rising band, 0.25 s |
| `click` | `("robert","look")` | the lamp: a 2 ms tick plus a 1.2 kHz blip, 0.05 s |
| `roll` | `("robert","roll")` and `("robert","sleep")` | a soft rustle of noise, 0.35 s |
| `step` | `("step",p)` | a quiet low tick, 0.04 s |
| `squeak` | `("squeak",)` | a saw sliding 600→900→500 Hz, 0.3 s |
| `pickup` | `("pickup",p)` | a paper rustle, 0.12 s |
| `jingle` | `("deliver",…)` | sleigh bells: three bright sine arpeggio notes (E6 G6 B6), 0.08 s each, with fast decay |
| `caught` | `("caught",p)` | a comic sting: square C5-G4-E4-C4 descending, 0.12 s each |
| `puff` | `("chimney",p)` | a noise burst with a falling filter, 0.4 s |
| `fanfare` | `("cleared",)` | square C5 E5 G5 C6, 0.12 s each |
| `gameover` | `("over",)` | a slow descending triangle G4 E4 C4, 0.3 s each |
| `menu` | `("menu",)` | a blip, emitted by `Match` on a title/pause row change |
| `start` | `("start",)` | emitted by `Match` |

`set_snoring(on)` plays `snore` on a dedicated channel with `loops=-1` when turned on, and fades it out
over 0.15 s when turned off. It is called by `game.py` each frame with `match.state == PLAY and
night.robert.state == ASLEEP and not match.paused`, and also on the title (the demo).

- [ ] **Step 1: Write the failing test**

```python
from christmas_surprise import audio


def test_every_sound_is_short_and_in_range():
    s = audio.sounds()
    for name in ("snore", "stir", "gasp", "click", "roll", "step", "squeak", "pickup", "jingle",
                 "caught", "puff", "fanfare", "gameover", "menu", "start"):
        samples = s[name]
        assert 0 < len(samples) <= audio.SAMPLE_RATE * 2, name
        assert max(abs(v) for v in samples) <= 32767, name


def test_every_event_maps_to_a_sound_or_nothing():
    for event in [("robert", "stir"), ("robert", "glance"), ("robert", "look"), ("robert", "roll"),
                  ("robert", "sleep"), ("step", "p1"), ("squeak",), ("pickup", "p1"),
                  ("deliver", "p1", "desk"), ("caught", "p1"), ("chimney", "p1"), ("cleared",),
                  ("over",), ("menu",), ("start",), ("hide", "p1"), ("back", "p1")]:
        name = audio.sound_for(event)
        assert name is None or name in audio.sounds()


def test_silent_audio_never_fails():
    a = audio.SilentAudio()
    a.play_events([("caught", "p1")])
    a.set_snoring(True)
```

- [ ] **Step 2: Run it to see it fail.**

- [ ] **Step 3: Write `audio.py`.**
  - It has a `sound_for(event) -> str | None` mapping as in the table. `hide`, `unhide` and `back` map
    to None.
  - `make_audio()` returns `SilentAudio()` if `pygame.mixer.init(SAMPLE_RATE, -16, 1)` raises.
  - Sounds are built once, through `pygame.mixer.Sound(buffer=array("h", samples))`.

- [ ] **Step 4: Run the tests.** Expected: PASS.

- [ ] **Step 5: Commit.** `feat: :loud_sound: Robert's Christmas Surprise: snoring and jingles`.

---

### Task 11: The game loop (`game.py`)

**Files:**
- Modify: `christmas-surprise/src/christmas_surprise/game.py` (replace the stub)
- Modify: `christmas-surprise/tests/test_main.py` (add the loop tests)

**Interfaces:**
- **Consumes** everything above.
- **Produces** `async run(fullscreen, window_size, show_fps)`.
  - It keeps a **local variable named `match`**: the attract capture reads `pads.loop.get("match")`.
  - `GAME_ID = "christmas-surprise"` and `PLAYING = (INTRO, PLAY, CLEARED)`.

- [ ] **Step 1: Write the failing test.** Append it to `tests/test_main.py`, adapting Gate Drop's
  `_run_frames` helper (copy it from `gate-drop/tests/test_main.py`, changing the module names):

```python
def test_the_game_runs_from_the_title_into_a_night_and_quits(monkeypatch):
    import pygame

    def on_frame(i):
        if i == 5:
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
        if i == 200:
            pygame.event.post(pygame.event.Event(pygame.QUIT))

    frames = _run_frames(monkeypatch, 260, on_frame)
    assert frames >= 200
```

- [ ] **Step 2: Run it to see it fail** (the stub returns at once).

- [ ] **Step 3: Write `game.py`.**
  - It is Gate Drop's `game.py` with `Match(random.Random(), Hiscores(config.HISCORE_FILE))` and
    `Renderer`/`make_audio` from this package.
  - After `events = match.update(...)`, it calls `audio.play_events(events)` and
    `audio.set_snoring(snoring(match))`, where:

```python
def snoring(match) -> bool:
    if match.paused:
        return False
    night = match.night if match.state == PLAY else (match.demo if match.state == TITLE else None)
    return night is not None and night.robert.state == "asleep"
```

  - Keep `_leave()` exactly as Gate Drop's (the browser path), and the `select_held_time >=
    BACK_HOLD_TO_QUIT` quit on the title.

- [ ] **Step 4: Run all the tests.** Run `uv run pytest -q`. Expected: PASS.
  - Then run `uv run python -m christmas_surprise` and play night 1 by hand on the keyboard (P1 is WASD
    + its action keys; see `arqade_common.input.KEYBOARD_LAYOUT`). Check:
    - the flow title → card → night → caught → cleared → game over;
    - the pause menu;
    - Start + Select (the keyboard's equivalents) quits.

- [ ] **Step 5: Commit.** `feat: :video_game: Robert's Christmas Surprise: playable`.

---

### Task 12: Cabinet, web and docs

**Files:**
- Create: `christmas-surprise/deploy_batocera.sh` (executable, LF), `christmas-surprise/game.json` and
  `christmas-surprise/README.md`
- Modify: `batocera/gamelist.xml` (add the entry), `quantum-pong/batocera/arqade-theme/install.py` (the
  autoLayout) and `AGENTS.md`
- Test: run the suites; `bash -n christmas-surprise/deploy_batocera.sh`

- [ ] **Step 1: Write `deploy_batocera.sh`.** Copy `gate-drop/deploy_batocera.sh`, with `GAME_NAME` and
  the package `christmas_surprise` and the docstring "Batocera entry point for Robert's Christmas
  Surprise". Run `chmod +x`.

- [ ] **Step 2: Write `game.json`**

```json
{
  "id": "christmas-surprise",
  "title": "Robert's Christmas Surprise",
  "tagline": "Sneak Santa's presents past a sleeping professor: freeze when he glances, hide when he looks.",
  "description": "It's Christmas Eve and Robert is asleep. As Santa, carry each present from your sack to its spot before dawn. When the snoring stops, watch out: if he only glances over, freeze; if he sits up and switches on the lamp, get behind the wardrobe, the tree or the curtain. Every night brings more presents and a lighter sleeper. Play alone or with a friend: two Santas, three lives between you.",
  "players": "1-2",
  "thumbnail": "thumbnail.png",
  "controls": {
    "keyboard": {
      "p1": "A / D to walk, W to hide, the P1 action key to take and put presents, Space to pause",
      "p2": "Arrows to walk, Up to hide, the P2 action key to take and put presents, Enter to pause"
    },
    "gamepad": true
  },
  "how_to_play": [
    "Walk with the stick. Press A at the sack to take a present, and A at the spot on its tag to put it down.",
    "When Robert glances over, freeze: don't move at all.",
    "When he sits up and the lamp goes on, hide: push up in front of the wardrobe, the tree, the desk or the curtain.",
    "Deliver every present before dawn. Start pauses the game."
  ],
  "scores": [
    {"mode": "default", "label": "Score", "order": "desc", "format": "points", "max": 9999999}
  ]
}
```

  Check the P1/P2 action-key names against `arqade_common.input.KEYBOARD_LAYOUT` and write the real key
  names in place of "the P1 action key".

- [ ] **Step 3: Write `README.md`,** in the style of `gate-drop/README.md`:
  - status;
  - how to run (`uv run python -m christmas_surprise`);
  - the rules in short;
  - the module table;
  - the art pipeline (`tools/render_art.py`);
  - `tools/snapshot.py`;
  - deploy.

- [ ] **Step 4: Add the gamelist entry.** Add to `batocera/gamelist.xml`, after Gate Prix:

```xml
	<game>
		<path>./christmas_surprise.pygame</path>
		<name>Robert's Christmas Surprise</name>
		<desc>Christmas stealth for 1 or 2 players: as Santa, sneak the presents into Robert's bedroom before dawn. Freeze when he glances over, hide when he sits up and switches on the lamp.</desc>
		<image>./images/christmas_surprise-wide.png</image>
		<marquee>./images/christmas_surprise-marquee.png</marquee>
		<lang>en</lang>
	</game>
```

- [ ] **Step 5: Make the game list 4x4.** In `quantum-pong/batocera/arqade-theme/install.py`, change the
  replacement `("<autoLayout>0 2</autoLayout>", "<autoLayout>4 3</autoLayout>")` to `...
  "<autoLayout>4 4</autoLayout>"`.
  - Update the comment beside it (16 fit on one screen).
  - Update AGENTS.md's sentence "It is set to `4 3`, so 12 fit on one screen" to `4 4`, 16.
  - If `install.py` has a test asserting `4 3`, update it.

- [ ] **Step 6: Update the rest of AGENTS.md.**
  - Add `christmas-surprise/` to the list of games in the first paragraph.
  - Add "Robert's Christmas Surprise" to the "Ported so far" list.
  - Add to the Pausing "where the games stand" list (RESUME and QUIT TO TITLE).
  - Add the logo identity line under "The current identities": a Christmas card / gift tag, with
    Robert's sly glance and Santa frozen mid-tiptoe.

- [ ] **Step 7: Verify.**
  - Run `bash -n christmas-surprise/deploy_batocera.sh`, `cd christmas-surprise && uv run pytest -q`,
    and `uvx --from 'ruff==0.15.22' ruff check src tests tools`.
  - Run `uv run --project tools tools/build_web.py christmas-surprise`. Expected: it builds
    `build/arqade-games-*.zip`. That needs the wide logo for the thumbnail, so do this step after Task 13
    if it fails for a missing `batocera/logos/christmas_surprise-wide.png`.

- [ ] **Step 8: Commit.** `feat: :package: Robert's Christmas Surprise: deploy, web manifest and docs`.

---

### Task 13: Logo and attract bot

**Files:**
- Create: `batocera/logos/logo_christmas_surprise.py`
- Create: `batocera/logos/christmas_surprise-logo.png`, `-wide.png`, `-marquee.png` and
  `extended/christmas_surprise-logo.png` (generated)
- Modify: `batocera/logos/generate_logos.py` (add `"christmas_surprise"` to its list)
- Create: `batocera/attract/bots/christmas_surprise.py`

**The logo:**
- Follow an existing module's interface exactly: `logo_gate_drop.py` has `ROM`, `art(size, pad=0)`,
  `wide(width, height)` and `marquee()`. Read `generate_logos.py`'s docstring for the contract.
- **The identity:** a Christmas card / gift tag. A cream card stock tag with a punched hole and a red
  string, on a night-purple field with halftone dots.
- **The hero:** `robert_glance` (his sly one-eyed look, cap and TUM logo) peeking over the tag's top
  edge, and `santa_frozen_p1` mid-tiptoe on the tag with a present.
- **The title:** "ROBERT'S" small, and "CHRISTMAS SURPRISE" in Bangers, red with a 4 px ink outline,
  slightly rotated (-4°) like a sticker.
- Load the game's own PNG sprites (`christmas_surprise.sprites.load()`), scaled smoothly. No new
  drawings.
- Readability: the hero recognisable at 128 px, the title at 256 px.

**The attract bot** `batocera/attract/bots/christmas_surprise.py`:
- `SECONDS = 80.0`, `SKIP = 3.0` and `HIGHLIGHTS = []`; the highlights are picked after a capture.
- `class Bot(pads, rng)` with `update(t)`, reading `match = self.pads.loop.get("match")`:
  - **TITLE:** set PLAYERS to 2 (stick right on row 0), then press Start.
  - **TUTORIAL:** press A once `match.t > 1.0`.
  - **PLAY:** one `SantaBot` per player. Turn its `PadInput` into sticks and buttons:
    `pads.stick(slot, dx, -1.0 if up else (1.0 if down else 0.0))`, and `pads.tap(slot, "a")` when `a`.
  - **GAME_OVER, NAME_ENTRY, HISCORES:** press A every 0.6 s.
  - If `match.paused`: press B.
  - Never press Start during play.
- Docstring in the style of `bots/qarrera.py`.

- [ ] **Step 1: Write the logo module.** Run `cd batocera/logos && uv run --project ../../launcher
  python generate_logos.py christmas_surprise` (check the exact invocation in `generate_logos.py`'s
  docstring). Look at all four PNGs, the 128 px and 256 px sizes too.
- [ ] **Step 2: Write the bot.** Run `launcher/.venv/bin/python batocera/attract/capture.py
  christmas_surprise --seconds 40`, then look at `clips/christmas_surprise-sheet.png`. Iterate until the
  footage shows freezes, hides and deliveries. Pick 8 `HIGHLIGHTS`.
- [ ] **Step 3: Check the web build.** Run `uv run --project tools tools/build_web.py
  christmas-surprise`. Expected: OK.
- [ ] **Step 4: Commit.** `feat: :christmas_tree: Robert's Christmas Surprise: logo and attract bot`.

---

### Task 14: Cabinet check (the controller, with the user)

Not for a subagent. It touches the cabinet.

- [ ] **Step 1: Run the tests on pygame 2.5.2,** the cabinet's version:

```bash
uv venv -p 3.11 /tmp/xmas-cabinet && uv pip install --python /tmp/xmas-cabinet pygame==2.5.2 pytest
cd christmas-surprise && PYTHONPATH=src:../common/src /tmp/xmas-cabinet/bin/python -m pytest -q
```

  Expected: PASS.
- [ ] **Step 2: Deploy the game.** Run `christmas-surprise/deploy_batocera.sh root@10.42.0.100` (or
  `batocera.local`), then check the files' md5s against the local copies.
- [ ] **Step 3: Deploy the UI.** `batocera/deploy_ui.sh` sends the gamelist entry, the images and the
  4x4 theme. **Ask the user before the ES restart it needs** (AGENTS.md, the black-screen incident).
- [ ] **Step 4: Playtest.** The user plays it on the cabinet. The frame rate is checked with `--fps`
  through a temporary loader edit, then restored.
