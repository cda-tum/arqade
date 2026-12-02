from christmas_surprise.robert import GLANCE, LOOK
from christmas_surprise.tutorial import DEMO_LOOP, Demo

DT = 1 / 60


def test_the_demo_shows_a_glance_freeze_then_a_look_and_hide_without_a_catch():
    d = Demo()
    seen, hidden_in_look = set(), False
    for _ in range(round(DEMO_LOOP / DT) - 1):
        d.update(DT)
        seen.add(d.night.robert.state)
        if d.night.robert.state == LOOK and d.night.santas["p1"].hidden_in:
            hidden_in_look = True
        assert d.night.state == "play"
    assert GLANCE in seen and LOOK in seen and hidden_in_look


def test_the_demo_loops():
    d = Demo()
    for _ in range(round(DEMO_LOOP / DT) + 5):
        d.update(DT)
    assert d.t < 1.0
