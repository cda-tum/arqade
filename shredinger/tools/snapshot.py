"""Render the game's screens to PNGs, headless, to look at them without a cabinet.

    uv run python tools/snapshot.py [out_dir] [--seed N]

Plays a real match (P1 is skied by the BRUTAL AI, two bots beside it) through
the title, the HOW TO PLAY card, the run, the pause menu, the results, the
initials and the high scores, and saves a frame of each, plus the run's best
moments: a spin in the air, a superposition, a measurement, a tunnel, a rail.
"""

from __future__ import annotations

import os
import random
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame  # noqa: E402

from shredinger import config  # noqa: E402
from shredinger.ai import Driver  # noqa: E402
from shredinger.controls import FrameInput  # noqa: E402
from shredinger.match import HISCORES, NAME_ENTRY, PLAY, RESULTS, TITLE, TUTORIAL, Match  # noqa: E402
from shredinger.render import Renderer  # noqa: E402
from shredinger.skier import AIR, RAIL  # noqa: E402

DT = 1 / 60


def frame(**kw) -> FrameInput:
    f = FrameInput()
    for p in ("p1", "p2"):
        f.nav[p] = (0, 0)
        f.confirms[p] = f.backs[p] = f.pauses[p] = f.starts[p] = False
    for key, value in kw.items():
        setattr(f, key, value)
    return f


def main(argv: list[str]) -> None:
    out = Path(argv[0]) if argv and not argv[0].startswith("--") else Path("snapshots")
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 3
    out.mkdir(parents=True, exist_ok=True)
    pygame.init()
    surface = pygame.display.set_mode((config.INTERNAL_WIDTH, config.INTERNAL_HEIGHT))
    match = Match(random.Random(seed))
    renderer = Renderer(surface)

    def step(inp: FrameInput | None = None, n: int = 1) -> None:
        for _ in range(n):
            events = match.update(DT, inp or frame())
            renderer.draw(match, events, DT)

    def save(name: str) -> None:
        pygame.image.save(surface, str(out / f"{name}.png"))
        print("saved", name)

    step(n=150)
    save("title")
    start = frame(any_button=True)
    start.starts["p1"] = start.confirms["p1"] = True
    step(start)
    assert match.state == TUTORIAL
    step(n=150)
    save("tutorial_kicker")
    shots = {"tutorial_split": 330, "tutorial_tunnel": 560}
    for i in range(1, 700):
        step()
        for name, at in shots.items():
            if i == at:
                save(name)
    step(frame(any_button=True))
    assert match.state == PLAY
    step(n=60)
    save("countdown")
    pilot = Driver("p1", "BRUTAL", random.Random(seed))
    wanted = {"air_spin", "superposed", "measure", "tunnel", "rail", "crash", "busy"}
    t = 0.0
    paused = False
    while match.state == PLAY:
        controls = pilot.controls(match.race, DT)
        inp = frame(skiing={"p1": controls})
        step(inp)
        t += DT
        s = match.race.by_id["p1"]
        others = match.race.skiers
        if "air_spin" in wanted and s.state == AIR and s.spinning and s.z > 25:
            save("air_spin")
            wanted.discard("air_spin")
        if "superposed" in wanted and s.superposed and s.split > 30 and s.state != AIR:
            save("superposed")
            wanted.discard("superposed")
        if "measure" in wanted and any(o.measure is not None and 0.1 < o.measure.t < 0.2 for o in others):
            save("measure")
            wanted.discard("measure")
        if "tunnel" in wanted and any(o.tunnel_t > 0.3 for o in others):
            save("tunnel")
            wanted.discard("tunnel")
        if "rail" in wanted and any(o.state == RAIL for o in others):
            save("rail")
            wanted.discard("rail")
        if "crash" in wanted and any(o.state == "crash" for o in others):
            save("crash")
            wanted.discard("crash")
        if "busy" in wanted and t > 20:
            save("busy")
            wanted.discard("busy")
        if not paused and t > 30:
            pause = frame()
            pause.pauses["p1"] = True
            step(pause)
            save("pause")
            step(pause)   # Start again resumes
            paused = True
        if match.race.state == "done" and match.race.t - match.race.done_t < DT * 2:
            save("finish")
    print("missed:", sorted(wanted))
    assert match.state == RESULTS
    step(n=10)
    save("results")
    step(n=int(config.RESULTS_LOCK * 60) + 1)
    step(frame(any_button=True))
    if match.state == NAME_ENTRY:
        step(n=5)
        save("name_entry")
        while match.state == NAME_ENTRY:
            ok = frame()
            ok.confirms[match.name_entry.player] = True
            step(ok)
            step()
    assert match.state == HISCORES
    step(n=10)
    save("hiscores")
    assert match.state in (HISCORES, TITLE)


if __name__ == "__main__":
    main(sys.argv[1:])
