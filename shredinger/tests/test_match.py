import random

from shredinger import config
from shredinger.controls import FrameInput
from shredinger.hiscores import Hiscores
from shredinger.match import (
    HISCORES, NAME_ENTRY, PAUSE_ITEMS, PLAY, RESULTS, ROW_BOTS, ROW_LEVEL, ROW_PLAYERS, ROW_QUIT, ROW_START,
    TITLE, TITLE_ROWS, TUTORIAL, Match,
)
from shredinger.race import DONE
from shredinger.skier import Controls

DT = 1 / 60


def frame(**kw) -> FrameInput:
    f = FrameInput()
    for p in ("p1", "p2"):
        f.nav[p] = (0, 0)
        f.confirms[p] = f.backs[p] = f.pauses[p] = f.starts[p] = False
        f.skiing[p] = Controls()
    for k, v in kw.items():
        setattr(f, k, v)
    return f


def press(button: str, player: str = "p1") -> FrameInput:
    f = frame(any_button=True, activity=True)
    if button == "a":
        f.confirms[player] = True
    elif button == "start":
        f.confirms[player] = f.starts[player] = f.pauses[player] = True
    elif button == "b":
        f.backs[player] = True
    return f


def stick(dx: int = 0, dy: int = 0, player: str = "p1") -> FrameInput:
    f = frame(activity=True)
    f.nav[player] = (dx, dy)
    return f


def wait(m: Match, seconds: float, inp: FrameInput | None = None) -> None:
    for _ in range(round(seconds / DT)):
        m.update(DT, inp or frame())


def to_run(m: Match) -> None:
    m.update(DT, press("start"))
    wait(m, config.TUTORIAL_LOCK + 0.05)
    m.update(DT, press("a"))
    assert m.state == PLAY


def test_quit_is_the_last_row_and_a_on_it_quits_at_once():
    assert TITLE_ROWS[-1] == "QUIT"
    m = Match(random.Random(1))
    m.row = ROW_QUIT
    m.update(DT, press("a"))
    assert m.quit_requested


def test_start_begins_from_any_row_but_quit():
    for row in range(len(TITLE_ROWS)):
        m = Match(random.Random(1))
        m.row = row
        m.update(DT, press("start"))
        if row == ROW_QUIT:
            assert m.quit_requested and m.state == TITLE
        else:
            assert m.state == TUTORIAL and not m.quit_requested


def test_the_stick_sets_players_bots_and_level_and_a_cycles_them():
    m = Match(random.Random(1))
    m.row = ROW_PLAYERS
    m.update(DT, stick(dx=1))
    assert m.people == 2
    m.update(DT, frame())
    m.update(DT, stick(dx=1))
    assert m.people == config.MAX_PEOPLE   # clamped
    m.row = ROW_BOTS
    for _ in range(5):
        m.update(DT, stick(dx=-1))
        m.update(DT, frame())
    assert m.bots == 0
    m.row = ROW_LEVEL
    for expected in (1, 2, 0):
        m.update(DT, press("a"))
        m.update(DT, frame())
        assert m.level == expected
    m.update(DT, stick(dy=1))
    assert m.row == ROW_START


def test_one_person_gets_bots_by_default():
    m = Match(random.Random(1))
    assert m.people == 1 and m.bots >= 1


def test_the_card_ignores_early_presses_and_the_stick():
    m = Match(random.Random(1))
    m.update(DT, press("start"))
    assert m.state == TUTORIAL
    m.update(DT, press("a"))
    assert m.state == TUTORIAL           # too soon
    wait(m, config.TUTORIAL_LOCK + 0.05, stick(dx=1))
    assert m.state == TUTORIAL           # the stick never dismisses it
    m.update(DT, press("b"))
    assert m.state == PLAY


def test_the_run_has_the_title_field():
    m = Match(random.Random(1))
    m.people, m.bots, m.level = 2, 3, 2
    to_run(m)
    assert [s.label for s in m.race.skiers] == ["P1", "P2", "CPU1", "CPU2", "CPU3"]
    assert {d.level for d in m.drivers.values()} == {"BRUTAL"}


def test_start_pauses_b_resumes_and_quit_to_title_waits_for_release():
    m = Match(random.Random(1))
    to_run(m)
    m.update(DT, press("start"))
    assert m.paused
    t = m.race.t
    wait(m, 0.5)
    assert m.race.t == t                 # frozen
    m.update(DT, press("b"))
    assert not m.paused
    m.update(DT, press("start"))
    m.update(DT, stick(dy=1))
    m.update(DT, frame())
    m.update(DT, stick(dy=1))
    assert PAUSE_ITEMS[m.pause_row] == "QUIT TO TITLE"
    m.update(DT, press("a"))
    assert m.state == TITLE
    m.update(DT, press("a"))             # the A that picked it is still down: nothing starts
    assert m.state == TITLE
    m.update(DT, frame())
    m.update(DT, press("start"))
    assert m.state == TUTORIAL


def test_restart_skips_the_card_and_starts_the_same_run_afresh():
    m = Match(random.Random(1))
    to_run(m)
    course = m.course
    wait(m, 5)
    m.update(DT, press("start"))
    m.update(DT, stick(dy=1))
    assert PAUSE_ITEMS[m.pause_row] == "RESTART"
    m.update(DT, press("a"))
    assert m.state == PLAY and m.race.t < 0.1 and m.course is course


def test_after_the_run_results_then_initials_then_the_table():
    m = Match(random.Random(1), Hiscores(None))
    m.people, m.bots = 2, 0
    to_run(m)
    for s in m.race.skiers:
        s.y = s.prev_y = m.course.finish_y - 2
        s.speed = 200.0
    m.race.state, m.race.t = "run", 0.0
    while m.state == PLAY:
        m.update(DT, frame())
    assert m.state == RESULTS and m.race.state == DONE
    wait(m, config.RESULTS_LOCK + 0.05)
    m.update(DT, press("a"))
    assert m.state == NAME_ENTRY
    first = m.name_entry.player
    m.update(DT, press("a", "p2" if first == "p1" else "p1"))   # the other pad can't type for them
    assert m.name_entry.pos == 0
    for _ in range(3):
        m.update(DT, press("a", first))
    assert m.state == NAME_ENTRY and m.name_entry.player != first   # the second person's turn
    for _ in range(3):
        m.update(DT, press("a", m.name_entry.player))
    assert m.state == HISCORES and len(m.hiscores.entries) == 2
    wait(m, config.HISCORES_TIME + 0.1)
    assert m.state == TITLE


def test_the_title_demo_keeps_skiing():
    m = Match(random.Random(2))
    wait(m, 5)
    assert all(s.y > m.demo.course.start_y + 300 for s in m.demo.skiers)
