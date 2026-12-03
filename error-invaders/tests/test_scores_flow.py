"""Game over -> initials -> high-score table -> title, as game.py runs it."""
import asyncio

import pytest

from error_invaders import game
from error_invaders.hiscores import SLOTS, Entry, Hiscores

DT = 1 / 60


class FakeInput:
    """One frame of input: `hits` are actions pressed this frame, `held`
    actions held down (both players); Start sets confirm, Select back."""

    def __init__(self, *, start=False, select=False, hits=(), held=()):
        self.pause = self.confirm = start
        self.back = select
        self.hits = set(hits)
        self.held = set(held) | self.hits
        self.ev_keys = set()
        self.back_held = 0.0

    def down(self, p, a): return a in self.held
    def hit(self, p, a): return a in self.hits
    def any_hit(self, a): return a in self.hits


@pytest.fixture
def scores(monkeypatch):
    """In-memory scores; post_score calls are collected."""
    hs = Hiscores(None)
    monkeypatch.setattr(game, "hiscores", hs)
    monkeypatch.setattr(game, "mode", "easy")
    posted = []
    monkeypatch.setattr(game.web, "post_score", lambda *a: posted.append(a))
    hs.posted = posted
    yield hs
    game.to_menu()


def frame(n=1, **kw):
    """n frames of the same input through the step function of the state
    (until the title)."""
    for _ in range(n):
        if game.state == "title": return
        game.inp = FakeInput(**kw)
        {"play": game.step_play, "over": game.step_over, "initials": game.step_initials,
         "scores": game.step_scores}[game.state](DT)


def end_game(score, two=False, skipped=False):
    """Play a game that ends with this score, up to its game-over screen."""
    game.new_game(two)
    game.g.score = score
    game.g.skipped = skipped
    game.g.overDelay = DT / 2
    frame()
    assert game.state == "over"


def press_fire():
    frame(30)               # the game-over screen ignores presses for a moment
    frame(70)
    frame(hits={"fire"})


def test_a_one_player_high_score_gets_initials_then_the_table(scores):
    end_game(1234)
    assert game.g.newHi and game.g.ranked
    assert scores.best["easy"] == 1234           # the HUD's HI: saved as the game ends
    press_fire()
    assert game.state == "initials"
    frame(40)                                    # past the screen's first moments
    frame(hits={"up"})                           # B
    frame(hits={"right"}); frame(hits={"down"})  # the stick to the next letter, then Z
    frame(hits={"fire"})                         # A: on to the last letter
    assert game.state == "initials"
    assert scores.tables["easy"] == []           # nothing saved before the last letter
    assert scores.posted == []
    frame(hits={"fire"})
    assert game.state == "scores" and game.new_rank == 0
    assert scores.tables["easy"] == [Entry("BZA", 1234, game.g.wave)]
    assert scores.posted == [(game.GAME_ID, "easy", 1234, "BZA")]
    frame(hits={"fire"})                          # too soon: the table stays a moment
    assert game.state == "scores"
    frame(60)
    frame(hits={"fire"})
    assert game.state == "title"


def test_the_initials_ignore_mashed_fire_at_first(scores):
    end_game(500)
    press_fire()
    for _ in range(10):
        frame(hits={"fire"}); frame()
    assert game.state == "initials" and game.entry.pos == 0


def test_a_held_stick_runs_through_the_letters(scores):
    end_game(500)
    press_fire()
    frame(40)
    frame(hits={"up"})
    assert game.entry.name == "BAA"
    frame(60, held={"up"})                       # a second held: B, then repeating
    assert game.entry.letters[0] > 3
    k = game.entry.letters[0]
    frame(30)                                    # let go: it stops
    assert game.entry.letters[0] == k


def test_each_mode_has_its_own_table(scores, monkeypatch):
    monkeypatch.setattr(game, "mode", "rush")
    end_game(800)
    press_fire()
    frame(40)
    for _ in range(3): frame(hits={"fire"})
    assert scores.tables["rush"][0].score == 800 and scores.tables["easy"] == []
    assert scores.posted[0][1] == "rush"


def test_a_score_off_the_table_shows_it_without_initials(scores):
    for i in range(SLOTS):
        scores.add("easy", "TOP", 10000 + i, 9)
    end_game(300)
    assert not game.g.ranked and not game.g.newHi
    press_fire()
    assert game.state == "scores" and game.new_rank is None
    assert len(scores.tables["easy"]) == SLOTS and scores.posted == []
    frame(int(game.SCORES_TIME / DT) + 2)        # nobody presses: back to the title
    assert game.state == "title"


def test_a_co_op_game_keeps_its_best_but_skips_the_table(scores):
    end_game(5000, two=True)
    assert game.g.newHi and not game.g.ranked
    assert scores.best["easy"] == 5000
    press_fire()
    assert game.state == "title"
    assert scores.tables["easy"] == [] and scores.posted == []


def test_a_skipped_boss_game_counts_for_nothing(scores):
    end_game(5000, skipped=True)
    assert not game.g.newHi and not game.g.ranked
    press_fire()
    assert game.state == "title"
    assert scores.best["easy"] == 0 and scores.tables["easy"] == []


def test_select_on_the_game_over_screen_still_offers_the_initials(scores):
    end_game(700)
    frame(select=True)
    assert game.state == "initials"


def test_leaving_mid_entry_keeps_the_score(scores, monkeypatch):
    """Start + Select (or the idle exit) during the initials: what is
    entered so far goes into the table."""
    end_game(900)
    press_fire()
    frame(40)
    frame(hits={"up"})
    monkeypatch.setattr(game.runtime, "is_browser", lambda: False)
    assert asyncio.run(game._leave())
    assert scores.tables["easy"] == [Entry("BAA", 900, game.g.wave)]
    assert game.entry is None


def test_the_initials_and_the_table_draw(scores, monkeypatch):
    """Both screens render on pad and keyboard hints (dummy video driver)."""
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    from arqade_common.input import KEYBOARD, PAD, LastDevice

    pygame.init()
    pygame.display.set_mode((1, 1))
    S = pygame.Surface((game.W, game.H))
    scores.add("easy", "TOP", 9000, 8)
    end_game(1234)
    press_fire()
    frame(40)
    frame(hits={"up"})
    for dev in (PAD, KEYBOARD):
        game.inp.devices = LastDevice(dev)
        game.inp.devices._devices.update(p1=dev, p2=dev)
        game.draw_initials(S)
    assert "LETTER" in game.entry_hint()
    for _ in range(3): frame(hits={"fire"})
    assert game.state == "scores" and game.new_rank == 1
    game.draw_scores(S)
    game.scores_t = 1.0
    game.draw_scores(S)
