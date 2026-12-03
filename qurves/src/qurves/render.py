"""Everything on screen: a neon vector look, all procedural.

Expensive things are drawn once and kept: the background, a persistent
board holding every solid trail (each tick only stamps the new segment
onto it, with BLEND_MAX so glows never dim a neighbouring core), one ghost
layer per player, and the scanline overlay. Per frame that is one opaque
blit of the board, the ghost layers only while someone is split, a few
small sprites, and the scanlines.
"""

from __future__ import annotations

import math

import pygame
from arqade_common.input import KEYBOARD, PAD, PLAYERS, LastDevice

from arqade_common import keycaps

from qurves import config, rules
from qurves.fonts import load_font
from qurves.fx import Fx
from qurves.match import COUNTDOWN, MATCH_RESULT, PAUSE_ITEMS, ROUND, ROUND_RESULT, TITLE, TITLE_ITEMS, TUTORIAL, Match
from qurves.tutorial import TutorialScreen

W, H = config.INTERNAL_WIDTH, config.INTERNAL_HEIGHT
CELL, HUD = config.CELL, config.HUD_HEIGHT
GLOW_R = 5  # how far a trail's glow reaches past its centre line, in px
WHITE = (255, 255, 255)


def scale(color, k: float) -> tuple[int, int, int]:
    return tuple(max(0, min(255, round(c * k))) for c in color)


def lighten(color, k: float) -> tuple[int, int, int]:
    return tuple(round(c + (255 - c) * k) for c in color)


