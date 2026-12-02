import random

from christmas_surprise import config, room
from christmas_surprise.controls import PadInput
from christmas_surprise.night import CAUGHT, CLEARED, DAWN, OVER, PLAY, Night, presents_for, time_for
from christmas_surprise.robert import GLANCE, LOOK

DT = 1 / 60
IDLE = PadInput()


def night(n=1, players=("p1",), lives=3, seed=0):
    return Night(n, players, random.Random(seed), lives=lives, score=0)


def force(robert, state):
    robert.state, robert.t = state, config.GRACE


def test_presents_and_time_grow_each_night():
    assert len(presents_for(1, random.Random(0))) == 3 and len(presents_for(4, random.Random(0))) == 6
    assert time_for(1) == config.NIGHT1_TIME and time_for(2) == config.NIGHT1_TIME + config.NIGHT_TIME_STEP
    assert set(presents_for(4, random.Random(0))) == set(room.DELIVERY)


def test_pick_up_carry_and_deliver_scores():
    n = night()
    s = n.santas["p1"]
    target = n.sack[0]
    assert ("pickup", "p1") in n.update(DT, {"p1": PadInput(a=True)})
    assert s.carrying == target and n.presents_left == 3
    s.x = room.DELIVERY[target].center
    ev = n.update(DT, {"p1": PadInput(a=True)})
    assert ("deliver", "p1", target) in ev and s.carrying is None
    assert n.score == config.PRESENT_POINTS + config.RISK_BONUS.get(target, 0)


def test_a_at_the_wrong_spot_does_nothing_and_a_at_the_sack_puts_back():
    n = night()
    s = n.santas["p1"]
    n.update(DT, {"p1": PadInput(a=True)})
    first = s.carrying
    s.x = room.SQUEAKY.center
    assert n.update(DT, {"p1": PadInput(a=True)}) == [] and s.carrying == first
    s.x = room.SACK.center
    assert ("putback", "p1") in n.update(DT, {"p1": PadInput(a=True)}) and n.sack[0] == first


def test_moving_in_a_glance_is_caught_and_freezing_is_not():
    n = night()
    force(n.robert, GLANCE)
    n.update(DT, {"p1": IDLE})
    assert n.state == PLAY
    ev = n.update(DT, {"p1": PadInput(dx=-1)})
    assert ("caught", "p1") in ev and n.state == CAUGHT and n.lives == 2


def test_the_grace_frames_dont_catch():
    n = night()
    n.robert.state, n.robert.t = GLANCE, 0.0
    n.update(DT, {"p1": PadInput(dx=-1)})
    assert n.state == PLAY


def test_in_a_look_the_open_is_caught_and_hidden_is_safe():
    n = night(players=("p1", "p2"))
    a, b = n.santas["p1"], n.santas["p2"]
    a.x, b.x = room.HIDING[0].center, room.SQUEAKY.center
    n.update(DT, {"p1": PadInput(up=True), "p2": IDLE})
    force(n.robert, LOOK)
    ev = n.update(DT, {"p1": IDLE, "p2": IDLE})
    assert ("caught", "p2") in ev and ("caught", "p1") not in ev and n.lives == 2


def test_after_the_panel_santa_goes_up_the_chimney_with_his_present_back_in_the_sack():
    n = night()
    s = n.santas["p1"]
    n.update(DT, {"p1": PadInput(a=True)})
    carried = s.carrying
    force(n.robert, GLANCE)
    n.update(DT, {"p1": PadInput(dx=-1)})
    ev = []
    for _ in range(round(config.CAUGHT_PANEL / DT) + 2):
        ev += n.update(DT, {"p1": IDLE})
    assert ("chimney", "p1") in ev and n.state == PLAY and not s.in_room
    assert n.sack[0] == carried and n.robert.state == "asleep"


def test_the_last_life_ends_the_game():
    n = night(lives=1)
    force(n.robert, GLANCE)
    n.update(DT, {"p1": PadInput(dx=-1)})
    ev = []
    for _ in range(round(config.CAUGHT_PANEL / DT) + 2):
        ev += n.update(DT, {"p1": IDLE})
    assert n.state == OVER and ("over",) in ev


def test_dawn_costs_a_life():
    n = night()
    n.time_left = DT / 2
    assert ("dawn",) in n.update(DT, {"p1": IDLE}) and n.state == DAWN and n.lives == 2


def test_the_squeaky_board_wakes_robert_from_night_three():
    for number, expect in ((2, False), (3, True)):
        n = night(n=number)
        s = n.santas["p1"]
        s.x = room.SQUEAKY.x1 + 2
        ev = n.update(0.1, {"p1": PadInput(dx=-1)})
        assert (("squeak",) in ev) == expect
        assert (n.robert.state == "warning") == expect


def test_clearing_the_night_adds_the_time_bonus():
    n = night()
    s = n.santas["p1"]
    for _ in range(3):
        n.update(DT, {"p1": PadInput(a=True)})  # at the sack: pick up
        s.x = room.DELIVERY[s.carrying].center
        n.update(DT, {"p1": PadInput(a=True)})
        s.x = room.SACK.center
    assert n.state == CLEARED
    assert n.time_bonus == config.TIME_BONUS_PER_SECOND * int(n.time_left)


def test_a_diagonal_held_while_hidden_under_a_look_is_not_caught():
    n = night()
    n.santas["p1"].x = room.HIDING[0].center
    n.update(DT, {"p1": PadInput(up=True)})
    force(n.robert, LOOK)
    for _ in range(10):
        n.update(DT, {"p1": PadInput(dx=1, up=True)})
    assert n.state == PLAY and n.lives == 3
