import random

from christmas_surprise.ai import SantaBot
from christmas_surprise.robert import GLANCE, LOOK, WARNING
from christmas_surprise.night import CLEARED, DAWN, OVER, PLAY, Night

DT = 1 / 60


def play_night(number, seed, players=("p1",)):
    rng = random.Random(seed)
    n = Night(number, players, rng, lives=3, score=0)
    bots = {p: SantaBot(p, random.Random(seed * 7 + i)) for i, p in enumerate(players)}
    for _ in range(round((n.total_time + 30) / DT)):
        if n.state in (CLEARED, DAWN, OVER):
            break
        n.update(DT, {p: b.controls(n, DT) for p, b in bots.items()})
    return n


def test_the_bot_clears_night_one_almost_always_without_being_caught_much():
    results = [play_night(1, s) for s in range(50)]
    cleared = sum(r.state == CLEARED for r in results)
    assert cleared >= 45, cleared


def test_the_bot_clears_night_three_more_often_than_not():
    cleared = sum(play_night(3, s).state == CLEARED for s in range(50))
    assert cleared > 25, cleared


def test_two_bots_cooperate():
    cleared = sum(play_night(2, s, ("p1", "p2")).state == CLEARED for s in range(20))
    assert cleared >= 14, cleared


def test_the_bot_never_reads_the_hidden_schedule():
    class Spy:
        def __init__(self, real):
            self.real = real

        def __getattr__(self, name):
            assert name not in ("next_kind", "asleep_for", "plan"), name
            return getattr(self.real, name)

    seen = set()
    for seed in range(5):
        n = Night(2, ("p1",), random.Random(seed), lives=3, score=0)
        bot = SantaBot("p1", random.Random(seed))
        real = n.robert
        n.robert = Spy(real)
        for _ in range(round(n.total_time / DT)):
            if n.state != PLAY:
                break
            n.update(DT, {"p1": bot.controls(n, DT)})
            seen.add(real.state)
    assert {WARNING, GLANCE, LOOK} <= seen, seen
