"""Make the pictures and videos the promo slides use (into promo/build/).

For each look (arqade: black, neon; mqt: white) a trailer video and its still:

- The trailer starts in its logo shot (T_START), so the still slide, the
  video's poster and its first frame are one picture, and clicking "play"
  doesn't jump. It ends by fading from the end card back to that picture
  (cutting the CRT switch-off), so it also stops where it began.
- The frame is part of the video: the trailer's CRT screen has curved edges
  and rounded corners, so its glow (arqade) or shadow (mqt) is drawn along
  that curve, on a margin in the slide's own background colour. A shape
  drawn in PowerPoint can't follow it.
- No sound.

Also: QR codes for https://arqade.de, the Arqade look's background and its
pixel lettering (the games' Press Start 2P).

Run: uv run --no-project --with pillow --with numpy --with segno --with imageio-ffmpeg promo/make_assets.py
"""

import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import segno
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).parent
OUT = HERE / "build"
REPO = HERE.parent
MEDIA = REPO.parent / "arqade-website" / "public" / "media"
TRAILER = MEDIA / "arqade-trailer-1080.mp4"
PIXEL_FONT = REPO / "quantum-towers/src/quantum_towers/assets/fonts/PressStart2P-Regular.ttf"
URL = "https://arqade.de"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

T_START = 2.0  # in the logo shot (1.4-2.9 s), which the website's poster shows too
T_END = 41.85  # the end card, just before the CRT switch-off
FADE = 0.8  # end card -> the logo shot
HOLD = 1.0  # the logo shot's length after the fade starts
PAD = 72  # margin around the 1920x1080 trailer for the glow or shadow
CANVAS = (1920 + 2 * PAD, 1080 + 2 * PAD)

BLUE, PURPLE, PINK = (48, 112, 179), (150, 70, 255), (255, 79, 216)


def ffmpeg(*args: str) -> None:
    subprocess.run([FFMPEG, "-v", "error", "-y", *args], check=True)


def screen_mask() -> Image.Image:
    """The trailer's CRT screen (white) inside its 1920x1080 frame, from the
    logo shot: everything brighter than the black around it, smoothed."""
    ffmpeg("-ss", str(T_START), "-i", str(TRAILER), "-frames:v", "1", str(OUT / "start.png"))
    lum = np.asarray(Image.open(OUT / "start.png").convert("L"))
    mask = Image.fromarray(((lum > 2) * 255).astype(np.uint8))
    # Fill the logo's own dark holes: the screen is one convex shape, so a
    # row is screen between its first and last bright pixel.
    rows = np.asarray(mask) > 0
    filled = np.zeros_like(rows)
    for y, row in enumerate(rows):
        xs = np.nonzero(row)[0]
        if len(xs):
            filled[y, xs[0] : xs[-1] + 1] = True
    mask = Image.fromarray((filled * 255).astype(np.uint8))
    mask = mask.filter(ImageFilter.GaussianBlur(4)).point(lambda v: 255 if v > 127 else 0)
    return mask.filter(ImageFilter.GaussianBlur(1.2))  # soft edge


def gradient(size, left, right) -> Image.Image:
    w, h = size
    t = np.linspace(0, 1, w)[None, :, None]
    row = (np.array(left)[None, None, :] * (1 - t) + np.array(right)[None, None, :] * t).astype(np.uint8)
    return Image.fromarray(np.repeat(row, h, axis=0), "RGB")


def frame(look: str, mask: Image.Image) -> Image.Image:
    """The canvas under the video: background colour plus the screen's glow
    or shadow, following the screen's curve."""
    big = Image.new("L", CANVAS, 0)
    big.paste(mask, (PAD, PAD))
    if look == "arqade":
        glow = big.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(22))
        glow = glow.point(lambda v: min(255, int(v * 1.6)))
        colour = gradient(CANVAS, BLUE, PURPLE)
        colour = Image.composite(gradient(CANVAS, PURPLE, PINK), colour, gradient(CANVAS, (0,) * 3, (255,) * 3).convert("L").point(lambda v: max(0, v * 2 - 255)))
        return Image.composite(colour, Image.new("RGB", CANVAS, (0, 0, 0)), glow)
    shadow = Image.new("L", CANVAS, 0)
    shadow.paste(mask, (PAD, PAD + 14))
    shadow = shadow.filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * 0.32))
    return Image.composite(Image.new("RGB", CANVAS, (27, 42, 68)), Image.new("RGB", CANVAS, (255, 255, 255)), shadow)


