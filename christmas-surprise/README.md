# Robert's Christmas Surprise

Christmas stealth for 1 or 2 players, for the ARQADE cabinet (Batocera,
`pygame` system) and the browser. It is Christmas Eve and Robert is asleep.
As Santa, carry each present from your sack to its spot before dawn, past a
sleeper who keeps stirring. **Freeze when he glances, hide when he looks.**

**Status:** new, playable, and not yet playtested on the cabinet. It has the
title, Robert's letter to Santa, a HOW TO PLAY card, 1 and 2 players (two
Santas, three lives between them), a top-10 table for single player, sound
effects, `--input-test` and a Batocera deploy script.

## Run

Requires [uv](https://docs.astral.sh/uv/).

```
cd christmas-surprise
uv run python -m christmas_surprise            # windowed
uv run python -m christmas_surprise --fullscreen --no-keyboard   # as on the cabinet
uv run python -m christmas_surprise --input-test
uv run pytest -q
```

Shared flags: `--fullscreen`, `--window-size`, `--no-keyboard`, `--fps`.

## Rules

- **Title:** 1 PLAYER, 2 PLAYERS and QUIT. Start plays (on QUIT, A or Start
  quits). After it, a short
  letter from Robert to Santa, then the HOW TO PLAY card; any button
  skips either.
- **A night:** presents wait in the sack. Walk to it, press A to take one (a
  Santa carries one at a time), walk to the spot on its tag and press A to put
  it down. Deliver them all before dawn.
- **Robert** sleeps, snoring. When the snoring stops he stirs, and then:
  - **a glance:** he turns his head. Freeze: any movement catches you;
  - **a full look:** he sits up and the lamp goes on. Hide: push up in front
    of the wardrobe, the tree, the desk or the curtain;
  - **a fake:** he only rolls over.
- **Caught:** Santa is puffed up the chimney and comes back down after a few
  seconds, and the team loses a life. Three lives for the whole game, shared.
- **Nights:** each night has one more present and 12 s more time, and Robert's
  warning gets shorter (from the third night the squeaky floorboard is in
  play). Risky spots (the nightstand, the desk) pay a bonus; so does time left.
- **Score:** 100 per present, a risk bonus, and 10 per second left at dawn.
  A top-10 single-player score gets your initials.

| Action | Pad | P1 keyboard | P2 keyboard |
|---|---|---|---|
| Walk | stick | A D | left / right arrows |
| Hide (at furniture) | stick up | W | up arrow |
| Take / put a present | A | B | L |
| Pause (resume or quit to title) | Start | Space | Enter |
| Quit | QUIT on the title, Start + Select | Space + L-Shift | Enter + R-Shift |

High scores are kept in `~/.christmas_surprise_hiscores.json`, outside the
package, so a redeploy keeps them. On the cabinet the loader passes
`--no-keyboard`.

## Code (`src/christmas_surprise/`)

The rules are pure (no pygame) and tested; pygame only appears in the files
marked below.

| Module | What it does |
|---|---|
| `config.py` | Every tunable number: times, speeds, scores, colours |
| `controls.py` | `PadInput` and `FrameInput`: what the players ask for in a frame. Pure |
| `input.py` | Polls pads and the keyboard into a `FrameInput` (pygame; shared devices come from `arqade_common`) |
| `room.py` | The bedroom as a line along the floor: where Santa walks, hides and puts presents |
| `robert.py` | Robert's states (asleep, warning, glance, look, fake) and his seeded schedule |
| `santa.py` | One Santa: walking, hiding, carrying, being puffed up the chimney |
| `night.py` | One night: presents, Robert, Santas, lives, score |
| `ai.py` | The one Santa bot (title demo, attract reel, tests); sees only what a player sees |
| `match.py` | Screen flow: title, letter, HOW TO PLAY, nights, pause, game over, initials |
| `letter.py` | Robert's letter to Santa, line by line |
| `tutorial.py` | The HOW TO PLAY card's scripted demo night |
| `hiscores.py` | The top-10 table, as JSON |
| `sprites.py` | Loads the PNG sprites (pygame) |
| `render.py` | Draws every screen (pygame) |
| `audio.py` | Synthesised sound effects and the snore (pygame) |
| `fonts.py` | The bundled Bangers font |
| `display.py` | Fixed 960x540 internal resolution scaled to the window or screen |
| `game.py` | The async main loop: input, match, sound, render |
| `main.py` | CLI arguments, then the loop |
| `input_test.py` | `--input-test`: live pad and key state |

## Art

The cartoon art is drawn as SVG, and the game loads only PNGs (the cabinet's
pygame 2.5.2 can't read SVG).

```
uv run python tools/draw_art.py     # writes art/*.svg from shared shapes
uv run python tools/render_art.py   # rasterizes them into src/christmas_surprise/assets/sprites/
```

Edit the shapes in `tools/draw_art.py`, run both, and commit the SVGs and
the PNGs. `tools/snapshot.py` draws every screen and every sprite to PNGs
without a display, for checking the look:

```
uv run python tools/snapshot.py /tmp/snaps
```

## Deploy

`./deploy_batocera.sh [user@host]` copies the package, `arqade_common` and
`arqade_idle.py` to `/userdata/games/christmas_surprise/` and writes the
loader `/userdata/roms/pygame/christmas_surprise.pygame`. A first deploy
needs the `batocera/gamelist.xml` entry (already there) and an
EmulationStation restart; see `../AGENTS.md`.

The code runs in the browser too, but the game is kept off the website for
now: its `game.json` (the manifest the web build and the website read) was
removed, so no release builds it. To build it again, restore it
(`git log --diff-filter=D -- game.json` finds it), then
`uv run --project ../tools ../tools/build_web.py christmas-surprise`. With a
`game.json` the next release puts it on the website.
