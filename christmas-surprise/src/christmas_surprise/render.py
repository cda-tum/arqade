"""Drawing every screen: the bedroom scene, the HUD, the caught panel and the menus.

The scene is laid out as sprites.py's docstring describes; the furniture sits at room.py's x ranges.
Everything scaled, flipped or lettered is made once and cached, so a frame only blits.
"""

from __future__ import annotations

import math
import random

import pygame
from arqade_common.input import KEYBOARD, LastDevice

from christmas_surprise import config, fonts, letter, room, sprites, tutorial
from christmas_surprise.match import (CLEARED, GAME_OVER, HISCORES, INTRO, LETTER, LETTERS, NAME_ENTRY,
                                      PAUSE_ITEMS, PLAY, ROW_PLAYERS, TITLE, TITLE_ROWS, TUTORIAL,
                                      Match)
from christmas_surprise.night import CAUGHT, Night
from christmas_surprise.robert import ASLEEP, FAKE, GLANCE, LOOK, WARNING

W, H = config.INTERNAL_WIDTH, config.INTERNAL_HEIGHT
FLOOR = config.FLOOR_Y

INK = (24, 14, 34)
WHITE = (255, 248, 236)
YELLOW = (255, 214, 64)
RED = (232, 52, 52)
GREEN = (76, 196, 110)
PINK = (255, 154, 138)
CARD = (30, 26, 62)
CARD_EDGE = (226, 176, 74)
PLAYER_COLOR = {"p1": (64, 140, 255), "p2": (236, 60, 60)}
KEYBOARD_STICKS = {"p1": "WASD", "p2": "ARROWS"}   # the keys that stand in for each player's stick

SKY_NIGHT = ((13, 20, 54), (30, 40, 92))     # top, horizon
SKY_DAWN = ((96, 70, 140), (255, 154, 138))
WINDOW = pygame.Rect(380, 90, 120, 170)
TITLE_PROGRESS = 0.08

BED_X, ROBERT_POS = 135, (102, 432)
NIGHTSTAND_X, LAMP_POS = 295, (296, 390)
LAMP_GLOW = (300, 372)
# Furniture, left to right: (sprite, bottom-centre x). The fireplace stands at the chimney.
FURNITURE = (("curtain", 355), ("desk", 440), ("wardrobe", 575), ("armchair", 665), ("tree", 755),
             ("fireplace", room.CHIMNEY_X))
# santa_peek's bottom-centre per hiding spot: his face out past the furniture's edge facing the bed.
# The armchair is low, so he peeks over its back instead.
PEEK = {"curtain": (321, 350), "desk": (414, 466), "wardrobe": (523, 404), "armchair": (668, 372),
        "tree": (708, 356), "fireplace": (809, 405)}
STOCKING_POS = (832, 352)
SACK_POS = (room.SACK.center + 8, FLOOR + 4)
PRESENT_OF = {"stocking": "present_red", "tree": "present_green", "desk": "present_blue",
              "nightstand": "present_gold"}
# Where a delivered present ends up (bottom centre), and the step between repeats.
DELIVERED_AT = {"nightstand": (318, 470), "desk": (410, 420), "tree": (742, 470),
                "stocking": (832, 348)}
DELIVERED_STEP = {"nightstand": (-14, 0), "desk": (-24, 0), "tree": (26, 0), "stocking": (0, -10)}
PUFF_TIME = 0.7
SKY_STEPS = 48
CAUGHT_SCALE, BURST_SCALE, GAMEOVER_SCALE = 1.5, 1.2, 1.6
INTRO_BURST, INTRO_POP = 1.3, 0.8
# Robert's letter: the sheet (internal px), its paper and ink colours, the left edge of the text
# (right of the red margin line) and each style's row height, colour and indent.
SHEET = pygame.Rect(0, 0, 700, 480)
PAPER, RULE, MARGIN = (255, 246, 214), (176, 206, 238), (222, 84, 84)
NAVY, BLUE_INK = (26, 34, 84), (36, 88, 206)
TEXT_X = 86
LETTER_STYLE = {   # style: (row height, colour, indent)
    "heading": (40, NAVY, 0), "body": (32, NAVY, 0), "item": (29, NAVY, 14),
    "signature": (52, BLUE_INK, 40), "ps": (26, RED, 0)}
SNORE_FROM = (88, 330)
STIR_MARK = (70, 300)


def lerp(a, b, f: float):
    return tuple(round(x + (y - x) * f) for x, y in zip(a, b))


