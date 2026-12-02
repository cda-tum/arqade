"""Everything on screen: the slope (SlopeView), the HUD and every screen.

The snow is a canvas that scrolls with the view: new rows are painted as they
come in (the snow's texture, powder, ice, moguls) and the skiers' tracks are
drawn into it, so they stay where they were cut, and split in two where a
skier is in superposition. Everything that stands up (trees, rocks, kickers,
rails, skiers) is drawn over it each frame, back to front.
"""

from __future__ import annotations

import math
import random

import pygame

from shredinger import config, sprites
from shredinger.course import BANNER, DROP, GROUND, KICKER, MOGUL, ORB, POWDER, RAIL, ROCK, TREE
from shredinger.fonts import load_font
from shredinger.match import (
    HISCORES, NAME_ENTRY, PAUSE_ITEMS, PLAY, RESULTS, ROW_BOTS, ROW_LEVEL, ROW_PLAYERS, TITLE, TITLE_ROWS,
    TUTORIAL,
)
from shredinger.race import COUNTDOWN
from shredinger.skier import AIR, CRASH, RAIL as ON_RAIL, RIDE
from shredinger.sprites import INK, NAVY, QUANTUM, QUANTUM_LIGHT, WHITE
from shredinger.tutorial import GOAL, VIEW_H as DEMO_H, VIEW_W as DEMO_W

W, H = config.INTERNAL_WIDTH, config.INTERNAL_HEIGHT
LIFT = config.DRAW_LIFT
GOLD = (250, 210, 60)
GOOD = (70, 200, 110)
BAD = (230, 70, 70)


# --- Text ------------------------------------------------------------------------------------

_text_cache: dict = {}


def text(s: str, size: int = 8, color=WHITE, outline=INK) -> pygame.Surface:
    """Pixel text, optionally with a 1 px outline (readable on snow and on dark)."""
    key = (s, size, color, outline)
    surf = _text_cache.get(key)
    if surf is None:
        font = load_font(size)
        body = font.render(s, False, color)
        if outline is None:
            surf = body
        else:
            edge = font.render(s, False, outline)
            surf = pygame.Surface((body.get_width() + 2, body.get_height() + 2), pygame.SRCALPHA)
            for dx, dy in ((0, 1), (1, 0), (2, 1), (1, 2), (0, 0), (2, 0), (0, 2), (2, 2)):
                surf.blit(edge, (dx, dy))
            surf.blit(body, (1, 1))
        if len(_text_cache) > 600:
            _text_cache.clear()
        _text_cache[key] = surf
    return surf


def blit_center(target: pygame.Surface, surf: pygame.Surface, cx: float, y: float) -> None:
    target.blit(surf, (round(cx - surf.get_width() / 2), round(y)))


def panel(target: pygame.Surface, rect, alpha: int = 215, border=WHITE) -> None:
    rect = pygame.Rect(rect)
    box = pygame.Surface(rect.size, pygame.SRCALPHA)
    box.fill(NAVY + (alpha,))
    target.blit(box, rect)
    pygame.draw.rect(target, border, rect, 1)


# --- The slope -------------------------------------------------------------------------------

