"""The ladder: alone on the same runs, BRUTAL scores more than TOUGH, TOUGH more than EASY,
and neither of the upper two makes the mistakes the game punishes."""

import random

import pytest

from shredinger import config
from shredinger.ai import SKILLS, Driver
from shredinger.course import generate
from shredinger.race import DONE, Entrant, Race
from shredinger.skier import Controls

DT = 1 / 60
SEEDS = (1, 2, 3, 4)


def solo(level: str, seed: int):
    race = Race(generate(seed), [Entrant("cpu1", "CPU1", config.BOT_COLORS[0], False, level)],
                seed=seed, countdown=False)
    driver = Driver("cpu1", level, random.Random(seed))
    events = []
    for _ in range(60 * 150):
        events += race.update(DT, {"cpu1": driver.controls(race, DT)})
        if race.state == DONE:
            break
    return race.skiers[0], events, race


@pytest.fixture(scope="module")
def runs():
    return {level: [solo(level, seed) for seed in SEEDS] for level in config.LEVELS}


def test_every_level_finishes_the_run(runs):
    for level, results in runs.items():
        for s, _events, race in results:
            assert race.state == DONE and s.finished == 1, level


def test_the_ladder(runs):
    mean = {level: sum(s.score for s, _e, _r in results) / len(results) for level, results in runs.items()}
    assert mean["BRUTAL"] > mean["TOUGH"] * 1.3
    assert mean["TOUGH"] > mean["EASY"] * 2


def test_tough_and_brutal_rarely_crash_and_brutal_lands_square(runs):
    for level in ("TOUGH", "BRUTAL"):
        crashes = sum(s.crashes for s, _e, _r in runs[level]) / len(SEEDS)
        assert crashes <= 3, level
    brutal_measures = sum(1 for _s, events, _r in runs["BRUTAL"] for e in events if e[0] == "measure")
    assert brutal_measures == 0


def test_the_upper_levels_ride_the_quantum_features(runs):
    for level in ("TOUGH", "BRUTAL"):
        kinds = {e[0] for _s, events, _r in runs[level] for e in events}
        assert {"split", "rail", "trick"} <= kinds, level


def test_easy_sometimes_holds_a_spin_too_long():
    assert SKILLS["EASY"].overcommit > 0 and SKILLS["BRUTAL"].overcommit == 0


def test_the_ai_only_returns_what_a_pad_can_give():
    race = Race(generate(5), [Entrant("cpu1", "CPU1", config.BOT_COLORS[0], False, "BRUTAL")],
                seed=5, countdown=False)
    driver = Driver("cpu1", "BRUTAL", random.Random(5))
    for _ in range(60 * 30):
        c = driver.controls(race, DT)
        assert isinstance(c, Controls)
        assert -1.0 <= c.steer <= 1.0 and -1.0 <= c.lean <= 1.0
        race.update(DT, {"cpu1": c})
