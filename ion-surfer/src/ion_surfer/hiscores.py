"""The local high-score tables: the top HISCORE_SLOTS (initials, score) for
1 PLAYER ("solo") and for 2 PLAYERS: CO-OP ("coop", one entry per team),
kept as JSON outside the package folder so a redeploy doesn't wipe them.
Versus and the sandbox have no table.

A missing or broken file just means empty tables, and a failed save is
ignored: a cabinet must never crash over its scoreboard. Pass path=None for
tables that only live in memory (the tests).

Before these tables the game kept one nameless best score per mode in
another file, {"solo": 1234, "coop": 567}. While the new file doesn't exist
yet, those records are read from there (`legacy`) as entries named "???",
so nothing anyone already set is lost; the old file is never written again.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from ion_surfer.config import HISCORE_SLOTS

MODES = ("solo", "coop")
LEGACY_NAME = "???"  # an old record, set before there were initials
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


@dataclass
class Entry:
    name: str
    score: int


def _table(raw) -> list[Entry]:
    try:
        entries = [Entry(str(e["name"]), int(e["score"])) for e in raw]
    except (ValueError, TypeError, KeyError):
        return []
    return sorted(entries, key=lambda e: -e.score)[:HISCORE_SLOTS]


class Hiscores:
    def __init__(self, path: Path | None, legacy: Path | None = None) -> None:
        self.path = path
        self.tables: dict[str, list[Entry]] = {m: [] for m in MODES}
        if path is None:
            return
        try:
            raw = json.loads(path.read_text())
        except FileNotFoundError:
            self._migrate(legacy)
            return
        except (OSError, ValueError):
            return
        if isinstance(raw, dict):
            for m in MODES:
                self.tables[m] = _table(raw.get(m, []))

    def _migrate(self, legacy: Path | None) -> None:
        if legacy is None:
            return
        try:
            old = json.loads(legacy.read_text())
            for m in MODES:
                score = int(old.get(m, 0))
                if score > 0:
                    self.tables[m] = [Entry(LEGACY_NAME, score)]
        except (OSError, ValueError, TypeError, AttributeError):
            pass

    def _save(self) -> None:
        if self.path is None:
            return
        try:
            self.path.write_text(json.dumps({m: [asdict(e) for e in t] for m, t in self.tables.items()}))
        except OSError:
            pass

    def entries(self, mode: str) -> list[Entry]:
        return self.tables[mode]

    def best(self, mode: str) -> Entry | None:
        t = self.tables[mode]
        return t[0] if t else None

    def rank_for(self, mode: str, score: int) -> int:
        """Where `score` would go in the table (below any equal score), or -1
        if it wouldn't make it."""
        if score <= 0:
            return -1
        t = self.tables[mode]
        rank = next((i for i, e in enumerate(t) if score > e.score), len(t))
        return rank if rank < HISCORE_SLOTS else -1

    def qualifies(self, mode: str, score: int) -> bool:
        return self.rank_for(mode, score) >= 0

    def add(self, mode: str, name: str, score: int) -> int:
        """Insert an entry and save. Returns its rank, or -1 if it didn't
        make the table."""
        rank = self.rank_for(mode, score)
        if rank < 0:
            return -1
        t = self.tables[mode]
        t.insert(rank, Entry(name, score))
        del t[HISCORE_SLOTS:]
        self._save()
        return rank


class NameEntry:
    """Three initials: up/down changes the letter (up = next), left/right
    moves the cursor, A moves on and finishes on the last letter, B steps
    back."""

    def __init__(self) -> None:
        self.letters = [0, 0, 0]
        self.pos = 0
        self.done = False

    @property
    def name(self) -> str:
        return "".join(LETTERS[i] for i in self.letters)

    def update(self, dx: int, dy: int, confirm: bool, back: bool) -> bool:
        """dx: -1 left, +1 right; dy: -1 up, +1 down. Returns whether anything
        was pressed."""
        if dy:
            self.letters[self.pos] = (self.letters[self.pos] - dy) % len(LETTERS)
        if dx:
            self.pos = max(0, min(2, self.pos + dx))
        if confirm:
            if self.pos < 2:
                self.pos += 1
            else:
                self.done = True
        if back:
            self.pos = max(0, self.pos - 1)
        return bool(dx or dy or confirm or back)
