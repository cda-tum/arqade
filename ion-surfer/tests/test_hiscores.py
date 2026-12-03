"""The solo and co-op high-score tables and the initials entry (hiscores.py)."""

import json

from ion_surfer.config import HISCORE_SLOTS
from ion_surfer.hiscores import LEGACY_NAME, Entry, Hiscores, NameEntry


def test_an_empty_table_takes_any_positive_score():
    h = Hiscores(None)
    assert h.best("solo") is None
    assert h.qualifies("solo", 1)
    assert not h.qualifies("solo", 0)


def test_entries_are_kept_best_first_and_a_tie_goes_below():
    h = Hiscores(None)
    assert h.add("solo", "AAA", 100) == 0
    assert h.add("solo", "BBB", 300) == 0
    assert h.add("solo", "CCC", 100) == 2
    assert [(e.name, e.score) for e in h.entries("solo")] == [("BBB", 300), ("AAA", 100), ("CCC", 100)]
    assert h.best("solo") == Entry("BBB", 300)


def test_a_full_table_keeps_the_top_ten():
    h = Hiscores(None)
    for s in range(1, HISCORE_SLOTS + 1):
        h.add("solo", "AAA", s * 10)
    assert not h.qualifies("solo", 10)       # equal to the last one: no
    assert h.add("solo", "ZZZ", 10) == -1
    assert h.rank_for("solo", 11) == HISCORE_SLOTS - 1
    assert h.add("solo", "NEW", 11) == HISCORE_SLOTS - 1
    assert len(h.entries("solo")) == HISCORE_SLOTS
    assert h.entries("solo")[-1] == Entry("NEW", 11)


def test_solo_and_coop_are_separate_tables():
    h = Hiscores(None)
    h.add("coop", "TMA", 500)
    assert h.entries("solo") == []
    assert h.best("coop") == Entry("TMA", 500)


def test_tables_are_saved_and_loaded(tmp_path):
    path = tmp_path / "hiscores.json"
    h = Hiscores(path)
    h.add("solo", "ABC", 120)
    h.add("coop", "XYZ", 80)
    again = Hiscores(path)
    assert again.entries("solo") == [Entry("ABC", 120)]
    assert again.entries("coop") == [Entry("XYZ", 80)]


def test_a_broken_file_is_an_empty_table_and_a_failed_save_is_ignored(tmp_path):
    path = tmp_path / "hiscores.json"
    path.write_text("not json{")
    assert Hiscores(path).entries("solo") == []
    path.write_text(json.dumps({"solo": [{"name": "A"}], "coop": [{"name": "B", "score": 5}]}))
    h = Hiscores(path)
    assert h.entries("solo") == [] and h.entries("coop") == [Entry("B", 5)]
    nowhere = Hiscores(tmp_path / "missing-dir" / "hiscores.json")
    assert nowhere.add("solo", "ABC", 10) == 0      # no crash, just not saved


def test_the_old_records_carry_over(tmp_path):
    """The one nameless best per mode from before the tables becomes the
    first entry of each, until the new file exists."""
    legacy = tmp_path / "scores.json"
    legacy.write_text(json.dumps({"solo": 1234, "coop": 0}))
    path = tmp_path / "hiscores.json"
    h = Hiscores(path, legacy=legacy)
    assert h.entries("solo") == [Entry(LEGACY_NAME, 1234)]
    assert h.entries("coop") == []
    h.add("solo", "ABC", 50)
    legacy.write_text(json.dumps({"solo": 9999}))   # ignored once the new file is there
    assert Hiscores(path, legacy=legacy).entries("solo") == [Entry(LEGACY_NAME, 1234), Entry("ABC", 50)]


def test_a_broken_old_file_carries_nothing_over(tmp_path):
    legacy = tmp_path / "scores.json"
    legacy.write_text("[1, 2]")
    assert Hiscores(tmp_path / "hiscores.json", legacy=legacy).entries("solo") == []


def test_name_entry_stick_changes_letters_and_moves():
    n = NameEntry()
    assert n.name == "AAA"
    n.update(0, -1, False, False)   # up: next letter
    assert n.name == "BAA"
    n.update(0, 1, False, False)
    n.update(0, 1, False, False)    # down from A wraps to Z
    assert n.name == "ZAA"
    n.update(1, 0, False, False)
    n.update(0, -1, False, False)
    assert n.name == "ZBA" and n.pos == 1
    n.update(5, 0, False, False)    # never past the last slot
    assert n.pos == 2


def test_name_entry_a_moves_on_and_finishes_b_steps_back():
    n = NameEntry()
    n.update(0, 0, True, False)
    n.update(0, 0, False, True)
    n.update(0, 0, False, True)     # never before the first slot
    assert n.pos == 0 and not n.done
    for _ in range(3):
        n.update(0, 0, True, False)
    assert n.done
    assert not NameEntry().update(0, 0, False, False)
