"""Every tunable number in one place.

Distances are internal pixels (the screen is 640x360, scaled x3 to the
cabinet's 1080p), times are seconds, angles are degrees. World y grows
downhill: the skiers ski down the screen and the view scrolls with them.
"""

from __future__ import annotations

from pathlib import Path

INTERNAL_WIDTH, INTERNAL_HEIGHT = 640, 360
FPS = 60
SHOW_FPS_DEFAULT = False
AXIS_DEADZONE = 0.5       # menus: how far the stick must go to count as a push
STEER_DEADZONE = 0.18     # skiing: the stick is read as an analog value past this
REPEAT_DELAY = 0.3
REPEAT_INTERVAL = 0.12
BACK_HOLD_TO_QUIT = 1.0   # holding Select on the title quits

# --- The slope ---------------------------------------------------------------------------
SLOPE_LEFT, SLOPE_RIGHT = 30, 610   # skiers stay between these; the forest is outside
START_Y = 110                       # the start gate
COURSE_LENGTH = 14000               # from the start gate to the finish line
FINISH_Y = START_Y + COURSE_LENGTH

# --- The view (one screen shared by everyone) ---------------------------------------------
PACE_START, PACE_END = 100.0, 150.0  # px/s the view scrolls at least, rising along the course
LEAD_LINE = 0.45     # the leading person is never further down the screen than this
CAMERA_CATCH = 6.0   # how quickly the view catches up with them (1/s)
PULL_IN_Y = 26       # a skier who falls off the top comes back in here (screen y) ...
PULL_IN_TIME = 0.6   # ... after this long in the tunnel
BOTTOM_ROOM = 44     # nobody gets further down the screen than INTERNAL_HEIGHT - this
FINISH_VIEW = 0.42   # the view stops with the finish line this far down the screen

# --- Skiing --------------------------------------------------------------------------------
GRAVITY = 260.0          # downhill pull, px/s^2
DRAG = 1.3               # straight down that settles at GRAVITY / DRAG = 200 px/s
TUCK_DRAG = 0.95         # stick down: ~274 px/s
BRAKE_DRAG = 3.4         # stick up: snowplough
POWDER_DRAG = 2.4        # deep snow is slow
MAX_HEADING = 66.0       # how far across the slope the skis can point
CARVE_HOLD = 0.6         # share of the downhill pull a carve keeps whatever its heading:
                         # at full steer it settles near 150 px/s, ~140 of it sideways
TURN_RATE = 300.0        # deg/s the skis swing round towards the stick
ICE_TURN = 0.35          # on ice they swing this much slower
MIN_SPEED = 25.0
START_SPEED = 40.0
AIR_GRAVITY = 420.0      # px/s^2, for the height above the snow
AIR_STEER = 90.0         # px/s^2 of sideways drift the stick gives in the air
HOP_VZ = 95.0            # A on the snow: a little hop (~0.45 s)
DRAW_LIFT = 0.8          # a skier in the air is drawn this many px up per px of height

# --- Tricks (in the air) -------------------------------------------------------------------
SPIN_RATE = 720.0        # hold A: deg/s; let go and it finishes the half turn
FLIP_RATE = 480.0        # hold B: deg/s; let go and it finishes the flip
CLEAN_SPIN = 5.0         # this close to a half turn counts as landed square
CLEAN_FLIP = 8.0         # this close to upright, likewise
GRAB_MIN = 0.15          # a grab shorter than this doesn't count
SPIN_POINTS = (0, 100, 250, 450, 700, 1000, 1350, 1750)   # by half turns
FLIP_POINTS = (0, 500, 1200, 2000)                         # by flips
GRAB_POINTS_PER_S = 300
AIR_POINTS_PER_S = 60
BOTH_AXES_BONUS = 1.5    # a spin and a flip in one jump
LUCKY_FROM = 0.95        # landed against these odds or worse: x(2 - P)
COMBO_MAX = 4            # the combo multiplier tops out here
COMBO_TIME = 6.0         # a combo is kept this long after the last trick

# --- Falling -------------------------------------------------------------------------------
CRASH_TIME = 1.1
GETUP_SPEED = 70.0
SAFE_TIME = 1.2          # blinking after a crash or a pull-in: nothing can hit you

# --- Things on the slope -------------------------------------------------------------------
SKIER_RADIUS = 3.0
TREE_HEIGHT = 40.0
ROCK_HEIGHT = 9.0
KICKER_VZ = {1: 130.0, 2: 170.0, 3: 215.0}     # by size: ~0.6 s, 0.8 s, 1.0 s of air
KICKER_SIZE = {1: (34, 22), 2: (40, 28), 3: (46, 34)}  # width, ramp length
KICKER_SPEED_REF = 190.0  # at this speed a kicker gives its listed pop
DROP_POP = 70.0           # the little pop off a cliff's edge
RAIL_HEIGHT = 8.0
RAIL_REACH = 6.0          # how close to a rail's line a skier gets on it
RAIL_ANGLE = 55.0         # coming at a rail more across than this misses it
RAIL_POP = 90.0           # off the end of a rail
RAIL_POINTS_PER_PX = 1.5
MOGUL_POP = 55.0
MOGUL_MIN_SPEED = 110.0

# --- Quantum -------------------------------------------------------------------------------
SPLIT = 34.0             # an H kicker: the two branches end up 2 x this apart
SPLIT_TIME = 0.4         # ... after this long
SUPER_TIME = 3.5         # unmeasured this long after landing, the superposition collapses by itself
COLLAPSE_SAVE_POINTS = 250
TUNNEL_TIME = 0.9
TUNNEL_START = 1         # charges at the start
TUNNEL_MAX = 3
TUNNEL_POINTS = 150
PICKUP_POINTS = 50

# --- The race ------------------------------------------------------------------------------
COUNTDOWN = 3.0
PLACE_BONUS = (1000, 600, 300, 150, 50)
FINISH_GRACE = 6.0       # once the first person is through, the rest have this long
MAX_PEOPLE = 2
MAX_BOTS = 3
DEFAULT_BOTS = 2
LEVELS = ("EASY", "TOUGH", "BRUTAL")

# --- Colours: P1 blue, P2 red; bots neutral (see AGENTS.md) -----------------------------------
PEOPLE_COLORS = {"p1": (40, 110, 235), "p2": (225, 45, 55)}
BOT_COLORS = ((240, 200, 30), (60, 60, 70), (170, 130, 80))   # yellow, charcoal, tan

# --- Screens -------------------------------------------------------------------------------
TUTORIAL_LOCK = 0.3      # presses ignored this long after the HOW TO PLAY card opens
RESULTS_LOCK = 1.2
RESULTS_TIME = 15.0
HISCORES_TIME = 6.0
HISCORES_LOCK = 0.3
HISCORE_SLOTS = 10
HISCORE_FILE = Path.home() / ".shredinger_hiscores.json"

COLOR_FPS = (20, 30, 60)
