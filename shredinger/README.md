# Shredinger

A top-down freeride ski race for the ARQADE cabinet (Batocera, `pygame`
system), for 1 or 2 players and computer skiers on one shared screen. You
look down on the slope as it scrolls: snow, pines, rocks, powder, ice,
moguls, kickers, cliffs and rails. Steer with the stick, jump, and spin,
flip and grab in the air for points.

The quantum part is in three moves:

- **Every landing is a measurement.** Land straight and the trick counts.
  Land crooked and the landing holds with probability cos² of how far off
  you are, so a half-finished spin lands by luck. A lucky landing scores
  extra.
- **The H kicker splits you in two.** Off it you ski on as two branches,
  side by side. A tree or rock that hits one branch measures you: that
  branch is gone and you carry on as the other.
- **Tunnelling.** With a quantum charge, Y lets you pass straight through a
  tree or rock. Orbs on the slope give more charges.

The name is Schrödinger, shredded. The logo is the old physics cartoon of a
skier's tracks passing both sides of a tree.

**Status:** complete, in the cabinet's game list (`../batocera/gamelist.xml`)
with its logo (`../batocera/logos/logo_shredinger.py`) and an attract bot
(`../batocera/attract/bots/shredinger.py`). Its code runs in the browser
too, but it is not on the website: it has no `game.json`, so no release
builds it (see "Browser" below). Not yet seen on the cabinet itself: see
"Not yet checked" below.

## How to play

- **Title:** the stick moves between the rows (up/down) and changes the one
  picked (left/right); A also steps through a row's values. Three CPU skiers
  race a run behind the menu.
  - PLAYERS: 1 or 2 people.
  - BOTS: 0 to 3 CPU skiers. One person gets 2 by default.
  - LEVEL: EASY, TOUGH or BRUTAL, for all the CPU skiers.
  - START, or **Start on any row**, sets out a new run.
  - QUIT: A here leaves the game. Start never quits, and B does nothing on
    the title. Holding Select on the title and Start + Select also quit.
- **HOW TO PLAY:** a card before every run started from the title: the goal,
  the cabinet's `L X R / Y B A` buttons with the ones in use lit, and a
  looping demo of the game's own code: a 360 off a kicker, an H kicker
  split and a tree that measures one branch, a tunnel through a pine and a
  rail. Any button goes on after 0.3 s; the stick doesn't.
- **The run:** a 3-2-1 countdown, then everyone sets off from the start
  banner. The run ends once everyone has crossed the finish, or 6 s after
  the first person has (with no people in the run, the first CPU skier).
- **Results:** everyone by score, with their place and number of tricks.
  Any button goes on. Each person whose score makes the local table types
  three initials with their own pad (stick up/down picks a letter, A takes
  it, B or the stick goes back a letter), then the table shows, then the
  title.
- **Pause:** Start, from either pad. RESUME, RESTART (the same run afresh,
  no card) and QUIT TO TITLE. Start or B resumes. Start + Select quits at
  once, as in every game.

### Controls

| | Pad | P1 keys | P2 keys |
|---|---|---|---|
| Steer | stick left / right | A / D | Left / Right |
| Tuck (faster) / brake | stick down / up | S / W | Down / Up |
| Spin (in the air); tap on the snow to hop | hold A | B | L |
| Backflip | hold B | V | K |
| Grab | hold X | G | I |
| Tunnel through a tree or rock | Y | C | J |
| Pause | Start | Space | Enter |

The keys are the shared two-player layout (`arqade_common.input`). On the
cabinet the loader passes `--no-keyboard`, so P1's encoder echoing its
buttons as keys can't fire anything twice.

## Rules

### Skiing

- The skis point where the stick points, up to 66° across the slope. Speed
  comes from gravity along that line, against drag: about 200 px/s straight
  down, more in a tuck, less when braking. Powder slows you; ice barely
  lets you turn.
- **Trees and rocks** knock you over: a second on the ground, then back up,
  slowly. Rocks are low enough to jump over.
- **Kickers** throw you into the air, harder the faster you hit them (three
  sizes). **Cliffs** drop you off their edge; go round, or take the gap in the
  middle where there is one. **Moguls** pop you up at speed. A tap of A hops
  on the flat.
- **Rails:** land on one at a shallow angle from above, or ski onto its
  start, and you grind it for points per pixel; you pop off its end.

### Tricks and points

- In the air, holding A spins (720°/s, the stick picks the direction), B
  backflips (480°/s) and X grabs. Letting go finishes the half turn or the
  flip you are in.
- Points depend on the half turns, flips, grab time and air time, more off
  kickers, cliffs and rails, and 1.5x for spinning and flipping in one jump.
