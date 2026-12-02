"""Write art/*.svg, the cartoon art's sources, from shared shapes.

    cd christmas-surprise && uv run python tools/draw_art.py && uv run python tools/render_art.py

nanosvg (what pygame-ce's SVG loader uses) has no <use>, so every pose of Robert and Santa repeats
the same head and body in full. This script keeps those shapes in one place and writes one plain
SVG per sprite; edit the shapes here and rerun it, then render_art.py. The SVGs use only paths,
basic shapes, groups with transforms, gradients and strokes.

Coordinates: the room, the bed and Robert's poses are drawn in screen coordinates (960x540) and
shifted into their own sprite, so they line up where sprites.py says they go.
"""

from __future__ import annotations

import math
from pathlib import Path

ART = Path(__file__).resolve().parents[1] / "art"

INK = "#111"
SKIN, SKIN_SH = "#ffd2ad", "#eba985"
WOOD, WOOD_SH, WOOD_HI = "#c2703f", "#a65a30", "#d9894f"
FLOOR, FLOOR_LINE = "#7a3f2a", "#5a2d1e"
DUVET, DUVET_SH, DUVET_HI = "#3c7be0", "#2a5bb0", "#6c9ff0"
TREE, TREE_SH = "#2fbf5f", "#22964a"
GOLD, GOLD_SH = "#ffd36b", "#e0a93a"
BEAM = "#ffef5c"
RED, RED_SH, RED_HI = "#e62b3a", "#b81c2a", "#ff6b74"
CAP, CAP_SH, BRIM, CAP_HI = "#2c6fe0", "#2259c4", "#1d55b8", "#8fbaff"
HAIR, HAIR_SH, HAIR_HI = "#ffd95e", "#e0b23a", "#fff0a8"
POLO, POLO_SH = "#ffffff", "#d8dde6"
BOOT, BOOT_BACK = "#2a1a12", "#1b100b"
FUR_SH = "#dfe4ee"
BOBBLE = "#B0BB1E"   # render_art.py swaps it for the player's colour

ROBERT_AT = (102, 432)   # Robert's poses: bottom centre
LOOK_AT, LOOK_SCALE = (104, 378), 0.92   # where robert_look's body is drawn
BED_AT = (135, 470)      # bed_back and bed_front: bottom centre
WINDOW_AT = (370, 80)    # window_frame: top left


# --------------------------------------------------------------------------------------- helpers

def svg(w: int, h: int, body: str, defs: str = "") -> str:
    d = f"<defs>{defs}</defs>\n" if defs else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">\n{d}{body}\n</svg>\n')


def g(body: str, transform: str = "", **attrs: object) -> str:
    a = f' transform="{transform}"' if transform else ""
    for k, v in attrs.items():
        a += f' {k.replace("_", "-")}="{v}"'
    return f"<g{a}>{body}</g>"


def path(d: str, fill: str = "none", stroke: str | None = INK, width: float = 3, **attrs: object) -> str:
    props: dict[str, object] = {"d": d, "fill": fill}
    if stroke:
        props.update({"stroke": stroke, "stroke-width": width, "stroke-linejoin": "round", "stroke-linecap": "round"})
    else:
        props["stroke"] = "none"
    props.update({k.replace("_", "-"): v for k, v in attrs.items()})
    return "<path " + " ".join(f'{k}="{v}"' for k, v in props.items()) + "/>"


def inked(d: str, fill: str, width: float = 3) -> str:
    return path(d, fill, INK, width)


def flat(d: str, fill: str, **attrs: object) -> str:
    return path(d, fill, None, **attrs)


def line(d: str, color: str = INK, width: float = 3, **attrs: object) -> str:
    return path(d, "none", color, width, **attrs)


def circle(cx: float, cy: float, r: float, fill: str, stroke: str | None = INK, width: float = 3,
           **attrs: object) -> str:
    s = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ' stroke="none"'
    extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{s}{extra}/>'


def ellipse(cx: float, cy: float, rx: float, ry: float, fill: str, stroke: str | None = INK,
            width: float = 3, **attrs: object) -> str:
    s = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ' stroke="none"'
    extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}"{s}{extra}/>'


def rect(x: float, y: float, w: float, h: float, fill: str, stroke: str | None = INK,
         width: float = 3, rx: float = 0, **attrs: object) -> str:
    s = f' stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round"' if stroke else ' stroke="none"'
    r = f' rx="{rx}"' if rx else ""
    extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}"{r} fill="{fill}"{s}{extra}/>'


def lingrad(gid: str, stops: list[tuple[float, str, float]], x1=0, y1=0, x2=0, y2=1) -> str:
    s = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
    pct = [f"{v * 100:g}%" for v in (x1, y1, x2, y2)]
    return (f'<linearGradient id="{gid}" x1="{pct[0]}" y1="{pct[1]}" x2="{pct[2]}" y2="{pct[3]}">'
            f"{s}</linearGradient>")


def radgrad(gid: str, stops: list[tuple[float, str, float]], cx=0.5, cy=0.5, r=0.5) -> str:
    s = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
    return f'<radialGradient id="{gid}" cx="{cx:.0%}" cy="{cy:.0%}" r="{r:.0%}">{s}</radialGradient>'


def star(cx: float, cy: float, r_out: float, r_in: float, points: int = 5, rot: float = -90) -> str:
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 180 / points)
        pts.append(f"{cx + r * math.cos(a):.1f} {cy + r * math.sin(a):.1f}")
    return "M" + " L".join(pts) + "Z"


def tum_logo(fill: str = "#fff") -> str:
    """The TUM logo as on Robert's cap: T, U and M as joined blocky bars, 24.4 x 10."""
    bars = [(0, 0, 9, 2.4), (3.3, 0, 2.4, 10), (7.4, 0, 2.4, 10), (7.4, 7.6, 7.4, 2.4),
            (12.4, 0, 2.4, 10), (12.4, 0, 12, 2.4), (16.6, 0, 2.4, 10), (22, 0, 2.4, 10)]
    return "".join(rect(x, y, w, h, fill, None) for x, y, w, h in bars)


# ----------------------------------------------------------------------------------------- Robert

FACE = "M-26 -10 q2 -26 30 -26 q30 2 30 28 q2 14 -2 22 q-6 22 -26 24 q-18 0 -28 -18 q-6 -12 -4 -30z"
STUBBLE = [(8, 33), (13, 31.5), (18, 29.5), (23, 26.5), (3, 33), (-2, 31), (-6, 28.5), (27, 22.5),
           (10, 29), (16, 27), (5, 30), (21, 24.5), (-9, 25), (24, 18.5), (20, 19.5), (14, 20.5)]

EYES_OPEN = (ellipse(3, 1, 4.4, 4.8, "#fff", width=2) + circle(5, 1.6, 2.5, INK, None)
             + circle(5.9, 0.6, 0.9, "#fff", None)
             + ellipse(19, 0, 4.4, 4.8, "#fff", width=2) + circle(21, 0.6, 2.5, INK, None)
             + circle(21.9, -0.4, 0.9, "#fff", None))
EYES_SHUT = line("M-2 1 q5 4 10 0 M14 0 q5 4 10 0", width=2.5)


