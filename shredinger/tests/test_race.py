import pytest

from shredinger import config
from shredinger.course import DROP, KICKER, ORB, RAIL, ROCK, TREE, Course, Thing
from shredinger.race import COUNTDOWN, DONE, RUN, Entrant, Race, lineup
from shredinger.skier import AIR, CRASH, RAIL as ON_RAIL, RIDE, Controls

DT = 1 / 60
P1 = Entrant("p1", "P1", config.PEOPLE_COLORS["p1"], True)


def race_on(*things, length=3000, entrants=(P1,), countdown=False, **kw) -> Race:
    return Race(Course(list(things), length=length), list(entrants), seed=1, countdown=countdown, **kw)


def place(race: Race, x: float, y: float, speed: float = 180.0):
    s = race.skiers[0]
    s.x, s.y, s.prev_y = x, y, y
    s.speed, s.heading = speed, 0.0
    race.cam = y - 100
    return s


def ski(race: Race, seconds: float, c: Controls = Controls()) -> list[tuple]:
    events = []
    for _ in range(round(seconds / DT)):
        events += race.update(DT, {"p1": c})
    return events


def kicker(x, y, size=2, quantum=False) -> Thing:
    w, h = config.KICKER_SIZE[size]
    return Thing(KICKER, x, y, size, w=w, h=h, quantum=quantum)


def test_lineup_people_first_in_their_colours_then_neutral_bots():
    field = lineup(2, 3, "TOUGH")
    assert [e.label for e in field] == ["P1", "P2", "CPU1", "CPU2", "CPU3"]
    assert field[0].color == config.PEOPLE_COLORS["p1"] and field[1].color == config.PEOPLE_COLORS["p2"]
    assert all(e.color in config.BOT_COLORS and e.level == "TOUGH" for e in field[2:])


def test_the_countdown_counts_then_goes():
    race = race_on(countdown=True)
    events = []
    while race.state == COUNTDOWN:
        events += race.update(DT, {})
    assert [e for e in events if e[0] in ("count", "go")] == [("count", 3), ("count", 2), ("count", 1), ("go",)]
    assert race.state == RUN


def test_a_kicker_launches_and_an_h_kicker_splits():
    race = race_on(kicker(320, 400), kicker(320, 900, quantum=True))
    s = place(race, 320, 360)
    ski(race, 0.3)
    assert s.state == AIR and s.takeoff == "kicker" and not s.superposed
    s.y = s.prev_y = 860
    race.cam = 760
    s.state, s.z, s.vz, s.heading = RIDE, 0.0, 0.0, 0.0
    ski(race, 0.3)
    assert s.state == AIR and s.superposed


def test_a_tree_that_hits_one_branch_measures_it_and_the_other_skis_on():
    race = race_on(Thing(TREE, 320 + config.SPLIT, 500, 1))
    s = place(race, 320, 440)
    s.split_up()
    s.split = config.SPLIT
    events = ski(race, 0.6)
    assert s.state == RIDE and not s.superposed
    assert s.x == pytest.approx(320 - config.SPLIT, abs=1)
    assert any(e[0] == "saved" for e in events)


def test_trees_in_front_of_both_branches_are_a_crash():
    race = race_on(Thing(TREE, 320 + config.SPLIT, 500, 2), Thing(TREE, 320 - config.SPLIT, 500, 2))
    s = place(race, 320, 440)
    s.split_up()
    s.split = config.SPLIT
    ski(race, 0.6)
    assert s.crashes == 1


def test_a_tree_is_a_crash_unless_you_tunnel_or_fly_over_it():
    race = race_on(Thing(TREE, 320, 500, 1))
    s = place(race, 320, 440)
    ski(race, 0.6)
    assert s.state == CRASH

    race = race_on(Thing(TREE, 320, 500, 1))
    s = place(race, 320, 470)
    s.charges = 1
    events = ski(race, 0.5, Controls(tunnel=True))
    assert s.crashes == 0 and any(e[0] == "tunnelled" for e in events)

    race = race_on(Thing(ROCK, 320, 500, 0))
    s = place(race, 320, 440)
    s.launch(150.0, "kicker")    # higher than a rock
    s.z = 20.0
    ski(race, 0.3)
    assert s.crashes == 0


