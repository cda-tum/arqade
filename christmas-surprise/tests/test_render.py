import random

import pygame
from arqade_common.input import LastDevice

from christmas_surprise import config
from christmas_surprise.hiscores import Hiscores
from christmas_surprise.match import (CLEARED, GAME_OVER, HISCORES, INTRO, LETTER, NAME_ENTRY, PLAY, TITLE,
                                      TUTORIAL, Match, NameEntry)
from christmas_surprise.night import CAUGHT, DAWN, Night
from christmas_surprise.render import Renderer
from christmas_surprise.robert import ASLEEP, GLANCE, LOOK, WARNING


def setup():
    pygame.init()
    surface = pygame.Surface((config.INTERNAL_WIDTH, config.INTERNAL_HEIGHT))
    m = Match(random.Random(0), Hiscores(None))
    return surface, m, Renderer(surface, LastDevice())


def test_every_screen_draws():
    surface, m, r = setup()
    for state in (TITLE, LETTER, TUTORIAL, INTRO, PLAY, CLEARED, GAME_OVER, NAME_ENTRY, HISCORES):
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


# --- focused checks ---------------------------------------------------------------------------

def _region(surface, rect, step=4):
    x0, y0, w, h = rect
    return [tuple(surface.get_at((x, y)))[:3] for x in range(x0, x0 + w, step) for y in range(y0, y0 + h, step)]


def _brightness(surface, rect):
    return sum(sum(c) for c in _region(surface, rect))


def _differing(a, b, step=12):
    samples = [(x, y) for x in range(0, a.get_width(), step) for y in range(0, a.get_height(), step)]
    return sum(a.get_at(p) != b.get_at(p) for p in samples) / len(samples)


def test_every_screen_draws_more_than_the_bare_room():
    surface, m, r = setup()
    m.hiscores.add("ROB", 1200, 2)
    ref = pygame.Surface(surface.get_size())
    for state in (TITLE, LETTER, TUTORIAL, INTRO, PLAY, CLEARED, GAME_OVER, NAME_ENTRY, HISCORES):
        m.state = state
        if state == NAME_ENTRY:
            m.name_entry = NameEntry()
        if m.night is None and state != INTRO:
            m.night = Night(1, ("p1", "p2"), random.Random(0), lives=3, score=0)
        r.draw(m, [], 1 / 60)
        night = m.demo if state == TITLE else (m.night or m.demo)
        r.draw_scene(night, title=state == TITLE, dest=ref, dawn_bar=state == PLAY)
        assert _differing(surface, ref) > 0.01, state


def test_each_robert_pose_looks_different_and_a_look_casts_a_beam():
    surface, m, r = setup()
    m.state = PLAY
    m.night = Night(4, ("p1",), random.Random(0), lives=3, score=0)
    m.night.santas["p1"].x = 900.0
    poses = {}
    for state in (ASLEEP, WARNING, GLANCE, LOOK):
        m.night.robert.state, m.night.robert.t = state, 0.5
        r.draw(m, [], 0)
        poses[state] = _region(surface, (22, 272, 160, 160))
        if state in (ASLEEP, LOOK):
            poses[state + "_beam"] = _brightness(surface, (200, 250, 500, 100))
    for a in (ASLEEP, WARNING, GLANCE, LOOK):
        for b in (ASLEEP, WARNING, GLANCE, LOOK):
            if a < b:
                assert poses[a] != poses[b], (a, b)
    assert poses[LOOK + "_beam"] > poses[ASLEEP + "_beam"] * 1.1


def test_negative_lives_draw_no_hats():
    surface, m, r = setup()
    m.state = PLAY
    m.night = Night(2, ("p1", "p2"), random.Random(0), lives=-1, score=0)
    m.night.state, m.night.caught_by = CAUGHT, ["p1", "p2"]
    r.draw(m, [], 0)   # the caught panel, with lives below zero
    m.night.state, m.night.caught_by = "play", []
    r.draw(m, [], 0)
    minus_one = _region(surface, (0, 0, 200, 56))
    m.night.lives = 0
    r.draw(m, [], 0)
    assert _region(surface, (0, 0, 200, 56)) == minus_one
    m.night.lives = 2
    r.draw(m, [], 0)
    assert _region(surface, (0, 0, 200, 56)) != minus_one


