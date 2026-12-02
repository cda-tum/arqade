"""The main loop: input -> match -> sound and render, at 60 fps."""

from __future__ import annotations

import asyncio
import random

import pygame
from arqade_common import runtime, web

from christmas_surprise import config
from christmas_surprise import audio as audio_module
from christmas_surprise.audio import make_audio
from christmas_surprise.display import make_display, present
from christmas_surprise.fonts import load_font
from christmas_surprise.hiscores import Hiscores
from christmas_surprise.input import Input, get_events, last_device, start_devices
from christmas_surprise.match import CLEARED, INTRO, PLAY, TITLE, Match
from christmas_surprise.render import Renderer

# Same as the folder name in the web build and the "id" in game.json.
GAME_ID = "christmas-surprise"
# While a night is being played (its title card, the night, the pause, the dawn),
# for the page events. The letter, the card, results and the title are outside it.
PLAYING = (INTRO, PLAY, CLEARED)


def snoring(match) -> bool:
    """Robert is asleep in the night being played, or behind the title menu; paused is silent."""
    if match.paused:
        return False
    night = match.night if match.state == PLAY else (match.demo if match.state == TITLE else None)
    return night is not None and night.robert.state == "asleep"


async def _leave(inp: Input, match: Match, surface: pygame.Surface, window: pygame.Surface | None) -> bool:
    """A player asked to quit: True ends the program. In the browser there is
    nothing to hand back to, so instead the game tells the page (which may
    take the player back to its game list) and returns to its title -- once
    the quit buttons are let go, or the title would quit again at once."""
    if not runtime.is_browser():
        return True
    web.post_event(web.QUIT, GAME_ID)
    clock = pygame.time.Clock()
    while True:
        get_events()
        inp.update(clock.tick(config.FPS) / 1000.0)
        if not inp.quit_combo() and inp.select_held_time == 0.0:
            break
        present(surface, window)
        pygame.display.flip()
        await asyncio.sleep(0)
    match.quit_requested = False
    match.back_to_title()
    return False


async def run(fullscreen: bool, window_size: str, show_fps: bool) -> None:
    pygame.mixer.pre_init(audio_module.SAMPLE_RATE, -16, 1, 512)
    pygame.init()
    pygame.joystick.init()
    start_devices()
    surface, window = make_display(fullscreen, window_size)
    pygame.display.set_caption("Robert's Christmas Surprise")
    pygame.mouse.set_visible(False)

    inp = Input()
    audio = make_audio()  # builds every sound now: ~0.5 s on a Pi 4, which must not stall a frame later
    match = Match(random.Random(), Hiscores(config.HISCORE_FILE))
    renderer = Renderer(surface, last_device())
    fps_font = load_font(16)
    clock = pygame.time.Clock()
    playing = False  # a match is on (for the page's game-start / game-end events)

    while True:
        dt = min(runtime.frame_seconds(clock.tick(config.FPS) / 1000.0), 0.05)
        quit_requested = False
        for event in get_events():
            if event.type == pygame.QUIT:
                quit_requested = True
            inp.handle(event)
        inp.update(dt)
        if inp.quit_combo() or (match.state == TITLE and inp.select_held_time >= config.BACK_HOLD_TO_QUIT):
            quit_requested = True
        if quit_requested:
            if playing:  # the match ends before the player leaves
                playing = False
                web.post_event(web.GAME_END, GAME_ID)
            if await _leave(inp, match, surface, window):
                break
            continue

        events = match.update(dt, inp.frame_input())
        if match.quit_requested:  # QUIT on the title: the same clean exit as Start + Select
            if await _leave(inp, match, surface, window):
                break
            continue
        if (match.state in PLAYING) != playing:
            playing = not playing
            web.post_event(web.GAME_START if playing else web.GAME_END, GAME_ID)
        audio.play_events(events)
        audio.set_snoring(snoring(match))
        renderer.draw(match, events, dt)
        if show_fps:
            label = fps_font.render(f"{clock.get_fps():.0f} FPS", False, config.COLOR_FPS)
            surface.blit(label, (config.INTERNAL_WIDTH - label.get_width() - 4, config.INTERNAL_HEIGHT - label.get_height() - 4))
        present(surface, window)
        pygame.display.flip()
        await asyncio.sleep(0)  # hand the frame to the browser (pygbag); no-op elsewhere
