import pygame

from christmas_surprise import config, fonts, letter
from christmas_surprise.letter import LINES, Letter

STYLES = {"heading", "body", "item", "signature", "ps"}


def run(lt, seconds):
    for _ in range(round(seconds * 60)):
        lt.update(1 / 60)


def test_lines_appear_one_per_line_time():
    lt = Letter()
    assert lt.shown == 1 and not lt.complete
    run(lt, config.LETTER_LINE_TIME * 3 + 0.01)
    assert lt.shown == 4
    run(lt, 100)
    assert lt.shown == len(LINES) and lt.complete


def test_finish_shows_every_line_at_once():
    lt = Letter()
    lt.finish()
    assert lt.shown == len(LINES) and lt.complete and not lt.done


def test_done_comes_hold_seconds_after_the_last_line():
    lt = Letter()
    run(lt, (len(LINES) - 1) * config.LETTER_LINE_TIME + config.LETTER_HOLD - 0.1)
    assert lt.complete and not lt.done
    run(lt, 0.2)
    assert lt.done


def test_done_counts_from_a_finish_too():
    lt = Letter()
    lt.finish()
    run(lt, config.LETTER_HOLD + 0.05)
    assert lt.done


def test_every_line_fits_the_sheet():
    pygame.font.init()
    assert {style for style, _ in LINES} <= STYLES
    for style, text in LINES:
        width = fonts.load_font(letter.SIZE[style]).size(text)[0]
        assert width <= letter.TEXT_WIDTH, text
