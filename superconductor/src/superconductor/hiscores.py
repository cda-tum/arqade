"""High scores: a top-HISCORE_SLOTS table (initials, score, gates) per chip
for 1 PLAYER, and one best score per chip for CO-OP. VERSUS keeps none.

All of it is one JSON file outside the package folder, so a redeploy doesn't
wipe it: "single-<chip>" holds a table (a list of entries), "coop-<chip>" a
number. Older versions kept a bare best score under "single-<chip>" too; such
a score comes back as a table entry named "---", so nobody's record is lost.

A missing or broken file just means empty tables, and a failed save is
ignored: a cabinet must never crash over its scoreboard. Pass path=None for
tables that only live in memory (the tests).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from superconductor import config
from superconductor.lattice import LAYOUTS

OLD_NAME = "---"  # a best score from before the tables had names


@dataclass
class Entry:
    name: str
    score: int
    gates: int


class Table:
    """One chip's top scores, best first."""

    def __init__(self, entries: list[Entry] | None = None) -> None:
        self.entries = sorted(entries or [], key=lambda e: -e.score)[: config.HISCORE_SLOTS]

    @property
    def best(self) -> int:
        return self.entries[0].score if self.entries else 0

    def qualifies(self, score: int) -> bool:
        if score <= 0:
            return False
        return len(self.entries) < config.HISCORE_SLOTS or score > self.entries[-1].score

    def rank(self, score: int) -> int:
        """Where `score` would go (below any equal score), or -1 if it wouldn't make it."""
        if not self.qualifies(score):
            return -1
        return next((i for i, e in enumerate(self.entries) if score > e.score), len(self.entries))

    def add(self, name: str, score: int, gates: int) -> int:
        rank = self.rank(score)
        if rank >= 0:
            self.entries.insert(rank, Entry(name, score, gates))
            del self.entries[config.HISCORE_SLOTS:]
        return rank


def mode_id(lattice_kind: str) -> str:
    """The table's id: its key in the file, and its "mode" in game.json."""
    return f"single-{lattice_kind}"


class Hiscores:
    def __init__(self, path: Path | None) -> None:
        self.path = path
        self.tables: dict[str, Table] = {kind: Table() for kind in LAYOUTS}
        self.coop: dict[str, int] = {}
        self._load()

    def _load(self) -> None:
        if self.path is None:
            return
        try:
            raw = json.loads(self.path.read_text())
        except (OSError, ValueError):
            return
        if not isinstance(raw, dict):
            return
        for kind in LAYOUTS:
            self.tables[kind] = Table(_entries(raw.get(mode_id(kind))))
            try:
                best = int(raw.get(f"coop-{kind}", 0))
            except (TypeError, ValueError):
                best = 0
            if best > 0:
                self.coop[kind] = best

    def _save(self) -> None:
        if self.path is None:
            return
        data: dict = {mode_id(kind): [asdict(e) for e in t.entries] for kind, t in self.tables.items()}
        data.update({f"coop-{kind}": best for kind, best in self.coop.items()})
        try:
            self.path.write_text(json.dumps(data))
        except OSError:
            pass

    def best(self, mode: str, lattice_kind: str) -> int:
        """The score to beat on the title and the game-over screen (0 for VERSUS)."""
        if mode == "single":
            return self.tables[lattice_kind].best
        if mode == "coop":
            return self.coop.get(lattice_kind, 0)
        return 0

    def qualifies(self, lattice_kind: str, score: int) -> bool:
        return self.tables[lattice_kind].qualifies(score)

    def add(self, lattice_kind: str, name: str, score: int, gates: int) -> int:
        """Put a 1 PLAYER score in its chip's table and save. Returns its rank,
        or -1 if it didn't make the table."""
        rank = self.tables[lattice_kind].add(name, score, gates)
        if rank >= 0:
            self._save()
        return rank

    def record_coop(self, lattice_kind: str, score: int) -> bool:
        """A CO-OP score: True (and saved) if it beats the chip's best."""
        if score <= self.coop.get(lattice_kind, 0):
            return False
        self.coop[lattice_kind] = score
        self._save()
        return True


LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class NameEntry:
    """Three initials for a 1 PLAYER score: the stick changes the letter
    (up = next) and moves the cursor, A moves on and finishes on the last
    letter, B steps back. finish() (Start) takes the letters as they stand."""

    def __init__(self, score: int, gates: int) -> None:
        self.score, self.gates = score, gates
        self.letters = [0, 0, 0]
        self.pos = 0
        self.done = False

    @property
    def name(self) -> str:
        return "".join(LETTERS[i] for i in self.letters)

    def update(self, dx: int, dy: int, confirm: bool, back: bool) -> bool:
        """One frame's input; True if anything changed (for the blip)."""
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

    def finish(self) -> None:
        self.done = True


def _entries(raw) -> list[Entry]:
    """A table from the file: a list of entries, or an old bare best score."""
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return [Entry(OLD_NAME, int(raw), 0)] if raw > 0 else []
    if not isinstance(raw, list):
        return []
    out = []
    for e in raw:
        try:
            out.append(Entry(str(e["name"])[:3], int(e["score"]), int(e.get("gates", 0))))
        except (TypeError, ValueError, KeyError, AttributeError):
            continue
    return out
