import math

from shredinger import config
from shredinger.course import DROP, KICKER, OBSTACLES, ORB, RAIL, TREE, Course, Thing, generate


def test_the_same_seed_lays_out_the_same_run():
    a, b = generate(42), generate(42)
    assert [(t.kind, round(t.x, 3), round(t.y, 3)) for t in a.things] == \
           [(t.kind, round(t.x, 3), round(t.y, 3)) for t in b.things]
    assert [(t.kind, t.x) for t in generate(43).things] != [(t.kind, t.x) for t in a.things]


def test_every_run_has_every_kind_of_feature():
    for seed in range(5):
        kinds = {t.kind for t in generate(seed).things if not t.decor}
        assert {KICKER, RAIL, DROP, ORB, TREE} <= kinds
        assert any(t.kind == KICKER and t.quantum for t in generate(seed).things)


def test_between_finds_everything_overlapping_a_band():
    course = generate(7)
    for y0 in (300, 2000, 9000):
        found = {t.uid for t in course.between(y0, y0 + 100)}
        expected = {t.uid for t in course.things if t.bottom >= y0 and t.top <= y0 + 100}
        assert found == expected


def test_the_start_and_the_finish_are_open():
    course = generate(3)
    for t in course.things:
        if t.kind in OBSTACLES and not t.decor:
            assert not (config.START_Y - 100 < t.y < config.START_Y + 200)
            assert not (course.finish_y - 280 < t.y < course.finish_y + 100)


def test_landings_below_kickers_are_kept_clear():
    for seed in range(5):
        course = generate(seed)
        kickers = [t for t in course.things if t.kind == KICKER]
        trunks = [t for t in course.things if t.kind in OBSTACLES and not t.decor]
        for k in kickers:
            for t in trunks:
                if k.y < t.y < k.y + 150:
                    assert abs(t.x - k.x) > 50, (seed, k, t)


def test_obstacles_stay_on_the_slope_and_the_forest_beside_it_is_decor():
    course = generate(9)
    for t in course.things:
        if t.kind in OBSTACLES and not t.decor:
            assert config.SLOPE_LEFT - 10 < t.x < config.SLOPE_RIGHT + 10
        if t.decor:
            assert t.x < config.SLOPE_LEFT or t.x > config.SLOPE_RIGHT


def test_rail_geometry():
    rail = Thing(RAIL, 100, 100, x1=100, y1=200)
    assert rail.rail_length == 100
    assert rail.rail_angle == 0
    t, d = rail.rail_point(103, 150)
    assert math.isclose(t, 0.5) and math.isclose(d, 3)
    course = Course([rail])
    assert course.between(150, 160) == [rail]
