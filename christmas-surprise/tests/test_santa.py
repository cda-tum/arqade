from christmas_surprise import config, room
from christmas_surprise.controls import PadInput
from christmas_surprise.santa import Santa

DT = 1 / 60


def test_walking_moves_at_walk_speed_and_stops_at_the_walls():
    s = Santa("p1", 600)
    s.update(1.0, PadInput(dx=-1))
    assert abs(s.x - (600 - config.WALK_SPEED)) < 1e-6 and s.moved and s.facing == -1
    s.update(10.0, PadInput(dx=-1))
    assert s.x == room.WALK_MIN
    s.update(DT, PadInput())
    assert not s.moved


def test_up_at_a_hiding_spot_hides_and_down_comes_out():
    spot = room.HIDING[0]
    s = Santa("p1", spot.center)
    assert s.update(DT, PadInput(up=True)) == ["hide"] and s.hidden_in == spot.name and s.moved
    s.update(DT, PadInput(up=True))
    assert not s.moved, "staying hidden is not moving"
    s.update(DT, PadInput(dx=1))
    assert s.hidden_in is None and s.moved and s.x == spot.center, "leaving doesn't step yet"


def test_up_in_the_open_does_nothing():
    s = Santa("p1", room.SQUEAKY.center)
    assert s.update(DT, PadInput(up=True)) == [] and s.hidden_in is None and not s.moved


def test_the_chimney_takes_santa_away_and_brings_him_back():
    s = Santa("p1", 500)
    s.carrying = "desk"
    s.send_up_chimney()
    assert not s.in_room and s.carrying is None and s.x == room.CHIMNEY_X
    s.update(config.RESPAWN_TIME - DT, PadInput(dx=-1))
    assert not s.in_room and s.x == room.CHIMNEY_X
    assert s.update(2 * DT, PadInput()) == ["back"] and s.in_room


def test_a_diagonal_held_while_hidden_stays_hidden():
    spot = room.HIDING[0]
    s = Santa("p1", spot.center)
    s.update(DT, PadInput(up=True))
    for _ in range(5):
        assert s.update(DT, PadInput(dx=1, up=True)) == []
        assert s.hidden_in == spot.name and not s.moved
