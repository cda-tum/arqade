import random

from christmas_surprise import config
from christmas_surprise.robert import ASLEEP, FAKE, GLANCE, LOOK, WARNING, Robert, plan_for

DT = 1 / 60


def run(robert, seconds):
    events = []
    for _ in range(round(seconds / DT)):
        events += robert.update(DT)
    return events


def test_plans_get_harder_each_night():
    p1, p3, p9 = plan_for(1), plan_for(3), plan_for(9)
    assert p1.warning == config.WARNING_START and p9.warning == config.WARNING_MIN
    assert p1.fake_chance == 0 and p3.fake_chance > 0
    assert p3.look_chance > p1.look_chance
    assert p3.asleep_max < p1.asleep_max and p9.asleep_min >= config.LOOK_COOLDOWN


def test_it_starts_asleep_and_warns_before_every_look():
    r = Robert(1, random.Random(0))
    assert r.state == ASLEEP
    events = run(r, 120)
    for i, e in enumerate(events):
        if e in ("glance", "look", "roll"):
            assert events[i - 1] == "stir"


def test_the_warning_lasts_the_nights_warning_time():
    r = Robert(1, random.Random(1))
    while r.state != WARNING:
        r.update(DT)
    t = 0.0
    while r.state == WARNING:
        r.update(DT)
        t += DT
    assert abs(t - plan_for(1).warning) < 2 * DT


def test_glance_and_look_last_their_times_then_he_sleeps():
    r = Robert(5, random.Random(2))
    seen = {}
    for _ in range(round(300 / DT)):
        before = r.state
        r.update(DT)
        if before in (GLANCE, LOOK) and r.state == ASLEEP:
            seen[before] = True
    assert seen.get(GLANCE) and seen.get(LOOK)


def test_catching_starts_after_the_grace():
    r = Robert(1, random.Random(3))
    while r.state not in (GLANCE, LOOK):
        r.update(DT)
    assert r.watching and not r.catching
    run(r, config.GRACE + DT)
    assert r.catching


def test_night_one_has_no_fakes_and_night_four_has_some():
    def kinds(night):
        r, out = Robert(night, random.Random(4)), []
        for _ in range(round(600 / DT)):
            before = r.state
            r.update(DT)
            if before == WARNING and r.state != WARNING:
                out.append(r.state)
        return out
    assert FAKE not in kinds(1)
    assert FAKE in kinds(4)


def test_a_look_never_follows_a_look_within_the_cooldown():
    r = Robert(9, random.Random(5))
    last_look_end, ok = None, True
    for _ in range(round(900 / DT)):
        before = r.state
        r.update(DT)
        if before == LOOK and r.state == ASLEEP:
            last_look_end = 0.0
        elif last_look_end is not None:
            last_look_end += DT
            if r.state == LOOK and before == WARNING and last_look_end < config.LOOK_COOLDOWN:
                ok = False
    assert ok


def test_the_squeaky_board_wakes_him_only_when_asleep():
    r = Robert(3, random.Random(6))
    assert r.wake() and r.state == WARNING
    assert not r.wake()


def test_the_same_seed_gives_the_same_night():
    a, b = Robert(2, random.Random(7)), Robert(2, random.Random(7))
    assert run(a, 60) == run(b, 60)


def test_sleep_resets_him():
    r = Robert(1, random.Random(8))
    while r.state != GLANCE and r.state != LOOK:
        r.update(DT)
    r.sleep()
    assert r.state == ASLEEP and not r.watching


def _in_look(seed=8):
    r = Robert(3, random.Random(seed))
    r.state, r.t = LOOK, 0.0
    return r


def test_wake_right_after_a_look_ends_by_itself_gives_a_glance():
    r = _in_look()
    run(r, config.LOOK_TIME + 0.1)
    assert r.state == ASLEEP
    r.next_kind = LOOK
    assert r.wake() and r.next_kind == GLANCE


def test_wake_right_after_a_catch_during_a_look_gives_a_glance():
    r = _in_look()
    r.sleep()  # Night does this after a catch
    r.next_kind = LOOK
    assert r.wake() and r.next_kind == GLANCE


def test_a_look_stays_a_look_after_the_cooldown():
    r = _in_look()
    r.sleep()
    r.asleep_for = 99.0
    run(r, config.LOOK_COOLDOWN + 0.1)
    r.next_kind = LOOK
    assert r.wake() and r.next_kind == LOOK
