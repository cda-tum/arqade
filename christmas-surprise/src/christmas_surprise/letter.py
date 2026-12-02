"""Robert's letter to Santa: the screen after the title. Pure (no pygame): lines appear one at a
time; render.py draws them on a sheet of notepaper."""

from __future__ import annotations

from christmas_surprise import config

LINES: tuple[tuple[str, str], ...] = (
    ("heading", "DEAR SANTA,"),
    ("body", "MY CHRISTMAS LIST THIS YEAR IS SHORT:"),
    ("item", "1. A MEETING WITH YOU. MONDAY, 9:00, MY OFFICE."),
    ("heading", "AGENDA:"),
    ("item", "- EFFICIENCY. ONE SLEIGH, ONE NIGHT, TWO BILLION HOMES."),
    ("item", "  STRICTLY SEQUENTIAL? WE NEED TO TALK."),
    ("item", "- ROUTING. YOUR CHIMNEY ORDER IS FAR FROM OPTIMAL."),
    ("item", "  WE HAVE TOOLS FOR THAT."),
    ("item", "- MORE PRAGMATIC APPROACHES TO DELIVERY."),
    ("body", "BEST REGARDS,"),
    ("signature", "ROBERT"),
    ("ps", "P.S. I SLEEP LIGHTLY. IF I CATCH YOU,"),
    ("ps", "WE HOLD THE MEETING RIGHT THERE."),
)

SIZE = {"heading": 34, "body": 27, "item": 25, "signature": 50, "ps": 22}   # Bangers font sizes
TEXT_WIDTH = 580   # the widest a line may be, in internal pixels (render.py's sheet is wider)
FADE = 0.2         # the newest line fades in over this long


class Letter:
    def __init__(self) -> None:
        self.t = 0.0

    @property
    def _last_at(self) -> float:
        return (len(LINES) - 1) * config.LETTER_LINE_TIME

    @property
    def shown(self) -> int:
        """Lines visible: the first at once, then one more every LETTER_LINE_TIME."""
        return min(len(LINES), int(self.t / config.LETTER_LINE_TIME + 1e-9) + 1)

    @property
    def complete(self) -> bool:
        return self.shown >= len(LINES)

    @property
    def done(self) -> bool:
        return self.t - self._last_at >= config.LETTER_HOLD

    @property
    def newest_alpha(self) -> float:
        """0..1: how far the newest line has faded in."""
        return min(1.0, (self.t - (self.shown - 1) * config.LETTER_LINE_TIME) / FADE)

    def update(self, dt: float) -> None:
        self.t += dt

    def finish(self) -> None:
        self.t = max(self.t, self._last_at)
