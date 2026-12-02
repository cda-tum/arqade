"""Every screen draws (on the dummy video driver), and the snow canvas scrolls."""

import random

import pygame
import pytest

from shredinger import config
from shredinger.match import Match
from shredinger.render import Renderer, SlopeView, text
from test_match import frame, press, to_run, wait

DT = 1 / 60


@pytest.fixture
def screen():
    pygame.init()
    return pygame.display.set_mode((config.INTERNAL_WIDTH, config.INTERNAL_HEIGHT))


def test_every_screen_draws(screen):
    m = Match(random.Random(3))
    r = Renderer(screen)
    for _ in range(30):
        r.draw(m, m.update(DT, frame()), DT)
    m.update(DT, press("start"))
    for _ in range(60):
        r.draw(m, m.update(DT, frame()), DT)
    wait(m, config.TUTORIAL_LOCK)
    m.update(DT, press("a"))
    for _ in range(400):
        r.draw(m, m.update(DT, frame()), DT)
    m.update(DT, press("start"))
    r.draw(m, [], DT)
    m.update(DT, press("b"))
    for s in m.race.skiers:
        s.y = s.prev_y = m.course.finish_y - 1
    while m.state == "play":
        r.draw(m, m.update(DT, frame()), DT)
    for _ in range(int((config.RESULTS_LOCK + 0.1) * 60)):
        r.draw(m, m.update(DT, frame()), DT)
    r.draw(m, m.update(DT, press("a")), DT)
    while m.state == "name_entry":
        r.draw(m, m.update(DT, press("a", m.name_entry.player)), DT)
        r.draw(m, m.update(DT, frame()), DT)
    assert m.state == "hiscores"
    r.draw(m, m.update(DT, frame()), DT)


def test_the_canvas_keeps_tracks_where_they_were_cut(screen):
    m = Match(random.Random(4))
    to_run(m)
    view = SlopeView()
    target = pygame.Surface((config.INTERNAL_WIDTH, config.INTERNAL_HEIGHT))
    for _ in range(int(config.COUNTDOWN * 60) + 120):
        m.update(DT, frame())
        view.draw(target, m.race)
    assert view.top == int(m.race.cam)
    assert any(v is not None for v in view.trails.values())


def test_text_is_cached():
    pygame.init()
    assert text("HELLO", 8) is text("HELLO", 8)