def robert_head(eyes: str, brows: str, mouth: str, cap_tilt: float = 0) -> str:
    """Robert's head, 3/4 view facing right, in the character sheet's coordinates (about 100 x 90)."""
    face = flat(FACE, SKIN)
    shade = (flat("M-24 6 q2 20 18 28 q-16 -4 -20 -28z", SKIN_SH)
             + flat("M-27 -12 q30 -9 61 -5 q1 5 0 9 q-30 -7 -60 3z", SKIN_SH))
    blush = ellipse(24, 14, 5, 3, "#ff9f8f", None, opacity=".55")
    stubble = g("".join(circle(x, y, 0.95, "#b0805a", None) for x, y in STUBBLE), opacity=".75")
    ear = (ellipse(-24, 6, 6.5, 9, SKIN) + line("M-25 1 q-4 5 0 10", "#c47c5e", 2))
    nose = line("M30 2 q6 8 0 12 q-3 1 -5 -1", width=2.5)
    hair = (inked("M-28 -6 q-5 -18 8 -24 q-2 10 4 12 q6 -8 14 -8 q-6 8 -2 12 q8 -6 18 -4 "
                  "q-8 6 -10 12 q-14 -6 -32 0z", HAIR, 2.5)
            + inked("M-28 -6 q-3 10 2 19 l5 -5 q-4 -6 -2 -14z", HAIR, 2.5)
            + line("M-22 -14 q4 -6 10 -6 M-10 -12 q6 -4 12 -2", HAIR_SH, 2)
            # the fringe, swept to the side from under the cap
            + inked("M4 -13 q14 -3 28 1 q-6 3 -12 3 q4 2 6 6 q-10 -1 -16 -5 q-3 -1 -6 -5z", HAIR, 2.5)
            + line("M10 -11 q8 0 14 3", HAIR_HI, 1.6))
    cap = (inked("M-32 -12 q2 -36 34 -36 q32 0 34 30 q-34 -6 -68 6z", CAP, 3)
           + flat("M-30.5 -13 q1 -30 28 -33.5 q-17 9 -17 30z", CAP_SH)
           + line("M-32 -12 q34 -12 68 -6", INK, 3)
           + line("M-12 -38 q12 -8 28 -6", CAP_HI, 3)
           + g(tum_logo(), "translate(5,-34) scale(1.05)")
           + circle(2, -47.5, 3.2, CAP, width=2.5)
           + inked("M30 -18 q22 -2 37 6 q-4 7 -13 7 q-14 -4 -26 -1z", BRIM, 3)
           + line("M36 -12 q12 0 22 6", "#14408f", 2))
    if cap_tilt:
        cap = g(cap, f"rotate({cap_tilt} 0 -20)")
    outline = path(FACE, "none", INK, 3)
    return ear + face + shade + blush + stubble + outline + nose + hair + eyes + brows + mouth + cap


TORSO = "M-58 76 L-58 18 q2 -38 48 -42 q46 4 48 42 L38 76z"
TORSO_SH = "M-57 76 L-57 18 q2 -36 46 -41 q-22 14 -24 99z"


def polo(bottom_open: bool = True) -> str:
    """Robert's white polo, collar and two buttons, sitting up; the neck at (-10,-24)."""
    neck = (inked("M-20 -38 l0 18 q10 8 20 0 l0 -18z", SKIN, 3)
            + flat("M-18.5 -36 l0 15 q4 3 8 3 l0 -18z", SKIN_SH))
    body = flat(TORSO, POLO) + flat(TORSO_SH, POLO_SH)
    body += path(TORSO.replace("z", "") if bottom_open else TORSO, "none", INK, 3)
    collar = (inked("M-25 -23 l15 17 l-3 -15z", POLO, 2.5) + inked("M5 -23 l-15 17 l3 -15z", POLO, 2.5)
              + line("M-10 -6 v20", INK, 2) + circle(-10, 2, 1.7, INK, None) + circle(-10, 10, 1.7, INK, None))
    return neck + body + collar


def robert_scene(body: str, w: int, h: int, defs: str = "") -> str:
    """A pose drawn in screen coordinates, shifted into its sprite (bottom centre at ROBERT_AT)."""
    ox, oy = ROBERT_AT[0] - w // 2, ROBERT_AT[1] - h
    return svg(w, h, g(body, f"translate({-ox},{-oy})"), defs)


def lying(head: str, rise: float = 0, turn: float = -70, head_at=(78, 376)) -> str:
    """Robert lying on the pillow: his shoulder and arm on the duvet, his head on the pillow."""
    hx, hy = head_at
    shoulder = (inked("M96 402 q4 -22 26 -24 q22 0 30 18 l2 12 z", POLO, 3)
                + flat("M99 400 q4 -16 20 -20 q-8 8 -8 22z", POLO_SH)
                + line("M108 386 q6 6 14 2", INK, 2))
    arm = (line("M140 388 q14 2 22 10", INK, 13) + line("M140 388 q14 2 22 10", SKIN, 7)
           + ellipse(165, 400, 6.5, 5, SKIN, width=2.5))
    head_g = g(head, f"translate({hx},{hy - rise}) rotate({turn}) scale(.82)")
    return g(shoulder + arm, f"translate(0,{-rise})") + head_g


def robert_asleep(frame: int) -> str:
    head = robert_head(EYES_SHUT, "", line("M8 21 q5 4 10 0", width=2.5), cap_tilt=-8)
    return robert_scene(lying(head, rise=2 * frame), 160, 120)


def robert_stir() -> str:
    brows = line("M-3 -7 l11 3 M14 -3 l11 -5", width=3)
    eyes = line("M-2 2 q5 -2 10 0 M14 1 q5 -2 10 0", width=2.5)
    mouth = line("M7 22 q3 -2 6 0 q3 2 6 0", width=2.5)
    return robert_scene(lying(robert_head(eyes, brows, mouth), turn=-48, head_at=(80, 371)), 160, 120)


def robert_glance() -> str:
    brows = line("M-3 -4 l11 1", width=3) + line("M13 -6 l13 -1", width=3.2)
    eyes = (line("M-2 1 q5 4 10 0", width=2.5)
            + ellipse(19, 1.5, 4.4, 3, "#fff", width=2) + circle(21, 1.8, 2.1, INK, None)
            + line("M14 -1.5 h10", width=2.4))
    mouth = line("M8 22 q6 1 10 -2", width=2.5)
    return robert_scene(lying(robert_head(eyes, brows, mouth), turn=-40, head_at=(82, 368)), 160, 120)


def sitting(head: str, arms_up: str = "") -> str:
    """Robert sitting bolt upright in bed, the duvet bunched at his waist."""
    o = f"translate{LOOK_AT} scale({LOOK_SCALE})"
    back_arm = (inked("M-50 -8 q-12 12 -12 34 l13 3 q0 -16 5 -26z", POLO_SH, 3)
                + line("M-56 28 q-2 20 6 30", INK, 13) + line("M-56 28 q-2 20 6 30", SKIN_SH, 7))
    sleeve = (inked("M24 -16 q22 2 26 26 l-15 6 q-3 -12 -10 -16z", POLO, 3)
              + flat("M26 -14 q10 4 12 12 l-6 2z", POLO_SH))
    forearm = (line("M42 12 q4 14 -8 22", INK, 13) + line("M42 12 q4 14 -8 22", SKIN, 7)
               + ellipse(30, 35, 8, 5.5, SKIN, width=2.5) + line("M26 33 v4 M30 33 v4", "#c47c5e", 1.4))
    body = g(back_arm + polo() + sleeve + g(head, "translate(-6,-62)"), o)
    lap_d = "M44 432 q-10 -18 4 -28 q20 -14 48 -6 q30 -12 64 -4 q16 4 26 0 L186 432z"
    lap = (flat(lap_d, DUVET)
           + flat("M46 424 q2 -10 12 -14 q20 -4 34 0 q-24 4 -36 20z", DUVET_SH)
           + flat("M100 404 q30 -10 60 -2 q-30 4 -60 6z", DUVET_HI)
           + path("M44 432 q-10 -18 4 -28 q20 -14 48 -6 q30 -12 64 -4 q16 4 26 0", "none", INK, 3)
           + line("M92 400 q4 10 0 18 M152 402 q-6 8 -4 16", DUVET_SH, 2.5))
    return body + lap + g(forearm, o) + arms_up


def robert_look(blink: bool) -> str:
    brows = line("M-4 -8 l12 2.5 M13 -5.5 l13 -3", width=3.2)
    eyes = (line("M-2 1 q5 3 10 0 M14 0 q5 3 10 0", width=2.5) if blink else
            ellipse(3, 1, 4.4, 4, "#fff", width=2) + circle(5, 1.6, 2.4, INK, None)
            + circle(5.9, 0.6, 0.9, "#fff", None)
            + ellipse(19, 0, 4.4, 4, "#fff", width=2) + circle(21, 0.6, 2.4, INK, None)
            + circle(21.9, -0.4, 0.9, "#fff", None)
            + line("M-1 -2.4 h8.5 M15 -3.4 h8.5", width=2))
    mouth = line("M6 23 q7 1 14 -3", width=2.5) + line("M20 20 l2 -2", width=2)
    return robert_scene(sitting(robert_head(eyes, brows, mouth)), 160, 160)


