"""Robert's Christmas Surprise app icon: a gift tag, with Robert peeking over it at a frozen Santa.

The look is a Christmas card: a printed night-purple field of halftone dots, the room's own wall
colours, and on it one big gift tag, drawn like the game's own delivery tags (the tag_* sprites):
cream card stock with a darker strip along its foot, an ink outline, a point at its right end with
a punched hole, and a red string running out of the hole and up off the card. The tag's top edge
is the stage. Robert peeks over it from behind, on the left: his sly one-eyed glance (the game's
`robert_glance`, the pose that means "freeze!"), cap and TUM logo, turned upright so his head rises
above the edge as it rises off his pillow in the game. To his right, on the edge, P1's Santa
(blue bobble) is caught mid-tiptoe, frozen (`santa_frozen_p1`) with a present in his hand, held
where the game holds it. Santa faces right, away from Robert and towards the hole and the string,
so the motion reads left to right.

The title is lettered on the tag the way the title screen letters it (Renderer.text): ROBERT'S
small in white and CHRISTMAS SURPRISE in the game's red, both in Bangers with an ink outline,
tilted 4 degrees like a sticker pressed on by hand, with a hard ink shadow under it.

Everything is the game's own: its sprites, rendered from the game's own SVGs at logo size by
render_christmas_art.py (christmas_surprise_art/; the game's PNGs are too small to scale up) and
smoothly scaled down, as the game's art is smooth rather than pixel art; its font and its colours (render.INK, WHITE and
RED, the tags' cream, strip and string from art/tag_*.svg, the room's wall purples). The marquee is
the title alone.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import kit
import pygame

sys.path.insert(0, str(kit.ROOT / "christmas-surprise/src"))
sys.path.insert(1, str(kit.ROOT / "common/src"))  # render.py imports the shared input code

from christmas_surprise import sprites  # noqa: E402
from christmas_surprise.fonts import load_font  # noqa: E402
from christmas_surprise.render import INK, RED, WHITE  # noqa: E402

ROM = "christmas_surprise"

WALL, DOT = (46, 33, 95), (66, 46, 124)   # the room's wall, and its lighter lower band
CREAM, STRIP = (255, 247, 214), (232, 217, 176)  # tag_*.svg: #fff7d6 and #e8d9b0
STRING = (230, 43, 58)                    # tag_*.svg: #e62b3a
TILT = 4  # degrees, anticlockwise: the title rises to the right like a sticker
HEAD_TURN = -52  # degrees: robert_glance lies on his pillow; this sits his head up
GLANCE_HEAD = (0, 0, 100 / 160, 1)  # robert_glance's left 100 of 160 px: no arm (the tag hides it)
CARRY = (30 / 90, -36 / 110)  # render.Renderer._santa: the present's bottom centre from Santa's
#                               feet, +30 and -36 px on a 90 x 110 Santa
ART = Path(__file__).resolve().parent / "christmas_surprise_art"  # render_christmas_art.py


def hero_art(name: str) -> tuple[pygame.Surface, float]:
    """A sprite rendered large from the game's SVG, and how many times game size it is."""
    surf = pygame.image.load(str(ART / f"{name}.png")).convert_alpha()
    return surf, surf.get_width() / sprites.SPRITES[name][0]


def robert(k: float) -> pygame.Surface:
    """Robert's glancing head (and a shoulder for the tag to hide), upright, `k` times game size."""
    glance, art_k = hero_art("robert_glance")
    w, h = glance.get_size()
    head = glance.subsurface((0, 0, round(w * GLANCE_HEAD[2]), round(h * GLANCE_HEAD[3])))
    turned = kit.trim(pygame.transform.rotozoom(head, HEAD_TURN, 1))
    f = k / art_k
    return pygame.transform.smoothscale(turned, (round(turned.get_width() * f), round(turned.get_height() * f)))


