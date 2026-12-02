"""Synthesised sound effects: no audio files and no numpy (the cabinet has none).

Generators adapted from christmas-surprise's and gate-drop's audio.py. If the
mixer can't start, everything becomes a silent no-op, so the cabinet never
crashes over audio.

Bots don't make every sound (see "AI opponents" in AGENTS.md): what happens to
them (a takeoff, a landing, a crash) sounds as it does for people, but the
personal cues (a trick's chime, a measurement, a grind, an orb) are only for
people, or a field of five turns into noise.
"""

from __future__ import annotations

import array
import math
import random

import pygame

SAMPLE_RATE = 22050
AMP = 32767
MASTER_VOLUME = 0.8


def _wave(kind: str, phase: float) -> float:
    p = phase % 1.0
    if kind == "square":
        return 1.0 if p < 0.5 else -1.0
    if kind == "triangle":
        return 4 * p - 1 if p < 0.5 else 3 - 4 * p
    if kind == "saw":
        return 2 * p - 1
    return math.sin(2 * math.pi * p)


def tone(freq: float, dur: float, vol: float, kind: str = "square", decay: float = 0.0,
         slide: float = 1.0, vibrato: float = 0.0) -> list[int]:
    """A note; `slide` is the frequency multiplier reached by the end."""
    n = max(1, int(SAMPLE_RATE * dur))
    fade = max(1, min(160, n // 6))
    out = []
    phase = 0.0
    for i in range(n):
        f = freq * (1 + (slide - 1) * i / n)
        if vibrato:
            f *= 1 + vibrato * math.sin(2 * math.pi * 18 * i / SAMPLE_RATE)
        phase += f / SAMPLE_RATE
        env = math.exp(-decay * i / SAMPLE_RATE) if decay else 1.0
        edge = min(1.0, i / fade, (n - 1 - i) / fade)
        out.append(int(AMP * vol * env * edge * _wave(kind, phase)))
    return out


def noise(dur: float, vol: float, decay: float = 0.0, lp: float = 1.0, lp_end: float | None = None,
          rise: bool = False, seed: int = 1) -> list[int]:
    """Noise through a one-pole low-pass (`lp` 1 = white, small = dull), the cutoff gliding to `lp_end`."""
    rng = random.Random(seed)
    n = max(1, int(SAMPLE_RATE * dur))
    end = lp if lp_end is None else lp_end
    out = []
    y = 0.0
    for i in range(n):
        k = lp + (end - lp) * i / n
        y += k * (rng.uniform(-1, 1) - y)
        env = math.exp(-decay * i / SAMPLE_RATE) if decay else 1.0
        if rise:
            env *= math.sin(math.pi * i / n)
        out.append(int(AMP * vol * env * min(1.0, i / 60, (n - 1 - i) / 60) * y))
    return out


def concat(*parts: list[int]) -> list[int]:
    out: list[int] = []
    for p in parts:
        out.extend(p)
    return out


def mix(*parts: list[int]) -> list[int]:
    out = [0] * max(len(p) for p in parts)
    for p in parts:
        for i, v in enumerate(p):
            out[i] += v
    return [max(-AMP, min(AMP, v)) for v in out]


def sounds() -> dict[str, list[int]]:
    """Name -> 16-bit mono samples at SAMPLE_RATE."""
    return {
        "hop": noise(0.12, 0.25, lp=0.15, lp_end=0.5, rise=True, seed=2),
        "launch": mix(noise(0.3, 0.3, lp=0.1, lp_end=0.6, rise=True, seed=3), tone(180, 0.2, 0.12, "triangle", slide=1.8)),
        "land": mix(noise(0.16, 0.45, decay=22, lp=0.35, seed=4), tone(90, 0.1, 0.25, "sine", decay=30)),
        "trick": concat(tone(784.0, 0.06, 0.2, "square"), tone(1046.5, 0.1, 0.2, "square", decay=12)),
        "lucky": concat(*(tone(f, 0.07, 0.2, "triangle", decay=8) for f in (1046.5, 1318.5, 1568.0, 2093.0))),
        "measure": tone(440, 0.22, 0.22, "sine", slide=2.0, vibrato=0.04),
        "wipeout": tone(660, 0.3, 0.22, "sine", slide=0.4, vibrato=0.05),
        "crash": mix(noise(0.45, 0.5, decay=6, lp=0.5, lp_end=0.08, seed=5), tone(70, 0.25, 0.3, "sine", decay=10)),
        "split": mix(tone(523.3, 0.35, 0.15, "sine", slide=0.8), tone(523.3, 0.35, 0.15, "sine", slide=1.25)),
        "collapse": concat(tone(1200, 0.05, 0.2, "square", slide=0.5), tone(300, 0.12, 0.18, "triangle", decay=14)),
        "saved": concat(tone(659.3, 0.06, 0.2, "triangle"), tone(987.8, 0.12, 0.2, "triangle", decay=8)),
        "tunnel": tone(220, 0.5, 0.2, "triangle", slide=3.0, vibrato=0.12),
        "rail": mix(noise(0.25, 0.18, lp=0.9, seed=6), tone(1900, 0.25, 0.05, "saw", decay=6)),
        "orb": concat(tone(1318.5, 0.05, 0.18, "sine"), tone(1975.5, 0.1, 0.18, "sine", decay=12)),
        "pulled": tone(300, 0.3, 0.18, "sine", slide=2.5),
        "count": tone(660, 0.12, 0.25, "square", decay=6),
        "go": tone(1320, 0.3, 0.25, "square", decay=4),
        "finish": concat(*(tone(f, 0.12, 0.25, "square", decay=3) for f in (523.3, 659.3, 784.0, 1046.5))),
        "menu": tone(880, 0.04, 0.2, "square"),
        "start": concat(tone(523.3, 0.06, 0.25, "square"), tone(784.0, 0.06, 0.25, "square"),
                        tone(1046.5, 0.1, 0.25, "square", decay=8)),
    }


# Race events end with whether a person is skiing (race.py). These sound for bots too:
_EVERYONE = {"launch": "launch", "crash": "crash", "split": "split", "collapse": "collapse",
             "pulled": "pulled", "finish": "finish"}
# ... and these only for people.
_PEOPLE = {"trick": "trick", "measure": "measure", "saved": "saved", "tunnel": "tunnel", "rail": "rail",
           "orb": "orb", "land": "land"}
_PLAIN = {"count": "count", "go": "go", "menu": "menu", "start": "start", "pause": "menu"}


def sound_for(event: tuple) -> str | None:
    kind = event[0]
    if kind in _PLAIN:
        return _PLAIN[kind]
    human = bool(event[-1]) if len(event) > 1 and isinstance(event[-1], bool) else False
    if kind == "launch" and len(event) > 2 and event[2] in ("hop", "bump"):
        return "hop" if human else None
    if kind == "measure":
        return ("measure" if event[3] else "wipeout") if human else None
    if kind == "trick":
        return ("lucky" if event[5] > 1.0 else "trick") if human else None
    if kind == "finish":
        return "finish" if human else None
    if kind in _EVERYONE:
        return _EVERYONE[kind]
    if kind in _PEOPLE and human:
        return _PEOPLE[kind]
    return None


class SilentAudio:
    def play_events(self, events) -> None:
        pass


class Audio:
    def __init__(self) -> None:
        if not pygame.mixer.get_init():
            pygame.mixer.init(SAMPLE_RATE, -16, 1, 512)
        info = pygame.mixer.get_init()
        if not info:
            raise pygame.error("mixer did not initialise")
        self.freq, _fmt, self.channels = info
        pygame.mixer.set_num_channels(16)
        self.sounds = {k: self._sound(v) for k, v in sounds().items()}
        for s in self.sounds.values():
            s.set_volume(MASTER_VOLUME)

    def _sound(self, samples: list[int]) -> pygame.mixer.Sound:
        buf = array.array("h", samples)
        if self.channels > 1:
            wide = array.array("h", [0]) * (len(buf) * self.channels)
            for ch in range(self.channels):
                wide[ch::self.channels] = buf
            buf = wide
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def play_events(self, events) -> None:
        for name in dict.fromkeys(sound_for(e) for e in events):
            if name is not None:
                self.sounds[name].play()


def make_audio() -> Audio | SilentAudio:
    try:
        return Audio()
    except (pygame.error, ValueError, OSError):
        return SilentAudio()
