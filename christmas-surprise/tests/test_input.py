from christmas_surprise.input import AutoRepeat, axis_sign, should_quit


def test_axis_sign_has_a_deadzone():
    assert axis_sign(-0.6, 0.5) == -1 and axis_sign(0.4, 0.5) == 0 and axis_sign(0.9, 0.5) == 1


def test_start_and_select_on_one_pad_quit():
    assert should_quit(p1_start=True, p1_select=True, p2_start=False, p2_select=False)
    assert not should_quit(p1_start=True, p1_select=False, p2_start=False, p2_select=True)


def test_auto_repeat_fires_once_then_after_the_delay():
    r = AutoRepeat(delay=0.3, interval=0.1)
    assert r.update(0.016, 1) == 1
    assert r.update(0.2, 1) == 0
    assert r.update(0.11, 1) == 1
    assert r.update(0.016, 0) == 0
