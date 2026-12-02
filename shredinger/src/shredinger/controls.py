"""What the players' pads ask for this frame. Pure."""

from __future__ import annotations

from dataclasses import dataclass, field

from shredinger.skier import Controls


@dataclass
class FrameInput:
    skiing: dict[str, Controls] = field(default_factory=dict)        # per player, held
    nav: dict[str, tuple[int, int]] = field(default_factory=dict)    # auto-repeated (dx, dy), menus
    confirms: dict[str, bool] = field(default_factory=dict)          # A or Start, fresh
    backs: dict[str, bool] = field(default_factory=dict)             # B, fresh
    pauses: dict[str, bool] = field(default_factory=dict)            # Start, fresh
    starts: dict[str, bool] = field(default_factory=dict)            # Start, fresh (the title starts on it)
    any_button: bool = False                                          # any button, fresh, either pad
    activity: bool = False                                            # anything held or pushed
