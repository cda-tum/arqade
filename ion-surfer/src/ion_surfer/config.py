"""Single source of truth for input mapping and tuning constants.

The first pad is P1's (blue), the second P2's (red). Raw button and axis
numbers live in arqade_common.input, shared by all games.
"""

from pathlib import Path

# --- Internal render resolution (scaled + letterboxed onto the real screen) ---
INTERNAL_WIDTH = 1200
INTERNAL_HEIGHT = 640

# --- Input mapping ---
# Pads, button numbers and the keyboard layout are shared by all games: see
# arqade_common.input (and input.BUTTON_ACTIONS for what each button does).
# Start pauses (and resumes) during play, on either controller; Select is
# never a pause button: it is half of the quit combo, Start + Select held
# together by one player.
INPUT_CONFIG = {
    "axis_deadzone": 0.5,
}

# Stored outside the package folder, so a redeploy doesn't wipe it
# (on Batocera, ~ is /userdata/system). HISCORE_FILE holds the top-10
# tables (hiscores.py); SCORE_FILE is the older one-best-score-per-mode file,
# only read now, to carry those records over into the tables.
HISCORE_FILE = Path.home() / ".ion_surfer_hiscores.json"
SCORE_FILE = Path.home() / ".ion_surfer_scores.json"
HISCORE_SLOTS = 10

# --- High-score screens (seconds) ---
NAME_LOCK = 0.5        # initials entry ignores input this long (and until everything is let go)
NAME_TIMEOUT = 30.0    # untouched this long, the initials are taken as they are
HISCORES_LOCK = 0.6    # the table ignores buttons this long
HISCORES_TIME = 10.0   # then it goes back to the title on its own

# --- Colors used outside the game's own palette (FPS overlay, --input-test) ---
COLOR_BACKGROUND = (6, 10, 24)
COLOR_TEXT = (195, 203, 232)
COLOR_FPS = (255, 211, 107)

# --- Debug ---
SHOW_FPS_DEFAULT = False
FPS = 60
