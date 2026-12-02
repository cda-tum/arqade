from christmas_surprise import audio

NAMES = ("snore", "stir", "gasp", "click", "roll", "step", "squeak", "pickup", "jingle",
         "caught", "puff", "fanfare", "gameover", "menu", "start")


def test_every_sound_is_short_and_in_range():
    s = audio.sounds()
    for name in NAMES:
        samples = s[name]
        assert 0 < len(samples) <= audio.SAMPLE_RATE * 2, name
        assert max(abs(v) for v in samples) <= 32767, name


def test_every_event_maps_to_a_sound_or_nothing():
    for event in [("robert", "stir"), ("robert", "glance"), ("robert", "look"), ("robert", "roll"),
                  ("robert", "sleep"), ("step", "p1"), ("squeak",), ("pickup", "p1"),
                  ("deliver", "p1", "desk"), ("caught", "p1"), ("chimney", "p1"), ("cleared",),
                  ("over",), ("menu",), ("start",), ("pause",), ("hide", "p1"), ("unhide", "p1"),
                  ("back", "p1")]:
        name = audio.sound_for(event)
        assert name is None or name in audio.sounds()


def test_snore_is_soft_and_loops_seamlessly():
    s = audio.sounds()
    snore = s["snore"]
    assert abs(snore[0]) < 200 and abs(snore[-1]) < 200
    assert max(abs(v) for v in snore) < 0.25 * 32767
    assert max(abs(v) for v in snore) < max(abs(v) for v in s["fanfare"]) / 2


def test_silent_audio_never_fails():
    a = audio.SilentAudio()
    a.play_events([("caught", "p1")])
    a.set_snoring(True)


def test_real_audio_plays_without_error():
    import os

    assert os.environ["SDL_AUDIODRIVER"] == "dummy"  # never makes a sound on a desktop
    a = audio.make_audio()
    a.play_events([("caught", "p1"), ("robert", "glance"), ("nonsense",)])
    a.set_snoring(True)
    a.set_snoring(True)
    a.set_snoring(False)


def test_the_snore_has_a_channel_of_its_own():
    a = audio.make_audio()
    assert isinstance(a, audio.Audio)
    a.set_snoring(True)
    assert a._snore_channel.get_busy()
    for _ in range(30):  # effects can't take channel 0, however many play
        a.sounds["step"].play()
    assert a._snore_channel.get_sound() is a.sounds["snore"]
    a.set_snoring(False)


def test_make_audio_is_silent_when_the_mixer_will_not_start(monkeypatch):
    import pygame

    def broken(*args, **kwargs):
        raise pygame.error("no audio device")

    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    monkeypatch.setattr(pygame.mixer, "init", broken)
    assert isinstance(audio.make_audio(), audio.SilentAudio)


def test_sounds_keep_their_length_when_the_mixer_runs_at_44100_stereo():
    import pygame

    pygame.mixer.quit()
    pygame.mixer.init(44100, -16, 2, 512)
    try:
        a = audio.Audio()
        assert a.freq == 44100 and a.channels == 2
        assert abs(a.sounds["snore"].get_length() - 1.6) < 0.05
    finally:
        pygame.mixer.quit()


def test_dawn_sounds_like_being_caught():
    assert audio.sound_for(("dawn",)) == "caught"
