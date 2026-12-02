"""One Santa: walks along the floor, hides behind furniture, carries one present, and is puffed up
the chimney when caught. Pure."""

from __future__ import annotations

from christmas_surprise import config, room
from christmas_surprise.controls import PadInput


class Santa:
    def __init__(self, player: str, x: float = room.CHIMNEY_X) -> None:
        self.player = player
        self.x = float(x)
        self.facing = -1
        self.hidden_in: str | None = None
        self.carrying: str | None = None
        self.away = 0.0
        self.moved = False
        self.walking = False

    @property
    def in_room(self) -> bool:
        return self.away <= 0.0

    def send_up_chimney(self) -> None:
        self.carrying = None
        self.hidden_in = None
        self.x = float(room.CHIMNEY_X)
        self.away = config.RESPAWN_TIME
        self.moved = self.walking = False

    def update(self, dt: float, c: PadInput) -> list[str]:
        self.moved = self.walking = False
        if not self.in_room:
            self.away -= dt
            return ["back"] if self.in_room else []
        if self.hidden_in is not None:
            if c.down or (c.dx and not c.up):  # a diagonal toward up keeps him hidden
                self.hidden_in = None
                self.moved = True
                return ["unhide"]
            return []
        if c.up:
            spot = room.hiding_at(self.x)
            if spot is not None:
                self.hidden_in = spot.name
                self.moved = True
                return ["hide"]
        if c.dx:
            self.facing = c.dx
            x = min(room.WALK_MAX, max(room.WALK_MIN, self.x + c.dx * config.WALK_SPEED * dt))
            self.moved = self.walking = x != self.x
            self.x = x
        return []
