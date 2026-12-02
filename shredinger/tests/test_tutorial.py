from shredinger.tutorial import Demo

DT = 1 / 60


def test_the_demo_shows_every_mechanic_then_starts_over():
    demo = Demo()
    seen, held = set(), set()
    for _ in range(60 * 25):
        for e in demo.update(DT):
            seen.add(e[0])
            if e[0] == "trick":
                seen.add("trick:" + e[2])
        held |= demo.held
    assert {"split", "saved", "tunnelled", "rail", "trick:360"} <= seen
    assert "crash" not in seen
    assert {"a", "x", "y"} <= held
    assert demo.skier.y < 2050   # it went round again
