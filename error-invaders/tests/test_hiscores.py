import json

from error_invaders.hiscores import LETTERS, MODES, SLOTS, Entry, Hiscores, NameEntry


def test_an_empty_table_takes_any_positive_score():
    hs = Hiscores(None)
    assert hs.qualifies("easy", 1)
    assert not hs.qualifies("easy", 0)
    assert hs.add("easy", "AAA", 0, 1) == -1
    assert hs.tables["easy"] == []


def test_entries_are_ranked_and_ties_go_below():
    hs = Hiscores(None)
    assert hs.add("easy", "AAA", 500, 3) == 0
    assert hs.add("easy", "BBB", 900, 5) == 0
    assert hs.add("easy", "CCC", 500, 4) == 2   # equal to AAA: below it
    assert [e.name for e in hs.tables["easy"]] == ["BBB", "AAA", "CCC"]
    assert hs.tables["hard"] == [] and hs.tables["rush"] == []   # one table per mode


def test_a_full_table_keeps_the_top_ten():
    hs = Hiscores(None)
    for i in range(SLOTS):
        hs.add("hard", "AAA", 100 * (i + 1), 1)
    assert len(hs.tables["hard"]) == SLOTS
    assert not hs.qualifies("hard", 100)         # equal to the last: not enough
    assert hs.add("hard", "LOW", 100, 1) == -1
    assert hs.qualifies("hard", 101)
    assert hs.add("hard", "NEW", 101, 1) == SLOTS - 1
    assert len(hs.tables["hard"]) == SLOTS
    assert hs.tables["hard"][-1] == Entry("NEW", 101, 1)


def test_the_best_counts_every_game_and_follows_the_table():
    hs = Hiscores(None)
    assert hs.record_best("easy", 700)            # a co-op game, say
    assert not hs.record_best("easy", 700)
    hs.add("easy", "SOL", 800, 6)                 # a 1-player game beats it
    assert hs.best == {"easy": 800, "hard": 0, "rush": 0}
    hs.add("easy", "LOW", 100, 1)
    assert hs.best["easy"] == 800


def test_saved_and_loaded_again(tmp_path):
    path = tmp_path / "hi.json"
    hs = Hiscores(path)
    hs.record_best("hard", 5000)
    hs.add("rush", "BOS", 4200, 3)
    hs.save()
    again = Hiscores(path)
    assert again.best == {"easy": 0, "hard": 5000, "rush": 4200}
    assert again.tables["rush"] == [Entry("BOS", 4200, 3)]


def test_the_file_still_has_the_old_best_scores_at_the_top_level(tmp_path):
    """Older builds read {"easy": n, ...} and write back whatever else is there."""
    path = tmp_path / "hi.json"
    hs = Hiscores(path)
    hs.add("easy", "ABC", 1234, 4)
    hs.save()
    raw = json.loads(path.read_text())
    assert raw["easy"] == 1234 and raw["hard"] == 0 and raw["rush"] == 0
    assert raw["tables"]["easy"] == [{"name": "ABC", "score": 1234, "wave": 4}]


def test_an_old_best_score_file_keeps_its_bests_and_starts_empty_tables(tmp_path):
    path = tmp_path / "hi.json"
    path.write_text(json.dumps({"easy": 4100, "hard": 250, "rush": 0}))
    hs = Hiscores(path)
    assert hs.best == {"easy": 4100, "hard": 250, "rush": 0}
    assert all(hs.tables[m] == [] for m in MODES)   # no names, maybe co-op: not in a table
    assert hs.qualifies("easy", 10)                 # the table is open to any 1-player score


def test_a_missing_or_broken_file_is_no_scores(tmp_path):
    assert Hiscores(tmp_path / "missing.json").best == {"easy": 0, "hard": 0, "rush": 0}
    path = tmp_path / "hi.json"
    for broken in ("not json", "[1, 2]", '{"easy": "x", "tables": {"easy": [{"name": "A"}]}}'):
        path.write_text(broken)
        hs = Hiscores(path)
        assert hs.best["easy"] == 0 and hs.tables["easy"] == []


def test_a_failed_save_is_ignored(tmp_path):
    hs = Hiscores(tmp_path / "no-such-dir" / "hi.json")
    hs.add("easy", "AAA", 10, 1)
    hs.save()   # must not raise


def test_name_entry_letters_cursor_and_confirm():
    ne = NameEntry()
    assert ne.name == "AAA"
    assert ne.update(0, -1, False, False) == "letter"   # up: the next letter
    assert ne.name == "BAA"
    assert ne.update(0, 1, False, False) == "letter"
    assert ne.update(0, 1, False, False) == "letter"    # down from A wraps to Z
    assert ne.name == "ZAA"
    assert ne.update(1, 0, False, False) == "move"
    assert ne.update(0, -1, False, False) == "letter"
    assert ne.name == "ZBA"
    assert ne.update(0, 0, False, True) == "back"       # B steps back
    assert ne.pos == 0
    assert ne.update(0, 0, False, True) is None         # nothing before the first
    assert ne.update(-1, 0, False, False) is None
    assert ne.update(0, 0, True, False) == "confirm"
    assert ne.update(0, 0, True, False) == "confirm"
    assert ne.update(0, 0, True, False) == "done"
    assert ne.done and ne.name == "ZBA"
    assert ne.update(0, -1, True, False) is None        # finished: input does nothing


def test_letters_are_what_the_website_accepts():
    assert set(LETTERS) <= set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
