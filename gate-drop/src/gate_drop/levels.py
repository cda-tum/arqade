"""Error layouts: where each round's Pauli errors sit. Pure and seeded, so
both boards get exactly the same layout."""

from __future__ import annotations

import random

from gate_drop import config


def is_secret(level: int) -> bool:
    """Levels past LEVEL_MAX: single player reaches them by clearing level 10."""
    return level > config.LEVEL_MAX


def error_rows(level: int) -> int:
    """How many rows at the bottom the errors fill."""
    return config.SECRET_ERROR_ROWS if is_secret(level) else config.ERROR_ROWS


def errors_for_level(level: int) -> int:
    """Level n has 2n + 2 errors: 4 on level 1, up to 22 on level 10. Each
    secret level after that has SECRET_ERROR_GROWTH times more, until the
    error rows are SECRET_ERROR_SHARE full."""
    level = max(config.LEVEL_MIN, level)
    if not is_secret(level):
        return 2 * level + 2
    cap = int(config.COLS * config.SECRET_ERROR_ROWS * config.SECRET_ERROR_SHARE)
    top = 2 * config.LEVEL_MAX + 2
    return min(cap, round(top * config.SECRET_ERROR_GROWTH ** (level - config.LEVEL_MAX)))


def speed_factor(level: int) -> float:
    """The fall interval's multiplier: 1, and SECRET_SPEEDUP^k on the k-th secret level."""
    return config.SECRET_SPEEDUP ** max(0, level - config.LEVEL_MAX)


def level_points(level: int, speed: str) -> int:
    """What clearing a level is worth without chains: its errors plus the clear bonus."""
    mult = config.SPEED_SCORE[speed] * level
    return errors_for_level(level) * config.ERROR_POINTS * mult + config.LEVEL_CLEAR_BONUS * mult


def head_start(start_level: int, speed: str) -> int:
    """Paid on clearing the first level of a game started at start_level:
    every level below it, as if cleared without chains."""
    return sum(level_points(n, speed) for n in range(config.LEVEL_MIN, start_level))


def error_layout(rng: random.Random, count: int, rows: int = config.ERROR_ROWS) -> list:
    """`count` errors on distinct cells in the bottom `rows` rows. Two
    identical errors are never next to each other on a wire (gaps skipped),
    so none cancels out on its own."""
    top = config.ROWS - rows
    cells = rng.sample([(x, y) for x in range(config.COLS) for y in range(top, config.ROWS)], count)
    layout = []
    for x in range(config.COLS):
        below = None
        for pos in sorted((c for c in cells if c[0] == x), key=lambda c: -c[1]):
            kind = rng.choice([k for k in config.PAULIS if k != below])
            layout.append((pos, kind))
            below = kind
    return sorted(layout)
