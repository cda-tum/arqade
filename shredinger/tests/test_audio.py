import pygame

from shredinger import audio
from shredinger.audio import SilentAudio, make_audio, sound_for, sounds


def test_every_sound_is_built_and_every_event_name_exists():
    built = sounds()
    assert all(built[name] for name in built)
    for event in (("count", 3), ("go",), ("menu",), ("start",), ("pause",),
                  ("launch", "p1", "kicker", True), ("launch", "p1", "hop", True), ("land", "p1", True),
                  ("trick", "p1", "360", 200, 1, 1.0, True), ("trick", "p1", "360", 200, 1, 1.5, True),
                  ("measure", "p1", 0.5, True, True), ("measure", "p1", 0.5, False, True),
                  ("crash", "p1", "hit", True), ("split", "p1", True), ("collapse", "p1", "hit", 0, True),
                  ("saved", "p1", 250, True), ("tunnel", "p1", True), ("rail", "p1", True),
                  ("orb", "p1", True), ("pulled", "p1", True), ("finish", "p1", 1, 1000, True)):
        name = sound_for(event)
        assert name in built, event


def test_bots_make_the_big_sounds_but_not_the_personal_ones():
    assert sound_for(("crash", "cpu1", "hit", False)) == "crash"
    assert sound_for(("launch", "cpu1", "kicker", False)) == "launch"
    for event in (("trick", "cpu1", "360", 200, 1, 1.0, False), ("measure", "cpu1", 0.5, True, False),
                  ("rail", "cpu1", False), ("orb", "cpu1", False), ("launch", "cpu1", "hop", False),
                  ("finish", "cpu1", 1, 1000, False)):
        assert sound_for(event) is None, event


def test_a_mixer_that_fails_means_silence(monkeypatch):
    def broken(*a, **k):
        raise pygame.error("no audio device")

    monkeypatch.setattr(audio, "Audio", broken)
    assert isinstance(make_audio(), SilentAudio)