def big_robert(head: str, arms_front: str, arms_back: str = "", extra: str = "", x: float = 84) -> str:
    """Waist-up Robert for the caught panel and the game-over screen (220 x 200)."""
    body = g(arms_back + polo() + g(head, "translate(-6,-62)") + arms_front, f"translate({x},140) scale(1.2)")
    return svg(220, 200, body + extra)


def robert_caught() -> str:
    eyes = (line("M-2 2 q5 -4 10 0", width=3)
            + ellipse(19, 0, 4.6, 5, "#fff", width=2) + circle(21, 0.6, 2.6, INK, None)
            + circle(22, -0.6, 1, "#fff", None))
    brows = line("M-3 -4 l12 1", width=3.2) + line("M13 -9 q6 -4 13 -2", width=3.2)
    mouth = (inked("M3 19 q12 7 23 -5 q-2 7 -9 9 q-9 2 -14 -4z", "#fff", 2.4)
             + line("M22 13 l3 -3", width=2.2))
    arm = (inked("M24 -16 q22 0 28 22 l-14 6 q-4 -12 -12 -14z", POLO, 3)
           + flat("M26 -14 q10 4 13 12 l-6 2z", POLO_SH)
           + line("M44 8 q14 -4 24 -22", INK, 14) + line("M44 8 q14 -4 24 -22", SKIN, 8)
           # the finger-gun: a fist, the index finger out, the thumb up
           + g(inked("M72 -30 q8 -8 16 -2 q2 6 -4 10 q-8 6 -14 0z", SKIN, 2.6)
               + inked("M80 -30 l20 -8 q4 -1 3 3 q-1 3 -4 4 l-15 6z", SKIN, 2.4)
               + inked("M76 -30 q-2 -10 2 -14 q4 -2 5 2 l-1 10z", SKIN, 2.4)
               + line("M80 -23 q4 2 8 0", "#c47c5e", 1.6)
               + line("M104 -46 l6 -4 M106 -38 h8 M104 -30 l6 4", BEAM, 3), "translate(-8,4)"))
    back = (inked("M-50 -8 q-14 14 -12 36 l13 3 q0 -16 5 -26z", POLO_SH, 3))
    spark = path(star(132, 34, 10, 3.5, 4, -90), "#fff", INK, 2)
    return big_robert(robert_head(eyes, brows, mouth), arm, back, spark)


def robert_gameover() -> str:
    eyes = (ellipse(3, 2, 4.4, 3.4, "#fff", width=2) + circle(5, 2.6, 2.2, INK, None)
            + ellipse(19, 1, 4.4, 3.4, "#fff", width=2) + circle(21, 1.6, 2.2, INK, None)
            + line("M-2 -0.5 h10 M14 -1.5 h10", width=2.4))
    brows = line("M-3 -6 l12 1", width=3.2) + line("M13 -11 q6 -4 13 -1", width=3.2)
    mouth = line("M5 22 q9 3 18 -5", width=2.6) + line("M23 17 l2 -3", width=2.2)
    # the arms crossed over the chest: sleeves at both sides, the back forearm under the front one,
    # its hand tucked away; the front hand rests on the back upper arm
    sleeves = (inked("M-56 -10 q-14 10 -12 34 l14 4 q0 -18 4 -28z", POLO_SH, 3)
               + inked("M30 -12 q16 8 14 34 l-14 2 q0 -16 -6 -26z", POLO, 3)
               + flat("M32 -8 q8 6 9 16 l-5 0z", POLO_SH))
    under = (line("M-58 30 Q-20 48 30 26", INK, 16) + line("M-58 30 Q-20 48 30 26", SKIN_SH, 10))
    over = (line("M38 30 Q0 50 -44 22", INK, 16) + line("M38 30 Q0 50 -44 22", SKIN, 10)
            + inked("M-52 14 q6 -6 14 -2 q4 6 0 12 q-8 4 -14 -2z", SKIN, 2.5)
            + line("M-46 13 v6 M-42 13 v7", "#c47c5e", 1.5))
    # x=94: the folded-arm sleeve reaches further left than the caught pose's, so clear the edge
    return big_robert(robert_head(eyes, brows, mouth), sleeves + under + over, x=94)


# ------------------------------------------------------------------------------------------ Santa

def santa_head(eyes: str, extra: str = "", bobble: bool = True) -> str:
    """Santa's head facing right, centred on his face (about 76 x 72)."""
    hat = (inked("M-26 -8 q20 -48 62 -12 q8 8 14 22 l-8 6 q-12 -18 -20 -18 q-20 -4 -48 2z", RED, 3)
           + flat("M18 -19 q12 2 18 7 q8 8 13 20 l-5 4 q-11 -17 -20 -18z", RED_SH)
           + line("M-14 -22 q12 -16 30 -14", RED_HI, 3))
    face = circle(0, 0, 24, SKIN) + flat("M-22 -4 q-4 14 6 24 q-10 -6 -6 -24z", SKIN_SH)
    beard = (inked("M-24 4 q24 52 48 0 q-4 32 -24 32 q-20 0 -24 -32z", "#fff", 3)
             + flat("M-22 8 q6 22 18 26 q-14 0 -18 -26z", FUR_SH)
             + line("M-6 24 q4 4 2 8 M8 24 q-2 5 2 8", FUR_SH, 2))
    tache = (inked("M12 17 q-10 -8 -20 1 q10 5 20 0 q8 6 17 -2 q-7 -8 -17 1z", "#fff", 2.5)
             + circle(20, 11, 5.2, "#ff9a8a", width=2.5) + circle(18.6, 9.4, 1.5, "#fff", None))
    trim = (rect(-28, -12, 56, 12, "#fff", rx=6) + flat("M-24 -3 h48 q2 0 2 1 q-26 3 -50 0z", FUR_SH))
    bob = circle(46, 16, 8, BOBBLE, width=3) + circle(43.5, 13.5, 2.2, "#fff", None, opacity=".6")
    return hat + face + beard + tache + trim + eyes + (bob if bobble else "") + extra


def santa_eyes(look: float = 1, wide: bool = False) -> str:
    rx, ry = (5, 6) if wide else (3.6, 4.2)
    p = 1.6 if wide else 1.9
    out = ""
    for cx, cy in ((0, 4.5), (11.5, 3.5)):
        out += ellipse(cx, cy, rx, ry, "#fff", width=2)
        out += circle(cx + look * (0.4 if wide else 1.2), cy + 0.6, p, INK, None)
    return out


def leg(hip: tuple[float, float], ankle: tuple[float, float], toe: float, color: str) -> str:
    """A leg in a boot: the shin as a fat stroke, the boot pointing right and tipped by `toe`."""
    (hx, hy), (ax, ay) = hip, ankle
    shin = line(f"M{hx} {hy} L{ax} {ay}", INK, 17) + line(f"M{hx} {hy} L{ax} {ay}", color, 11)
    boot = g(inked("M-8 -8 h9 q12 0 15 9 q1 4 -3 5 h-22 q-3 -6 1 -14z", color, 3)
             + line("M-4 -3 h12", "#4a3226", 2), f"translate({ax},{ay}) rotate({toe})")
    return shin + boot


def arm(shoulder, hand, color=RED) -> str:
    (sx, sy), (hx, hy) = shoulder, hand
    mx, my = (sx + hx) / 2 + (hy - sy) * 0.25, (sy + hy) / 2 - (hx - sx) * 0.25
    d = f"M{sx} {sy} Q{mx:.1f} {my:.1f} {hx} {hy}"
    return (line(d, INK, 14) + line(d, color, 8)
            + circle(hx, hy, 6.5, "#fff", width=3) + flat(f"M{hx - 5} {hy + 1} q4 5 9 1 q-4 4 -9 -1z", FUR_SH))


