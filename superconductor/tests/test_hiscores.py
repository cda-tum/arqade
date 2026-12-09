import json
import os
from pathlib import Path

import pygame
import pytest

from superconductor import config
from superconductor.hiscores import OLD_NAME, Hiscores, NameEntry, Table, mode_id
from superconductor.lattice import LAYOUTS

DT = 1 / 60


# ---------------------------------------------------------------- the table
def test_table_keeps_the_top_ten_best_first():
    t = Table()
    for s in (300, 100, 500, 200, 400, 50, 600, 700, 800, 900):
        assert t.add("ABC", s, 3) >= 0
    assert [e.score for e in t.entries] == [900, 800, 700, 600, 500, 400, 300, 200, 100, 50]
    assert t.best == 900
    assert not t.qualifies(50) and not t.qualifies(10)
    assert t.add("LOW", 10, 1) == -1
    assert t.add("NEW", 450, 1) == 5
    assert len(t.entries) == config.HISCORE_SLOTS and t.entries[-1].score == 100


def test_equal_scores_go_below_and_zero_never_counts():
    t = Table()
    t.add("AAA", 200, 1)
    assert t.add("BBB", 200, 1) == 1
    assert not t.qualifies(0) and t.add("CCC", 0, 0) == -1


def test_mode_ids_match_game_json():
    path = Path(__file__).parent.parent / "game.json"
    tables = json.loads(path.read_text())["scores"]
    assert [s["mode"] for s in tables] == [mode_id(k) for k in LAYOUTS]
    assert [s["label"] for s in tables] == ["Square", "Brick", "Bottleneck", "Distributed"]
    assert all(s["order"] == "desc" and s["format"] == "points" for s in tables)


# ---------------------------------------------------------------- the file
def test_tables_and_coop_bests_survive_a_restart(tmp_path):
    path = tmp_path / "hi.json"
    h = Hiscores(path)
    assert h.add("brick", "XYZ", 1234, 9) == 0
    assert h.record_coop("square", 800)
    assert not h.record_coop("square", 700)
    again = Hiscores(path)
    assert [(e.name, e.score, e.gates) for e in again.tables["brick"].entries] == [("XYZ", 1234, 9)]
    assert again.best("single", "brick") == 1234
    assert again.best("coop", "square") == 800
    assert again.best("single", "square") == 0
    assert again.best("versus", "brick") == 0


def test_old_best_scores_carry_over(tmp_path):
    path = tmp_path / "hi.json"
    path.write_text(json.dumps({"single-square": 2500, "coop-brick": 900, "single-brick": 0}))
    h = Hiscores(path)
    assert [(e.name, e.score) for e in h.tables["square"].entries] == [(OLD_NAME, 2500)]
    assert h.tables["brick"].entries == []
    assert h.best("coop", "brick") == 900


@pytest.mark.parametrize("content", ["", "not json", "[1, 2]", '{"single-square": [{"name": "A"}, 7, null]}'])
def test_a_broken_file_is_empty_tables(tmp_path, content):
    path = tmp_path / "hi.json"
    path.write_text(content)
    h = Hiscores(path)
    assert all(not t.entries for t in h.tables.values())
    assert h.add("square", "ABC", 10, 1) == 0  # and saving over it works


def test_a_failed_save_is_ignored(tmp_path):
    h = Hiscores(tmp_path / "missing-dir" / "hi.json")
    assert h.add("square", "ABC", 10, 1) == 0
    assert h.record_coop("square", 10)


# ---------------------------------------------------------------- initials
def test_name_entry_letters_cursor_and_done():
    e = NameEntry(100, 2)
    assert e.name == "AAA"
    e.update(0, -1, False, False)  # stick up: next letter
    assert e.name == "BAA"
    e.update(0, 1, False, False)
    e.update(0, 1, False, False)  # down wraps round to Z
    assert e.name == "ZAA"
    e.update(0, 0, True, False)  # A: on to the next letter
    e.update(0, -1, False, False)
    assert e.name == "ZBA" and e.pos == 1
    e.update(0, 0, False, True)  # B: back a letter
    assert e.pos == 0
    e.update(1, 0, False, False)
    e.update(1, 0, False, False)
    e.update(1, 0, False, False)  # the cursor stops at the last letter
    assert e.pos == 2 and not e.done
    e.update(0, 0, True, False)  # A on the last letter finishes
    assert e.done


