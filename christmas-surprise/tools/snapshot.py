"""Draw every screen of Robert's Christmas Surprise to PNGs, to check the look without a cabinet.

    cd christmas-surprise && uv run python tools/snapshot.py OUT_DIR

Each picture is a real Renderer drawing a Match set into that state; sprites_sheet.png shows every
sprite with its name.
"""

from __future__ import annotations

import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame  # noqa: E402
from arqade_common.input import LastDevice  # noqa: E402

from christmas_surprise import config, fonts, sprites  # noqa: E402
from christmas_surprise import match as m  # noqa: E402
from christmas_surprise.controls import FrameInput  # noqa: E402
from christmas_surprise.hiscores import Hiscores  # noqa: E402
from christmas_surprise.match import Match, NameEntry  # noqa: E402
from christmas_surprise.night import CAUGHT, Night  # noqa: E402
from christmas_surprise.render import Renderer  # noqa: E402
from christmas_surprise.robert import ASLEEP, GLANCE, LOOK, WARNING  # noqa: E402
from christmas_surprise.tutorial import Demo  # noqa: E402

DT = 1 / 60


class Shooter:
    def __init__(self, out_dir: str) -> None:
        self.out_dir = out_dir
        self.surface = pygame.Surface((config.INTERNAL_WIDTH, config.INTERNAL_HEIGHT))
        scores = Hiscores(None)
        for name, score, night in (("ROB", 4210, 5), ("MQT", 3380, 4), ("TUM", 2950, 4), ("QBT", 2400, 3),
                                   ("ELF", 1990, 3), ("XMS", 1200, 2), ("SNO", 860, 2)):
            scores.add(name, score, night)
        self.mt = Match(random.Random(1), scores)
        self.renderer = Renderer(self.surface, LastDevice("pad"))

    def frame(self, inp: FrameInput | None = None) -> None:
        events = self.mt.update(DT, inp or FrameInput())
        self.renderer.draw(self.mt, events, DT)

    def run(self, seconds: float) -> None:
        for _ in range(round(seconds / DT)):
            self.frame()

    def still(self, frames: int = 1) -> None:
        """Draw without updating the match (for states set up by hand)."""
        for _ in range(frames):
            self.renderer.draw(self.mt, [], DT)

    def shot(self, name: str) -> None:
        pygame.image.save(self.surface, os.path.join(self.out_dir, name))
        print("wrote", name)

    def play_night(self, robert_state: str) -> Night:
        """2P, night 3: P1 hidden behind the wardrobe, P2 in the open carrying the nightstand's
        present toward the bed, one present already under the tree, a third of the night gone."""
        mt = self.mt
        mt.state, mt.players, mt.paused = m.PLAY, 2, False
        night = Night(3, ("p1", "p2"), random.Random(3), lives=2, score=700)
        night.time_left = night.total_time * 0.62
        p1, p2 = night.santas["p1"], night.santas["p2"]
        p1.x, p1.hidden_in = 575.0, "wardrobe"
        p2.x, p2.facing, p2.carrying = 470.0, -1, "nightstand"
        p2.walking = robert_state == ASLEEP
        for spot in ("nightstand", "tree"):
            if spot in night.sack:
                night.sack.remove(spot)
        night.delivered = ["tree"]
        night.robert.state, night.robert.t = robert_state, 0.4
        mt.night, mt.number, mt.lives, mt.score = night, 3, 2, 700
        return night


def sprite_sheet(path: str, width: int = 1600) -> None:
    """Every sprite but the room, labelled; laid out in rows first, then the sheet sized to fit."""
    art = sprites.load()
    font = fonts.load_font(16)
    cells, x, y, row_h = [], 0, 0, 0
    for name in (n for n in sprites.SPRITES if n != "room"):
        w, h = art[name].get_size()
        cell_w = max(w, font.size(name)[0]) + 12
        if x and x + cell_w > width:
            x, y, row_h = 0, y + row_h, 0
        cells.append((name, x, y))
        x += cell_w
        row_h = max(row_h, h + 30)
    sheet = pygame.Surface((width, y + row_h))
    sheet.fill((52, 48, 86))
    for name, x, y in cells:
        surf = art[name]
        pygame.draw.rect(sheet, (80, 76, 120), (x + 4, y + 4, *surf.get_size()), 1)
        sheet.blit(surf, (x + 4, y + 4))
        sheet.blit(font.render(name, True, (255, 240, 200)), (x + 4, y + surf.get_height() + 6))
    pygame.image.save(sheet, path)
    print("wrote", os.path.basename(path))


def main(out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    pygame.init()
    s = Shooter(out_dir)
    mt = s.mt

    s.run(3.0)
    s.shot("title.png")

    mt.update(DT, FrameInput(starts={"p1": True}, confirms={"p1": True}, pauses={"p1": True}, any_button=True))
    assert mt.state == m.LETTER
    s.run(3.5)
    s.shot("letter_partial.png")
    s.run(4.0)
    s.shot("letter.png")

    mt.state, mt.t, mt.tutorial = m.TUTORIAL, 0.0, Demo()
    s.run(1.5)
    s.shot("tutorial.png")
    s.run(2.3)
    s.shot("tutorial_hide.png")

    for state, name in ((ASLEEP, "asleep"), (WARNING, "warning"), (GLANCE, "glance"), (LOOK, "look")):
        s.renderer.t = 0.3
        s.play_night(state)
        s.still()
        s.shot(f"play_{name}.png")

    night = s.play_night(LOOK)
    night.robert.state = GLANCE
    night.state, night.t, night.caught_by = CAUGHT, 0.5, ["p2"]
    s.still()
    s.shot("caught.png")

    night = s.play_night(ASLEEP)
    mt.paused, mt.pause_row = True, 0
    s.still()
    s.shot("pause.png")
    mt.paused = False

    mt.state, mt.t, mt.number, mt.night = m.INTRO, 0.6, 2, None
    s.still()
    s.shot("intro.png")

    night = s.play_night(ASLEEP)
    night.delivered = ["tree", "stocking", "desk", "nightstand", "tree"]
    night.risk_bonus, night.time_bonus = 150, 320
    night.score = mt.score = 1270
    night.sack.clear()
    for santa in night.santas.values():
        santa.carrying, santa.hidden_in, santa.walking = None, None, False
    mt.state, mt.t = m.CLEARED, 2.0
    s.still()
    s.shot("cleared.png")

    mt.state, mt.t, mt.score = m.GAME_OVER, 2.0, 2730
    s.still()
    s.shot("gameover.png")

    mt.state, mt.t, mt.name_entry = m.NAME_ENTRY, 0.5, NameEntry()
    mt.name_entry.letters, mt.name_entry.pos = [17, 14, 0], 1
    s.renderer.t = 0.1
    s.still()
    s.shot("name_entry.png")

    mt.new_rank = mt.hiscores.add("ROB", 2730, 3)
    mt.state, mt.t, mt.name_entry = m.HISCORES, 1.0, None
    s.still()
    s.shot("hiscores.png")

    sprite_sheet(os.path.join(out_dir, "sprites_sheet.png"))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