def santa(legs_back: str, legs_front: str, back_hand, eyes: str, bob: float = 0,
          extra_head: str = "", front_hand=(30, 4)) -> str:
    """Santa facing right, sneaking, in the character sheet's coordinates (feet at y 72)."""
    coat = (inked("M-34 4 q34 -28 68 0 l6 38 q-40 12 -80 0z", RED, 3)
            + flat("M-32 5 q14 -14 26 -16 l-5 54 q-16 0 -26 -4z", RED_SH)
            + line("M24 2 q7 10 8 26", RED_HI, 3)
            + inked("M-40 40 q40 12 80 0 l1 8 q-41 12 -82 0z", "#fff", 3)
            + flat("M-39 44 q20 7 36 8 l0 4 q-18 -1 -36 -7z", FUR_SH)
            + rect(-36, 21, 72, 9, BOOT, rx=2) + rect(-8, 19, 17, 13, GOLD, rx=2, width=2.5)
            + rect(-3, 22.5, 7, 6, BOOT, None))
    head = g(santa_head(eyes, extra_head), "translate(0,-28)")
    body = (legs_back + arm((-26, 8), back_hand, RED_SH) + legs_front + coat + head
            + arm((22, 8), front_hand))
    shadow = ellipse(0, 70, 34, 5, "#000", None, opacity=".3")
    return shadow + g(body, f"translate(0,{bob})")


def santa_sprite(body: str) -> str:
    return svg(90, 110, g(body, "translate(45,58.5) scale(.68)"))


WALK = [  # (back leg hip, ankle, toe), (front leg ...), back hand, bob
    (((-10, 44), (-26, 62), 24), ((8, 44), (24, 60), -10), (-56, -6), 0),
    (((-8, 44), (-10, 58), 34), ((8, 44), (12, 64), 6), (-52, -14), -2),
    (((-10, 44), (-22, 64), 10), ((8, 44), (26, 62), -2), (-58, 0), 0),
    (((-8, 44), (-6, 64), 14), ((6, 44), (14, 56), -20), (-52, -10), -2),
]


def santa_walk(i: int) -> str:
    (bh, ba, bt), (fh, fa, ft), hand, bob = WALK[i]
    return santa_sprite(santa(leg(bh, ba, bt, BOOT_BACK), leg(fh, fa, ft, BOOT), hand,
                              santa_eyes(), bob))


def santa_idle() -> str:
    return santa_sprite(santa(leg((-10, 44), (-12, 63), 16, BOOT_BACK), leg((8, 44), (12, 64), 4, BOOT),
                              (-50, -2), santa_eyes()))


def santa_frozen() -> str:
    sweat = (inked("M-30 -26 q5 9 0 13 q-5 -4 0 -13z", "#8fd8ff", 2)
             + inked("M33 -30 q4 8 0 11 q-4 -3 0 -11z", "#8fd8ff", 2)
             + line("M-37 -14 l-5 -2 M-36 -8 l-6 1", INK, 2))
    tremble = line("M-48 -40 q-4 -4 0 -8 M-56 -34 q-4 -4 0 -8", INK, 2)
    body = santa(leg((-10, 44), (-22, 64), 10, BOOT_BACK), leg((8, 44), (24, 56), -24, BOOT),
                 (-50, -34), santa_eyes(look=-1, wide=True), extra_head=sweat)
    return santa_sprite(body + tremble)


def santa_peek() -> str:
    head = santa_head(santa_eyes(look=1.3))
    return svg(50, 50, g(head, "translate(33,25) scale(-.58,.58)"))


def santa_puff() -> str:
    puffs = [(60, 74, 30), (34, 70, 22), (86, 70, 22), (46, 46, 22), (76, 44, 24), (60, 30, 18),
             (24, 88, 14), (98, 90, 14), (60, 98, 18)]
    out = ""
    for cx, cy, r in puffs:
        out += circle(cx, cy, r, "#e9e4f5", width=3.5)
    for cx, cy, r in puffs:
        out += circle(cx, cy, r - 1.7, "#e9e4f5", None)
    for cx, cy, r in puffs:
        out += flat(f"M{cx - r * .8:.1f} {cy + r * .35:.1f} a{r * .85:.1f} {r * .85:.1f} 0 0 0 "
                    f"{r * 1.6:.1f} 0 a{r:.1f} {r * .7:.1f} 0 0 1 {-r * 1.6:.1f} 0z", "#b9b0d6")
    for cx, cy, r in puffs[:6]:
        out += circle(cx - r * .35, cy - r * .35, r * .22, "#fff", None, opacity=".8")
    out += line("M10 30 l-6 -6 M110 30 l6 -6 M8 60 h-6 M112 60 h6", INK, 3)
    out += path(star(18, 18, 6, 2, 4), "#fff", INK, 1.6) + path(star(102, 104, 5, 1.8, 4), "#fff", INK, 1.6)
    return svg(120, 120, out)


# ---------------------------------------------------------------------------------------- the room

def window_body() -> str:
    """The window frame and sill in frame coordinates (140 x 190); the glass is 10..130 x 10..180."""
    frame = (flat("M0 0 H140 V180 H0z M10 10 V180 H130 V10z", WOOD, fill_rule="evenodd")
             + flat("M0 0 H140 V5 H5 V180 H0z", WOOD_HI)
             + flat("M130 10 H140 V180 H130z", WOOD_SH)
             + path("M1.5 1.5 H138.5 V180 H1.5z", "none", INK, 3)
             + path("M10 10 H130 V180 H10z", "none", INK, 3)
             + path("M12.5 12.5 H127.5 V178", "none", GOLD, 1.6))
    snow = (flat("M11 180 q10 -16 26 -8 q12 6 26 4 l0 4 H11z", "#eef3ff", opacity=".9")
            + flat("M75 180 q8 -10 22 -6 q14 4 33 -6 V180z", "#eef3ff", opacity=".9")
            + flat("M11 92 q10 -8 22 -2 q12 4 30 0 v2 H11z", "#eef3ff", opacity=".8")
            + flat("M75 92 q16 -6 28 -2 q12 2 27 -4 v6 H75z", "#eef3ff", opacity=".8"))
    bars = (inked("M66 10 H74 V180 H66z", WOOD, 2.5) + inked("M10 89 H130 V96 H10z", WOOD, 2.5)
            + flat("M72 12 H74 V88 H72z M72 97 H74 V178 H72z", WOOD_SH))
    glint = line("M20 22 l14 -6 M20 32 l24 -10 M84 108 l20 -8", "#ffffff", 2.5, opacity=".35")
    sill = (inked("M1.5 181.5 H138.5 V188.5 H1.5z", WOOD, 3) + flat("M3 185 H137 V187 H3z", WOOD_SH))
    return snow + glint + bars + frame + sill


def window_frame() -> str:
    return svg(140, 190, window_body())


def garland() -> str:
    out = ""
    pts = list(range(-40, 1001, 80))
    d = f"M{pts[0]} 14" + "".join(f" Q{x - 40} 50 {x} 14" for x in pts[1:])
    out += line(d, INK, 15) + line(d, "#1f8a45", 10) + line(d, TREE, 4)
    for i, x in enumerate(pts[1:]):
        out += flat(f"M{x - 6} 10 l6 -6 l6 6 l-6 6z", "#c0283a") + circle(x, 14, 4, GOLD, width=2)
        cx, cy = x - 40, 34
        col = (RED, GOLD, "#4dc3ff", "#ff7ad9")[i % 4]
        out += (rect(cx - 3, cy - 2, 6, 5, "#8a8f9c", width=1.6)
                + ellipse(cx, cy + 9, 5, 7.5, col, width=2.2) + ellipse(cx - 1.6, cy + 6.5, 1.5, 2.4, "#fff", None,
                                                                         opacity=".7"))
    return out


