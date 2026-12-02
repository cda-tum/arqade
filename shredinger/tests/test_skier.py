import math
import random

import pytest

from shredinger import config
from shredinger.skier import (
    AIR, CRASH, RIDE, Controls, Skier, landing_probability, rotations, trick_name, trick_points,
)

DT = 1 / 60


def skier(**kw) -> Skier:
    s = Skier("p1", "P1", (40, 110, 235), True, 320.0, 200.0)
    for k, v in kw.items():
        setattr(s, k, v)
    return s


def run(s: Skier, seconds: float, c: Controls = Controls()) -> None:
    for _ in range(round(seconds / DT)):
        s.update(DT, c)


# --- Born's rule for landings --------------------------------------------------------------

@pytest.mark.parametrize("spin,flip,p", [
    (0, 0, 1.0), (180, 0, 1.0), (360, 0, 1.0), (-540, 0, 1.0), (0, 360, 1.0), (720, 720, 1.0),
    (90, 0, 0.0), (270, 0, 0.0), (0, 180, 0.0),
    (45, 0, 0.5), (0, 90, 0.5), (45, 90, 0.25),
])
def test_landing_probability_is_the_qubits_cos_squared(spin, flip, p):
    assert landing_probability(spin, flip) == pytest.approx(p, abs=1e-9)


def test_a_few_degrees_off_still_counts_as_square():
    assert landing_probability(180 + config.CLEAN_SPIN - 0.1, 0) == 1.0
    assert landing_probability(0, 360 - config.CLEAN_FLIP + 0.1) == 1.0
    assert landing_probability(180 + config.CLEAN_SPIN + 1, 0) < 1.0


def test_rotations_and_names():
    assert rotations(360, 0) == (2, 0)
    assert rotations(-540, 360) == (3, 1)
    assert rotations(170, 350) == (1, 1)   # what was finished after being rounded to square
    assert trick_name(2, 0, False) == "360"
    assert trick_name(3, 1, True) == "540 BACKFLIP GRAB"
    assert trick_name(0, 0, False) == "AIR"


def test_bigger_tricks_score_more_and_both_axes_get_a_bonus():
    assert trick_points(2, 0, 0, 0, False) > trick_points(1, 0, 0, 0, False) > 0
    both = trick_points(2, 1, 0, 0, False)
    assert both == round((config.SPIN_POINTS[2] + config.FLIP_POINTS[1]) * config.BOTH_AXES_BONUS / 10) * 10
    assert trick_points(0, 0, 0.1, 0, False) == 0   # too short a grab


# --- on the snow --------------------------------------------------------------------------

def test_straight_down_settles_at_gravity_over_drag_and_tucking_is_faster():
    plain, tuck, brake = skier(speed=50.0), skier(speed=50.0), skier(speed=50.0)
    run(plain, 8)
    run(tuck, 8, Controls(lean=1.0))
    run(brake, 8, Controls(lean=-1.0))
    assert plain.speed == pytest.approx(config.GRAVITY / config.DRAG, rel=0.02)
    assert tuck.speed > plain.speed > brake.speed


def test_the_stick_carves_across_the_slope_and_slows_the_skier():
    s = skier(speed=200.0)
    x0 = s.x
    run(s, 1.0, Controls(steer=1.0))
    assert s.heading == pytest.approx(config.MAX_HEADING)
    assert s.x > x0 + 50
    assert s.speed < 200.0


def test_a_held_carve_crosses_the_slope_briskly():
    s = skier(speed=50.0)
    run(s, 8, Controls(steer=1.0))
    sideways = s.speed * math.sin(math.radians(s.heading))
    downhill = s.speed * math.cos(math.radians(s.heading))
    assert sideways > 130.0      # the whole slope in about four seconds
    assert downhill < config.GRAVITY / config.DRAG / 2   # but it costs progress downhill


def test_a_tap_of_a_hops_but_doesnt_spin_until_it_is_pressed_again():
    s = skier(speed=150.0)
    s.update(DT, Controls(spin=True))
    assert s.state == AIR and s.takeoff == "hop"
    run(s, 0.15, Controls(spin=True))      # still holding the A that hopped
    assert s.spin == 0.0
    s.update(DT, Controls())
    run(s, 0.1, Controls(spin=True))        # a fresh press spins
    assert abs(s.spin) > 0


