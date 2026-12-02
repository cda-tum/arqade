"""Synthesised sound effects: no audio files and no numpy (the cabinet has none).

Generators are adapted from gate-drop's audio.py. If the mixer can't start,
everything becomes a silent no-op, so the cabinet never crashes over audio.
"""

from __future__ import annotations

import array
import math
import random

import pygame

SAMPLE_RATE = 22050
AMP = 32767
SNORE_VOLUME = 0.3  # the loop is also built quiet; this keeps it well under the effects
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
         slide: float = 1.0, jitter: float = 0.0, seed: int = 1) -> list[int]:
    """A note; `slide` is the frequency multiplier reached by the end, `jitter` randomises the amplitude."""
    rng = random.Random(seed)
    n = max(1, int(SAMPLE_RATE * dur))
    fade = max(1, min(160, n // 6))
    out = []
    phase = 0.0
    amp = 1.0
    for i in range(n):
        phase += freq * (1 + (slide - 1) * i / n) / SAMPLE_RATE
        if jitter and i % 120 == 0:
            amp = 1 - jitter * rng.random()
        env = math.exp(-decay * i / SAMPLE_RATE) if decay else 1.0
        edge = min(1.0, i / fade, (n - 1 - i) / fade)
        out.append(int(AMP * vol * env * edge * amp * _wave(kind, phase)))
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


def _snore() -> list[int]:
    """1.6 s: a soft rising inhale, a low buzzy exhale, a pause. Zero at both ends, so it loops cleanly."""
    inhale = noise(0.6, 0.5, lp=0.05, lp_end=0.12, rise=True, seed=7)
    rng = random.Random(3)
    n = int(SAMPLE_RATE * 0.55)
    exhale = []
    phase = 0.0
    am = 0.0
    for i in range(n):
        t = i / n
        phase += 90 * (1 - 0.25 * t) / SAMPLE_RATE
        am += 0.02 * (rng.uniform(0, 1) - am)  # noise, slowed down: the flutter of the soft palate
        env = math.sin(math.pi * t) ** 1.5
        exhale.append(int(AMP * 0.35 * env * (0.4 + 0.6 * am * 2) * _wave("saw", phase)))
    rest = [0] * (int(SAMPLE_RATE * 1.6) - len(inhale) - len(exhale))
    return [int(v * SNORE_VOLUME) for v in concat(inhale, exhale, rest)]


def _jingle() -> list[int]:
    return concat(*(tone(f, 0.08, 0.2, "sine", decay=18) for f in (1318.5, 1568.0, 1975.5)))


def sounds() -> dict[str, list[int]]:
    """Name -> 16-bit mono samples at SAMPLE_RATE."""
    return {
        "snore": _snore(),
        "stir": tone(220, 0.3, 0.25, "saw", slide=180 / 220, jitter=0.6, seed=2),
        "gasp": noise(0.25, 0.3, lp=0.1, lp_end=0.7, rise=True, seed=5),
        "click": mix(tone(900, 0.002, 0.5, "square"), concat([0] * 300, tone(1200, 0.035, 0.2, "square", decay=40))),
        "roll": noise(0.35, 0.18, lp=0.3, rise=True, seed=9),
        "step": tone(110, 0.04, 0.12, "triangle", decay=60),
        "squeak": concat(tone(600, 0.15, 0.2, "saw", slide=1.5), tone(900, 0.15, 0.2, "saw", slide=500 / 900)),
        "pickup": noise(0.12, 0.2, decay=15, lp=0.6, seed=4),
        "jingle": _jingle(),
        "caught": concat(*(tone(f, 0.12, 0.25, "square", decay=3) for f in (523.3, 392.0, 329.6, 261.6))),
        "puff": noise(0.4, 0.3, decay=6, lp=0.6, lp_end=0.05, seed=6),
        "fanfare": concat(*(tone(f, 0.12, 0.25, "square", decay=3) for f in (523.3, 659.3, 784.0, 1046.5))),
        "gameover": concat(*(tone(f, 0.3, 0.3, "triangle", decay=2) for f in (392.0, 329.6, 261.6))),
        "menu": tone(880, 0.04, 0.2, "square"),
        "start": concat(tone(523.3, 0.06, 0.25, "square"), tone(784.0, 0.06, 0.25, "square"),
                        tone(1046.5, 0.1, 0.25, "square", decay=8)),
    }


_ROBERT = {"stir": "stir", "glance": "gasp", "look": "click", "roll": "roll", "sleep": "roll"}
_PLAIN = {"step": "step", "squeak": "squeak", "pickup": "pickup", "deliver": "jingle", "caught": "caught", "dawn": "caught",
          "chimney": "puff", "cleared": "fanfare", "over": "gameover", "menu": "menu", "start": "start",
          "pause": "menu"}  # Start pausing blips like a menu row; hide, unhide and back are silent


def sound_for(event: tuple) -> str | None:
    if event[0] == "robert":
        return _ROBERT.get(event[1])
    return _PLAIN.get(event[0])


class SilentAudio:
    def play_events(self, events) -> None:
        pass

    def set_snoring(self, on: bool) -> None:
        pass


class Audio:
    def __init__(self) -> None:
        if not pygame.mixer.get_init():
            pygame.mixer.init(SAMPLE_RATE, -16, 1, 512)
        info = pygame.mixer.get_init()
        if not info:
            raise pygame.error("mixer did not initialise")
        self.freq, _fmt, self.channels = info
        pygame.mixer.set_num_channels(12)
        pygame.mixer.set_reserved(1)  # channel 0 is the snore's alone: Sound.play() never picks a reserved one
        self.sounds = {k: self._sound(v) for k, v in sounds().items()}
        for k, s in self.sounds.items():
            s.set_volume(1.0 if k == "snore" else MASTER_VOLUME)
        self._snore_channel = pygame.mixer.Channel(0)
        self._snoring = False

    def _sound(self, samples: list[int]) -> pygame.mixer.Sound:
        buf = array.array("h", samples)
        if self.freq != SAMPLE_RATE:  # the mixer may already run at 44100 Hz (pygame.init does that)
            ratio = SAMPLE_RATE / self.freq
            buf = array.array("h", (buf[min(len(buf) - 1, int(i * ratio))] for i in range(int(len(buf) / ratio))))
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

    def set_snoring(self, on: bool) -> None:
        if on == self._snoring:
            return
        self._snoring = on
        if on:
            self._snore_channel.play(self.sounds["snore"], loops=-1)
        else:
            self._snore_channel.fadeout(150)


def make_audio() -> Audio | SilentAudio:
    try:
        return Audio()
    except (pygame.error, ValueError, OSError):
        return SilentAudio()
