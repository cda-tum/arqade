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
LETTER_LINE_TIME = 0.55  # Robert's letter: one line appears every this long
LETTER_LOCK = 0.5        # presses ignored this long after the letter opens
LETTER_HOLD = 4.0        # once complete, the letter goes on by itself after this long
TUTORIAL_LOCK = 0.3      # presses ignored this long after the card opens
INTRO_TIME = 2.0         # "NIGHT n"
CLEARED_TIME = 3.5       # the dawn tally
GAME_OVER_LOCK = 1.5     # the game-over screen ignores buttons this long
HISCORES_TIME = 6.0
HISCORES_LOCK = 0.3      # the table ignores buttons this long, so the last initial's A can't skip it

COLOR_FPS = (255, 255, 255)