class Renderer:
    def __init__(self, surface: pygame.Surface, last_device: LastDevice | None = None) -> None:
        self.surface = surface
        self.last_device = last_device or LastDevice()
        self.art = sprites.load()
        self.t = 0.0
        self._img: dict[tuple, pygame.Surface] = {}
        self._texts: dict[tuple, pygame.Surface] = {}
        self._fonts: dict[int, pygame.font.Font] = {}
        self._skies: dict[int, pygame.Surface] = {}
        self._glows: dict[tuple, pygame.Surface] = {}
        self._preview: dict[tuple, Night] = {}
        self._popups: list[list] = []
        self._scene = pygame.Surface((W, H))
        self._half = pygame.Surface((W // 2, H // 2))
        self._half_frame = 0   # the tutorial's half-size demo is refreshed every other frame
        self._beams = {name: self._dimmed(self.art[name], 120) for name in ("beam_glance", "beam_look")}
        self._lamp_glow = self._radial(250, (120, 82, 30))
        self._pills: dict[tuple, pygame.Surface] = {}
        self._title_shade = pygame.Surface((W, 260))
        for y in range(260):
            v = round(140 + 115 * max(0.0, (y - 150) / 110) ** 1.5)
            pygame.draw.line(self._title_shade, (v, v, min(255, v + 10)), (0, y), (W, y))
        self._prewarm()
        stars = random.Random(7)
        self._stars = [(stars.randrange(WINDOW.left + 4, WINDOW.right - 4),
                        stars.randrange(WINDOW.top + 4, WINDOW.top + 110), stars.random() * 6)
                       for _ in range(14)]

    # --- caches -------------------------------------------------------------------------------

    def _prewarm(self) -> None:
        """Make the first catch, intro and game over hitch-free: every scaling and sky up front."""
        for name, flip, scale in (("robert_caught", False, CAUGHT_SCALE), ("burst", False, BURST_SCALE),
                                  ("burst", False, INTRO_BURST), ("burst", False, INTRO_BURST * INTRO_POP),
                                  ("santa_frozen_p1", True, CAUGHT_SCALE),
                                  ("santa_frozen_p2", True, CAUGHT_SCALE),
                                  ("robert_gameover", False, GAMEOVER_SCALE)):
            self.img(name, flip, scale)
        for step in range(SKY_STEPS + 1):
            self._sky(step / SKY_STEPS)
        for spot in room.DELIVERY.values():
            for level in range(8):
                self._glow(round(spot.x1 - spot.x0) + 40, level)

    def img(self, name: str, flip: bool = False, scale: float = 1.0) -> pygame.Surface:
        key = (name, flip, scale)
        surf = self._img.get(key)
        if surf is None:
            surf = self.art[name]
            if scale != 1.0:
                w, h = surf.get_size()
                surf = pygame.transform.smoothscale(surf, (round(w * scale), round(h * scale)))
            if flip:
                surf = pygame.transform.flip(surf, True, False)
            self._img[key] = surf
        return surf

    def put(self, name: str, x: float, y: float, flip: bool = False, scale: float = 1.0,
            dest: pygame.Surface | None = None) -> None:
        """Blit a sprite with its anchor (sprites.anchor) at (x, y)."""
        ax, ay = sprites.anchor(name)
        surf = self.img(name, flip, scale)
        (dest or self.surface).blit(surf, (round(x - ax * scale), round(y - ay * scale)))

    def font(self, size: int) -> pygame.font.Font:
        if size not in self._fonts:
            self._fonts[size] = fonts.load_font(size)
        return self._fonts[size]

    def text(self, text: str, size: int, color=WHITE, outline: int = 3) -> pygame.Surface:
        """Lettering with an ink outline: the text in ink all around, then in colour on top."""
        key = (text, size, color, outline)
        surf = self._texts.get(key)
        if surf is None:
            if len(self._texts) > 800:   # counting scores make new strings; keep the cache bounded
                self._texts.clear()
            font = self.font(size)
            face = font.render(text, True, color)
            if not outline:
                surf = face
            else:
                ink = font.render(text, True, INK)
                o = outline
                surf = pygame.Surface((face.get_width() + 2 * o, face.get_height() + 2 * o), pygame.SRCALPHA)
                for dx in range(-o, o + 1):
                    for dy in range(-o, o + 1):
                        if dx * dx + dy * dy <= o * o + 1:
                            surf.blit(ink, (o + dx, o + dy))
                surf.blit(face, (o, o))
            self._texts[key] = surf
        return surf

    def write(self, text: str, size: int, pos, color=WHITE, align: str = "center", outline: int = 3,
              dest: pygame.Surface | None = None) -> pygame.Rect:
        surf = self.text(text, size, color, outline)
        rect = surf.get_rect(**{align: (round(pos[0]), round(pos[1]))})
        (dest or self.surface).blit(surf, rect)
        return rect

    @staticmethod
    def _dimmed(src: pygame.Surface, alpha: int) -> pygame.Surface:
        """A copy for BLEND_ADD (which ignores alpha) whose colour is scaled by alpha/255."""
        out = src.copy()
        out.fill((alpha, alpha, alpha, 255), special_flags=pygame.BLEND_RGBA_MULT)
        return out

    @staticmethod
    def _radial(radius: int, color, ry: int | None = None) -> pygame.Surface:
        """A soft glow for BLEND_ADD: colour at the centre fading to black at the edge."""
        ry = ry or radius
        surf = pygame.Surface((radius * 2, ry * 2))
        surf.fill((0, 0, 0))
        steps = 24
        for i in range(steps, 0, -1):
            f = i / steps
            k = (1 - f) ** 1.6
            c = tuple(round(v * k) for v in color)
            rect = pygame.Rect(0, 0, round(radius * 2 * f), round(ry * 2 * f))
            rect.center = (radius, ry)
            pygame.draw.ellipse(surf, c, rect)
        return surf

    def pill(self, rect: pygame.Rect) -> None:
        """A dark see-through backing that keeps the HUD readable over the garland."""
        key = rect.size
        if key not in self._pills:
            surf = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.rect(surf, (*INK, 165), surf.get_rect(), border_radius=rect.height // 2)
            self._pills[key] = surf
        self.surface.blit(self._pills[key], rect)

    def _glow(self, width: int, level: int) -> pygame.Surface:
        key = (width, level)
        if key not in self._glows:
            f = 0.55 + 0.45 * level / 7
            self._glows[key] = self._radial(width // 2, (round(230 * f), round(180 * f), round(70 * f)), 12)
        return self._glows[key]

    def _sky(self, progress: float) -> pygame.Surface:
        step = max(0, min(SKY_STEPS, round(progress * SKY_STEPS)))
        surf = self._skies.get(step)
        if surf is None:
            f = step / SKY_STEPS
            top, low = lerp(SKY_NIGHT[0], SKY_DAWN[0], f), lerp(SKY_NIGHT[1], SKY_DAWN[1], f)
            surf = pygame.Surface(WINDOW.size)
            for y in range(WINDOW.height):
                g = (y / (WINDOW.height - 1)) ** 1.4
                pygame.draw.line(surf, lerp(top, low, g), (0, y), (WINDOW.width, y))
            self._skies[step] = surf
        return surf

    # --- the frame ----------------------------------------------------------------------------

    def draw(self, match: Match, events: list, dt: float) -> None:
        if not match.paused:
            self.t += dt
        self._apply(events, match, dt)
        state = match.state
        if state != TUTORIAL:
            self._half_frame = 0   # a new card draws its demo on its first frame
        if state == TITLE:
            self.draw_scene(match.demo, title=True)
            self._title(match)
        elif state == LETTER:
            self.draw_scene(match.demo, title=True)
            self._letter(match)
        elif state == TUTORIAL:
            self._tutorial(match)
        elif state == INTRO:
            self.draw_scene(self._intro_night(match))
            self._intro(match)
        elif state == PLAY:
            self._play(match)
        elif state == CLEARED:
            self.draw_scene(self._night(match))
            self._cleared(match)
        elif state == GAME_OVER:
            self._game_over(match)
        elif state == NAME_ENTRY:
            self._name_entry(match)
        elif state == HISCORES:
            self._hiscores(match)

    def _night(self, match: Match) -> Night:
        return match.night if match.night is not None else match.demo

    def _intro_night(self, match: Match) -> Night:
        """The night about to start, before it exists: its room with Santa at the sack, at dusk."""
        key = (match.number, match.players)
        if key not in self._preview:
            self._preview.clear()
            self._preview[key] = Night(match.number, ("p1", "p2")[: match.players], random.Random(0),
                                       lives=match.lives, score=match.score)
        return self._preview[key]

    def _apply(self, events: list, match: Match, dt: float) -> None:
        for e in events:
            if e[0] == "deliver" and match.night is not None:
                spot = e[2]
                points = config.PRESENT_POINTS + config.RISK_BONUS.get(spot, 0)
                x = room.DELIVERY[spot].center
                self._popups.append([f"+{points}", x, FLOOR - 120, 0.0])
        if not match.paused:
            for p in self._popups:
                p[3] += dt
            self._popups = [p for p in self._popups if p[3] < 1.0]
        if match.state != PLAY:
            self._popups.clear()

    # --- the room -----------------------------------------------------------------------------

    def draw_scene(self, night: Night, title: bool = False, dest: pygame.Surface | None = None,
                   dawn_bar: bool = False) -> None:
        s = dest or self.surface
        robert = night.robert
        progress = TITLE_PROGRESS if title else 1 - night.time_left / night.total_time
        self._window(s, progress)
        s.blit(self.art["room"], (0, 0))
        self.put("window_frame", 370, 80, dest=s)
        if dawn_bar:   # part of the HUD, but on the wall: Santa's P1/P2 marks go over it
            self._dawn_bar(s, night)

        pose = self._pose(robert)
        self.put("bed_back", BED_X, 470, dest=s)
        if robert.state != LOOK:
            self.put(pose, *ROBERT_POS, dest=s)
        self.put("bed_front", BED_X, 470, dest=s)
        if robert.state == LOOK:
            self.put(pose, *ROBERT_POS, dest=s)

        self.put("nightstand", NIGHTSTAND_X, 470, dest=s)
        lamp_on = robert.state == LOOK
        self.put("lamp_on" if lamp_on else "lamp_off", *LAMP_POS, dest=s)

        hidden = {}
        for p, santa in night.santas.items():
            if santa.in_room and santa.hidden_in is not None:
                hidden.setdefault(santa.hidden_in, []).append(p)
        delivered = self._delivered_positions(night)
        for name, x in FURNITURE:
            for p in hidden.get(name, ()):
                self.put(f"santa_peek_{p}", *PEEK[name], dest=s)
            self.put(name, x, FLOOR, dest=s)
            if name == "fireplace":
                self.put("stocking", *STOCKING_POS, dest=s)
        for sprite, x, y in delivered:
            self.put(sprite, x, y, dest=s)
        self.put("sack", *SACK_POS, dest=s)
        if night.squeaky_on:
            self._squeaky(s)

        self._spot_glows(s, night)
        two = len(night.santas) > 1
        if two:
            for name, players in hidden.items():
                px, py = PEEK[name]
                for i, p in enumerate(players):
                    self._player_mark(s, p, px - 10 + 22 * i, py - 50)
        on_panel = night.caught_by if night.state == CAUGHT else ()
        for p, santa in night.santas.items():
            if p in on_panel:
                continue
            if santa.in_room and santa.hidden_in is None:
                self._santa(s, p, santa, robert.state in (GLANCE, LOOK), two)
            elif not santa.in_room and santa.away > config.RESPAWN_TIME - PUFF_TIME:
                self.put("santa_puff", room.CHIMNEY_X, FLOOR - 150, dest=s)

        if lamp_on:
            s.blit(self._lamp_glow, self._lamp_glow.get_rect(center=LAMP_GLOW), special_flags=pygame.BLEND_ADD)
        if robert.state in (GLANCE, LOOK):
            name = "robert_glance" if robert.state == GLANCE else "robert_look"
            ex, ey = sprites.EYE[name]
            beam = self._beams["beam_" + robert.state]
            s.blit(beam, (ROBERT_POS[0] + ex, ROBERT_POS[1] + ey - beam.get_height() // 2),
                   special_flags=pygame.BLEND_ADD)
        if robert.state == ASLEEP:
            self._snore(s)
        elif robert.state in (WARNING, FAKE):
            bob = abs(math.sin(robert.t * 9)) * 6
            self.write("?", 46, (STIR_MARK[0], STIR_MARK[1] - bob), YELLOW, dest=s)
            self.write("?", 30, (STIR_MARK[0] + 26, STIR_MARK[1] + 12 - bob * 0.6), YELLOW, dest=s)

    def _window(self, s: pygame.Surface, progress: float) -> None:
        s.blit(self._sky(progress), WINDOW)
        fade = max(0.0, 1 - progress * 1.6)
        if fade > 0:
            for x, y, phase in self._stars:
                v = fade * (0.6 + 0.4 * math.sin(self.t * 2.2 + phase))
                c = lerp((40, 50, 100), (255, 250, 220), v)
                s.fill(c, (x, y, 2, 2))
        moon = lerp((250, 244, 210), (255, 226, 214), progress)
        my = WINDOW.top + 34 + progress * 30
        pygame.draw.circle(s, moon, (WINDOW.right - 32, round(my)), 15)
        pygame.draw.circle(s, self._sky(progress).get_at((90, min(169, round(my - WINDOW.top) - 5))),
                           (WINDOW.right - 25, round(my) - 5), 13)

    def _pose(self, robert) -> str:
        if robert.state == ASLEEP:
            return f"robert_asleep_{int(self.t / 0.8) % 2}"
        if robert.state in (WARNING, FAKE):
            return "robert_stir"
        if robert.state == GLANCE:
            return "robert_glance"
        return "robert_look_blink" if robert.t % 1.7 >= 1.7 - 0.12 else "robert_look"

    def _delivered_positions(self, night: Night) -> list[tuple[str, int, int]]:
        out, counts = [], {}
        for spot in night.delivered:
            n = counts.get(spot, 0)
            counts[spot] = n + 1
            (x, y), (dx, dy) = DELIVERED_AT[spot], DELIVERED_STEP[spot]
            out.append((PRESENT_OF[spot], x + dx * n, y + dy * n))
        return out

    def _squeaky(self, s: pygame.Surface) -> None:
        x0, x1 = room.SQUEAKY.x0, room.SQUEAKY.x1
        pts = [(x0, 481), (x0 + 8, 478), (x0 + 13, 483), (x0 + 20, 479), (x1, 482)]
        pygame.draw.lines(s, (58, 30, 22), False, pts, 2)
        pygame.draw.lines(s, (150, 92, 62), False, [(x, y + 2) for x, y in pts], 1)

    def _spot_glows(self, s: pygame.Surface, night: Night) -> None:
        spots = {santa.carrying for santa in night.santas.values() if santa.carrying and santa.in_room}
        level = round((0.5 + 0.5 * math.sin(self.t * 5)) * 7)
        for name in spots:
            spot = room.DELIVERY[name]
            glow = self._glow(round(spot.x1 - spot.x0) + 40, level)
            s.blit(glow, glow.get_rect(center=(spot.center, FLOOR + 2)), special_flags=pygame.BLEND_ADD)

    def _santa(self, s: pygame.Surface, p: str, santa, watched: bool, two: bool) -> None:
        flip = santa.facing == -1
        if watched:
            name = "santa_frozen"
        elif santa.walking:
            name = f"santa_walk_{int(self.t * 8) % 4}"
        else:
            name = "santa_idle"
        x = santa.x
        self.put(f"{name}_{p}", x, FLOOR, flip, dest=s)
        top = FLOOR - 110
        if santa.carrying:
            self.put(PRESENT_OF[santa.carrying], x + 30 * santa.facing, FLOOR - 50 + 14, dest=s)
            bob = math.sin(self.t * 4 + (1 if p == "p2" else 0)) * 4
            self.put(f"tag_{santa.carrying}", x, top - 6 + bob, dest=s)
            top -= 42
        if two:
            self._player_mark(s, p, x, top - 4)

    def _player_mark(self, s: pygame.Surface, p: str, x: float, tip: float) -> None:
        """The small P1/P2 arrow in the player's colour, its tip at (x, tip)."""
        color = PLAYER_COLOR[p]
        pygame.draw.polygon(s, INK, [(x - 9, tip - 12), (x + 9, tip - 12), (x, tip + 1)])
        pygame.draw.polygon(s, color, [(x - 6, tip - 10), (x + 6, tip - 10), (x, tip - 2)])
        self.write(p.upper(), 20, (x, tip - 12), color, "midbottom", 2, dest=s)

    def _snore(self, s: pygame.Surface) -> None:
        for i, size in enumerate((20, 26, 32)):
            f = (self.t / 2.4 + i / 3) % 1.0
            surf = self.text("Z" if i else "z", size, (200, 214, 255), 2)
            surf.set_alpha(round(255 * min(1.0, 4 * f, 3 * (1 - f))))
            x = SNORE_FROM[0] + f * 46 + math.sin(f * 6 + i) * 5
            y = SNORE_FROM[1] - f * 80
            s.blit(surf, surf.get_rect(center=(round(x), round(y))))
            surf.set_alpha(None)

    # --- play ---------------------------------------------------------------------------------

    def _play(self, match: Match) -> None:
        night = match.night
        self.draw_scene(night, dawn_bar=True)
        if night.state == CAUGHT:
            self._caught(night)
        else:
            for text, x, y, age in self._popups:
                self.write(text, 30, (x, y - age * 40), YELLOW)
            self._hud(night)
        if match.paused:
            self._pause(match)

    def _hud(self, night: Night) -> None:
        s = self.surface
        lives = max(0, night.lives)
        if lives:
            self.pill(pygame.Rect(8, 8, 16 + lives * 38, 44))
            for i in range(lives):
                self.put("hat_life", 31 + i * 38, 45)
        left = list(night.sack) + [x.carrying for x in night.santas.values() if x.carrying]
        n = len(left)
        if n:
            step = 32
            x0 = W / 2 - (n - 1) * step / 2
            self.pill(pygame.Rect(round(x0 - 30), 8, (n - 1) * step + 60, 44))
            for i, spot in enumerate(left):
                self.put(PRESENT_OF[spot], x0 + i * step, 44)
        score = self.text(f"{night.score}", 38, YELLOW)
        self.pill(pygame.Rect(W - score.get_width() - 34, 8, score.get_width() + 26, 44))
        s.blit(score, score.get_rect(topright=(W - 20, 6)))

    def _dawn_bar(self, s: pygame.Surface, night: Night) -> None:
        """Under the window, a thin bar draining toward dawn."""
        bar = pygame.Rect(WINDOW.left, 278, WINDOW.width, 8)
        pygame.draw.rect(s, INK, bar.inflate(4, 4), border_radius=4)
        f = max(0.0, night.time_left / night.total_time)
        fill = bar.copy()
        fill.width = round(bar.width * f)
        if fill.width:
            pygame.draw.rect(s, lerp(PINK, (120, 150, 255), f), fill, border_radius=3)

    def _caught(self, night: Night) -> None:
        s = self.surface
        s.fill((128, 128, 128), special_flags=pygame.BLEND_RGB_MULT)
        shake = 0
        if night.t < 0.2:
            shake = round(math.sin(night.t * 90) * 6)
        self.put("robert_caught", 250 + shake, H, scale=CAUGHT_SCALE)
        self.put("burst", 480 + shake, 86, scale=BURST_SCALE)
        bx, by = sprites.anchor("burst")
        burst = self.img("burst", False, BURST_SCALE)
        centre = (480 - bx * BURST_SCALE + burst.get_width() / 2 + shake,
                  86 - by * BURST_SCALE + burst.get_height() / 2)
        self.write("NICE TRY!", 64, centre, RED, outline=4)
        players = night.caught_by
        for i, p in enumerate(players):
            x = 720 + (i - (len(players) - 1) / 2) * 150 - shake
            self.put(f"santa_frozen_{p}", x, 470, True, scale=CAUGHT_SCALE)

    def _pause(self, match: Match) -> None:
        s = self.surface
        s.fill((110, 110, 120), special_flags=pygame.BLEND_RGB_MULT)
        box = pygame.Rect(0, 0, 400, 230)
        box.center = (W // 2, H // 2)
        self._card(box)
        self.write("PAUSED", 52, (box.centerx, box.top + 16), YELLOW, "midtop")
        for i, item in enumerate(PAUSE_ITEMS):
            self._row(item, (box.centerx, box.top + 108 + i * 52), i == match.pause_row, 38)

    # --- screens ------------------------------------------------------------------------------

    def _card(self, box: pygame.Rect) -> None:
        pygame.draw.rect(self.surface, INK, box.inflate(8, 8), border_radius=18)
        pygame.draw.rect(self.surface, CARD, box, border_radius=14)
        pygame.draw.rect(self.surface, CARD_EDGE, box, 3, border_radius=14)

    def _marker(self, x: float, y: float, color=YELLOW) -> None:
        pts = [(x - 9, y - 11), (x + 7, y), (x - 9, y + 11)]
        pygame.draw.polygon(self.surface, INK, [(x - 12, y - 15), (x + 11, y), (x - 12, y + 15)])
        pygame.draw.polygon(self.surface, color, pts)

    def _row(self, text: str, centre, selected: bool, size: int) -> None:
        rect = self.write(text, size, centre, YELLOW if selected else WHITE)
        if selected:
            self._marker(rect.left - 16, rect.centery)

    def _title(self, match: Match) -> None:
        s = self.surface
        s.blit(self._title_shade, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        self.write("ROBERT'S", 56, (W // 2, 16), WHITE, "midtop", 4)
        self.write("CHRISTMAS SURPRISE", 104, (W // 2, 66), RED, "midtop", 5)
        box = pygame.Rect(0, 0, 300, 160)
        box.midtop = (W // 2, 214)
        self._card(box)
        for i, row in enumerate(TITLE_ROWS):
            text = f"PLAYERS  <  {match.players}  >" if i == ROW_PLAYERS else row
            self._row(text, (box.centerx + 8, box.top + 32 + i * 48), i == match.row, 38)

    def _letter_rows(self) -> list[tuple[int, int, int]]:
        """Per line: (top y on the sheet, row height, x). A little air before AGENDA and the sign-off."""
        rows, y = [], 26
        for i, (style, text) in enumerate(letter.LINES):
            height, _, indent = LETTER_STYLE[style]
            if style == "heading" and i or text.startswith("BEST"):
                y += 6
            rows.append((y, height, TEXT_X + indent))
            y += height
        return rows

    def _sheet(self) -> pygame.Surface:
        """The notepaper, made once: drop shadow, ink edge, ruled lines under each row, the red
        margin and Robert's cap as a die-cut sticker in the top-right corner."""
        sheet = self._img.get("letter_sheet")
        if sheet is not None:
            return sheet
        pad = 14
        sheet = pygame.Surface((SHEET.width + 2 * pad, SHEET.height + 2 * pad), pygame.SRCALPHA)
        shadow = pygame.Surface(SHEET.size, pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 110), shadow.get_rect(), border_radius=10)
        sheet.blit(shadow, (pad + 8, pad + 10))
        page = pygame.Rect(pad, pad, *SHEET.size)
        pygame.draw.rect(sheet, INK, page.inflate(8, 8), border_radius=12)
        pygame.draw.rect(sheet, PAPER, page, border_radius=9)
        rows = self._letter_rows()
        ys = [page.top + top + height - 5 for top, height, _ in rows]
        while ys[-1] + 28 < page.bottom - 14:
            ys.append(ys[-1] + 28)
        for y in ys:
            pygame.draw.line(sheet, RULE, (page.left + 18, y), (page.right - 18, y), 2)
        pygame.draw.line(sheet, MARGIN, (page.left + 66, page.top + 8), (page.left + 66, page.bottom - 8), 3)
        for y in range(page.top + 40, page.bottom - 30, 120):   # punched holes
            pygame.draw.circle(sheet, INK, (page.left + 28, y), 8)
            pygame.draw.circle(sheet, (150, 120, 96), (page.left + 28, y), 6)
        head = self.art["robert_look"].subsurface(pygame.Rect(20, 0, 124, 108)).copy()
        head = pygame.transform.rotozoom(head, 8, 0.95)
        outline = pygame.mask.from_surface(head).to_surface(setcolor=WHITE, unsetcolor=(0, 0, 0, 0))
        edge = pygame.mask.from_surface(head).to_surface(setcolor=INK, unsetcolor=(0, 0, 0, 0))
        sticker = pygame.Surface((head.get_width() + 16, head.get_height() + 16), pygame.SRCALPHA)
        for r, surf in ((7, edge), (5, outline)):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if dx * dx + dy * dy <= r * r:
                        sticker.blit(surf, (8 + dx, 8 + dy))
        sticker.blit(head, (8, 8))
        sheet.blit(sticker, sticker.get_rect(topright=(page.right - 12, page.top + 8)))
        self._img["letter_sheet"] = sheet
        return sheet

    def _letter(self, match: Match) -> None:
        s, lt = self.surface, match.letter
        s.fill((102, 102, 102), special_flags=pygame.BLEND_RGB_MULT)   # the room at 40%
        sheet = self._sheet()
        origin = (W // 2 - sheet.get_width() // 2, 8)
        s.blit(sheet, origin)
        pad = 14
        for i, ((style, text), (top, height, x)) in enumerate(zip(letter.LINES, self._letter_rows())):
            if i >= lt.shown:
                break
            color = LETTER_STYLE[style][1]
            line = self.text(text, letter.SIZE[style], color, 0)
            fade = i == lt.shown - 1 and lt.newest_alpha < 1.0
            if fade:
                line.set_alpha(round(255 * lt.newest_alpha))
            s.blit(line, (origin[0] + pad + x, origin[1] + pad + top + (height - line.get_height()) // 2 - 1))
            if fade:
                line.set_alpha(255)
        if lt.complete:
            color = YELLOW if int(match.t * 4) % 2 == 0 else WHITE   # 2 Hz, never off
            prompt = "PRESS ANY KEY" if self.last_device.everyone_on("keyboard") else "PRESS ANY BUTTON"
            self.write(prompt, 34, (W // 2, H - 6), color, "midbottom", 3)

    def _tutorial(self, match: Match) -> None:
        s, demo = self.surface, match.tutorial
        s.fill(CARD)
        pygame.draw.rect(s, CARD_EDGE, s.get_rect().inflate(-16, -16), 3, border_radius=18)
        self.write(tutorial.HEADING, 62, (W // 2, 14), YELLOW, "midtop", 4)
        for i, line in enumerate(tutorial.GOAL):
            self.write(line, 30, (W // 2, 92 + i * 34), WHITE, "midtop", 2)
        if self._half_frame % 2 == 0:   # 30 fps is plenty for a demo at half size, and halves the cost
            self.draw_scene(demo.night, dest=self._scene)
            pygame.transform.smoothscale(self._scene, self._half.get_size(), self._half)
        self._half_frame += 1
        box = self._half.get_rect(topleft=(34, 172))
        pygame.draw.rect(s, INK, box.inflate(14, 14), border_radius=8)
        pygame.draw.rect(s, CARD_EDGE, box.inflate(8, 8), border_radius=6)
        s.blit(self._half, box)

        control = demo.control()
        x0 = 548
        rows = self.card_controls()
        gap = max(self.text(key, 28, WHITE, 2).get_width() for key, _ in rows) + 20
        for i, (key, what) in enumerate(rows):
            y = 186 + i * 40
            lit = (i == 0 and control == "right") or (i == 1 and control == "up")
            self.write(key, 28, (x0, y), YELLOW if lit else (255, 200, 120), "topleft", 2)
            self.write(what, 28, (x0 + gap, y), WHITE, "topleft", 2)
        self._pad(pygame.Rect(560, 352, 360, 96), control)

        prompt = tutorial.KEYBOARD_PROMPT if self.last_device.everyone_on("keyboard") else tutorial.PROMPT
        color = YELLOW if int(match.t * 4) % 2 == 0 else WHITE   # 2 Hz, never off: always readable
        self.write(prompt, 36, (W // 2, H - 22), color, "midbottom", 3)

    def card_controls(self) -> list[tuple[str, str]]:
        """The HOW TO PLAY card's (button, what it does) rows, named for the devices in use:
        STICK / A / START on the cabinet's pads, the keys on a keyboard."""
        ld = self.last_device
        stick, up = "STICK", "STICK UP"
        if ld.everyone_on(KEYBOARD):
            stick = " / ".join(KEYBOARD_STICKS.values())
            up = " / ".join(ld.label("up", p) for p in KEYBOARD_STICKS)
        return [(stick, "WALK"), (up, "HIDE"), (ld.shared_label("a"), "TAKE / PUT PRESENT"),
                (ld.shared_label("start"), "PAUSE")]

    def _pad(self, box: pygame.Rect, control: str | None) -> None:
        """The stick and the L X R / Y B A cluster, with A lit (and the stick while it moves)."""
        s = self.surface
        cx, cy = box.left + 50, box.centery
        pygame.draw.circle(s, INK, (cx, cy), 36)
        pygame.draw.circle(s, (60, 54, 96), (cx, cy), 33)
        dx, dy = {"right": (14, 0), "up": (0, -14)}.get(control, (0, 0))
        ball = YELLOW if control else (210, 210, 220)
        pygame.draw.circle(s, INK, (cx + dx, cy + dy), 19)
        pygame.draw.circle(s, ball, (cx + dx, cy + dy), 16)
        for row, labels in enumerate(("LXR", "YBA")):
            for col, label in enumerate(labels):
                x, y = box.left + 160 + col * 52, box.top + 22 + row * 52
                lit = label == "A"
                pygame.draw.circle(s, INK, (x, y), 22)
                pygame.draw.circle(s, GREEN if lit else (70, 64, 104), (x, y), 19)
                self.write(label, 24, (x, y + 1), WHITE if lit else (150, 146, 180), outline=0)

    def _intro(self, match: Match) -> None:
        pop = 1.0 if match.t >= 0.15 else INTRO_POP   # the burst pops in
        scale = INTRO_BURST * pop
        self.put("burst", W / 2 - 130 * scale, 170, scale=scale)
        self.write(f"NIGHT {match.number}", 72, (W / 2, 170 + 58 * pop), RED, outline=4)
        n = config.NIGHT1_PRESENTS + match.number - 1
        self.write(f"{n} PRESENTS", 44, (W / 2, 316), WHITE)

    def _cleared(self, match: Match) -> None:
        s, night = self.surface, self._night(match)
        s.fill((255, 200, 190), special_flags=pygame.BLEND_RGB_MULT)
        s.fill((70, 26, 40), special_flags=pygame.BLEND_RGB_ADD)
        self.write(f"NIGHT {match.number} CLEARED!", 72, (W / 2, 70), YELLOW, outline=4)
        lines = (("PRESENTS", len(night.delivered) * config.PRESENT_POINTS),
                 ("RISK BONUS", night.risk_bonus), ("TIME BONUS", night.time_bonus))
        box = pygame.Rect(0, 0, 440, 250)
        box.midtop = (W // 2, 130)
        self._card(box)
        for i, (label, value) in enumerate(lines):
            f = max(0.0, min(1.0, (match.t - i * 0.5) / 0.5))
            y = box.top + 30 + i * 50
            self.write(label, 36, (box.left + 30, y), WHITE, "topleft")
            self.write(f"{round(value * f)}", 36, (box.right - 30, y), YELLOW, "topright")
        pygame.draw.line(s, CARD_EDGE, (box.left + 24, box.top + 182), (box.right - 24, box.top + 182), 3)
        self.write("SCORE", 40, (box.left + 30, box.top + 192), WHITE, "topleft")
        self.write(f"{match.score}", 40, (box.right - 30, box.top + 192), YELLOW, "topright")

    def _backdrop(self, match: Match) -> None:
        self.draw_scene(self._night(match))
        self.surface.fill((90, 90, 110), special_flags=pygame.BLEND_RGB_MULT)

    def _game_over(self, match: Match) -> None:
        self._backdrop(match)
        self.put("robert_gameover", 230, H, scale=GAMEOVER_SCALE)
        self.write("GAME OVER", 64, (660, 120), RED, outline=4)
        self.write("SEE YOU NEXT YEAR!", 48, (660, 210), YELLOW, outline=4)
        self.write("FINAL SCORE", 34, (660, 300), WHITE)
        self.write(f"{match.score}", 64, (660, 360), YELLOW, outline=4)

    def _name_entry(self, match: Match) -> None:
        self._backdrop(match)
        entry = match.name_entry
        self.write("NEW HIGH SCORE!", 64, (W / 2, 70), YELLOW, outline=4)
        self.write(f"{match.score}", 48, (W / 2, 140), WHITE)
        letters = entry.letters if entry else [0, 0, 0]
        pos = entry.pos if entry else 0
        for i, li in enumerate(letters):
            x = W / 2 + (i - 1) * 110
            box = pygame.Rect(0, 0, 90, 120)
            box.center = (round(x), 280)
            self._card(box)
            if i != pos or int(self.t * 3) % 2 == 0:
                self.write(LETTERS[li], 96, (x, 284), YELLOW if i == pos else WHITE, outline=4)
            if i == pos:
                pygame.draw.polygon(self.surface, YELLOW, [(x - 12, 216), (x + 12, 216), (x, 202)])
                pygame.draw.polygon(self.surface, YELLOW, [(x - 12, 344), (x + 12, 344), (x, 358)])
        p = self.last_device.latest
        on_keys = self.last_device[p] == KEYBOARD
        stick = KEYBOARD_STICKS[p] if on_keys else "STICK"
        a, b = self.last_device.label("a", p), self.last_device.label("b", p)
        hint = self.text(f"{stick}: LETTER     {a}: NEXT     {b}: BACK", 30, WHITE, 2)
        rect = hint.get_rect(center=(W // 2, 490))
        self.pill(rect.inflate(36, 10))
        self.surface.blit(hint, rect)

    def _hiscores(self, match: Match) -> None:
        self._backdrop(match)
        box = pygame.Rect(0, 0, 560, 460)
        box.center = (W // 2, H // 2 + 10)
        self._card(box)
        self.write("HIGH SCORES", 56, (W / 2, box.top - 4), YELLOW, "midtop", 4)
        entries = match.hiscores.entries
        for i in range(config.HISCORE_SLOTS):
            y = box.top + 66 + i * 38
            new = i == match.new_rank
            color = YELLOW if new else WHITE
            self.write(f"{i + 1}.", 30, (box.left + 70, y), color, "topright", 2)
            if i < len(entries):
                e = entries[i]
                self.write(e.name, 30, (box.left + 100, y), color, "topleft", 2)
                self.write(f"{e.score}", 30, (box.left + 340, y), color, "topright", 2)
                self.write(f"NIGHT {e.night}", 30, (box.right - 30, y), color, "topright", 2)
            else:
                self.write("---", 30, (box.left + 100, y), (130, 126, 170), "topleft", 2)