def halftone(x0: float, y0: float, cols: int, rows: int, step: float = 14, r0: float = 3.4) -> str:
    out = ""
    for j in range(rows):
        for i in range(cols):
            r = r0 * (1 - (i + j) / (cols + rows))
            if r > 0.6:
                out += circle(x0 + i * step + (j % 2) * step / 2, y0 + j * step, round(r, 2), "#6a4aa3", None)
    return g(out, opacity=".75")


def curtain_top() -> str:
    """The painted part of the left curtain, from the rod to the tie-back where the sprite starts."""
    left = (flat("M312 80 H372 q-2 70 -6 134 h-28 q-14 -60 -26 -134z", "#e0a73a")
            + flat("M312 80 h18 q2 70 10 134 h-2 q-14 -60 -26 -134z", "#b98322")
            + line("M330 84 q4 60 12 126 M352 84 q0 60 -2 126", "#b98322", 2)
            + path("M312 80 H372 q-2 70 -6 134 M338 214 q-14 -60 -26 -134", "none", INK, 3))
    right = (flat("M510 80 H540 q-4 70 -8 134 q8 120 10 256 H508 q-2 -136 4 -256 q-4 -64 -2 -134z", "#e0a73a")
             + flat("M528 80 H540 q-4 70 -8 134 q8 120 10 256 h-8 q-2 -130 -6 -256 q2 -60 4 -134z", "#b98322")
             + path("M510 80 H540 q-4 70 -8 134 q8 120 10 256 H508 q-2 -136 4 -256 q-4 -64 -2 -134z",
                    "none", INK, 3)
             + inked("M508 208 h28 v10 h-28z", GOLD, 2.5))
    rod = (line("M300 78 H548", INK, 9) + line("M300 78 H548", GOLD, 4)
           + circle(300, 78, 6, GOLD, width=2.5) + circle(548, 78, 6, GOLD, width=2.5))
    return left + right + rod


def room() -> str:
    defs = (lingrad("wall", [(0, "#2a1f5c", 1), (1, "#4a2f7a", 1)])
            + lingrad("floor", [(0, "#8a4a32", 1), (1, FLOOR, 1)]))
    # the wall, with the window's glass cut out (x 380-500, y 90-260)
    wall = flat("M0 0 H960 V470 H0z M380 90 V260 H500 V90z", "url(#wall)", fill_rule="evenodd")
    dots = (halftone(40, 80, 7, 4) + halftone(600, 80, 8, 4) + halftone(220, 300, 5, 3)
            + halftone(840, 300, 6, 3, r0=3) + halftone(560, 330, 5, 2, r0=2.6))
    clock = (circle(160, 210, 27, "#fff7d6", width=3.5) + circle(160, 210, 21, "none", "#e0d2a8", 2)
             + line("M160 210 v-14 M160 210 l10 6", INK, 3) + circle(160, 210, 2.5, INK, None)
             + line("M160 186 v4 M184 210 h-4 M160 234 v-4 M136 210 h4", INK, 2.5))
    bloch = (rect(626, 256, 66, 66, WOOD, rx=3) + rect(634, 264, 50, 50, "#fff7d6", width=2)
             + circle(659, 289, 17, "none", INK, 2) + ellipse(659, 289, 17, 6, "none", "#8a8f9c", 1.6)
             + line("M659 289 l9 -13", RED, 2.5) + circle(668, 276, 2.4, RED, None)
             + flat("M630 260 H688 V263 H630z", WOOD_HI))
    window = g(flat("M0 0 H140 V180 H0z M10 10 V180 H130 V10z", WOOD, fill_rule="evenodd")
               + path("M1.5 180 V1.5 H138.5 V180", "none", INK, 3)
               + inked("M1.5 181.5 H138.5 V188.5 H1.5z", WOOD, 3), f"translate{WINDOW_AT}")
    skirting = (rect(0, 454, 960, 16, WOOD_SH, None) + line("M0 455 H960", INK, 3)
                + flat("M0 457 H960 V460 H0z", WOOD))
    floor = flat("M0 470 H960 V540 H0z", "url(#floor)") + line("M0 470 H960", INK, 4)
    planks = ""
    for y, off in ((494, 0), (518, 70)):
        planks += line(f"M0 {y} H960", FLOOR_LINE, 2.5)
    for x in range(40, 960, 140):
        planks += line(f"M{x} 472 v22 M{x + 70} 494 v24 M{x + 35} 518 v22", FLOOR_LINE, 2.5)
    shine = line("M120 480 h80 M520 504 h60 M760 482 h90", "#9a5a3e", 2.5, opacity=".7")
    return svg(960, 540, wall + dots + garland() + clock + bloch + window + curtain_top()
               + skirting + floor + planks + shine, defs)


def bed_back() -> str:
    x0, y0 = BED_AT[0] - 130, BED_AT[1] - 200
    head = (inked("M8 470 V312 q0 -14 13 -14 q13 0 13 14 V470z", WOOD, 3)
            + flat("M10 466 V314 q0 -9 6 -12 q-2 6 -2 12 V466z", WOOD_HI)
            + flat("M27 466 V312 q0 -9 -4 -11 q8 2 8 11 V466z", WOOD_SH)
            + circle(21, 298, 7, WOOD, width=2.5) + circle(19, 296, 2, WOOD_HI, None))
    panel = (inked("M30 330 H52 V430 H30z", WOOD_SH, 2.5))
    mattress = (inked("M30 400 q0 -6 6 -6 H252 q6 0 6 6 V428 H30z", "#f2efe8", 3)
                + flat("M32 418 H256 V426 H32z", "#d9d4c8"))
    rail = (inked("M26 426 H262 V452 H26z", WOOD, 3) + flat("M28 446 H260 V450 H28z", WOOD_SH)
            + flat("M28 429 H260 V432 H28z", WOOD_HI))
    legs = inked("M34 452 h12 v18 h-12z M236 452 h12 v18 h-12z", WOOD_SH, 2.5)
    pillow = (inked("M40 394 q-4 -22 18 -24 q34 -4 60 2 q14 4 12 18 q-2 12 -14 12 q-30 4 -64 2 q-10 0 -12 -10z",
                    "#ffffff", 3)
              + flat("M44 400 q20 4 50 2 q20 -2 28 -8 q-2 10 -12 12 q-30 4 -58 2 q-6 -2 -8 -8z", "#d8dde6")
              + line("M62 380 q10 4 24 2", "#d8dde6", 2))
    return svg(260, 200, g(legs + rail + mattress + panel + head + pillow, f"translate({-x0},{-y0})"))


def bed_front() -> str:
    x0, y0 = BED_AT[0] - 130, BED_AT[1] - 90
    duvet = (flat("M106 404 q4 -14 22 -14 q30 -4 60 2 q30 4 48 0 L248 396 L250 446 q-70 8 -144 2z", DUVET)
             + flat("M108 432 q70 8 140 0 L250 446 q-70 8 -144 2z", DUVET_SH)
             + flat("M126 396 q30 -6 60 0 q24 4 46 0 q-20 8 -50 4 q-30 -4 -56 0z", DUVET_HI)
             + line("M150 404 q6 20 2 40 M206 404 q-4 18 0 40", DUVET_SH, 2.5)
             + path("M106 404 q4 -14 22 -14 q30 -4 60 2 q30 4 48 0 L248 396 L250 446 q-70 8 -144 2z",
                    "none", INK, 3)
             # the turned-down sheet along the top
             + inked("M110 400 q4 -10 18 -10 q30 -4 60 2 q-30 0 -54 6 q-14 4 -24 2z", "#f2efe8", 2.5))
    rail = inked("M26 446 H262 V454 H26z", WOOD, 2.5)
    foot = (inked("M240 470 V398 q0 -12 11 -12 q11 0 11 12 V470z", WOOD, 3)
            + flat("M255 466 V398 q0 -7 -3 -9 q7 2 7 9 V466z", WOOD_SH)
            + circle(251, 384, 6, WOOD, width=2.5) + circle(249, 382, 1.8, WOOD_HI, None))
    legs = inked("M34 454 h12 v16 h-12z M220 454 h12 v16 h-12z", WOOD_SH, 2.5)
    return svg(260, 90, g(legs + rail + duvet + foot, f"translate({-x0},{-y0})"))