class SlopeView:
    """Draws one race's slope into a surface of `size`, whose left edge is
    world x = x_off (the title and the run use the whole width; the HOW TO
    PLAY demo a narrow window onto its own slope)."""

    def __init__(self, size: tuple[int, int] = (W, H), x_off: int = 0) -> None:
        self.w, self.h = size
        self.x_off = x_off
        self.canvas = pygame.Surface(size)
        self.race = None
        self.top = 0
        self.trails: dict = {}
        self.particles: list[list] = []
        self.texts: list[list] = []
        self.rng = random.Random(3)
        self.clock = 0.0

    # --- the snow canvas -----------------------------------------------------------------

    def _attach(self, race) -> None:
        if race is not self.race:
            self.race = race
            self.trails.clear()
            self.particles.clear()
            self.texts.clear()
            self.top = int(race.cam)
            self._paint(self.top, self.top + self.h)

    def _scroll(self, cam: float) -> None:
        new_top = int(cam)
        dy = new_top - self.top
        if dy == 0:
            return
        if dy < 0 or dy >= self.h:
            self.top = new_top
            self._paint(new_top, new_top + self.h)
            return
        self.canvas.scroll(0, -dy)
        old_bottom = self.top + self.h
        self.top = new_top
        self._paint(old_bottom, new_top + self.h)

    def _paint(self, wy0: int, wy1: int) -> None:
        """World rows wy0..wy1 onto the canvas: snow, then the flat things on it."""
        tile = sprites.snow_tile(self.w)
        y = wy0
        while y < wy1:
            ty = y % sprites.TILE_H
            n = min(wy1 - y, sprites.TILE_H - ty)
            self.canvas.blit(tile, (0, y - self.top), (0, ty, self.w, n))
            y += n
        clip = pygame.Rect(0, wy0 - self.top, self.w, wy1 - wy0)
        self.canvas.set_clip(clip)
        for thing in self.race.course.between(wy0 - 2, wy1 + 2):
            if thing.kind not in GROUND:
                continue
            if thing.kind == MOGUL:
                img = sprites.mogul(int(thing.radius))
                pos = (thing.x - thing.radius - self.x_off, thing.y - thing.radius - self.top)
            else:
                img = sprites.patch("powder" if thing.kind == POWDER else "ice", int(thing.w), int(thing.h))
                pos = (thing.left - self.x_off, thing.top - self.top)
            self.canvas.blit(img, (round(pos[0]), round(pos[1])))
        self.canvas.set_clip(None)

    def _tracks(self, race) -> None:
        """Cut this frame of every skier on the snow into the canvas (both branches of one in
        superposition). The ends are kept in world coordinates, as the canvas scrolls."""
        for s in race.skiers:
            on_snow = s.state in (RIDE, CRASH) and s.z <= 0
            branches = s.branches
            for i, bx in enumerate(branches):
                key = (s.id, i, len(branches))
                last = self.trails.get(key)
                if on_snow and last is not None:
                    nx, ny = bx - self.x_off, s.y - self.top
                    lx, ly = last[0] - self.x_off, last[1] - self.top
                    if s.state == CRASH:
                        pygame.draw.circle(self.canvas, sprites.TRACK, (nx, ny), 2)
                    else:
                        a = math.radians(s.heading)
                        ox, oy = math.cos(a) * 2, -math.sin(a) * 2
                        for side in (-1, 1):
                            pygame.draw.line(self.canvas, sprites.TRACK, (lx + side * ox, ly + side * oy),
                                             (nx + side * ox, ny + side * oy))
                self.trails[key] = (bx, s.y) if on_snow else None
            for n in (1, 2):   # a split or a collapse starts the other trail afresh
                if n != len(branches):
                    for i in range(n):
                        self.trails.pop((s.id, i, n), None)

    # --- events: particles and floating words ----------------------------------------------

    def feed(self, race, events: list[tuple], dt: float) -> None:
        self.clock += dt
        for e in events:
            kind = e[0]
            s = race.by_id.get(e[1]) if len(e) > 1 and isinstance(e[1], str) else None
            if s is None:
                continue
            if kind == "trick":
                name, total, combo, lucky = e[2], e[3], e[4], e[5]
                label = f"{name} +{total}"
                self._say(s, label, s.color)
                if lucky > 1.0:
                    self._say(s, f"LUCKY x{lucky:.1f}", GOLD, dy=-10)
                elif combo > 1:
                    self._say(s, f"COMBO x{combo}", WHITE, dy=-10)
            elif kind == "measure":
                p, landed = e[2], e[3]
                self._say(s, f"{round(p * 100)}% {'LANDED' if landed else 'WIPEOUT'}", GOOD if landed else BAD, dy=10)
            elif kind == "crash":
                self._burst(s.x, s.y, 14, sprites.SNOW_GLINT, 90)
            elif kind == "land":
                self._burst(s.x, s.y, 6, sprites.SNOW_GLINT, 50)
            elif kind == "collapse":
                self._burst(s.x, s.y, 10, QUANTUM_LIGHT, 70)
                if e[2] == "time":
                    self._say(s, "MEASURED", QUANTUM_LIGHT)
            elif kind == "saved":
                self._say(s, f"COLLAPSE SAVE +{e[2]}", QUANTUM_LIGHT, dy=-10)
            elif kind == "split":
                self._say(s, "SUPERPOSITION!", QUANTUM_LIGHT)
            elif kind == "tunnelled":
                self._say(s, f"TUNNEL +{e[2]}", sprites.ORB_LIGHT)
            elif kind == "tunnel":
                self._burst(s.x, s.y, 8, sprites.ORB, 60)
            elif kind == "orb":
                self._burst(s.x, s.y, 8, sprites.ORB_LIGHT, 50)
                self._say(s, "+ψ", sprites.ORB_LIGHT)
            elif kind == "pulled":
                self._burst(s.x, s.y, 12, QUANTUM_LIGHT, 60)
            elif kind == "finish":
                self._say(s, _ordinal(e[2]) + (f" +{e[3]}" if e[3] else ""), GOLD, dy=-14)
        for s in race.skiers:   # spray from hard carving
            if s.state == RIDE and s.speed > 120 and abs(s.heading) > 40 and self.rng.random() < 0.5:
                side = -1 if s.heading > 0 else 1
                self.particles.append([s.x + side * 3, s.y, 1.0, side * self.rng.uniform(10, 40),
                                       -self.rng.uniform(0, 30), self.rng.uniform(20, 50), 0.4, sprites.SNOW_GLINT])
        alive = []
        for p in self.particles:
            p[0] += p[3] * dt
            p[1] += p[4] * dt
            p[5] -= 300 * dt
            p[2] = max(0.0, p[2] + p[5] * dt)
            p[6] -= dt
            if p[6] > 0:
                alive.append(p)
        self.particles = alive[-220:]
        for t in self.texts:
            t[2] -= 18 * dt
            t[4] -= dt
        self.texts = [t for t in self.texts if t[4] > 0]

    def _say(self, s, words: str, color, dy: float = 0.0) -> None:
        self.texts.append([words, s.x, s.y - 26 - s.z * LIFT + dy, color, 1.3])

    def _burst(self, x: float, y: float, n: int, color, speed: float) -> None:
        for _ in range(n):
            a = self.rng.uniform(0, math.tau)
            v = self.rng.uniform(0.3, 1.0) * speed
            self.particles.append([x, y, 2.0, math.cos(a) * v, math.sin(a) * v * 0.6,
                                   self.rng.uniform(30, 90), self.rng.uniform(0.3, 0.6), color])

    # --- drawing ------------------------------------------------------------------------

    def draw(self, target: pygame.Surface, race) -> None:
        self._attach(race)
        self._scroll(race.cam)
        self._tracks(race)
        target.blit(self.canvas, (0, 0))
        cam = self.top   # whole pixels, the same as the canvas
        things = race.course.between(cam - 50, cam + self.h + 50)
        xo = self.x_off
        # Flat things first.
        for t in things:
            if t.kind == DROP:
                img = sprites.cliff(int(t.w), int(t.face))
                target.blit(img, (round(t.x - xo), round(t.y - cam)))
            elif t.kind == KICKER:
                img = sprites.kicker(t.size, t.quantum)
                target.blit(img, (round(t.left - xo - 4), round(t.top - cam - 4)))
            elif t.kind == BANNER:   # the line and the banner over it, behind everyone
                self._line(target, t, cam)
                self._banner(target, t, cam)
        # Shadows on the snow.
        for s in race.skiers:
            if s.z > 0 or s.state == ON_RAIL:
                size = max(4, int(12 - s.z * 0.08))
                img = sprites.shadow(size, max(2, size // 2))
                for bx in s.branches:
                    target.blit(img, (round(bx - xo - size / 2), round(s.y - cam - size / 4)))
        for t in things:
            if t.kind == RAIL:
                self._rail(target, t, cam)
            elif t.kind == ORB and not t.taken:
                img = sprites.orb(self.clock + t.uid * 0.37)
                bob = math.sin(self.clock * 4 + t.uid) * 1.5
                target.blit(img, (round(t.x - xo - 8), round(t.y - cam - 12 + bob)))
        # Standing things and skiers, back to front.
        upright = [(t.y, 0, t) for t in things if t.kind in (TREE, ROCK)]
        upright += [(s.y, 1, s) for s in race.skiers]
        upright.sort(key=lambda item: (item[0], item[1]))
        for _y, is_skier, item in upright:
            if is_skier:
                self._skier(target, item, cam)
            elif item.kind == TREE:
                img = sprites.tree(item.size)
                sh = sprites.shadow(img.get_width(), 5)
                target.blit(sh, (round(item.x - xo - img.get_width() / 2 + 3), round(item.y - cam - 3)))
                target.blit(img, (round(item.x - xo - img.get_width() / 2), round(item.y - cam - img.get_height() + 1)))
            elif item.kind == ROCK:
                img = sprites.rock(item.size)
                target.blit(img, (round(item.x - xo - img.get_width() / 2), round(item.y - cam - img.get_height() + 3)))
        for p in self.particles:
            pygame.draw.rect(target, p[7], (round(p[0] - xo), round(p[1] - cam - p[2]), 2, 2))
        for words, x, y, color, life in self.texts:
            img = text(words, 8, color)
            if life < 0.3:
                img = img.copy()
                img.set_alpha(int(255 * life / 0.3))
            blit_center(target, img, min(max(x - xo, img.get_width() / 2 + 2), self.w - img.get_width() / 2 - 2),
                        y - cam)

    def _line(self, target, banner, cam) -> None:
        y = round(banner.y - cam)
        x0, x1 = config.SLOPE_LEFT - self.x_off, config.SLOPE_RIGHT - self.x_off
        if banner.text == "FINISH":
            for i, x in enumerate(range(x0, x1, 6)):
                for row in range(2):
                    color = INK if (i + row) % 2 else WHITE
                    pygame.draw.rect(target, color, (x, y - 3 + row * 3, 6, 3))
        else:
            for x in range(x0, x1, 10):
                pygame.draw.rect(target, (40, 110, 235), (x, y - 1, 6, 2))

    def _banner(self, target, banner, cam) -> None:
        y = round(banner.y - cam)
        x0, x1 = config.SLOPE_LEFT - self.x_off, config.SLOPE_RIGHT - self.x_off
        for x in (x0 + 2, x1 - 2):
            pygame.draw.line(target, sprites.POLE, (x, y), (x, y - 48), 2)
        label = text(banner.text, 16, WHITE, None)
        box = pygame.Rect(0, 0, label.get_width() + 16, 22)
        box.midbottom = ((x0 + x1) // 2, y - 32)
        pygame.draw.line(target, sprites.POLE, (x0 + 2, y - 46), (box.left, box.top + 4))
        pygame.draw.line(target, sprites.POLE, (x1 - 2, y - 46), (box.right, box.top + 4))
        pygame.draw.rect(target, (40, 110, 235) if banner.text == "START" else INK, box)
        pygame.draw.rect(target, WHITE, box, 1)
        target.blit(label, (box.x + 8, box.y + 4))

    def _rail(self, target, rail, cam) -> None:
        xo = self.x_off
        lift = config.RAIL_HEIGHT * LIFT
        a = (rail.x - xo, rail.y - cam)
        b = (rail.x1 - xo, rail.y1 - cam)
        pygame.draw.line(target, sprites.SHADOW, (a[0] + 2, a[1] + 1), (b[0] + 2, b[1] + 1), 2)
        for k in (0.0, 0.5, 1.0):
            px, py = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
            pygame.draw.line(target, sprites.RAIL_DARK, (px, py), (px, py - lift), 2)
        pygame.draw.line(target, sprites.RAIL_DARK, (a[0], a[1] - lift + 1), (b[0], b[1] - lift + 1), 3)
        pygame.draw.line(target, sprites.RAIL_METAL, (a[0], a[1] - lift), (b[0], b[1] - lift), 2)
        pygame.draw.line(target, sprites.RAIL_LIGHT, (a[0] - 1, a[1] - lift), (b[0] - 1, b[1] - lift), 1)

    def _skier(self, target, s, cam) -> None:
        xo = self.x_off
        if s.safe_t > 0 and int(s.safe_t * 10) % 2:
            return
        lift = s.z * LIFT
        scale = 1.25 + min(s.z, 80) / 100
        yaw = s.heading + s.facing + s.spin
        pose = "ride"
        if s.state == CRASH:
            pose, yaw = "crash", s.heading + s.tumble
        elif s.state == AIR and s.grabbing:
            pose = "grab"
        elif s.state == RIDE and s.prev.lean > 0.5:
            pose = "tuck"
        outline = WHITE if s.human else None
        y = s.y - cam - lift
        if s.measure is not None and s.measure.t < 0.8:
            self._ghost(target, s, cam)
        if s.superposed:
            xs = s.branches
            for i in range(9):   # the wave that joins the two branches
                k = i / 8
                wx = xs[0] + (xs[1] - xs[0]) * k
                wy = y + math.sin(k * math.pi * 3 + self.clock * 12) * 2
                target.set_at((round(wx - xo), round(wy)), QUANTUM_LIGHT)
            for bx in xs:
                self._sprite(target, bx - xo, y, yaw, s.flip, s.color, scale, pose, outline, alpha=150)
        elif s.tunnel_t > 0:
            r = 6 + (config.TUNNEL_TIME - s.tunnel_t) * 22
            pygame.draw.circle(target, sprites.ORB, (round(s.x - xo), round(y)), round(r), 1)
            wobble = math.sin(self.clock * 40) * 1.5
            self._sprite(target, s.x - xo + wobble, y, yaw, s.flip, s.color, scale, pose, outline, alpha=110)
        else:
            sprites.draw_skier(target, s.x - xo, y, yaw, s.flip, s.color, scale, pose, outline)
        if s.state == AIR and (s.spin % 180 or s.flip % 360) and s.time_to_land() < 0.35:
            p = s.landing_p()
            if p < 0.999:   # it's going to be a measurement: show the odds as it comes down
                blit_center(target, text(f"{round(p * 100)}%", 8, GOOD if p > 0.5 else BAD), s.x - xo, y - 22)
        tag = text(s.label, 8, s.color if s.human else WHITE)
        blit_center(target, tag, s.x - xo, y - 18 - (6 if s.state == AIR else 0))

    def _sprite(self, target, x, y, yaw, flip, color, scale, pose, outline, alpha) -> None:
        tmp = pygame.Surface((40, 40), pygame.SRCALPHA)
        sprites.draw_skier(tmp, 20, 20, yaw, flip, color, scale, pose, outline)
        tmp.set_alpha(alpha)
        target.blit(tmp, (round(x - 20), round(y - 20)))

    def _ghost(self, target, s, cam) -> None:
        """The outcome that didn't happen, fading: a landing is a measurement."""
        m = s.measure
        alpha = int(150 * (1 - m.t / 0.8))
        pose = "ride" if not m.landed else "crash"
        yaw = s.heading if not m.landed else s.heading + m.t * 900
        color = sprites.shade(s.color, 0.4)
        x, y = m.x - self.x_off + (m.t * 30 if m.landed else 0), m.y - cam - m.t * 10
        self._sprite(target, x, y, yaw, 0, color, 1.0, pose, None, alpha)


def _ordinal(n: int) -> str:
    return f"{n}{'ST' if n == 1 else 'ND' if n == 2 else 'RD' if n == 3 else 'TH'}"


# --- The screens -------------------------------------------------------------------------------

class Renderer:
    def __init__(self, surface: pygame.Surface, device=None) -> None:
        self.surface = surface
        self.device = device
        self.view = SlopeView()
        self.demo_view = SlopeView((DEMO_W, DEMO_H), x_off=320 - DEMO_W // 2)
        self.clock = 0.0

    def draw(self, match, events: list[tuple], dt: float) -> None:
        self.clock += dt
        surf = self.surface
        state = match.state
        if state == TITLE:
            self.view.feed(match.demo, [], dt)
            self.view.draw(surf, match.demo)
            self._title(match)
        elif state == TUTORIAL:
            self._tutorial(match, dt)
        elif state == PLAY:
            race = match.race
            if not match.paused:
                self.view.feed(race, events, dt)
            self.view.draw(surf, race)
            self._hud(race)
            if race.state == COUNTDOWN:
                self._countdown(race)
            if match.paused:
                self._pause(match)
        elif state == RESULTS:
            self.view.draw(surf, match.race)
            self._results(match)
        elif state == NAME_ENTRY:
            self.view.draw(surf, match.race)
            self._name_entry(match)
        elif state == HISCORES:
            self._snow_backdrop()
            self._hiscores(match)

    # --- in the run ---------------------------------------------------------------------------

    def _hud(self, race) -> None:
        surf = self.surface
        band = pygame.Surface((W, 16), pygame.SRCALPHA)
        band.fill(NAVY + (190,))
        surf.blit(band, (0, 0))
        n = len(race.skiers)
        cell = min(128, W // max(1, n))
        for i, s in enumerate(race.skiers):
            x = 6 + i * cell
            pygame.draw.rect(surf, s.color, (x, 4, 8, 8))
            pygame.draw.rect(surf, WHITE if s.human else INK, (x, 4, 8, 8), 1)
            surf.blit(text(s.label, 8, WHITE, None), (x + 11, 4))
            score = text(f"{s.score:>6}", 8, GOLD if s.human else WHITE, None)
            surf.blit(score, (x + 11 + 8 * len(s.label) + 4, 4))
            if s.combo > 1:
                surf.blit(text(f"x{s.combo}", 8, QUANTUM_LIGHT, None), (x + 11 + 8 * len(s.label) + 4 + score.get_width() + 2, 4))
            if s.human:
                for k in range(config.TUNNEL_MAX):
                    color = sprites.ORB if k < s.charges else (60, 70, 100)
                    pygame.draw.circle(surf, color, (x + 13 + k * 8, 22), 3)
        # How far down the run everyone is: a bar on the right.
        top, bottom = 26, H - 10
        pygame.draw.line(surf, NAVY, (W - 6, top), (W - 6, bottom), 3)
        span = race.course.finish_y - race.course.start_y
        for s in race.skiers:
            k = min(1.0, max(0.0, (s.y - race.course.start_y) / span))
            y = top + (bottom - top) * k
            pygame.draw.rect(surf, s.color, (W - 9, round(y) - 2, 7, 4))
        pygame.draw.rect(surf, WHITE, (W - 10, bottom, 9, 2))

    def _countdown(self, race) -> None:
        left = config.COUNTDOWN - race.t
        label = str(max(1, math.ceil(left)))
        blit_center(self.surface, text(label, 32, GOLD), W / 2, H * 0.45)
        blit_center(self.surface, text("GET READY", 8, WHITE), W / 2, H * 0.45 + 40)

    def _pause(self, match) -> None:
        surf = self.surface
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((10, 16, 36, 150))
        surf.blit(dim, (0, 0))
        panel(surf, (W // 2 - 100, H // 2 - 56, 200, 112))
        blit_center(surf, text("PAUSED", 16, WHITE), W / 2, H / 2 - 46)
        for i, item in enumerate(PAUSE_ITEMS):
            selected = i == match.pause_row
            label = text(("> " if selected else "  ") + item, 8, GOLD if selected else WHITE)
            surf.blit(label, (W // 2 - 70, H // 2 - 14 + i * 18))

    # --- title --------------------------------------------------------------------------------

    def _logo(self, cy: float) -> None:
        """SHREDINGER in two places at once: two faint branches either side, one solid."""
        surf = self.surface
        main = text("SHREDINGER", 32, WHITE, INK)
        ghost = text("SHREDINGER", 32, QUANTUM_LIGHT, None).copy()
        ghost.set_alpha(110)
        spread = 3 + 2 * math.sin(self.clock * 2.2)
        for dx in (-spread, spread):
            blit_center(surf, ghost, W / 2 + dx, cy + 1)
        blit_center(surf, main, W / 2, cy)
        blit_center(surf, text("EVERY LANDING IS A MEASUREMENT", 8, QUANTUM_LIGHT, INK), W / 2, cy + 40)

    def _title(self, match) -> None:
        surf = self.surface
        self._logo(30)
        box = pygame.Rect(W // 2 - 120, 118, 240, 128)
        panel(surf, box)
        values = {ROW_PLAYERS: str(match.people), ROW_BOTS: str(match.bots), ROW_LEVEL: match.level_name}
        for i, row in enumerate(TITLE_ROWS):
            selected = i == match.row
            y = box.y + 12 + i * 22
            color = GOLD if selected else WHITE
            if selected:
                surf.blit(text(">", 8, GOLD), (box.x + 10, y))
            surf.blit(text(row, 8, color), (box.x + 26, y))
            if i in values:
                v = values[i]
                arrows = selected
                label = text(f"{'<' if arrows else ' '} {v:^6} {'>' if arrows else ' '}", 8, color)
                surf.blit(label, (box.right - label.get_width() - 10, y))
        best = match.hiscores.best
        if best is not None:
            blit_center(surf, text(f"HI-SCORE  {best.name}  {best.score}", 8, GOLD), W / 2, box.bottom + 10)
        start = self.device.label("start", "p1") if self.device else "START"
        if int(self.clock * 2) % 2 == 0:
            blit_center(surf, text(f"PRESS {start}", 8, WHITE), W / 2, H - 22)

    # --- HOW TO PLAY ----------------------------------------------------------------------

    def _tutorial(self, match, dt: float) -> None:
        surf = self.surface
        demo = match.tutorial
        surf.fill((206, 220, 242))
        for y in range(0, H, 4):   # a few faint stripes: the card, not the slope
            pygame.draw.line(surf, (200, 215, 238), (0, y), (W, y))
        blit_center(surf, text("HOW TO PLAY", 16, WHITE), W / 2, 10)
        frame = pygame.Rect(20, 36, DEMO_W, DEMO_H)
        self.demo_view.feed(demo.race, [], dt)
        self.demo_view.draw(surf.subsurface(frame), demo.race)
        pygame.draw.rect(surf, INK, frame.inflate(4, 4), 2)
        pygame.draw.rect(surf, WHITE, frame.inflate(2, 2), 1)

        x0 = frame.right + 22
        y = 40
        for line in GOAL:
            surf.blit(text(line, 8, INK, None), (x0, y))
            y += 12
        y += 8
        self._cluster(surf, x0 + 4, y, demo.held)
        labels = (("a", "HOLD: SPIN  (TAP: HOP)"), ("b", "HOLD: BACKFLIP"), ("x", "HOLD: GRAB"),
                  ("y", "TUNNEL THROUGH TREES"))
        ly = y
        for button, words in labels:
            name = self.device.label(button, "p1") if self.device else button.upper()
            lit = button in demo.held
            surf.blit(text(f"{name:>2} {words}", 8, QUANTUM if lit else INK, None), (x0 + 84, ly))
            ly += 14
        y = max(ly, y + 60) + 10
        stick = "STICK" if not self.device or self.device["p1"] == "pad" else "MOVE KEYS"
        for line in (f"{stick}: STEER, DOWN TUCK, UP BRAKE",
                     "H KICKER: TWO OF YOU. A TREE",
                     "MEASURES ONE, THE OTHER SKIS ON.",
                     "ψ ORBS GIVE TUNNELS.  START: PAUSE"):
            surf.blit(text(line, 8, INK, None), (x0, y))
            y += 12
        if int(self.clock * 2.5) % 2 == 0:
            blit_center(surf, text("PRESS ANY BUTTON TO START", 8, WHITE), W / 2, H - 18)

    def _cluster(self, surf, x: int, y: int, held: set[str]) -> None:
        """The pad's 2x3 buttons, printed L X R / Y B A; the ones the game uses outlined,
        the ones the demo holds lit."""
        used = {"a", "b", "x", "y"}
        for row, names in enumerate((("l", "x", "r"), ("y", "b", "a"))):
            for col, name in enumerate(names):
                cx, cy = x + 10 + col * 22, y + 10 + row * 22
                if name in held:
                    fill = QUANTUM
                elif name in used:
                    fill = WHITE
                else:
                    fill = (170, 180, 200)
                pygame.draw.circle(surf, INK, (cx, cy), 10)
                pygame.draw.circle(surf, fill, (cx, cy), 8)
                blit_center(surf, text(name.upper(), 8, WHITE if name in held else INK, None), cx + 1, cy - 3)

    # --- after the run ------------------------------------------------------------------------

    def _results(self, match) -> None:
        surf = self.surface
        rows = match.standings
        box = pygame.Rect(W // 2 - 170, 40, 340, 56 + 22 * len(rows))
        panel(surf, box)
        winner = rows[0]
        blit_center(surf, text("RESULTS", 16, WHITE), W / 2, box.y + 10)
        blit_center(surf, text(f"{winner.label} WINS!", 8, winner.color if winner.human else GOLD), W / 2, box.y + 32)
        for i, s in enumerate(rows):
            y = box.y + 50 + i * 22
            pygame.draw.rect(surf, s.color, (box.x + 44, y, 10, 10))
            pygame.draw.rect(surf, WHITE if s.human else INK, (box.x + 44, y, 10, 10), 1)
            surf.blit(text(f"{i + 1}.", 8, WHITE), (box.x + 16, y + 1))
            surf.blit(text(s.label, 8, WHITE), (box.x + 62, y + 1))
            place = _ordinal(s.finished) if s.finished else "--"
            surf.blit(text(place, 8, (180, 190, 210)), (box.x + 130, y + 1))
            surf.blit(text(f"{s.tricks} TRICKS", 8, (180, 190, 210)), (box.x + 176, y + 1))
            score = text(f"{s.score}", 8, GOLD)
            surf.blit(score, (box.right - score.get_width() - 14, y + 1))
        if match.t >= config.RESULTS_LOCK and int(self.clock * 2) % 2 == 0:
            blit_center(surf, text("PRESS ANY BUTTON", 8, WHITE), W / 2, box.bottom + 10)

    def _name_entry(self, match) -> None:
        surf = self.surface
        entry = match.name_entry
        box = pygame.Rect(W // 2 - 140, 80, 280, 150)
        panel(surf, box)
        color = config.PEOPLE_COLORS.get(entry.player, WHITE)
        blit_center(surf, text("NEW HIGH SCORE!", 16, GOLD), W / 2, box.y + 12)
        blit_center(surf, text(f"{entry.player.upper()}  {entry.score}", 8, color), W / 2, box.y + 38)
        for i, letter in enumerate(entry.name):
            x = W / 2 - 36 + i * 36
            selected = i == entry.pos
            blit_center(surf, text(letter, 24, GOLD if selected else WHITE), x, box.y + 64)
            if selected and int(self.clock * 3) % 2 == 0:
                pygame.draw.rect(surf, GOLD, (x - 10, box.y + 94, 20, 3))
        blit_center(surf, text("STICK: LETTER   A: NEXT   B: BACK", 8, (180, 190, 210)), W / 2, box.bottom - 20)

    def _snow_backdrop(self) -> None:
        surf = self.surface
        tile = sprites.snow_tile(W)
        for y in range(0, H, sprites.TILE_H):
            surf.blit(tile, (0, y))

    def _hiscores(self, match) -> None:
        surf = self.surface
        box = pygame.Rect(W // 2 - 140, 30, 280, 300)
        panel(surf, box)
        blit_center(surf, text("HIGH SCORES", 16, WHITE), W / 2, box.y + 12)
        new = set(match.new_ranks.values())
        for i in range(config.HISCORE_SLOTS):
            y = box.y + 44 + i * 24
            if i < len(match.hiscores.entries):
                e = match.hiscores.entries[i]
                color = GOLD if i in new else WHITE
                surf.blit(text(f"{i + 1:>2}. {e.name}", 8, color), (box.x + 40, y))
                score = text(str(e.score), 8, color)
                surf.blit(score, (box.right - 40 - score.get_width(), y))
            else:
                surf.blit(text(f"{i + 1:>2}. ---", 8, (120, 130, 160)), (box.x + 40, y))