def cell_px(c) -> tuple[int, int]:
    """The pixel centre of grid cell c."""
    return (c[0] * CELL + CELL // 2, HUD + c[1] * CELL + CELL // 2)


# --- pre-rendered pieces --------------------------------------------------------------


def _stroke_layers():
    """(radius, brightness) from the outer glow in to the bright core."""
    if config.GLOW:
        return ((5, 0.24), (3, 0.55), (1, 1.0))
    return ((1, 1.0),)


def make_stamps(color, ghost: bool = False) -> dict[bool, pygame.Surface]:
    """Capsules for one trail segment between neighbouring cell centres, keyed
    by horizontal (True) or vertical (False). Solid stamps are opaque on black,
    for BLEND_MAX onto the board. Ghost stamps carry their brightness in alpha,
    for BLEND_RGBA_MAX onto a transparent ghost layer."""
    size = (CELL + 2 * GLOW_R + 1, 2 * GLOW_R + 1)
    a, b = (GLOW_R, GLOW_R), (GLOW_R + CELL, GLOW_R)
    surf = pygame.Surface(size, pygame.SRCALPHA) if ghost else pygame.Surface(size)
    surf.fill((0, 0, 0, 0) if ghost else (0, 0, 0))
    for radius, k in _stroke_layers():
        hue = lighten(color, 0.55) if k >= 1.0 else color
        paint = (*hue, min(255, round(255 * k * 1.15))) if ghost else scale(hue, k)
        pygame.draw.line(surf, paint, a, b, 2 * radius + 1)
        pygame.draw.circle(surf, paint, a, radius)
        pygame.draw.circle(surf, paint, b, radius)
    return {True: surf, False: pygame.transform.rotate(surf, 90)}


def make_glow(color, radius: int, k: float = 1.0) -> pygame.Surface:
    """A soft round halo with a hot white-ish core, on black, for BLEND_ADD."""
    surf = pygame.Surface((2 * radius + 1, 2 * radius + 1))
    surf.fill((0, 0, 0))
    centre = (radius, radius)
    if config.GLOW:
        for r in range(radius, 0, -1):
            f = (1 - r / (radius + 1)) ** 1.1
            pygame.draw.circle(surf, scale(lighten(color, 0.6 * f), f * k), centre, r)
    pygame.draw.circle(surf, scale(lighten(color, 0.85), k), centre, 2)
    return surf


def make_token(font: pygame.font.Font, kind: str, k: float) -> pygame.Surface:
    """A gate at brightness k, on black, for BLEND_ADD. It covers the gate's
    whole 5x5-cell pickup area, so what you see is what you can catch."""
    color = config.GATE_COLORS[kind]
    reach = (2 * config.GATE_REACH + 1) * CELL  # 30 px
    size = reach + 8
    surf = pygame.Surface((size, size))
    surf.fill((0, 0, 0))
    centre = size // 2
    if config.GLOW:
        for r in range(centre, reach // 2 - 2, -1):
            f = (1 - (r - reach / 2 + 2) / (centre - reach / 2 + 3)) ** 1.2
            pygame.draw.circle(surf, scale(color, 0.55 * k * f), (centre, centre), r)
    box = pygame.Rect(0, 0, reach - 6, reach - 6)
    box.center = (centre, centre)
    pygame.draw.rect(surf, scale(color, 0.18 * k), box, border_radius=5)
    pygame.draw.rect(surf, scale(lighten(color, 0.3), k), box, 2, border_radius=5)
    letter = font.render(kind, False, scale(lighten(color, 0.6), k), (0, 0, 0))
    surf.blit(letter, letter.get_rect(center=(centre + 1, centre + 1)), special_flags=pygame.BLEND_MAX)
    return surf


def glow_text(font: pygame.font.Font, text: str, color) -> pygame.Surface:
    """Text with a halo, on black, for BLEND_ADD."""
    core = font.render(text, False, lighten(color, 0.45), (0, 0, 0))
    pad = 4
    surf = pygame.Surface((core.get_width() + 2 * pad, core.get_height() + 2 * pad))
    surf.fill((0, 0, 0))
    if config.GLOW:
        halo = font.render(text, False, scale(color, 0.45), (0, 0, 0))
        for dx in (-2, 0, 2):
            for dy in (-2, 0, 2):
                surf.blit(halo, (pad + dx, pad + dy), special_flags=pygame.BLEND_MAX)
    surf.blit(core, (pad, pad), special_flags=pygame.BLEND_MAX)
    return surf


def make_logo(font: pygame.font.Font, word: str = "QURVES") -> pygame.Surface:
    """A word (QURVES) shading letter by letter through the four player colours."""
    stops = list(config.PLAYER_COLORS.values())
    pieces = []
    for i, ch in enumerate(word):
        t = i / (len(word) - 1) * (len(stops) - 1)
        lo = min(int(t), len(stops) - 2)
        a, b, k = stops[lo], stops[lo + 1], t - lo
        pieces.append(glow_text(font, ch, tuple(round(a[j] + (b[j] - a[j]) * k) for j in range(3))))
    overlap = 8  # each piece's halo padding, both sides
    surf = pygame.Surface((sum(p.get_width() for p in pieces) - overlap * (len(pieces) - 1),
                           max(p.get_height() for p in pieces)))
    surf.fill((0, 0, 0))
    x = 0
    for p in pieces:
        surf.blit(p, (x, 0), special_flags=pygame.BLEND_MAX)
        x += p.get_width() - overlap
    return surf


def make_arena(width: int, height: int) -> pygame.Surface:
    """An empty arena of width x height cells: the wall ring, the floor, the grid."""
    s = pygame.Surface((width * CELL, height * CELL))
    arena = s.get_rect()
    inner = arena.inflate(-2 * CELL, -2 * CELL)
    s.fill(config.COLOR_WALL_FILL, arena)
    s.fill(config.COLOR_BACKGROUND, inner)
    for x in range(4, width - 1, 4):
        pygame.draw.line(s, config.COLOR_GRID, (x * CELL, inner.top), (x * CELL, inner.bottom - 1))
    for y in range(4, height - 1, 4):
        pygame.draw.line(s, config.COLOR_GRID, (inner.left, y * CELL), (inner.right - 1, y * CELL))
    if config.GLOW:
        pygame.draw.rect(s, scale(config.COLOR_WALL, 0.35), inner.inflate(4, 4), 3)
    pygame.draw.rect(s, config.COLOR_WALL, inner.inflate(2, 2), 1)
    return s


def make_background() -> pygame.Surface:
    s = pygame.Surface((W, H))
    s.fill(config.COLOR_HUD)
    s.blit(make_arena(config.GRID_W, config.GRID_H), (0, HUD))
    # Vignette: a tiny brightness map, smoothly scaled up and multiplied in.
    vignette = pygame.Surface((32, 18))
    for vy in range(18):
        for vx in range(32):
            dx, dy = (vx + 0.5) / 16 - 1, (vy + 0.5) / 9 - 1
            f = max(0.55, 1 - 0.45 * (dx * dx + dy * dy))
            vignette.set_at((vx, vy), (round(255 * f),) * 3)
    s.blit(pygame.transform.smoothscale(vignette, (W, H)), (0, 0), special_flags=pygame.BLEND_MULT)
    return s


def make_scanlines() -> pygame.Surface:
    s = pygame.Surface((W, H))
    s.fill(WHITE)
    for y in range(1, H, 2):
        pygame.draw.line(s, (196, 196, 210), (0, y), (W - 1, y))
    return s


class TitleTrails:
    """Light trails chasing round the logo, one per player."""

    RECT = pygame.Rect(220, 70, 520, 140)
    LENGTH = 70

    def __init__(self) -> None:
        self.s = 0.0
        self.tails: dict[str, list] = {}

    def _point(self, u: float) -> tuple[float, float]:
        r = self.RECT
        d = (u % 1.0) * 2 * (r.width + r.height)
        if d < r.width:
            return (r.left + d, r.top)
        d -= r.width
        if d < r.height:
            return (r.right, r.top + d)
        d -= r.height
        if d < r.width:
            return (r.right - d, r.bottom)
        return (r.left, r.bottom - (d - r.width))

    def update(self, dt: float, players: tuple[str, ...]) -> None:
        """One trail per player, spread evenly round the box, alternating direction."""
        self.s = (self.s + dt * 0.12) % 1.0
        for player in list(self.tails):
            if player not in players:
                del self.tails[player]
        for i, player in enumerate(players):
            offset = i / len(players)
            u = offset + self.s if i % 2 == 0 else offset - self.s
            tail = self.tails.setdefault(player, [])
            tail.append(self._point(u))
            del tail[:-self.LENGTH]

    def draw(self, surface: pygame.Surface) -> None:
        for player, tail in self.tails.items():
            color = config.PLAYER_COLORS[player]
            for width, k, hue in ((7, 0.35, color), (3, 1.0, lighten(color, 0.5))):
                if width > 3 and not config.GLOW:
                    continue
                for i in range(1, len(tail)):
                    pygame.draw.line(surface, scale(hue, k * i / len(tail)), tail[i - 1], tail[i], width)


# --- the renderer -----------------------------------------------------------------------


KEYBOARD_STICKS = {"p1": "WASD", "p2": "ARROWS"}  # the keys that stand in for each side's stick


class Renderer:
    RULES = (
        "DRIVE OVER H TO SPLIT INTO MIRRORED COPIES",
        "YOU ONLY LOSE WHEN EVERY COPY CRASHES",
        "DRIVE THROUGH A GHOST TRAIL TO MEASURE IT",
        "X: SWAP HEAD AND TAIL, SHIELD     Z: SHIELD",
    )

    def __init__(self, surface: pygame.Surface, devices: LastDevice | None = None) -> None:
        self.surface = surface
        # Which side of the keyboard or which pad was used last, so the hints
        # name what each side is holding. Sides are "p1" (left) and "p2" (right).
        self.devices = devices or LastDevice()
        self.font8, self.font16, self.font32, self.font48 = (load_font(n) for n in (8, 16, 32, 48))
        self.background = make_background()
        self.scanlines = make_scanlines() if config.SHOW_SCANLINES else None
        colors = config.PLAYER_COLORS
        self.solid_stamps = {p: make_stamps(c) for p, c in colors.items()}
        self.ghost_stamps = {p: make_stamps(c, ghost=True) for p, c in colors.items()}
        self.heads = {(p, False): make_glow(c, 15) for p, c in colors.items()}
        self.heads.update({(p, True): make_glow(c, 12, 0.75) for p, c in colors.items()})
        self.tokens = {kind: [make_token(self.font16, kind, 0.55 + 0.45 * i / 7) for i in range(8)]
                       for kind in config.GATE_COLORS}
        self.shield_head = make_glow(WHITE, 15)
        self.logo = make_logo(load_font(72))
        self.board = self.background.copy()
        self.ghost = {p: pygame.Surface((W, H), pygame.SRCALPHA) for p in colors}
        # What has been drawn on each ghost layer, so only that area is blitted:
        # a full-screen alpha blit per layer is most of a frame on a Pi 4.
        self.ghost_bounds: dict[str, pygame.Rect | None] = {p: None for p in colors}
        self.fx = Fx()
        self.title_trails = TitleTrails()
        self.round: rules.RoundState | None = None
        self.t = 0.0
        self._cache: dict = {}
        self.tutorial = TutorialScreen(self)
        self._state = None

    # --- per frame ------------------------------------------------------------------------

    def draw(self, match: Match, events: list, dt: float) -> None:
        self.t += dt
        if match.round is not self.round:
            self._reset(match.round)
        self._apply(events)
        self.fx.update(dt)
        if match.state == TUTORIAL and self._state != TUTORIAL:
            self.tutorial.reset()
        self._state = match.state
        if match.state == TITLE:
            self._draw_title(match, dt)
        elif match.state == TUTORIAL:
            self.tutorial.draw(self.surface, match.mode, match.t, dt)
        else:
            self._draw_arena(match)
            self._draw_hud(match)
            self._draw_banner(match)
            if match.paused:
                self._draw_pause(match)
        if self.scanlines is not None:
            self.surface.blit(self.scanlines, (0, 0), special_flags=pygame.BLEND_MULT)

    def _reset(self, round_state) -> None:
        self.board.blit(self.background, (0, 0))
        for p, layer in self.ghost.items():
            layer.fill((0, 0, 0, 0))
            self.ghost_bounds[p] = None
        self.fx.clear()
        self.round = round_state

    def _apply(self, events: list) -> None:
        for e in events:
            if isinstance(e, rules.Moved):
                if e.node is None:
                    self._stamp(self.board, self.solid_stamps[e.player], e.frm, e.to, pygame.BLEND_MAX)
                elif (e.to[0] + e.to[1]) % 2 == 0:  # every other cell: a dashed ghost trail
                    area = self._stamp(self.ghost[e.player], self.ghost_stamps[e.player], e.frm, e.to,
                                       pygame.BLEND_RGBA_MAX)
                    bounds = self.ghost_bounds[e.player]
                    self.ghost_bounds[e.player] = area if bounds is None else bounds.union(area)
                continue
            color = config.PLAYER_COLORS.get(getattr(e, "player", None), WHITE)
            if isinstance(e, rules.Split):
                self.fx.ring(cell_px(e.pos), color)
            elif isinstance(e, rules.Collapse):
                for path in e.solidified:
                    for a, b in zip(path, path[1:]):
                        self._stamp(self.board, self.solid_stamps[e.player], a, b, pygame.BLEND_MAX)
                self._rebuild_ghost(e.player)
                self.fx.dissolve([cell_px(c) for c in e.dissolved], color)
                for pos in e.at:
                    self.fx.ring(cell_px(pos), lighten(color, 0.5))
            elif isinstance(e, rules.Teleported):
                self.fx.ring(cell_px(e.frm), config.GATE_COLORS["X"])
                self.fx.ring(cell_px(e.to), config.GATE_COLORS["X"], life=0.6)
                self.fx.burst(cell_px(e.to), config.GATE_COLORS["X"], count=24, speed=120)
            elif isinstance(e, rules.Measured):
                self.fx.ring(cell_px(e.pos), WHITE, life=0.6)
                self.fx.burst(cell_px(e.pos), WHITE, count=16, speed=90)
            elif isinstance(e, rules.Crash):
                self.fx.burst(cell_px(e.pos), lighten(color, 0.3))
                self.fx.kick(5)
            elif isinstance(e, rules.PickedUp):
                self.fx.burst(cell_px(e.pos), config.GATE_COLORS[e.kind], count=20, speed=100, life=0.4)

    def _rebuild_ghost(self, player: str) -> None:
        """Redraw a player's ghost layer from the copies still in play, after
        some of them were eliminated (their trails are gone from the state)."""
        layer = self.ghost[player]
        layer.fill((0, 0, 0, 0))
        self.ghost_bounds[player] = None
        pl = self.round.players.get(player) if self.round else None
        if pl is None:
            return
        for node in pl.nodes.values():
            for a, b in zip(node.cells, node.cells[1:]):
                if (b[0] + b[1]) % 2 == 0:
                    area = self._stamp(layer, self.ghost_stamps[player], a, b, pygame.BLEND_RGBA_MAX)
                    bounds = self.ghost_bounds[player]
                    self.ghost_bounds[player] = area if bounds is None else bounds.union(area)

    @staticmethod
    def _stamp(target: pygame.Surface, stamps: dict, a, b, flags: int) -> pygame.Rect:
        """Draw one segment; returns the area it touched."""
        (ax, ay), (bx, by) = cell_px(a), cell_px(b)
        if abs(ax - bx) + abs(ay - by) != CELL:  # only ever neighbouring cells
            return pygame.Rect(ax, ay, 0, 0)
        return target.blit(stamps[ay == by], (min(ax, bx) - GLOW_R, min(ay, by) - GLOW_R), special_flags=flags)

    # --- the arena --------------------------------------------------------------------------

    def _draw_arena(self, match: Match) -> None:
        s = self.surface
        ox, oy = self.fx.offset()
        if ox or oy:
            s.fill(config.COLOR_BACKGROUND)
        s.blit(self.board, (ox, oy))
        rs = self.round
        if rs is None:
            return
        for i, (p, pl) in enumerate(rs.players.items()):
            bounds = self.ghost_bounds[p]
            if pl.is_split and bounds is not None:
                layer = self.ghost[p]
                layer.set_alpha(round(205 + 50 * math.sin(self.t * 23 + i * 2.1)))
                s.blit(layer, (bounds.x + ox, bounds.y + oy), bounds)
        level = int((0.5 + 0.5 * math.sin(self.t * 6)) * 7.999)
        for gate in rs.gates:
            token = self.tokens[gate.kind][level]
            half = token.get_width() // 2
            x, y = cell_px(gate.pos)
            s.blit(token, (x - half + ox, y - half + oy), special_flags=pygame.BLEND_ADD)
        frac = match.tick_fraction if match.state == ROUND else 1.0
        for p, pl in rs.players.items():
            if not pl.alive:
                continue
            for bike in pl.bikes:
                (px, py), (qx, qy) = cell_px(bike.prev or bike.pos), cell_px(bike.pos)
                sprite = self.heads[(p, bike.node is not None)]
                if bike.shield > 0 and int(self.t * 14) % 2 == 0:
                    sprite = self.shield_head
                r = sprite.get_width() // 2
                x, y = round(px + (qx - px) * frac), round(py + (qy - py) * frac)
                s.blit(sprite, (x - r + ox, y - r + oy), special_flags=pygame.BLEND_ADD)
        self.fx.draw(s)

    def _draw_hud(self, match: Match) -> None:
        """One block per player: name, superposition bar, round pips. The left
        pad's players sit on the left, the right pad's on the right."""
        s = self.surface
        s.fill(config.COLOR_HUD, (0, 0, W, HUD))
        pygame.draw.line(s, scale(config.COLOR_WALL, 0.6), (0, HUD - 1), (W - 1, HUD - 1))
        rs = self.round
        order = [p for p in ("p1", "p3", "p4", "p2") if p in match.players]
        block_w = W // len(order)
        for i, p in enumerate(order):
            color = config.PLAYER_COLORS[p]
            pl = rs.players[p] if rs else None
            x0 = i * block_w
            label = self._plain(p.upper(), self.font16, color if pl is None or pl.alive else scale(color, 0.35))
            s.blit(label, (x0 + 10, 10))
            pips_w = config.ROUNDS_TO_WIN * 14
            bar = pygame.Rect(x0 + 52, 13, block_w - 52 - pips_w - 24, 10)
            s.fill((14, 18, 34), bar)
            meter = pl.meter if pl else 0.0
            fill_w = round(bar.width * meter / config.SUPERPOSITION_MAX)
            if fill_w:
                s.fill(scale(color, 0.7 + 0.3 * math.sin(self.t * 20)), (bar.x, bar.y, fill_w, bar.height))
            for k in range(1, round(config.SUPERPOSITION_MAX / config.H_TIME)):
                tx = bar.x + round(bar.width * k * config.H_TIME / config.SUPERPOSITION_MAX)
                pygame.draw.line(s, (60, 66, 100), (tx, bar.top), (tx, bar.bottom - 1))
            shielded = pl is not None and any(b.shield > 0 for b in pl.bikes)
            border = WHITE if shielded and int(self.t * 8) % 2 == 0 else scale(color, 0.5)
            pygame.draw.rect(s, border, bar.inflate(4, 4), 1)
            for k in range(config.ROUNDS_TO_WIN):
                pip = pygame.Rect(bar.right + 12 + k * 14, 12, 10, 12)
                if k < match.scores.get(p, 0):
                    s.fill(color, pip)
                else:
                    pygame.draw.rect(s, scale(color, 0.45), pip, 1)

    def _draw_banner(self, match: Match) -> None:
        state = match.state
        if state == COUNTDOWN:
            self._center(self._glow(str(max(1, 3 - int(match.t))), self.font48, WHITE), H // 2)
        elif state == ROUND and match.round_time < 0.7:
            self._center(self._glow("GO!", self.font48, WHITE), H // 2)
        elif state == ROUND_RESULT:
            winner = match.last_winner
            if winner:
                self._center(self._glow(f"{winner.upper()} TAKES THE ROUND", self.font32,
                                        config.PLAYER_COLORS[winner]), H // 2)
            else:
                self._center(self._glow("DRAW - REPLAY", self.font32, WHITE), H // 2)
        elif state == MATCH_RESULT:
            winner = match.match_winner or match.players[0]
            self._center(self._glow(f"{winner.upper()} WINS", self.font48, config.PLAYER_COLORS[winner]),
                         H // 2 - 40)
            scores = [self._glow(str(match.scores[p]), self.font32, config.PLAYER_COLORS[p]) for p in match.players]
            gap = 90
            x = W // 2 - gap * (len(scores) - 1) // 2
            for img in scores:
                self.surface.blit(img, (x - img.get_width() // 2, H // 2 + 24 - img.get_height() // 2),
                                  special_flags=pygame.BLEND_ADD)
                x += gap
            if match.t >= config.MATCH_RESULT_LOCK and not self.devices.everyone_on(PAD):
                keys = self.key_hint(((("a", "start"), "REMATCH"), (("b",), "TITLE")), PLAYERS, self.font16,
                                     config.COLOR_TEXT)
                self._center(keys, H // 2 + 88, add=False)
            elif match.t >= config.MATCH_RESULT_LOCK:
                a, start, b = (self.name(k) for k in ("a", "start", "b"))
                self._center(self._plain(f"{a} / {start}: REMATCH      {b}: TITLE", self.font16, config.COLOR_TEXT),
                             H // 2 + 88, add=False)

    def _draw_pause(self, match: Match) -> None:
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((*config.COLOR_BACKGROUND, 190))
        self.surface.blit(veil, (0, 0))
        self._center(self._glow("PAUSED", self.font48, WHITE), H // 2 - 60)
        for i, item in enumerate(PAUSE_ITEMS):
            active = i == match.pause_index
            label = f"> {item} <" if active else item
            self._center(self._glow(label, self.font16, config.COLOR_FPS if active else config.COLOR_TEXT),
                         H // 2 + 6 + i * 34)
        side = self.devices.latest  # one player works the menu
        if self.devices[side] == KEYBOARD:
            keys = self.key_hint(((("stick",), "CHOOSE"), (("a",), "PICK"), (("start",), "RESUME")), (side,),
                                 self.font8, config.COLOR_DIM)
            self._center(keys, H // 2 + 96, add=False)
            return
        stick, pick, start, back = (self.name(k, side) for k in ("stick", "a", "start", "b"))
        self._center(self._plain(f"{stick}: CHOOSE    {pick}: PICK    {start} / {back}: RESUME", self.font8,
                                 config.COLOR_DIM),
                     H // 2 + 96, add=False)

    # --- button names ---------------------------------------------------------------------

    def name(self, control: str, side: str | None = None) -> str:
        """A control's on-screen name for one side's device, or for both sides'
        when `side` is None (e.g. "SPACE / ENTER"). "stick" is the stick or the
        direction keys, "face" the X Y B A buttons that steer."""
        if side is None:
            return " / ".join(dict.fromkeys(self.name(control, p) for p in PLAYERS))
        on_keys = self.devices[side] == KEYBOARD
        if control == "stick":
            return KEYBOARD_STICKS[side] if on_keys else "STICK"
        if control == "face":
            return " ".join(self.devices.label(b, side) for b in ("x", "y", "b", "a"))
        return self.devices.label(control, side)

    def key_items(self, parts, sides) -> tuple:
        """keycaps.hint_items for hints a keyboard player reads: parts =
        ((controls, action), ...); each side's keys become keycaps, a pad's
        buttons (and WASD / ARROWS) are written, so a key never passes for a
        pad button."""
        def name(control, side):
            return self.name(control, side), self.devices[side] == KEYBOARD and control != "stick"
        return keycaps.hint_items(parts, sides, name)

    def key_hint(self, parts, sides, font, color) -> pygame.Surface:
        return self.key_line(self.key_items(parts, sides), font, color)

    def key_line(self, items, font, color) -> pygame.Surface:
        """keycaps.key_hint_surface in this game's colours, cached."""
        key = ("keys", items, id(font), color)
        if key not in self._cache:
            self._cache[key] = keycaps.key_hint_surface(font, items, config.COLOR_BACKGROUND, config.COLOR_DIM,
                                                        config.COLOR_TEXT, color, config.COLOR_TEXT)
        return self._cache[key]

    def _quit_keys(self) -> tuple:
        """The quit combo for key_line, as keycaps: each side's two keys (or
        buttons) together, "SPACE + L-SHIFT / ENTER + R-SHIFT"."""
        keys: list[str] = []
        for side in PLAYERS:
            combo = [self.name("start", side), "+", self.name("select", side)]
            if self.devices[side] != KEYBOARD:
                combo = [keycaps.Plain(" + ".join(combo[::2]))]
            keys += (["/"] if keys else []) + combo
        return tuple(keys)

    def _quit_combo(self) -> str:
        return " / ".join(dict.fromkeys(f"{self.name('start', p)} + {self.name('select', p)}" for p in PLAYERS))

    # --- the title ------------------------------------------------------------------------

    def _draw_title(self, match: Match, dt: float) -> None:
        s = self.surface
        s.blit(self.background, (0, 0))
        s.fill(config.COLOR_BACKGROUND, (0, 0, W, HUD))
        self.title_trails.update(dt, match.players)
        self.title_trails.draw(s)
        self._center(self.logo, 140)
        y = 250
        for line in self.RULES:
            self._center(self._plain(line, self.font16, config.COLOR_TEXT), y, add=False)
            y += 26
        players, quit_ = (TITLE_ITEMS[match.title_index] == item for item in TITLE_ITEMS)
        mode_color = config.COLOR_FPS if players else config.COLOR_DIM
        self._center(self._glow(f"<  {match.mode} PLAYERS  >", self.font32, mode_color), 380)
        self._center(self._glow("> QUIT <" if quit_ else "QUIT", self.font16,
                                config.COLOR_FPS if quit_ else config.COLOR_DIM), 422)
        if int(self.t * 2) % 2 == 0:
            self._center(self._glow(f"PRESS {self.name('start')}", self.font32, WHITE), 460)
        if match.mode == 4:
            if self.devices.everyone_on(PAD):
                sides = "EACH PAD: THE STICK IS ONE PLAYER, THE X Y B A BUTTONS ANOTHER"
                self._center(self._plain(sides, self.font8, config.COLOR_TEXT), 494, add=False)
            else:  # each side's own keys (as keycaps) or buttons
                items = []
                for label, (side, stick, face) in (("LEFT", ("p1", "P1", "P3")), ("RIGHT", ("p2", "P2", "P4"))):
                    face_keys = tuple(self.devices.label(b, side) for b in ("x", "y", "b", "a"))
                    if self.devices[side] != KEYBOARD:
                        face_keys = (keycaps.Plain(" ".join(face_keys)),)
                    items.append(((keycaps.Plain(f"{label}: {stick} {self.name('stick', side)}, {face} "),
                                   *face_keys), ""))
                self._center(self.key_line(tuple(items), self.font8, config.COLOR_TEXT), 494, add=False)
        if not self.devices.everyone_on(PAD):
            keys = self.key_items(((("stick",), "CHOOSE"), (("a",), "PICK"), (("start",), "PLAY")), PLAYERS)
            items = (*keys, ((keycaps.Plain("QUIT: "), *self._quit_keys()), ""))
            self._center(self.key_line(items, self.font8, config.COLOR_DIM), 512, add=False)
            return
        stick, pick, start = (self.name(k) for k in ("stick", "a", "start"))
        self._center(self._plain(f"{stick}: CHOOSE     {pick}: PICK     {start}: PLAY     QUIT: {self._quit_combo()}",
                                 self.font8, config.COLOR_DIM), 512, add=False)

    # --- text -------------------------------------------------------------------------------

    def _plain(self, text: str, font: pygame.font.Font, color) -> pygame.Surface:
        key = ("plain", text, id(font), color)
        if key not in self._cache:
            self._cache[key] = font.render(text, False, color)
        return self._cache[key]

    def _glow(self, text: str, font: pygame.font.Font, color) -> pygame.Surface:
        key = ("glow", text, id(font), color)
        if key not in self._cache:
            self._cache[key] = glow_text(font, text, color)
        return self._cache[key]

    def _center(self, img: pygame.Surface, cy: int, add: bool = True) -> None:
        pos = (W // 2 - img.get_width() // 2, cy - img.get_height() // 2)
        self.surface.blit(img, pos, special_flags=pygame.BLEND_ADD if add else 0)