def santa(k: float) -> tuple[pygame.Surface, int]:
    """P1's Santa frozen with a present, `k` times game size, and his feet's x on the result."""
    body, art_k = hero_art("santa_frozen_p1")
    gift, _ = hero_art("present_gold")  # rendered at Santa's scale
    bw, bh = body.get_size()
    gw, gh = gift.get_size()
    reach, lift = round(bw * CARRY[0]), round(bh * CARRY[1])
    canvas = pygame.Surface((bw + 2 * reach, bh), pygame.SRCALPHA)
    feet = canvas.get_width() // 2
    canvas.blit(body, (feet - bw // 2, 0))
    canvas.blit(gift, (feet + reach - gw // 2, bh + lift - gh))
    f = k / art_k
    w, h = canvas.get_size()
    return pygame.transform.smoothscale(canvas, (round(w * f), round(h * f))), round(feet * f)


def lettering(text: str, size: int, color, outline: int) -> pygame.Surface:
    """Renderer.text: the text in ink all round, then in colour on top."""
    font = load_font(size)
    face = font.render(text, True, color)
    ink = font.render(text, True, INK)
    o = outline
    out = pygame.Surface((face.get_width() + 2 * o, face.get_height() + 2 * o), pygame.SRCALPHA)
    for dx in range(-o, o + 1):
        for dy in range(-o, o + 1):
            if dx * dx + dy * dy <= o * o + 1:
                out.blit(ink, (o + dx, o + dy))
    out.blit(face, (o, o))
    return kit.trim(out)


def title(size: int, one_line: bool = False, shadow: int = 0) -> pygame.Surface:
    """ROBERT'S over CHRISTMAS SURPRISE (on one line, or CHRISTMAS over SURPRISE), tilted like a
    sticker, with a hard ink shadow `shadow` px down and right."""
    outline = max(4, round(size * 0.05))
    small = lettering("ROBERT'S", round(size * 0.5), WHITE, outline)
    lines = ["CHRISTMAS SURPRISE"] if one_line else ["CHRISTMAS", "SURPRISE"]
    big = [lettering(t, size, RED, outline) for t in lines]
    gap = -round(size * 0.12)
    w = max(s.get_width() for s in [small, *big])
    h = small.get_height() + sum(b.get_height() + gap for b in big)
    flat = pygame.Surface((w, h), pygame.SRCALPHA)
    flat.blit(small, ((w - small.get_width()) // 2, 0))
    y = small.get_height() + gap
    for b in big:
        flat.blit(b, ((w - b.get_width()) // 2, y))
        y += b.get_height() + gap
    tilted = pygame.transform.rotozoom(flat, TILT, 1)
    if not shadow:
        return kit.trim(tilted)
    out = pygame.Surface((tilted.get_width() + shadow, tilted.get_height() + shadow), pygame.SRCALPHA)
    out.blit(kit.tint(tilted, INK), (shadow, shadow))
    out.blit(tilted, (0, 0))
    return kit.trim(out)


def background(size: tuple[int, int], origin: tuple[int, int], step: int) -> pygame.Surface:
    """The wall purple with halftone dots, biggest at the top and fading out downwards. The dot grid
    is anchored at `origin`, so a padded canvas carries the same dots on outwards."""
    W, H = size
    surf = pygame.Surface(size)
    surf.fill(WALL)
    ox, oy = origin
    reach = 1.1 * step * 40
    for gy in range(-(oy // step) - 2, (H - oy) // step + 2):
        for gx in range(-(ox // step) - 2, (W - ox) // step + 2):
            x = ox + gx * step + (step // 2 if gy % 2 else 0)
            y = oy + gy * step
            f = max(0.0, 1 - (y - oy) / reach) if y > oy else 1.0
            r = 0.36 * step * f
            if r >= 1.0:
                pygame.draw.circle(surf, DOT, (x, y), r)
    return surf


def draw_tag(surf: pygame.Surface, rect: pygame.Rect, line: int) -> tuple[float, float]:
    """The gift tag over `rect` (its point is the last fifth of the width), supersampled for clean
    edges, and the punched hole's centre."""
    ss = 2
    w, h = rect.size
    pad = line * 2
    big = pygame.Surface(((w + 2 * pad) * ss, (h + 2 * pad) * ss), pygame.SRCALPHA)
    x0, y0 = pad * ss, pad * ss
    x1, xp = (pad + w - h * 0.42) * ss, (pad + w) * ss
    y1, ym = (pad + h) * ss, (pad + h / 2) * ss
    outline = [(x0, y0), (x1, y0), (xp, ym), (x1, y1), (x0, y1)]
    pygame.draw.polygon(big, CREAM, outline)
    b = h * 0.13 * ss  # the strip along the foot
    xb = x1 + (xp - x1) * (b / (y1 - ym))
    pygame.draw.polygon(big, STRIP, [(x0, y1 - b), (xb, y1 - b), (x1, y1), (x0, y1)])
    lw = line * ss
    pygame.draw.lines(big, INK, True, outline, lw)
    for p in outline:
        pygame.draw.circle(big, INK, p, lw / 2)
    hole = (xp - h * 0.22 * ss, ym)
    pygame.draw.circle(big, INK, hole, h * 0.075 * ss + lw * 0.6)
    pygame.draw.circle(big, (255, 255, 255), hole, h * 0.075 * ss)
    small = pygame.transform.smoothscale(big, (w + 2 * pad, h + 2 * pad))
    surf.blit(small, (rect.x - pad, rect.y - pad))
    return rect.x - pad + hole[0] / ss, rect.y - pad + hole[1] / ss


def draw_string(surf: pygame.Surface, hole: tuple[float, float], to: tuple[float, float],
                bend: tuple[float, float], width: int) -> None:
    """The red string from the hole, a loose curve through `bend` to `to`, then straight on off the
    canvas."""
    ss = 2
    W, H = surf.get_size()
    big = pygame.Surface((W * ss, H * ss), pygame.SRCALPHA)
    pts = []
    for i in range(601):
        t = i / 600
        x = (1 - t) ** 2 * hole[0] + 2 * (1 - t) * t * bend[0] + t * t * to[0]
        y = (1 - t) ** 2 * hole[1] + 2 * (1 - t) * t * bend[1] + t * t * to[1]
        pts.append((x * ss, y * ss))
    # then straight on, the way it was heading, to beyond the canvas's edge
    dx, dy = to[0] - bend[0], to[1] - bend[1]
    n = math.hypot(dx, dy)
    for i in range(1, 600):
        d = i * (W + H) / 600
        pts.append(((to[0] + dx / n * d) * ss, (to[1] + dy / n * d) * ss))
    for color, wd in ((INK, width + 2 * max(2, width // 4)), (STRING, width)):
        for p in pts:  # a round brush along the curve: no gaps at the joints
            pygame.draw.circle(big, color, p, wd * ss / 2)
    surf.blit(pygame.transform.smoothscale(big, (W, H)), (0, 0))


def scene(size: tuple[int, int], pad: int, tag: pygame.Rect, line: int, head_k: float, head_x: float,
          santa_k: float, santa_x: float, word: pygame.Surface, word_at: tuple[float, float],
          string_bend: tuple[float, float], string_to: tuple[float, float], dot_step: int) -> pygame.Surface:
    """Everything placed in an unpadded W x H frame, drawn on a canvas `pad` px bigger all round."""
    W, H = size
    E = (W + 2 * pad, H + 2 * pad)
    tag = tag.move(pad, pad)
    surf = background(E, (pad, pad), dot_step)
    surf.blit(kit.radial(E, (pad + W / 2, tag.top), max(W, H) * 0.55, (40, 30, 70), 0.9), (0, 0),
              special_flags=pygame.BLEND_ADD)
    surf = kit.finish(surf, vignette_strength=0.5)
    # Robert behind the tag: his chin sinks below its top edge
    head = robert(head_k)
    surf.blit(head, head.get_rect(midbottom=(pad + head_x, tag.top + head.get_height() * 0.22)))
    hole = draw_tag(surf, tag, line)
    draw_string(surf, hole, (pad + string_to[0], pad + string_to[1]),
                (pad + string_bend[0], pad + string_bend[1]), line)
    # Santa on the edge, his feet (and the shadow under them) on the outline
    figure, feet = santa(santa_k)
    surf.blit(figure, (pad + santa_x - feet, tag.top + line // 2 - figure.get_height()))
    kit.blit_center(surf, word, (pad + word_at[0], pad + word_at[1]))
    return surf


def art(size: int, pad: int = 0) -> pygame.Surface:
    """The square logo, `size` px; with `pad`, on a canvas `pad` px bigger on every side, the dotted
    wall running on (see generate_logos.py: extended/). The string runs off the 1024 square's top
    right corner, and on out to the padded canvas's edge."""
    S = 1024
    tag = pygame.Rect(64, 480, 880, 430)
    surf = scene((S, S), pad, tag, line=12, head_k=4.4, head_x=290, santa_k=3.4, santa_x=650,
                 word=title(150, shadow=8), word_at=(450, 694),
                 string_bend=(990, 600), string_to=(1060, 330), dot_step=30)
    return surf if size == S else pygame.transform.smoothscale(surf, (round(surf.get_width() * size / S),) * 2)


def wide(width: int, height: int) -> pygame.Surface:
    """The same card turned landscape: a long tag across the bottom with the title on one line,
    Robert and Santa on its top edge, the string rising off the top right."""
    W, H = 1024, 512
    tag = pygame.Rect(72, 262, 880, 216)
    surf = scene((W, H), 0, tag, line=9, head_k=2.95, head_x=215, santa_k=2.3, santa_x=500,
                 word=title(96, one_line=True, shadow=5), word_at=(440, 370),
                 string_bend=(990, 330), string_to=(1040, 150), dot_step=22)
    return surf if (width, height) == (W, H) else pygame.transform.smoothscale(surf, (width, height))


def marquee() -> pygame.Surface:
    return title(150, shadow=8)