def test_a_rail_is_ground_points_and_pops_you_off_its_end():
    race = race_on(Thing(RAIL, 320, 500, x1=320, y1=620))
    s = place(race, 320, 470)
    states = set()
    events = []
    for _ in range(90):
        events += race.update(DT, {"p1": Controls()})
        states.add(s.state)
    assert ON_RAIL in states
    trick = [e for e in events if e[0] == "trick" and e[2] == "RAIL"]
    assert trick and trick[0][3] > 0
    assert any(e[0] == "launch" and e[2] == "rail" for e in events)


def test_a_rail_coming_from_too_far_across_is_missed():
    race = race_on(Thing(RAIL, 300, 500, x1=300, y1=600))
    s = place(race, 250, 480)
    s.heading = 70.0
    ski(race, 0.5, Controls(steer=1.0))
    assert s.crashes == 0 and s.rail is None


def test_off_a_cliff_the_ground_drops_away():
    race = race_on(Thing(DROP, 200, 500, w=240, h=80))
    s = place(race, 320, 480)
    ski(race, 0.15)
    assert s.state == AIR and s.z > 60
    assert s.time_to_land() > 0.5


def test_an_orb_gives_a_tunnel_charge_once():
    race = race_on(Thing(ORB, 320, 500))
    s = place(race, 320, 470)
    s.charges = 0
    ski(race, 0.5)
    assert s.charges == 1
    assert race.course.things[0].taken


def test_falling_off_the_top_pulls_you_back_in_and_costs_the_combo():
    race = race_on()
    s = place(race, 320, 500)
    s.combo = 3
    race.cam = 600
    events = ski(race, DT)
    assert any(e[0] == "pulled" for e in events)
    assert s.y > race.cam and s.combo == 0 and s.safe_t > 0


def test_the_view_follows_the_leading_person_and_never_goes_back_up():
    race = race_on()
    s = place(race, 320, 400, speed=260.0)
    cams = []
    for _ in range(200):
        race.update(DT, {"p1": Controls(lean=1.0)})
        cams.append(race.cam)
        assert s.y - race.cam <= race.view_h * config.LEAD_LINE + 25
    assert cams == sorted(cams)


def test_nobody_gets_below_the_bottom_of_the_screen():
    bot = Entrant("cpu1", "CPU1", config.BOT_COLORS[0], False, "EASY")
    race = race_on(entrants=(P1, bot))
    place(race, 320, 400, speed=60.0)
    cpu = race.by_id["cpu1"]
    cpu.y = cpu.prev_y = 600
    cpu.speed = 300.0
    for _ in range(120):
        race.update(DT, {"p1": Controls(lean=-1.0), "cpu1": Controls(lean=1.0)})
        assert cpu.y - race.cam <= race.view_h - config.BOTTOM_ROOM + 1


def test_the_finish_places_and_ends_the_race():
    bot = Entrant("cpu1", "CPU1", config.BOT_COLORS[0], False, "EASY")
    race = race_on(entrants=(P1, bot), length=400)
    p1, cpu = race.skiers
    p1.y = p1.prev_y = race.course.finish_y - 5
    p1.speed = cpu.speed = 200.0
    cpu.y = cpu.prev_y = race.course.finish_y - 60
    events = []
    while race.state != DONE:
        events += race.update(DT, {})
    finishes = [e for e in events if e[0] == "finish"]
    assert [e[1] for e in finishes] == ["p1", "cpu1"]
    assert p1.finished == 1 and cpu.finished == 2
    assert p1.score >= config.PLACE_BONUS[0]
    assert race.standings()[0] is p1


def test_same_seed_same_run():
    from shredinger.ai import Driver
    from shredinger.course import generate
    import random

    def play(seed):
        bot = Entrant("cpu1", "CPU1", config.BOT_COLORS[0], False, "TOUGH")
        race = Race(generate(seed), [bot], seed=seed, countdown=False)
        driver = Driver("cpu1", "TOUGH", random.Random(seed))
        for _ in range(60 * 20):
            race.update(DT, {"cpu1": driver.controls(race, DT)})
        s = race.skiers[0]
        return s.score, round(s.x, 6), round(s.y, 6)

    assert play(11) == play(11)
