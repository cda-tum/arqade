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
