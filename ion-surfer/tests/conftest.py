import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pytest  # noqa: E402

from ion_surfer import game as game_mod  # noqa: E402


@pytest.fixture(autouse=True)
def _no_real_score_files(tmp_path, monkeypatch):
    """Every Game in the tests keeps its high scores in tmp_path, never in ~."""
    monkeypatch.setattr(game_mod, "HISCORE_FILE", tmp_path / "hiscores.json")
    monkeypatch.setattr(game_mod, "SCORE_FILE", tmp_path / "scores.json")
