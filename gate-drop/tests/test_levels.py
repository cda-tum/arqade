import random

from gate_drop import config, levels


def test_level_n_has_2n_plus_2_errors():
    assert [levels.errors_for_level(n) for n in (1, 2, 5, 10)] == [4, 6, 12, 22]


def test_secret_levels_grow_geometrically_until_the_rows_fill():
    counts = [levels.errors_for_level(n) for n in range(10, 15)]
    assert counts == [22, 28, 34, 40, 40]  # x1.25 each, capped at 3/4 of 9 rows
    assert levels.errors_for_level(99) == 40
    assert levels.error_rows(10) == config.ERROR_ROWS and levels.error_rows(11) == config.SECRET_ERROR_ROWS
    assert levels.speed_factor(10) == 1.0
    assert abs(levels.speed_factor(14) - config.SECRET_SPEEDUP ** 4) < 1e-12


def test_secret_layouts_fit_in_their_rows():
    for level in range(11, 20):
        rows = levels.error_rows(level)
        layout = levels.error_layout(random.Random(level), levels.errors_for_level(level), rows)
        assert all(config.ROWS - rows <= y for (_x, y), _ in layout)


def test_the_head_start_pays_the_skipped_levels():
    assert levels.head_start(1, "MED") == 0
    assert levels.head_start(3, "MED") == levels.level_points(1, "MED") + levels.level_points(2, "MED")
    # level 2 on MED: 6 errors x 100 x 2 x 2, plus 500 x 2 x 2
    assert levels.level_points(2, "MED") == 6 * 100 * 4 + 500 * 4


def test_layouts_fit_the_rules():
    for seed in range(50):
        count = levels.errors_for_level(1 + seed % 10)
        layout = levels.error_layout(random.Random(seed), count)
        assert len(layout) == count and len({pos for pos, _ in layout}) == count
        for (x, y), kind in layout:
            assert 0 <= x < config.COLS
            assert config.ROWS - config.ERROR_ROWS <= y < config.ROWS
            assert kind in config.PAULIS
        for x in range(config.COLS):
            wire = [kind for (cx, _y), kind in sorted(layout, key=lambda e: -e[0][1]) if cx == x]
            assert all(a != b for a, b in zip(wire, wire[1:])), wire


def test_the_same_seed_gives_the_same_layout():
    assert levels.error_layout(random.Random(3), 8) == levels.error_layout(random.Random(3), 8)