def test_name_entry_finish_takes_the_letters_as_they_are():
    e = NameEntry(100, 2)
    e.update(0, -1, False, False)
    e.finish()
    assert e.done and e.name == "BAA"


# ---------------------------------------------------------------- the game's flow
@pytest.fixture
def game(tmp_path, monkeypatch):
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    from superconductor import game as game_mod

    monkeypatch.setattr(config, "HISCORE_FILE", tmp_path / "hiscores.json")
    posted = []
    monkeypatch.setattr(game_mod.web, "post_score", lambda *a: posted.append(a))
    g = game_mod.Game(False, "320x180", False)
    g.posted = posted
    yield g
    pygame.quit()


def frame(g, *, confirm=False, back=False, hit=None, move=None):
    """One frame of the current state's update, with these inputs."""
    inp = g.inp
    inp.update(DT)
    inp.confirm = inp.pause = confirm
    inp.back = back
    if hit:
        inp.pressed["p1"].add(hit)
    if move:
        inp.move["p1"] = move
    g.t += DT
    g.state_t += DT
    getattr(g, f"update_{g.state}")(DT)
    inp.end_frame()


def game_over(g, mode, kind, score, gates=5):
    g.mode, g.lattice_kind = mode, kind
    g.start_game()
    g.set_state("play")
    for v in g.views:
        v.board.score, v.board.gates, v.board.lives = score, gates, 0
    frame(g)  # update_play sees every chip over
    assert g.state == "over"


def leave_over(g):
    g.state_t = config.OVER_LOCK + 0.1
    frame(g, hit="next")


def wait(g, seconds):
    for _ in range(int(seconds / DT) + 1):
        frame(g)


def test_a_table_score_goes_initials_then_table_then_title(game):
    game_over(game, "single", "brick", 1500, 12)
    assert game.new_best and game.final_rank == 0
    leave_over(game)
    assert game.state == "initials"
    frame(game, hit="next")  # the grace time: A does nothing yet
    assert game.name_entry.pos == 0
    wait(game, 0.3)
    frame(game, move="up")  # B
    frame(game, hit="next")
    frame(game, move="up")
    frame(game, move="up")  # C
    frame(game, hit="next")
    frame(game, hit="next")  # done on the last letter: BCA
    assert game.state == "hiscores" and game.new_rank == 0
    entry = game.hiscores.tables["brick"].entries[0]
    assert (entry.name, entry.score, entry.gates) == ("BCA", 1500, 12)
    assert game.posted == [("superconductor", "single-brick", 1500, "BCA")]
    assert Hiscores(config.HISCORE_FILE).best("single", "brick") == 1500  # saved
    frame(game, hit="next")  # too soon after the initials' A
    assert game.state == "hiscores"
    wait(game, config.HISCORES_LOCK)
    frame(game, hit="next")
    assert game.state == "title"


def test_start_takes_the_initials_as_they_stand(game):
    game_over(game, "single", "square", 700)
    leave_over(game)
    wait(game, 0.3)
    frame(game, move="up")
    frame(game, confirm=True)
    assert game.state == "hiscores"
    assert game.hiscores.tables["square"].entries[0].name == "BAA"


def test_a_score_off_the_table_goes_straight_to_the_table(game):
    for i in range(config.HISCORE_SLOTS):
        game.hiscores.add("square", "AAA", 1000 + i, 1)
    game_over(game, "single", "square", 999)
    assert game.final_rank == -1 and not game.new_best
    leave_over(game)
    assert game.state == "hiscores" and game.new_rank is None
    wait(game, config.HISCORES_TIME)  # and it goes back to the title by itself
    assert game.state == "title"
    assert game.posted == []


