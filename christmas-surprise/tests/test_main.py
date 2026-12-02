from christmas_surprise.main import parse_args


def test_defaults_are_a_windowed_dev_run():
    args = parse_args([])
    assert not args.fullscreen and not args.no_keyboard and not args.input_test
    assert args.window_size == "1440x810"


def test_a_pad_layout_can_be_picked():
    assert parse_args([]).pad_layout is None
    assert parse_args(["--pad-layout", "xbox"]).pad_layout == "xbox"


def test_the_cabinet_loader_flags_parse():
    args = parse_args(["--fullscreen", "--no-keyboard"])
    assert args.fullscreen and args.no_keyboard


def test_the_input_test_screen_runs_and_leaves_on_quit():
    import pygame

    from christmas_surprise.input_test import run_input_test

    pygame.init()
    surface = pygame.Surface((960, 540))
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    run_input_test(surface, None)


def _run_frames(monkeypatch, n, on_frame, tmp_path=None):
    """The real game loop on the dummy video driver; on_frame(i) runs after each flip."""
    import asyncio

    import pygame

    from christmas_surprise import config, game

    if tmp_path is not None:
        monkeypatch.setattr(config, "HISCORE_FILE", tmp_path / "hiscores.json")
    frames = {"n": 0}
    real_flip = pygame.display.flip

    def flip():
        real_flip()
        frames["n"] += 1
        assert frames["n"] < n, "the loop didn't end"
        on_frame(frames["n"])

    monkeypatch.setattr(pygame.display, "flip", flip)
    asyncio.run(game.run(fullscreen=False, window_size="480x270", show_fps=True))
    return frames["n"]


def test_the_game_runs_from_the_title_into_a_night_and_quits(monkeypatch, tmp_path):
    import pygame

    from christmas_surprise.input import Input
    from christmas_surprise.match import PLAY, Match

    # Real time runs the loop (60 fps), so the screens' locks (0.5 s letter, 0.3 s card) are real.
    presses = {5: "start", 45: "any", 50: "any", 100: "any"}  # title, letter (rest, then on), card
    pending = {"name": None}
    real_frame_input = Input.frame_input

    def frame_input(self):
        frame = real_frame_input(self)
        name, pending["name"] = pending["name"], None
        if name == "start":
            frame.starts["p1"] = frame.confirms["p1"] = True
        elif name == "any":
            frame.any_button = True
        return frame

    states, played = [], []
    real_update = Match.update

    def update(self, dt, inp):
        events = real_update(self, dt, inp)
        states.append(self.state)
        return events

    monkeypatch.setattr(Input, "frame_input", frame_input)
    monkeypatch.setattr(Match, "update", update)
    from christmas_surprise import audio as audio_module

    real_play = audio_module.Audio.play_events
    monkeypatch.setattr(audio_module.Audio, "play_events",
                        lambda self, events: (played.extend(events), real_play(self, events))[1])

    def on_frame(i):
        pending["name"] = presses.get(i + 1)
        if i == 300:
            pygame.event.post(pygame.event.Event(pygame.QUIT))

    frames = _run_frames(monkeypatch, 400, on_frame, tmp_path)
    assert frames >= 300
    assert PLAY in states
    assert ("start",) in played


def test_snoring_follows_robert_but_not_the_pause():
    from types import SimpleNamespace as NS

    from christmas_surprise.game import snoring

    asleep, awake = NS(robert=NS(state="asleep")), NS(robert=NS(state="look"))
    assert snoring(NS(paused=False, state="play", night=asleep, demo=awake))
    assert not snoring(NS(paused=True, state="play", night=asleep, demo=awake))
    assert not snoring(NS(paused=False, state="play", night=awake, demo=asleep))
    assert snoring(NS(paused=False, state="title", night=None, demo=asleep))  # behind the menu
    assert not snoring(NS(paused=False, state="letter", night=None, demo=asleep))