def nightstand() -> str:
    body = (inked("M6 18 H54 V72 H6z", WOOD, 3) + flat("M8 20 H14 V70 H8z", WOOD_HI)
            + flat("M46 20 H52 V70 H46z", WOOD_SH)
            + inked("M2 10 H58 V20 H2z", WOOD, 3) + flat("M4 17 H56 V19 H4z", WOOD_SH)
            + inked("M12 26 H48 V44 H12z", WOOD_SH, 2.5) + inked("M12 50 H48 V66 H12z", WOOD_SH, 2.5)
            + circle(30, 35, 3, GOLD, width=2) + circle(30, 58, 3, GOLD, width=2)
            + inked("M9 72 h7 v6 h-7z M44 72 h7 v6 h-7z", WOOD_SH, 2.5))
    book = inked("M38 4 H54 V10 H38z", "#4dc3ff", 2) + inked("M40 0 H52 V4 H40z", RED, 2)
    return svg(60, 80, body + book)


def lamp(on: bool) -> str:
    defs = radgrad("glow", [(0, "#fff7c0", 1), (1, BEAM, 1)]) if on else ""
    shade_fill = "url(#glow)" if on else "#e8d9b0"
    base = (inked("M10 47 q10 -6 20 0z", WOOD_SH, 2.5) + inked("M18 22 H22 V45 H18z", GOLD, 2)
            + ellipse(20, 47, 10, 2.5, WOOD_SH, width=2.5))
    shade = (inked("M8 26 L13 4 H27 L32 26z", shade_fill, 3)
             + (flat("M10 24 L14.5 6 H17 L13 24z", "#fffbe0", opacity=".9") if on
                else flat("M24 6 H27 L31 24 H27z", "#cbb78a")))
    rays = (line("M3 6 l-3 -3 M37 6 l3 -3 M2 18 h-2 M38 18 h2", BEAM, 2.5) if on else "")
    return svg(40, 50, base + shade + rays, defs)


def curtain() -> str:
    d = "M20 12 q-6 120 -18 246 H68 q-12 -126 -18 -246z"
    body = (flat(d, "#e0a73a") + flat("M20 12 q-6 120 -18 246 H20 q-6 -120 6 -246z", "#b98322")
            + line("M30 16 q-2 120 -10 240 M42 16 q4 120 12 240 M36 20 v236", "#b98322", 2)
            + path(d, "none", INK, 3)
            + line("M4 250 q8 4 16 0 q8 4 16 0 q8 4 16 0 q8 4 14 0", INK, 2.5))
    tie = (inked("M16 2 H54 V14 H16z", GOLD, 2.5) + flat("M18 10 H52 V12 H18z", GOLD_SH)
           + inked("M50 8 q10 4 6 22 l-4 -2 q2 -10 -4 -16z", GOLD, 2) + circle(56, 32, 3.5, GOLD, width=2))
    return svg(70, 260, body + tie)


def desk() -> str:
    top = inked("M2 56 H108 V66 H2z", WOOD, 3) + flat("M4 63 H106 V65 H4z", WOOD_SH)
    legs = (inked("M8 66 h9 v42 h-9z", WOOD_SH, 2.5)
            + inked("M66 66 H104 V108 H66z", WOOD, 3) + flat("M98 68 H102 V106 H98z", WOOD_SH)
            + inked("M71 72 H99 V86 H71z", WOOD_SH, 2.5) + inked("M71 90 H99 V104 H71z", WOOD_SH, 2.5)
            + circle(85, 79, 2.6, GOLD, width=2) + circle(85, 97, 2.6, GOLD, width=2))
    monitor = (inked("M48 46 h14 v10 h-14z", "#5a5f6c", 2.5) + inked("M38 54 h34 v3 h-34z", "#5a5f6c", 2.5)
               + inked("M20 8 H90 V48 H20z", "#2b2f3a", 3) + rect(25, 13, 60, 30, "#1b2a55", None)
               # a quantum circuit on the screen: three wires, an H gate, a CNOT
               + line("M29 20 H81 M29 28 H81 M29 36 H81", "#8fbaff", 1.4)
               + rect(36, 16, 8, 8, BEAM, None) + line("M54 20 V36", "#8fbaff", 1.4)
               + circle(54, 20, 2, "#8fbaff", None) + circle(54, 36, 3, "none", "#8fbaff", 1.4)
               + rect(64, 24, 8, 8, "#ff7ad9", None)
               + line("M27 15 l8 0", "#ffffff", 1.5, opacity=".4"))
    mug = (inked("M10 42 h10 v14 h-10z", CAP, 2.5) + line("M20 46 q5 0 5 4 q0 3 -5 3", INK, 2.2)
           + line("M13 38 q2 -3 0 -6 M17 38 q2 -3 0 -6", "#e9e4f5", 1.6))
    return svg(110, 110, legs + top + monitor + mug)


def wardrobe() -> str:
    body = (inked("M6 22 H84 V218 H6z", WOOD, 3) + flat("M8 24 H44 V216 H8z", WOOD_SH)
            + inked("M0 8 H90 V22 H0z", WOOD, 3) + flat("M2 18 H88 V21 H2z", WOOD_SH)
            + flat("M2 10 H88 V13 H2z", WOOD_HI)
            + line("M45 26 V214", INK, 3)
            + inked("M12 34 H39 V120 H12z", "none", 2) + inked("M51 34 H78 V120 H51z", "none", 2)
            + inked("M12 130 H39 V206 H12z", "none", 2) + inked("M51 130 H78 V206 H51z", "none", 2)
            + circle(40, 124, 3.2, GOLD, width=2) + circle(50, 124, 3.2, GOLD, width=2)
            + inked("M8 218 h10 v10 h-10z M72 218 h10 v10 h-10z", WOOD_SH, 2.5))
    hatbox = inked("M18 0 q0 -2 2 -2 h28 q2 0 2 2 V8 H18z", "#4dc3ff", 2.5)
    return svg(90, 230, g(hatbox, "translate(0,2)") + body)


def armchair() -> str:
    c, sh, hi = "#2f8f9d", "#23707b", "#5bb6c2"
    back = inked("M14 70 V22 q0 -18 26 -18 q26 0 26 18 V70z", c, 3) + flat("M16 66 V24 q0 -14 10 -17 q-4 8 -4 18 V66z", sh)
    seat = inked("M8 68 q32 -8 64 0 V86 H8z", c, 3) + flat("M10 80 H70 V85 H10z", sh)
    arms = (inked("M2 50 q0 -8 9 -8 q9 0 9 8 V92 H2z", c, 3) + flat("M4 52 q0 -6 4 -7 V90 H4z", sh)
            + inked("M60 50 q0 -8 9 -8 q9 0 9 8 V92 H60z", c, 3) + flat("M71 46 q5 2 6 6 V90 h-6z", sh))
    base = inked("M4 90 H76 V100 H4z", sh, 3) + inked("M8 100 h8 v8 h-8z M64 100 h8 v8 h-8z", WOOD_SH, 2.5)
    shine = line("M26 12 q10 -5 22 -2", hi, 3)
    cushion = (inked("M24 34 q16 -10 32 0 q4 12 -4 24 q-12 6 -24 0 q-8 -12 -4 -24z", RED, 2.5)
               + flat("M26 52 q12 6 24 0 q-2 4 -12 5 q-8 0 -12 -5z", RED_SH)
               + path(star(40, 44, 7, 3), "#fff", None))
    return svg(80, 110, back + shine + seat + cushion + arms + base)