def test_leaving_mid_initials_still_saves_them(game):
    game_over(game, "single", "distributed", 400)
    leave_over(game)
    wait(game, 0.3)
    frame(game, move="down")
    game.to_menu()  # what the browser's quit and the idle exit come to
    assert game.hiscores.tables["distributed"].entries[0].name == "ZAA"
    assert game.posted == [("superconductor", "single-distributed", 400, "ZAA")]
    game.to_menu()
    assert len(game.hiscores.tables["distributed"].entries) == 1  # only once


def test_a_lower_score_that_still_makes_the_table(game):
    game.hiscores.add("bottleneck", "TOP", 5000, 30)
    game_over(game, "single", "bottleneck", 300)
    assert game.final_rank == 1 and not game.new_best
    assert game.best() == 5000


@pytest.mark.parametrize("mode", ["coop", "versus"])
def test_coop_and_versus_skip_the_tables(game, mode):
    game_over(game, mode, "square", 900)
    leave_over(game)
    assert game.state == "title"
    assert game.hiscores.tables["square"].entries == []
    assert game.posted == []
    assert game.hiscores.best("coop", "square") == (900 if mode == "coop" else 0)


def test_coop_best_still_works(game):
    game_over(game, "coop", "brick", 600)
    assert game.new_best
    game_over(game, "coop", "brick", 500)
    assert not game.new_best and game.best() == 600


def test_select_on_game_over_still_goes_through_the_initials(game):
    game_over(game, "single", "square", 250)
    frame(game, back=True)
    assert game.state == "initials"


def test_initials_and_table_draw(game):
    surf = pygame.Surface((config.INTERNAL_WIDTH, config.INTERNAL_HEIGHT))
    game.hiscores.add("square", "OLD", 2000, 3)
    game_over(game, "single", "square", 900)
    game.draw_over(surf)
    leave_over(game)
    game.draw_initials(surf)
    wait(game, 0.3)
    frame(game, confirm=True)
    game.draw_hiscores(surf)
    game.lattice_kind = "brick"
    game.draw_hiscores(surf)  # an empty table


def _record_board_calls(g, monkeypatch):
    """Swap the boards' input methods for spies: [(player, method, arg), ...]."""
    calls = []
    for v in g.views:
        for name in ("move", "select", "other_end", "undo"):
            monkeypatch.setattr(v.board, name, lambda p, *a, _n=name: calls.append((p, _n, *a)))
    return calls


def p2_frame(g, *, hit=None, move=None):
    """One play frame with only P2's controls used: the arrows, or the right pad."""
    inp = g.inp
    inp.update(DT)
    if hit:
        inp.pressed["p2"].add(hit)
    if move:
        inp.move["p2"] = move
    g.update_play(DT)
    inp.end_frame()


def test_alone_player_2s_controls_route_the_one_cursor(game, monkeypatch):
    """The HOW TO PLAY card and the hints show the controls of whoever pressed
    something last, so the arrows (or the right pad) must work solo too."""
    game.mode = "single"
    game.start_game()
    game.set_state("play")
    calls = _record_board_calls(game, monkeypatch)
    p2_frame(game, move="right")
    for action in ("next", "prev", "other", "undo"):
        p2_frame(game, hit=action)
    assert calls == [("p1", "move", "right"), ("p1", "select", 1), ("p1", "select", -1),
                     ("p1", "other_end"), ("p1", "undo")]


@pytest.mark.parametrize("mode", ["coop", "versus"])
def test_with_two_players_each_keeps_their_own_cursor(game, monkeypatch, mode):
    game.mode = mode
    game.start_game()
    game.set_state("play")
    calls = _record_board_calls(game, monkeypatch)
    p2_frame(game, move="up", hit="next")
    assert calls == [("p2", "move", "up"), ("p2", "select", 1)]
