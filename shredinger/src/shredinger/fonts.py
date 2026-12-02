"""Press Start 2P (SIL OFL, assets/fonts/OFL.txt), the pixel font the sibling
games share. Crisp at multiples of 8 px. Falls back to pygame's own font if
the file is missing."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pygame

_FONT_PATH = Path(__file__).parent / "assets" / "fonts" / "PressStart2P-Regular.ttf"


@lru_cache(maxsize=None)
def load_font(size: int) -> pygame.font.Font:
    if _FONT_PATH.is_file():
        return pygame.font.Font(str(_FONT_PATH), size)
    return pygame.font.Font(None, size * 2)
