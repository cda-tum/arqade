"""High scores: the best score per mode, and a top-10 table per mode for
1-player games, with three initials each.

Pure (no pygame), so it is unit tested. The file is the old best-score file,
extended rather than replaced:

    {"easy": 4200, "hard": 0, "rush": 900,
     "tables": {"easy": [{"name": "LIN", "score": 3100, "wave": 7}, ...], ...}}

The top-level numbers are each mode's best score as before, from any game,
co-op included (the HUD's HI line and the title show it). An old file has
only those and simply starts with empty tables: its scores have no names, and
may be co-op ones, which the tables leave out. Older builds of the game read
the numbers and write the "tables" key back untouched.

A missing or broken file just means no scores, and a failed save is ignored:
a cabinet must never crash over its scoreboard. Pass path=None for scores
that only live in memory (the tests, the attract capture).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

MODES = ("easy", "hard", "rush")  # rush: every wave a boss
SLOTS = 10
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


@dataclass
class Entry:
    name: str
    score: int
    wave: int


class Hiscores:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path
        self.best = {m: 0 for m in MODES}
        self.tables: dict[str, list[Entry]] = {m: [] for m in MODES}
        self._load()

    def _load(self) -> None:
        if self.path is None:
            return
        try:
            raw = json.loads(Path(self.path).read_text())
        except (OSError, ValueError):
            return
        if not isinstance(raw, dict):
            return
        for m in MODES:
            try:
                self.best[m] = max(0, int(raw.get(m, 0)))
            except (TypeError, ValueError):
                pass
            try:
                entries = [Entry(str(e["name"])[:3], int(e["score"]), int(e["wave"]))
                           for e in raw["tables"][m]]
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
            self.tables[m] = sorted(entries, key=lambda e: -e.score)[:SLOTS]
        # the best is never below the table's top (e.g. a hand-edited file)
        for m in MODES:
            if self.tables[m]:
                self.best[m] = max(self.best[m], self.tables[m][0].score)

    def save(self) -> None:
        if self.path is None:
            return
        data = dict(self.best)
        data["tables"] = {m: [asdict(e) for e in self.tables[m]] for m in MODES}
        try:
            Path(self.path).write_text(json.dumps(data))
        except OSError:
            pass

    def record_best(self, mode: str, score: int) -> bool:
        """Any finished game (co-op too): True if it beats the mode's best."""
        if score > self.best.get(mode, 0):
            self.best[mode] = score
            return True
        return False

    def qualifies(self, mode: str, score: int) -> bool:
        """Would a 1-player score make the mode's table?"""
        if score <= 0:
            return False
        table = self.tables[mode]
        return len(table) < SLOTS or score > table[-1].score

    def add(self, mode: str, name: str, score: int, wave: int) -> int:
        """Insert a 1-player entry (below any equal score). Returns its rank
        (0 is the top), or -1 if it didn't make the table. Doesn't save."""
        table = self.tables[mode]
        if score <= 0:
            return -1
        rank = next((i for i, e in enumerate(table) if score > e.score), len(table))
        if rank >= SLOTS:
            return -1
        table.insert(rank, Entry(name, score, wave))
        del table[SLOTS:]
        self.record_best(mode, score)
        return rank


class NameEntry:
    """Three initials: up/down on the stick changes the letter (up = next),
    left/right moves the cursor, A moves on and finishes on the last letter,
    B steps back."""

    def __init__(self) -> None:
        self.letters = [0, 0, 0]
        self.pos = 0
        self.done = False

    @property
    def name(self) -> str:
        return "".join(LETTERS[i] for i in self.letters)

    def update(self, dx: int, dy: int, confirm: bool, back: bool) -> str | None:
        """One frame of input. Returns "letter", "move", "confirm", "back",
        "done" (the last letter confirmed) or None, for the sound."""
        if self.done:
            return None
        if confirm:
            if self.pos < 2:
                self.pos += 1
                return "confirm"
            self.done = True
            return "done"
        if back:
            if self.pos > 0:
                self.pos -= 1
                return "back"
            return None
        if dy:
            self.letters[self.pos] = (self.letters[self.pos] - dy) % len(LETTERS)
            return "letter"
        if dx:
            pos = max(0, min(2, self.pos + dx))
            if pos != self.pos:
                self.pos = pos
                return "move"
        return None
