import random

from christmas_surprise import config, letter
from christmas_surprise.hiscores import Hiscores
from christmas_surprise.match import (CLEARED, GAME_OVER, HISCORES, INTRO, LETTER, NAME_ENTRY, PLAY,
                                      TITLE, TUTORIAL, FrameInput, Match, PadInput)
from christmas_surprise import match as match_module
from christmas_surprise.night import DAWN, OVER

DT = 1 / 60


def press(**kw):
    """One frame of input: start=, a=, b=, nav=(dx, dy), p= player."""
    p = kw.get("p", "p1")
    f = FrameInput()
    f.players = {q: PadInput() for q in ("p1", "p2")}
    f.nav = {q: (0, 0) for q in ("p1", "p2")}
    f.confirms = {q: False for q in ("p1", "p2")}
    f.backs, f.pauses, f.starts = dict(f.confirms), dict(f.confirms), dict(f.confirms)
    if kw.get("a"):
        f.confirms[p] = True
        f.players[p] = PadInput(a=True)
    if kw.get("start"):
        f.confirms[p] = f.pauses[p] = f.starts[p] = True
    if kw.get("b"):
        f.backs[p] = True
    if "nav" in kw:
        f.nav[p] = kw["nav"]
    f.any_button = bool(kw.get("a") or kw.get("start") or kw.get("b"))
    return f


def idle():
    return press()


def step(m, seconds, f=None):
    for _ in range(round(seconds / DT)):
        m.update(DT, f or idle())


def started(players=1):
    m = Match(random.Random(0), Hiscores(None))
    if players == 2:
        m.update(DT, press(nav=(1, 0)))
    m.update(DT, press(start=True))
    through_the_letter(m)
    step(m, config.TUTORIAL_LOCK + 0.05)
    m.update(DT, press(a=True))
    return m


def through_the_letter(m):
    """From LETTER (just opened) to TUTORIAL: wait out the lock, then two presses."""
    assert m.state == LETTER
    step(m, config.LETTER_LOCK + 0.05)
    m.update(DT, press(a=True))
    m.update(DT, press(a=True))
    assert m.state == TUTORIAL


def test_start_from_the_title_shows_the_card_then_the_intro():
    m = Match(random.Random(0), Hiscores(None))
    assert m.state == TITLE
    m.update(DT, press(start=True))
    through_the_letter(m)
    m.update(DT, press(a=True))
    assert m.state == TUTORIAL, "presses in the first 0.3 s are ignored"
    step(m, config.TUTORIAL_LOCK)
    m.update(DT, press(b=True))
    assert m.state == INTRO and m.number == 1 and m.lives == config.LIVES


def test_quit_row_quits_with_a_or_start():
    m = Match(random.Random(0), Hiscores(None))
    m.update(DT, press(nav=(0, 1)))
    m.update(DT, press(nav=(0, 1)))
    assert m.row == 2
    m.update(DT, press(start=True))
    assert m.quit_requested and m.state == TITLE
    m = Match(random.Random(0), Hiscores(None))
    m.row = 2
    m.update(DT, press(a=True))
    assert m.quit_requested


def test_start_on_players_begins():
    m = Match(random.Random(0), Hiscores(None))
    m.row = 0
    m.update(DT, press(start=True))
    assert not m.quit_requested and m.state == LETTER


def test_players_row_sets_two_players():
    m = started(players=2)
    step(m, config.INTRO_TIME + DT)
    assert m.state == PLAY and set(m.night.santas) == {"p1", "p2"}


def test_pause_freezes_and_quit_to_title_works():
    m = started()
    step(m, config.INTRO_TIME + DT)
    m.update(DT, press(start=True))
    assert m.paused
    t = m.night.time_left
    step(m, 1.0)
    assert m.night.time_left == t
    m.update(DT, press(nav=(0, 1)))
    m.update(DT, press(a=True))
    assert m.state == TITLE and not m.paused


def test_a_cleared_night_leads_to_the_next():
    m = started()
    step(m, config.INTRO_TIME + DT)
    m.night.sack.clear()
    step(m, DT)
    assert m.state == CLEARED
    step(m, config.CLEARED_TIME + DT)
    assert m.state == INTRO and m.number == 2


def test_game_over_then_initials_then_the_table():
    m = started()
    step(m, config.INTRO_TIME + DT)
    m.night.score = 500
    m.night.lives = 0
    m.night.state = OVER
    step(m, DT)
    assert m.state == GAME_OVER
    m.update(DT, press(a=True))
    assert m.state == GAME_OVER, "the game-over screen ignores buttons at first"
    step(m, config.GAME_OVER_LOCK)
    m.update(DT, press(a=True))
    assert m.state == NAME_ENTRY
    for _ in range(3):
        m.update(DT, press(a=True))
    assert m.state == HISCORES and m.hiscores.entries[0].score == 500


def in_play(players=1):
    m = started(players)
    step(m, config.INTRO_TIME + DT)
    assert m.state == PLAY
    return m


