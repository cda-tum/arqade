"""Bangers (SIL OFL, assets/fonts/OFL.txt): the comic lettering for every text.
Falls back to pygame's bundled font if the file is missing."""

from __future__ import annotations

from pathlib import Path

import pygame

_FONT_PATH = Path(__file__).parent / "assets" / "fonts" / "Bangers-Regular.ttf"


def load_font(size: int) -> pygame.font.Font:
    if _FONT_PATH.is_file():
        return pygame.font.Font(str(_FONT_PATH), size)
    return pygame.font.Font(None, size)
