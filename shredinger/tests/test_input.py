import pytest
from arqade_common.input import PlayerState

from shredinger.input import AutoRepeat, analog, should_quit, skiing_controls


def test_analog_has_a_deadzone_and_reaches_full_at_the_edge():
    assert analog(0.1, 0.2) == 0.0
    assert analog(1.0, 0.2) == 1.0
    assert analog(-0.6, 0.2) == pytest.approx(-0.5)


def test_buttons_map_to_spin_flip_grab_tunnel():
    c = skiing_controls(PlayerState(frozenset({"a", "x"}), 0.9, -0.9))
    assert c.spin and c.grab and not c.flip and not c.tunnel
    assert c.steer > 0.8 and c.lean < -0.8          # stick up is a brake
    keys = skiing_controls(PlayerState(frozenset({"left", "down", "b", "y"})))
    assert keys.steer == -1.0 and keys.lean == 1.0 and keys.flip and keys.tunnel


def test_auto_repeat():
    r = AutoRepeat(delay=0.3, interval=0.1)
    assert r.update(0.016, 1) == 1
    assert r.update(0.2, 1) == 0
    assert r.update(0.2, 1) == 1
    assert r.update(0.016, 0) == 0


def test_quit_needs_start_and_select_on_one_pad():
    assert should_quit(p1_start=True, p1_select=True, p2_start=False, p2_select=False)
    assert not should_quit(p1_start=True, p1_select=False, p2_start=False, p2_select=True)