def test_the_intro_draws_before_the_first_night_and_after_a_dawn():
    surface, m, r = setup()
    m.state, m.night = INTRO, None
    r.draw(m, [], 1 / 60)
    assert surface.get_at((480, 230)) != (0, 0, 0, 255)
    night = Night(2, ("p1",), random.Random(0), lives=2, score=300)
    night.state, night.robert.state, night.time_left = DAWN, LOOK, 0.0
    m.night, m.number = night, 2
    r.draw(m, [], 1 / 60)
    assert surface.get_at((480, 230)) != (0, 0, 0, 255)


def _fields(m):
    n = m.night
    return (m.state, m.t, m.lives, m.score, m.paused, n.state, n.t, n.lives, n.score, list(n.sack),
            list(n.delivered), n.time_left, n.robert.state, n.robert.t,
            [(s.x, s.hidden_in, s.carrying, s.facing, s.away) for s in n.santas.values()])


def test_drawing_never_changes_the_match():
    surface, m, r = setup()
    m.night = Night(3, ("p1", "p2"), random.Random(0), lives=2, score=400)
    m.night.santas["p1"].hidden_in = "tree"
    m.night.santas["p2"].carrying = "desk"
    for state in (PLAY, CLEARED, GAME_OVER, INTRO, HISCORES):
        m.state = state
        for robert in (ASLEEP, LOOK):
            m.night.robert.state = robert
            before = _fields(m)
            r.draw(m, [("deliver", "p2", "desk")], 1 / 60)
            assert _fields(m) == before, (state, robert)
    m.state, m.night.state, m.night.caught_by = PLAY, CAUGHT, ["p2"]
    before = _fields(m)
    r.draw(m, [], 1 / 60)
    assert _fields(m) == before


def test_a_hidden_santa_is_behind_his_spot():
    surface, m, r = setup()
    m.state = PLAY
    m.night = Night(1, ("p1",), random.Random(0), lives=3, score=0)
    santa = m.night.santas["p1"]
    santa.x, santa.hidden_in = 575.0, "wardrobe"
    r.draw(m, [], 0)
    hidden = _region(surface, (552, 330, 56, 130))
    santa.away = 0.1   # out of the room: the bare wardrobe
    r.draw(m, [], 0)
    assert _region(surface, (552, 330, 56, 130)) == hidden


def test_the_caught_santa_is_only_on_the_panel():
    surface, m, r = setup()
    m.state = PLAY
    m.night = Night(1, ("p1",), random.Random(0), lives=3, score=0)
    santa = m.night.santas["p1"]
    santa.x = 470.0
    m.night.state, m.night.caught_by, m.night.t = CAUGHT, ["p1"], 0.5
    r.draw(m, [], 0)
    with_santa = _region(surface, (440, 360, 60, 110))
    santa.away = 0.1
    r.draw(m, [], 0)
    assert _region(surface, (440, 360, 60, 110)) == with_santa


def test_the_letter_draws_partway_and_complete_on_cream_paper():
    surface, m, r = setup()
    m.state = LETTER
    cream = (255, 246, 214)
    for seconds in (0.0, 2.0, 100.0):
        m.letter.t = seconds
        r.draw(m, [], 1 / 60)
        # the centre may sit on a ruled line or a letter: look for paper in a small box around it
        assert any(surface.get_at((x, y))[:3] == cream for x in range(470, 491, 2)
                   for y in range(260, 281, 2)), seconds
    assert m.letter.complete


def test_the_card_names_the_controls_for_the_device_in_use():
    surface = pygame.Surface((config.INTERNAL_WIDTH, config.INTERNAL_HEIGHT))
    pads = Renderer(surface, LastDevice("pad"))
    assert [k for k, _ in pads.card_controls()] == ["STICK", "STICK UP", "A", "START"]
    keys = Renderer(surface, LastDevice("keyboard"))
    labels = [k for k, _ in keys.card_controls()]
    assert "WASD" in labels[0] and "ARROWS" in labels[0]
    assert "STICK" not in labels[1] and "START" not in labels[3] and "SPACE" in labels[3]
    m = Match(random.Random(0), Hiscores(None))
    m.state = TUTORIAL
    keys.draw(m, [], 0.016)
