from shredinger.main import parse_args


def test_defaults_are_a_windowed_dev_run():
    args = parse_args([])
    assert not args.fullscreen and not args.no_keyboard and not args.input_test
    assert args.window_size == "1280x720"


def test_the_cabinet_loader_flags_parse():
    args = parse_args(["--fullscreen", "--no-keyboard", "--fps"])
    assert args.fullscreen and args.no_keyboard and args.fps


def test_a_pad_layout_can_be_picked():
    assert parse_args(["--pad-layout", "xbox"]).pad_layout == "xbox"


def test_the_input_test_screen_runs_and_leaves_on_quit():
    import pygame

    from shredinger.input_test import run_input_test

    pygame.init()
    surface = pygame.Surface((640, 360))
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    run_input_test(surface, None)


def test_the_game_runs_from_the_title_into_a_run_and_quits(monkeypatch, tmp_path):
    import asyncio

    import pygame

    from shredinger import audio as audio_module
    from shredinger import config, game
    from shredinger.input import Input
    from shredinger.match import PLAY, Match

    monkeypatch.setattr(config, "HISCORE_FILE", tmp_path / "hiscores.json")
    presses = {5: "start", 40: "any"}   # the title, then the card (after its 0.3 s lock)
    pending = {"name": None}
    real_frame_input = Input.frame_input

    def frame_input(self):
        f = real_frame_input(self)
        name, pending["name"] = pending["name"], None
        if name == "start":
            f.starts["p1"] = f.confirms["p1"] = True
        elif name == "any":
            f.any_button = True
        return f

    states, played = [], []
    real_update = Match.update

    def update(self, dt, inp):
        events = real_update(self, dt, inp)
        states.append(self.state)
        return events

    monkeypatch.setattr(Input, "frame_input", frame_input)
    monkeypatch.setattr(Match, "update", update)
    real_play = audio_module.Audio.play_events
    monkeypatch.setattr(audio_module.Audio, "play_events",
                        lambda self, events: (played.extend(events), real_play(self, events))[1])
    frames = {"n": 0}
    real_flip = pygame.display.flip

    def flip():
        real_flip()
        frames["n"] += 1
        assert frames["n"] < 400, "the loop didn't end"
        pending["name"] = presses.get(frames["n"] + 1)
        if frames["n"] == 300:
            pygame.event.post(pygame.event.Event(pygame.QUIT))

    monkeypatch.setattr(pygame.display, "flip", flip)
    asyncio.run(game.run(fullscreen=False, window_size="640x360", show_fps=True))
    assert frames["n"] >= 300
    assert PLAY in states
    assert ("start",) in played