def test_quit_to_title_waits_for_the_buttons_to_be_let_go():
    m = in_play()
    m.update(DT, press(start=True))
    m.update(DT, press(nav=(0, 1)))
    m.update(DT, press(a=True))
    assert m.state == TITLE
    m.row = 1  # START: A would begin the card, were it not for the wait
    m.update(DT, press(a=True))
    assert m.state == TITLE
    m.row = 2  # QUIT
    m.update(DT, press(a=True))
    m.update(DT, press(start=True))
    assert m.state == TITLE and not m.quit_requested
    m.row = 1
    m.update(DT, idle())
    m.update(DT, press(start=True))
    assert m.state == LETTER


def test_the_lives_clamp_when_the_night_ends_on_minus_one():
    m = in_play()
    m.night.lives = -1
    m.night.state = OVER
    step(m, DT)
    assert m.state == GAME_OVER and m.lives == 0


def test_a_dawn_replays_the_same_night_with_lives_carried_over():
    m = in_play()
    m.night.lives = 2
    m.night.state = DAWN
    step(m, DT)
    assert m.state == INTRO and m.number == 1 and m.lives == 2
    step(m, config.INTRO_TIME + DT)
    assert m.state == PLAY and m.night.number == 1 and m.night.lives == 2


def test_events_for_start_and_menu_changes():
    m = Match(random.Random(0), Hiscores(None))
    assert ("menu",) in m.update(DT, press(nav=(0, 1)))
    m.row = 0
    assert ("menu",) in m.update(DT, press(nav=(1, 0)))
    assert m.players == 2
    assert ("menu",) not in m.update(DT, press(nav=(1, 0))), "no change, no sound"
    assert ("start",) in m.update(DT, press(start=True))


def test_confirmed_initials_are_posted(monkeypatch):
    posted = []
    monkeypatch.setattr(match_module.web, "post_score", lambda *a: posted.append(a))
    m = in_play()
    m.night.score = 500
    m.night.lives = 0
    m.night.state = OVER
    step(m, DT + config.GAME_OVER_LOCK)
    m.update(DT, press(a=True))
    for _ in range(3):
        m.update(DT, press(a=True))
    assert posted == [("christmas-surprise", "default", 500, "AAA")]


def test_the_stick_alone_does_not_dismiss_the_card():
    m = Match(random.Random(0), Hiscores(None))
    m.update(DT, press(start=True))
    through_the_letter(m)
    step(m, config.TUTORIAL_LOCK + 0.5)
    m.update(DT, press(nav=(1, 0)))
    m.update(DT, press(nav=(0, 1)))
    assert m.state == TUTORIAL


def test_back_and_start_each_resume_from_the_pause_menu():
    for resume in (press(b=True), press(start=True)):
        m = in_play()
        m.update(DT, press(start=True))
        assert m.paused
        m.update(DT, resume)
        assert not m.paused and m.state == PLAY


def test_the_table_ignores_buttons_at_first_then_returns_to_the_title():
    m = Match(random.Random(0), Hiscores(None))
    m._set_state(HISCORES)
    m.update(DT, press(a=True))
    assert m.state == HISCORES
    step(m, config.HISCORES_LOCK)
    m.update(DT, press(a=True))
    assert m.state == TITLE


def test_start_opens_the_letter_and_says_so():
    m = Match(random.Random(0), Hiscores(None))
    assert ("start",) in m.update(DT, press(start=True))
    assert m.state == LETTER and m.letter.shown == 1


def test_the_letter_ignores_presses_inside_the_lock():
    m = Match(random.Random(0), Hiscores(None))
    m.update(DT, press(start=True))
    step(m, config.LETTER_LOCK - 0.1, press(a=True))
    assert m.state == LETTER and not m.letter.complete


def test_the_first_press_shows_the_whole_letter_and_the_second_goes_on():
    m = Match(random.Random(0), Hiscores(None))
    m.update(DT, press(start=True))
    step(m, config.LETTER_LOCK + 0.05)
    assert not m.letter.complete
    assert ("menu",) in m.update(DT, press(a=True))
    assert m.state == LETTER and m.letter.complete
    m.update(DT, press(a=True))
    assert m.state == TUTORIAL


def test_the_stick_alone_does_nothing_on_the_letter():
    m = Match(random.Random(0), Hiscores(None))
    m.update(DT, press(start=True))
    step(m, config.LETTER_LOCK + 0.05)
    m.update(DT, press(nav=(1, 0)))
    m.update(DT, press(nav=(0, 1)))
    assert m.state == LETTER and not m.letter.complete


def test_the_letter_goes_on_by_itself():
    m = Match(random.Random(0), Hiscores(None))
    m.update(DT, press(start=True))
    step(m, len(letter.LINES) * config.LETTER_LINE_TIME + config.LETTER_HOLD + 0.5)
    assert m.state == TUTORIAL
