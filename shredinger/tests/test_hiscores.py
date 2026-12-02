from shredinger import config
from shredinger.hiscores import Hiscores


def test_an_empty_table_takes_any_positive_score():
    table = Hiscores(None)
    assert table.qualifies(1) and not table.qualifies(0)
    assert table.best is None


def test_ranks_keep_the_best_first_and_drop_the_worst(tmp_path):
    path = tmp_path / "scores.json"
    table = Hiscores(path)
    for i in range(config.HISCORE_SLOTS + 2):
        table.add(f"A{i % 10}A", 100 * (i + 1))
    assert len(table.entries) == config.HISCORE_SLOTS
    assert table.best.score == 100 * (config.HISCORE_SLOTS + 2)
    assert not table.qualifies(150)
    assert Hiscores(path).entries == table.entries   # saved and read back


def test_a_tie_goes_below_the_earlier_score():
    table = Hiscores(None)
    table.add("AAA", 500)
    assert table.add("BBB", 500) == 1


def test_a_broken_file_is_an_empty_table(tmp_path):
    path = tmp_path / "scores.json"
    path.write_text("{not json")
    assert Hiscores(path).entries == []
