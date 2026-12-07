# Promo slide

`arqade-promo.pptx`: one slide for a lecture or talk, in two looks, each as a
still slide and a video slide:

| Slide | Look | What |
|---|---|---|
| 1 | Arqade (black, synthwave neon, pixel lettering) | still |
| 2 | Arqade | the trailer, starting on the next click |
| 3 | MQT (white, MQT blue) | still |
| 4 | MQT | the trailer, starting on the next click |

Pick the look that suits the talk and delete the other two slides.

- **Seamless:** the still, the video's poster and its first frame are the
  same picture (the trailer's logo shot), so going from the still to the
  video slide, and clicking play, never jumps. The trailer (40 s, no sound)
  ends by fading from its end card back to that picture, so it also stops
  where it began.
- **The frame is in the video:** the trailer's CRT screen has curved edges,
  so its glow (Arqade, blue to pink) or shadow (MQT) is part of the video,
  on a margin in the slide's background colour. Keep those backgrounds
  (pure black, pure white) where the video sits.
- Beside it: the tagline, "From the developers of the MQT", and a QR code for
  https://arqade.de with www.arqade.de under it. The speaker notes say how
  the video starts.

Text is Calibri (ships with Office). The pixel lettering of the Arqade look
(PLAY NOW, WWW.ARQADE.DE) is a picture in the games' own Press Start 2P font,
so it looks the same on any computer; edit it in `make_assets.py`.

## Rebuilding

```bash
uv run --no-project --with pillow --with numpy --with segno --with imageio-ffmpeg promo/make_assets.py
NODE_PATH=<dir with pptxgenjs>/node_modules node promo/build_deck.js
```

then on Windows, with PowerPoint (it puts the trailers in and sets them to
start on a click, which pptxgenjs can't):

```powershell
powershell -File promo\finish_deck.ps1 promo\build\deck-raw.pptx promo\build promo\arqade-promo.pptx
```

`make_assets.py` takes the trailer from the website repo
(`../arqade-website/public/media/`); its timings (`T_START`, `T_END`) are
for that cut of the trailer. `build/` is scratch and not committed.
