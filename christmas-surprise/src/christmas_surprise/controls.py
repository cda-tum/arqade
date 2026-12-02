"""What the players' pads ask for this frame. Pure."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PadInput:
    """One player's controls this frame. dx is the stick held (-1, 0, 1), not auto-repeated: Santa
    walks while it is held. up/down are held too. a is a fresh press."""
    dx: int = 0
    up: bool = False
    down: bool = False
    a: bool = False


@dataclass
class FrameInput:
    players: dict[str, PadInput] = field(default_factory=dict)
    nav: dict[str, tuple[int, int]] = field(default_factory=dict)   # auto-repeated (dx, dy), menus
    confirms: dict[str, bool] = field(default_factory=dict)        # A or Start, fresh
    backs: dict[str, bool] = field(default_factory=dict)           # B, fresh
    pauses: dict[str, bool] = field(default_factory=dict)          # Start, fresh
    starts: dict[str, bool] = field(default_factory=dict)          # Start, fresh (the title starts on it)
    any_button: bool = False                                        # any button, fresh, either pad
    activity: bool = False