def tree() -> str:
    trunk = inked("M52 204 H68 V230 H52z", "#7a3f2a", 3)
    pot = (inked("M38 226 H82 L78 247 H42z", RED, 3) + flat("M40 232 H80 V235 H40z", RED_SH)
           + inked("M34 222 H86 V230 H34z", RED, 3))
    tiers = [(60, 26, 38, 78), (60, 62, 48, 136), (60, 108, 58, 200)]
    out = ""
    for cx, top, half, bot in reversed(tiers):
        d = f"M{cx} {top} L{cx - half} {bot} q{half} 12 {half * 2} 0z"
        out += flat(d, TREE)
        out += flat(f"M{cx} {top} L{cx - half} {bot} q{half * .5} 9 {half} 10z", TREE_SH)
        out += path(d, "none", INK, 3.5)
    tinsel = (line("M34 74 q30 12 52 -6", GOLD, 3) + line("M24 132 q40 14 74 -8", GOLD, 3)
              + line("M14 194 q50 16 94 -10", GOLD, 3))
    balls = [(46, 60, RED), (72, 104, "#4dc3ff"), (36, 118, GOLD), (84, 168, RED), (28, 178, "#4dc3ff"),
             (58, 150, "#ff7ad9"), (66, 58, GOLD), (96, 192, GOLD)]
    orn = "".join(circle(x, y, 6, c, width=2.2) + circle(x - 2, y - 2, 1.6, "#fff", None, opacity=".8")
                  for x, y, c in balls)
    top_star = path(star(60, 20, 17, 7), BEAM, INK, 3) + path(star(60, 20, 8, 3.4), "#fffbe0", None)
    return svg(120, 250, pot + trunk + out + tinsel + orn + top_star)


def fireplace() -> str:
    brick, mortar = "#b5523b", "#8c3a29"
    body = inked("M10 40 H130 V198 H10z", brick, 3)
    rows = ""
    for j, y in enumerate(range(52, 196, 12)):
        rows += line(f"M12 {y} H128", mortar, 2)
        for x in range(20 + (j % 2) * 12, 128, 24):
            rows += line(f"M{x} {y - 12} v12", mortar, 2)
    hearth_hole = inked("M34 198 V118 q0 -30 36 -30 q36 0 36 30 V198z", "#1a0f22", 3)
    fire = (flat("M48 198 q-6 -26 10 -40 q-2 16 8 18 q-4 -22 12 -36 q0 22 12 26 q4 -10 2 -18 q16 18 6 50z", "#ff8a2a")
            + flat("M58 198 q-2 -16 8 -24 q0 10 6 12 q2 -10 8 -14 q8 16 0 26z", BEAM)
            + inked("M40 198 l20 -10 h24 l18 10z", "#5a3424", 2.5))
    glow = flat("M36 198 V170 q34 -10 68 0 V198z", "#ff8a2a", opacity=".25")
    mantel = (inked("M0 28 H140 V42 H0z", WOOD, 3) + flat("M2 38 H138 V41 H2z", WOOD_SH)
              + flat("M2 30 H138 V32 H2z", WOOD_HI))
    deco = (inked("M14 28 l6 -16 l6 16z", TREE, 2.2) + circle(20, 10, 2.5, BEAM, width=1.6)
            + inked("M112 28 v-14 h6 v14z", "#fff7d6", 2.2) + path("M115 14 q-3 -5 0 -9 q3 4 0 9z", BEAM, INK, 1.6))
    hearth = inked("M2 196 H138 V200 H2z", "#5a5f6c", 2)
    return svg(140, 200, body + rows + hearth_hole + glow + fire + mantel + deco + hearth)


def stocking_shape(scale: float = 1, dx: float = 0, dy: float = 0) -> str:
    d = "M8 10 H22 V30 q0 6 4 8 q4 4 0 9 q-4 3 -12 0 q-8 -4 -10 -10 q-2 -5 4 -9z"
    body = (inked(d, RED, 3) + flat("M8 12 h5 v20 q-5 4 -3 8 q-6 -4 -4 -10z", RED_SH)
            + inked("M5 2 H25 V12 H5z", "#fff", 2.6) + flat("M7 9 H23 V11 H7z", FUR_SH)
            + inked("M18 44 q6 -2 6 -8", "none", 2.2))
    return g(body, f"translate({dx},{dy}) scale({scale})")


def stocking() -> str:
    hook = line("M15 0 v3", INK, 2.5)
    candy = (line("M20 4 V-6 q0 -4 4 -4", INK, 5.5) + line("M20 4 V-6 q0 -4 4 -4", "#fff", 3)
             + line("M20 4 V-6 q0 -4 4 -4", RED, 3, stroke_dasharray="2 2", stroke_linecap="butt"))
    return svg(30, 50, hook + g(candy, "translate(0,8)") + stocking_shape())


def sack() -> str:
    d = "M14 22 q-14 14 -10 30 q4 8 26 8 q22 0 26 -8 q4 -16 -10 -30z"
    peek = (inked("M14 20 l4 -14 h12 l-2 14z", TREE, 2.5) + inked("M22 6 v14", "none", 0)
            + inked("M30 20 l6 -16 h14 l-6 16z", RED, 2.5) + line("M41 6 l-5 14", GOLD, 3)
            + line("M20 6 v14", GOLD, 3))
    bag = (flat(d, "#b98a55") + flat("M14 22 q-14 14 -10 30 q4 8 14 8 q-10 -14 2 -38z", "#94683a")
           + path(d, "none", INK, 3)
           + line("M26 40 l3 3 M36 48 l-3 3", "#94683a", 2.2))
    neck = inked("M12 18 q18 8 36 0 l-2 6 q-16 6 -32 0z", "#94683a", 2.5) + line("M46 21 q6 4 4 10", INK, 2.5)
    return svg(60, 60, peek + bag + neck)


def present(color: str, shade: str, ribbon: str) -> str:
    box = (inked("M2 10 H28 V26 H2z", color, 2.6) + flat("M3.5 20 H26.5 V24.5 H3.5z", shade)
           + inked("M1 7 H29 V12 H1z", color, 2.4) + flat("M12 7 h6 v19 h-6z", ribbon)
           + line("M12 7 v19 M18 7 v19", INK, 1.2))
    bow = (inked("M15 7 q-10 -10 -12 -2 q2 4 12 2z", ribbon, 2) + inked("M15 7 q10 -10 12 -2 q-2 4 -12 2z", ribbon, 2)
           + circle(15, 6.5, 2.4, ribbon, width=1.8))
    return svg(30, 28, box + bow)


def tag(icon: str) -> str:
    card = (inked("M3 6 H25 L33 18 L25 30 H3z", "#fff7d6", 2.6)
            + flat("M4.5 27 H26 L28 24 H4.5z", "#e8d9b0") + circle(27, 18, 2.2, "#fff", width=1.6)
            + line("M28.5 17 q3 -9 6 -14", RED, 2))
    return svg(36, 36, card + g(icon, "translate(1,2)"))


TAG_ICONS = {
    "nightstand": (inked("M8 17 L10 9 H16 L18 17z", BEAM, 1.8) + line("M13 17 v5", INK, 1.8)
                   + line("M10 22 h6", INK, 2)),
    "desk": (inked("M6 9 H20 V19 H6z", "#1b2a55", 1.8) + line("M13 19 v3 M9 22 h8", INK, 1.8)
             + line("M8 13 h10", "#8fbaff", 1.2)),
    "tree": path("M13 6 L7 15 h3 L6 21 H20 L16 15 h3z", TREE, INK, 1.8) + line("M13 21 v2", INK, 2),
    "stocking": stocking_shape(0.48, 7, 3),
}


def icon_mug() -> str:
    body = (inked("M6 8 H26 V30 q0 3 -3 3 H9 q-3 0 -3 -3z", CAP, 2.6)
            + flat("M7.5 9.5 h4 V31.5 q-4 0 -4 -2z", CAP_SH)
            + line("M26 13 q8 0 8 7 q0 7 -8 7", INK, 6) + line("M26 13 q8 0 8 7 q0 7 -8 7", CAP, 2.5)
            + ellipse(16, 8, 10, 2.4, "#5a3424", width=2))
    letters = "".join(rect(x, y, w, h, "#fff", None) for x, y, w, h in [
        # M
        (9, 15, 1.8, 8), (13, 15, 1.8, 8), (9, 15, 6, 1.8), (11, 15, 1.6, 5),
        # Q
        (16, 15, 1.8, 8), (19.2, 15, 1.8, 8), (16, 15, 5, 1.8), (16, 21.2, 5, 1.8), (19.6, 22, 2.2, 2.2),
        # T
        (22, 15, 4, 1.8), (23.1, 15, 1.8, 8)])
    steam = line("M12 4 q2 -2 0 -4 M18 4 q2 -2 0 -4", "#b9b0d6", 1.8)
    return svg(36, 36, steam + body + letters)


