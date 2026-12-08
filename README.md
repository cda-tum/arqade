<p align="center">
  <img src="logos/Arqade_logo.png" alt="Munich Quantum ARQADE" width="420">
</p>

# ARQADE: the Munich Quantum Arcade

Arcade games about quantum computing, built at the
[Chair for Design Automation](https://www.cda.cit.tum.de/) of the Technical
University of Munich. Each game turns one quantum idea into a rule you can
play: gates that warp a Pong ball, error correction as Space Invaders, a
kitchen that cooks Bell pairs, a fighting game played in two bases. You
don't need to know any physics to play them.

The games are written for a real arcade cabinet (a Raspberry Pi 4 running
Batocera, a 1920x1080 screen and two six-button joystick pads), and the same
code also runs on an ordinary PC and in the browser.

## The games

| | Game | Players | |
|---|---|---|---|
| <img src="batocera/logos/quantum_pong-wide.png" width="200"> | **[Quantum Pong](quantum-pong/)** | 2 | Pong, but gates warp the ball: split it in two, bounce it off a wall, or teleport and reverse it. |
| <img src="batocera/logos/quantum_towers-wide.png" width="200"> | **[Qlimbers](quantum-towers/)** | 1–2 | Race a rival to the top of your tower by matching each floor's target qubit state before they do. |
| <img src="batocera/logos/error_invaders-wide.png" width="200"> | **[Pauli Invaders](error-invaders/)** | 1–2 | Retro meets quantum error correction: only the matching colour code clears an invader. |
| <img src="batocera/logos/ion_surfer-wide.png" width="200"> | **[Ion Surfer](ion-surfer/)** | 1–2 | Shape the trap potential to keep your ion riding the wave. |
| <img src="batocera/logos/superconductor-wide.png" width="200"> | **[Superconductor](superconductor/)** | 1–2 | Route two-qubit gates across a superconducting chip before they decohere. Solo, co-op or versus. |
| <img src="batocera/logos/overquqed-wide.png" width="200"> | **[Overquqed](overquqed/)** | 1–2 | Co-op quantum kitchen: prepare \|0>, \|+>, Bell pairs and cat states with gate appliances, and serve them before they decohere. |
| <img src="batocera/logos/qurves-wide.png" width="200"> | **[Qurves](qurves/)** | 2–4 | Light cycles in superposition: split into mirrored copies and survive as long as one of them does. |
| <img src="batocera/logos/gate_drop-wide.png" width="200"> | **[Gate Drop](gate-drop/)** | 1–2 | A falling-pill puzzle on a quantum circuit: cancel each gate with its inverse and clear every Pauli error. |
| <img src="batocera/logos/planck_time-wide.png" width="200"> | **[Planck Time](planck-time/)** | 1–2 | A quantum microgame party: five-second games, one verb each, faster and faster. |
| <img src="batocera/logos/brawl_ket-wide.png" width="200"> | **[Brawl-Ket](brawl-ket/)** | 2 | A fighting game where every fighter is in a basis, shown by their colour, and only a hit in that colour hurts. |
| <img src="batocera/logos/qarrera-wide.png" width="200"> | **[Qarrera](qarrera/)** | 1–4 + bots | Slot-car racing in 3D on the four wires of a quantum circuit. Every second in the lead counts. |
| <img src="batocera/logos/gate_prix-wide.png" width="200"> | **[Gate Prix](gate-prix/)** | 1–2 + bots | Kart racing through a dilution fridge: steer through the right gates to build the target circuit. |
| <img src="batocera/logos/christmas_surprise-wide.png" width="200"> | **[Robert's Christmas Surprise](christmas-surprise/)** | 1–2 | Christmas stealth: as Santa, sneak the presents into Robert's bedroom before dawn. |
| <img src="batocera/logos/shredinger-wide.png" width="200"> | **[Shredinger](shredinger/)** | 1–2 + bots | Freeride ski race where every landing is a measurement and an H kicker splits you in two. |

Each folder has its own README with the rules, controls, code layout and
tests.

## Play on a PC

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It
fetches Python 3.11 and everything else on the first run.

```bash
./arqade.sh
```

On Windows, run `arqade.cmd` instead. This opens a fullscreen menu with every
game, the same way the cabinet shows them. `./arqade.sh --windowed` runs it in
a window, and `./arqade.sh --help` lists the other options. Esc in a game goes
back to the menu.

The keyboard stands in for the cabinet's two pads:

| | Stick | L X R | Y B A | Start | Select |
|---|---|---|---|---|---|
| **Player 1** | W A S D | F G H | V B N | 1 | 2 |
| **Player 2** | arrow keys | U I O | J K L | Enter | Right Shift |

Gamepads work too, and the keys can be changed in the menu's settings. More
in [launcher/README.md](launcher/README.md).

### Run one game on its own

Every game is its own uv project:

```bash
cd gate-drop
uv run python -m gate_drop.main            # in a window
uv run python -m gate_drop.main --fullscreen
uv run pytest
```

Run on its own, a game reads the keyboard in its own way; its README lists
the keys. All games take `--fullscreen`, `--window-size`, `--no-keyboard`
and `--fps`, and most have an `--input-test` mode that shows the raw pad
state.

## Play in the browser

The games are compiled to WebAssembly with
[pygbag](https://pypi.org/project/pygbag/), from the same code. To try one
locally:

```bash
uv run --project tools tools/build_web.py --serve gate-drop   # http://localhost:8000
```

`uv run --project tools tools/build_web.py` builds every game that has a
`game.json` into one zip. The **Release web games** workflow
([.github/workflows/release.yml](.github/workflows/release.yml)) runs the
tests, builds that zip and publishes it as a GitHub release for a website to
embed. Robert's Christmas Surprise and Shredinger have no `game.json` yet, so
they are not in the release.

## Run it on the cabinet

The cabinet runs [Batocera](https://batocera.org/), whose `pygame` system
starts a game by running its `.pygame` file with Python 3.11 and pygame 2.5.2.
Each game deploys itself over SSH:

```bash
gate-drop/deploy_batocera.sh                    # defaults to root@batocera.local
gate-drop/deploy_batocera.sh root@10.42.0.100   # or the cabinet's address
```

[batocera/deploy_ui.sh](batocera/deploy_ui.sh) installs everything around the
games: the menu names and logos, the attract reels that play when nobody is
using it, the loading screens, and the kiosk lock for public demos.

**Read [AGENTS.md](AGENTS.md) before changing anything on the cabinet.** It
collects the hardware facts and hard-won quirks: which raw button number is
which printed button, why the stick is an axis and not a hat, which
EmulationStation settings are safe to touch, and what does not survive a
reboot.

## What's in the repo

| Folder | What |
|---|---|
| `quantum-pong/`, `gate-drop/`, ... | One folder per game: `src/<package>/`, `tests/`, a `pyproject.toml`, a `deploy_batocera.sh` and, for the browser, a `game.json`. |
| [`launcher/`](launcher/) | The PC menu behind `./arqade.sh`. |
| [`common/`](common/) | Code the games share: pad layouts, the two-player keyboard, button hints, browser events. |
| [`batocera/`](batocera/) | The cabinet's front end: menu entries (`gamelist.xml`), game logos, attract reels and trailer, kiosk lock, idle exit. |
| [`tools/`](tools/) | The browser build. |
| `docs/superpowers/` | Design specs and implementation plans for the games. |
| [`promo/`](promo/), `logos/` | The ARQADE logo and a slide for talks. |

## Adding a game

A new game shows up in the PC menu on its own if it follows the existing
ones: folder and package names match (`gate-drop/src/gate_drop/`), its
`main(argv)` takes the shared flags, and it reads input through
`pygame.event.get()` and `pygame.joystick.Joystick`. It also has to keep to
the cabinet's conventions, so a visitor never has to relearn the basics:

- **A** confirms, **B** goes back, **Start** starts and pauses, and
  **Start + Select** quits.
- The title has a **QUIT** row, and a **HOW TO PLAY** card comes before every
  match.
- Player 1 is **blue** (the left pad), player 2 is **red** (the right pad).
- It runs on pygame 2.5.2 (the cabinet) as well as pygame-ce (PC and browser).

[AGENTS.md](AGENTS.md) has the full list and the reasons for each rule.

## License

MIT, © 2026 Chair for Design Automation, Technical University of Munich. See
[LICENSE](LICENSE). The bundled fonts keep their own licenses, in a text
file next to each font.
