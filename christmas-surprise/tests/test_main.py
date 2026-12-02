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