def test_a_released_spin_finishes_its_half_turn():
    s = skier(speed=150.0)
    s.launch(400.0, "kicker")
    run(s, 0.1, Controls(spin=True))         # 72 degrees
    run(s, 0.5)                              # let go: it rounds up to 180, no further
    assert abs(s.spin) == pytest.approx(180.0)


def test_a_released_flip_finishes_the_whole_flip():
    s = skier(speed=150.0)
    s.launch(400.0, "kicker")
    run(s, 0.2, Controls(flip=True))
    run(s, 1.0)
    assert s.flip == pytest.approx(360.0)


def test_the_stick_picks_which_way_a_spin_goes():
    s = skier(speed=150.0)
    s.launch(400.0, "kicker")
    run(s, 0.1, Controls(spin=True, steer=-1.0))
    assert s.spin < 0


def test_a_square_landing_banks_the_trick_and_builds_the_combo():
    s = skier(speed=150.0)
    s.launch(300.0, "kicker")
    s.spin = 360.0
    s.z, s.vz = 0.0, -10.0
    assert s.land(random.Random(1))
    assert s.state == RIDE
    trick = [e for e in s.events if e[0] == "trick"]
    assert trick and trick[0][2] == "360" and s.combo == 1 and s.score > 0
    assert not [e for e in s.events if e[0] == "measure"]   # nothing to measure


def test_a_crooked_landing_is_measured_and_lands_with_its_probability():
    rng = random.Random(4)
    landed = 0
    for _ in range(2000):
        s = skier(speed=150.0)
        s.launch(300.0, "kicker")
        s.spin = 45.0 + 180.0      # halfway between square and sideways: p = 0.5
        landed += s.land(rng)
        assert any(e[0] == "measure" for e in s.events)
    assert landed / 2000 == pytest.approx(0.5, abs=0.04)


def test_a_lucky_landing_scores_extra():
    s = skier(speed=150.0)
    s.launch(300.0, "kicker")
    s.spin = 360.0 + 60.0          # p = cos^2(60) = 0.25
    rng = random.Random(0)
    while not s.land(rng):
        s = skier(speed=150.0)
        s.launch(300.0, "kicker")
        s.spin = 420.0
    trick = next(e for e in s.events if e[0] == "trick")
    assert trick[5] == pytest.approx(2.0 - 0.25)


def test_a_crash_lasts_crash_time_then_the_skier_blinks_safe():
    s = skier(speed=200.0)
    s.crash("hit")
    assert s.state == CRASH and s.combo == 0
    run(s, config.CRASH_TIME + DT)
    assert s.state == RIDE and s.safe_t > 0


def test_in_superposition_each_branch_is_measured_on_its_own():
    rng = random.Random(9)
    held = 0
    for _ in range(2000):
        s = skier(speed=150.0)
        s.split_up()
        s.split = config.SPLIT
        s.launch(300.0, "kicker")
        s.spin = 225.0              # p = 0.5 per branch: 1 - 0.25 = 0.75 that one holds
        held += s.land(rng)
    assert held / 2000 == pytest.approx(0.75, abs=0.04)


def test_superposition_collapses_by_itself_after_a_while_on_the_snow():
    s = skier(speed=150.0)
    s.split_up()
    run(s, config.SUPER_TIME + 0.1)
    assert not s.superposed
    assert any(e[0] == "collapse" and e[2] == "time" for e in s.events)


def test_tunnelling_costs_a_charge_and_lasts_tunnel_time():
    s = skier(speed=150.0, charges=1)
    s.update(DT, Controls(tunnel=True))
    assert s.charges == 0 and s.tunnel_t > 0
    run(s, config.TUNNEL_TIME)
    assert s.tunnel_t == 0
    s.update(DT, Controls())
    s.update(DT, Controls(tunnel=True))
    assert s.tunnel_t == 0          # no charges left


def test_time_to_land_matches_the_flight():
    s = skier(speed=150.0)
    s.launch(200.0, "kicker")
    predicted = s.time_to_land()
    t = 0.0
    while s.z > 0 or s.vz > 0:
        s.update(DT, Controls())
        t += DT
    assert t == pytest.approx(predicted, abs=2 * DT)
    assert predicted == pytest.approx(2 * 200.0 / config.AIR_GRAVITY, abs=0.01)
    assert math.isfinite(predicted)