def icon_qubit() -> str:
    defs = radgrad("plush", [(0, "#c9e4ff", 1), (0.7, "#6fb0ff", 1), (1, "#3c7be0", 1)], cx=0.38, cy=0.35, r=0.7)
    ball = (circle(18, 19, 14, "url(#plush)", width=2.6)
            + ellipse(18, 19, 14, 5, "none", "#2a5bb0", 1.6, stroke_dasharray="3 2")
            + line("M18 19 L26 7", RED, 2.6) + flat("M27.5 4.5 l-1 6.5 l-5 -3z", RED)
            + circle(13, 22, 1.6, INK, None) + circle(21, 22, 1.6, INK, None)
            + line("M15.5 25 q1.5 1.5 3 0", INK, 1.4) + circle(18, 19, 1.6, INK, None)
            + ellipse(11, 25, 2, 1.2, "#ff9f8f", None) + ellipse(24, 25, 2, 1.2, "#ff9f8f", None))
    return svg(36, 36, ball, defs)


def icon_fridge() -> str:
    out = line("M18 2 V34", INK, 2.2)
    for y, half in ((6, 12), (13, 10), (20, 8), (27, 6)):
        out += inked(f"M{18 - half} {y} H{18 + half} V{y + 3.5} H{18 - half}z", GOLD, 2)
        out += flat(f"M{18 - half + 1} {y + 2.3} H{18 + half - 1} V{y + 3} H{18 - half + 1}z", GOLD_SH)
    out += line("M10 9.5 V13 M26 9.5 V13 M12 16.5 V20 M24 16.5 V20 M14 23.5 V27 M22 23.5 V27", GOLD_SH, 1.8)
    out += line("M14 10 q4 4 0 6 M22 17 q-3 4 0 6", "#d0d4dd", 1.4)
    out += inked("M15 31 h6 v4 h-6z", "#d0d4dd", 1.6)
    return svg(36, 36, out)


def icon_scarf() -> str:
    """A TUM scarf, blue and white: a wrapped loop and two striped, fringed tails."""
    loop_d = "M5 11 q13 -9 26 0 q-13 8 -26 0z"
    loop = (path(loop_d, "none", INK, 10) + path(loop_d, "none", CAP, 6.5)
            + path(loop_d, "none", "#fff", 6.5, stroke_dasharray="3.2 3.2", stroke_linecap="butt"))

    def tail(x: float, angle: float) -> str:
        stripes = "".join(rect(0, y, 9, 3.5, "#fff" if k % 2 else CAP, None)
                          for k, y in enumerate((0, 3.5, 7, 10.5, 14)))
        fringe = line("M1.5 18 v3 M4.5 18 v3 M7.5 18 v3", CAP, 1.5)
        return g(stripes + rect(0, 0, 9, 17.5, "none", INK, 2.2) + fringe, f"translate({x},14) rotate({angle})")

    knot = inked("M12 12 q6 -3 12 0 l-1 6 q-5 2 -10 0z", CAP, 2.2) + line("M15 13 v4 M21 13 v4", "#fff", 1.4)
    return svg(36, 36, loop + tail(17, 14) + tail(11, -10) + knot)


def hat_life() -> str:
    hat = (inked("M5 22 q4 -20 18 -18 q8 2 6 18z", RED, 2.6)
           + flat("M20 6 q6 2 7 14 h-4 q0 -9 -3 -14z", RED_SH)
           + inked("M2 20 H31 V27 H2z", "#fff", 2.6) + flat("M4 24.5 H29 V25.5 H4z", FUR_SH)
           + circle(23.5, 5, 4, "#fff", width=2.2))
    return svg(34, 30, hat)


def burst() -> str:
    pts = []
    n = 26
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1.0 if i % 2 == 0 else 0.72 + 0.06 * ((i * 7) % 3)
        pts.append((130 + 126 * r * math.cos(a), 45 + 42 * r * math.sin(a)))
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"
    inner = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        r = 0.8 if i % 2 == 0 else 0.66
        inner.append((130 + 112 * r * math.cos(a), 45 + 36 * r * math.sin(a)))
    d2 = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in inner) + "Z"
    return svg(260, 90, inked(d, "#ff8a2a", 3.5) + inked(d2, BEAM, 3)
               + flat("M48 34 q80 -24 164 -2 q-80 -14 -164 2z", "#fffbe0", opacity=".8"))


def scaled(color: str, k: float) -> str:
    """The colour times k, so a translucent fill adds no more than it shows (premultiplied)."""
    rgb = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c * k):02x}" for c in rgb)


def beam(spread: float, peak: float, lines: bool) -> str:
    """A wedge from the left middle to the right edge. Its colour fades with its alpha, so it adds
    the same light under BLEND_ADD as it shows under normal blending."""
    y0, y1 = 150 - spread / 2, 150 + spread / 2
    level = round(peak, 2)
    defs = lingrad("b", [(0, scaled(BEAM, level), level), (0.5, scaled(BEAM, level * .45), round(level * .45, 2)),
                         (1, "#000000", 0)], x2=1, y2=0)
    out = flat(f"M0 146 L700 {y0} L700 {y1} L0 154z", "url(#b)")
    if lines:
        defs += lingrad("l", [(0, scaled("#fffbe0", .8), .8), (1, "#000000", 0)], x2=1, y2=0)
        out += line(f"M6 148 L520 {y0 + 40}", "url(#l)", 3) + line(f"M6 152 L560 {y1 - 50}", "url(#l)", 3)
    return svg(700, 300, out, defs)


# ------------------------------------------------------------------------------------------ main

def sources() -> dict[str, str]:
    return {
        "room": room(),
        "window_frame": window_frame(),
        "bed_back": bed_back(),
        "bed_front": bed_front(),
        "nightstand": nightstand(),
        "lamp_off": lamp(False),
        "lamp_on": lamp(True),
        "curtain": curtain(),
        "desk": desk(),
        "wardrobe": wardrobe(),
        "armchair": armchair(),
        "tree": tree(),
        "fireplace": fireplace(),
        "stocking": stocking(),
        "sack": sack(),
        "robert_asleep_0": robert_asleep(0),
        "robert_asleep_1": robert_asleep(1),
        "robert_stir": robert_stir(),
        "robert_glance": robert_glance(),
        "robert_look": robert_look(False),
        "robert_look_blink": robert_look(True),
        "robert_caught": robert_caught(),
        "robert_gameover": robert_gameover(),
        "santa_idle": santa_idle(),
        **{f"santa_walk_{i}": santa_walk(i) for i in range(4)},
        "santa_frozen": santa_frozen(),
        "santa_peek": santa_peek(),
        "santa_puff": santa_puff(),
        "present_green": present(TREE, TREE_SH, GOLD),
        "present_blue": present(DUVET, DUVET_SH, "#fff"),
        "present_gold": present(GOLD, GOLD_SH, RED),
        "present_red": present(RED, RED_SH, "#fff"),
        **{f"tag_{k}": tag(v) for k, v in TAG_ICONS.items()},
        "icon_mug": icon_mug(),
        "icon_qubit": icon_qubit(),
        "icon_fridge": icon_fridge(),
        "icon_scarf": icon_scarf(),
        "hat_life": hat_life(),
        "burst": burst(),
        "beam_glance": beam(130, 0.55, False),
        "beam_look": beam(290, 0.9, True),
    }


def main() -> None:
    ART.mkdir(exist_ok=True)
    for name, text in sources().items():
        (ART / f"{name}.svg").write_text(text)
    print(f"{len(sources())} sources in {ART}")


if __name__ == "__main__":
    main()