- **The landing:** within 5° of square (8° of a whole flip) it simply holds.
  Further off it is measured: P = cos²(spin off square) · cos²(flip off / 2).
  If it holds, the trick counts as the nearest square landing and is worth
  (2 − P) times as much (LUCKY x1.6); if not, you wipe out. A superposed
  skier's two branches are measured separately, and you keep one that held.
- **Combo:** each trick within 6 s of the last raises the multiplier, up to
  x4. A crash ends it.
- Also: 250 for a branch saved from a tree, 150 per tunnel, 50 per orb, and
  1000 / 600 / 300 / 150 / 50 for finishing 1st to 5th.

### Quantum

- **H kickers** have purple poles and an H on the ramp. Off one, the skier
  splits into two branches 34 px apart for 3.5 s, then collapses into one
  at random. A tree or rock that hits one branch collapses you into the
  other (SAVED +250); hit with both and you crash.
- **Tunnelling:** Y spends a charge (you start with 1, hold up to 3) and for
  0.9 s trees and rocks don't stop you. Orbs (ψ) give a charge each.

### One screen for everyone

The camera scrolls down at a pace that rises from 100 to 150 px/s over the
run, and faster when the leading person is past 45% of the screen. Fall off
the top and you are put back in just below it, out of superposition and off
any rail; anyone who would run off the bottom is held back. People are outlined in
white and coloured P1 blue and P2 red; CPU skiers are yellow, charcoal and
tan, labelled CPU1 to CPU3.

## CPU skiers (`ai.py`)

One `Driver` skis everything the game runs itself: the CPU skiers in a
race, the three behind the title and the attract bot's two (only the HOW TO
PLAY card's demo is scripted). It reads the race state and returns the same
`Controls` a pad gives. A level is a `Skill` in `SKILLS`:

| | EASY | TOUGH | BRUTAL |
|---|---|---|---|
| looks ahead | 170 px | 200 px | 240 px |
| largest spin | 360 | 720 | 1260 |
| flips / grabs | no / no | yes / no | yes / yes |
| H kickers, tunnels | avoids them / never | aims for them / when stuck | aims for them / when stuck |
| holds a spin too long | 15% of jumps | 4% | never |

`tests/test_ai.py` checks the ladder: alone on the same runs BRUTAL scores
well above TOUGH and TOUGH well above EASY, and BRUTAL never lands crooked.

## Code

`src/shredinger/`:

| Module | What |
|---|---|
| `config.py` | every constant: screen, physics, points, timings, colours |
| `course.py` | the run: `Thing`s (trees, rocks, kickers, cliffs, rails, ...) laid out from a seed in sections |
| `skier.py` | one skier: steering, air, tricks, the landing measurement, superposition, tunnelling |
| `race.py` | a run: countdown, collisions, the shared camera, finishing |
| `ai.py` | the CPU skiers |
| `match.py` | the screens: title, card, run, pause, results, initials, high scores |
| `tutorial.py` | the HOW TO PLAY card's scripted demo |
| `render.py`, `sprites.py` | drawing: a scrolling snow canvas with the ski tracks cut into it, sprites made in code |
| `audio.py` | synthesized sound effects |
| `input.py`, `controls.py` | pads and keys into per-frame input |
| `hiscores.py` | the local high-score table (`~/.shredinger_hiscores.json`) |
| `game.py`, `main.py` | the async main loop and the command line |
| `input_test.py` | `--input-test`, the raw pad dump |

## Running

```bash
uv sync
uv run python -m shredinger                    # windowed, 1280x720
uv run python -m shredinger --fullscreen --fps
uv run python -m shredinger --input-test
uv run pytest
uv run python tools/snapshot.py /tmp/shots    # a headless run, screenshots of every screen
```

The game draws at 640x360 and scales by a whole 3x to the cabinet's
1920x1080.

- **Cabinet:** `./deploy_batocera.sh [root@host]` (see `../AGENTS.md`).
- **Browser:** kept off the website for now, so its `game.json` (the
  manifest the web build and the website read) was removed. To build it
  again, restore it (`git log --diff-filter=D -- game.json` finds it), then
  `uv run --project ../tools ../tools/build_web.py shredinger`, or
  `--serve shredinger` to play it on localhost:8000. With a `game.json` the
  next release puts it on the website.
- **PC launcher:** `../arqade.sh` lists it with the other games.

## Not yet checked

- On the cabinet itself: frame rate on the Pi 4 (a run is ~2400 things, drawn
  from a scrolling canvas), and the pads. The game runs headless on pygame
  2.5.2 (the attract capture uses it, title to high scores), but not yet on
  the hardware.
- In the browser it loads and runs the title; playing it with real keys
  wasn't tried (the browser pane's synthetic keys reach no pygbag game).
- The attract reels have no Shredinger clips yet: the bot records
  (`capture.py shredinger`), but the reels weren't re-cut.
