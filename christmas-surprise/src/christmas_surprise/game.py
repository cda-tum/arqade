"""The main loop. Filled in by Task 11; for now it opens the display and returns."""

from __future__ import annotations

import pygame

from christmas_surprise.display import make_display


async def run(fullscreen: bool, window_size: str, show_fps: bool) -> None:
    pygame.init()
    make_display(fullscreen, window_size)