def trailer(look: str, mask: Image.Image) -> None:
    frame(look, mask).save(OUT / f"frame-{look}.png")
    mask.save(OUT / "mask.png")
    main = T_END - T_START
    length = main - FADE + HOLD
    ffmpeg(
        "-loop", "1", "-t", f"{length}", "-i", str(OUT / f"frame-{look}.png"),
        "-ss", str(T_START), "-to", str(T_END), "-i", str(TRAILER),
        "-loop", "1", "-t", f"{HOLD}", "-i", str(OUT / "start.png"),
        "-loop", "1", "-t", f"{length}", "-i", str(OUT / "mask.png"),
        "-filter_complex",
        f"[1:v]fps=30,setpts=PTS-STARTPTS,format=yuv420p[m];"
        f"[2:v]fps=30,format=yuv420p[s];"
        f"[m][s]xfade=transition=fade:duration={FADE}:offset={main - FADE}[v];"
        f"[3:v]fps=30,format=gray[a];"
        f"[v][a]alphamerge[va];"
        f"[0:v]fps=30[bg];"
        f"[bg][va]overlay={PAD}:{PAD}:shortest=1,format=yuv420p",
        "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-movflags", "+faststart",
        str(OUT / f"trailer-{look}.mp4"),
    )
    # The still is the video's own first frame, so the two are the same picture.
    ffmpeg("-i", str(OUT / f"trailer-{look}.mp4"), "-frames:v", "1", str(OUT / f"poster-{look}.png"))


def qr() -> None:
    code = segno.make(URL, error="m")
    code.save(OUT / "qr-dark.png", scale=24, border=2, dark="#000000", light="#ffffff")
    code.save(OUT / "qr-light.png", scale=24, border=2, dark="#1b2a44", light="#ffffff")


def background() -> None:
    """Black, with a faint synthwave glow in the bottom right, kept clear of
    the video (its margin is pure black, so the slide must be too)."""
    w, h = 1920, 1080
    glow = Image.new("L", (w, h), 0)
    ImageDraw.Draw(glow).ellipse((1650, 820, 2400, 1500), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(160)).point(lambda v: int(v * 0.3))
    clear = gradient((w, h), (0,) * 3, (255,) * 3).convert("L").point(lambda v: 255 if v > 200 else 0)  # right of x ~ 1510
    glow = Image.composite(glow, Image.new("L", (w, h), 0), clear.filter(ImageFilter.GaussianBlur(40)))
    img = Image.composite(gradient((w, h), PURPLE, PINK), Image.new("RGB", (w, h), (0, 0, 0)), glow)
    img.save(OUT / "bg-arqade.png")


def pixel_text(name: str, text: str, left, right, size: int = 64) -> None:
    font = ImageFont.truetype(str(PIXEL_FONT), size)
    box = font.getbbox(text)
    pad = size // 2
    size_px = (box[2] - box[0] + 2 * pad, box[3] - box[1] + 2 * pad)
    shape = Image.new("L", size_px, 0)
    ImageDraw.Draw(shape).text((pad - box[0], pad - box[1]), text, font=font, fill=255)
    colour = gradient(size_px, left, right)
    glow = shape.filter(ImageFilter.GaussianBlur(size / 6)).point(lambda v: int(v * 0.8))
    img = Image.new("RGBA", size_px, (0, 0, 0, 0))
    img = Image.composite(Image.merge("RGBA", (*colour.split(), glow)), img, glow)
    img.paste(colour, (0, 0), shape)
    img.save(OUT / f"{name}.png")
    print(name, img.size)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    mask = screen_mask()
    for look in ("arqade", "mqt"):
        trailer(look, mask)
    qr()
    background()
    pixel_text("px-play-now", "PLAY NOW", (152, 198, 234), (152, 198, 234))
    pixel_text("px-url", "WWW.ARQADE.DE", (178, 107, 255), PINK, 48)


if __name__ == "__main__":
    main()
