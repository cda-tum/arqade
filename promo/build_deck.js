// The promo slides: one layout, in the Arqade look (dark) and the MQT look
// (white). Each look gets a still slide (the trailer's poster) and a video
// slide; the video itself is put in by finish_deck.ps1, in PowerPoint.
//
// Run: node promo/build_deck.js  (after make_assets.py; needs pptxgenjs)

const path = require("path");
const pptxgen = require("pptxgenjs");

const B = (f) => path.join(__dirname, "build", f);
const BRAND = path.join(__dirname, "..", "..", "arqade-website", "public", "brand");

const LOOKS = {
  arqade: {
    section: "Arqade (dark)",
    bg: { path: B("bg-arqade.png") },
    text: "FFFFFF",
    muted: "B6C0D8",
    twist: "FF4FD8",
    accent: "98C6EA",
    qr: B("qr-dark.png"),
    chair: path.join(BRAND, "tum-cda-white.png"),
    pixel: true,
  },
  mqt: {
    section: "MQT (white)",
    bg: { color: "FFFFFF" },
    text: "3D3D3C",
    muted: "5F6368",
    twist: "3070B3",
    accent: "3070B3",
    qr: B("qr-light.png"),
    chair: path.join(BRAND, "tum-cda.png"),
    pixel: false,
  },
};

// Inches on the 13.333 x 7.5 canvas. The video is the 1920x1080 trailer on a
// 72 px margin (2064x1224) that holds its glow or shadow; SCREEN is where the
// trailer itself shows.
const VIDEO = { x: 0.3, y: 0.78, w: 9.2, h: 9.2 * (1224 / 2064) };
const SCREEN = {
  x: VIDEO.x + VIDEO.w * (72 / 2064),
  y: VIDEO.y + VIDEO.h * (72 / 1224),
  w: VIDEO.w * (1920 / 2064),
  h: VIDEO.h * (1080 / 1224),
};
const COL = { x: 9.5, w: 3.25 };
const FONT = "Calibri";

function slide(pres, look, withVideo) {
  const s = pres.addSlide({ sectionTitle: look.section });
  s.background = look.bg;

  // On a video slide finish_deck.ps1 puts trailer-<look>.mp4 over this picture.
  s.addImage({
    path: B(`poster-${look.key}.png`),
    ...VIDEO,
    objectName: withVideo ? `VIDEO_SLOT:${look.key}` : "Trailer poster",
    altText: "Trailer: Welcome to the Munich Quantum Arqade",
  });

  let y = SCREEN.y - 0.05;
  s.addText(
    [
      { text: "An homage to retro gaming with a ", options: { color: look.text } },
      { text: "quantum twist", options: { color: look.twist } },
    ],
    { x: COL.x, y, w: COL.w, h: 1.25, fontFace: FONT, fontSize: 26, bold: true, margin: 0, valign: "top", isTextBox: true, objectName: "Tagline" },
  );
  y += 1.4;
  s.addText("From the developers of the MQT", {
    x: COL.x, y, w: COL.w, h: 0.4, fontFace: FONT, fontSize: 16, color: look.muted, margin: 0, isTextBox: true, objectName: "Developers",
  });
  y += 0.75;
  if (look.pixel) {
    s.addImage({ path: B("px-play-now.png"), x: COL.x - 0.17, y: y - 0.12, w: 2.25, h: 0.5, altText: "Play now", objectName: "Play now" });
  } else {
    s.addText("Play now:", {
      x: COL.x, y: y - 0.05, w: COL.w, h: 0.4, fontFace: FONT, fontSize: 20, bold: true, color: look.accent, margin: 0, isTextBox: true, objectName: "Play now",
    });
  }
  y += 0.5;
  const qr = 1.85;
  s.addImage({
    path: look.qr, x: COL.x, y, w: qr, h: qr, altText: "QR code for arqade.de", objectName: "QR code",
    ...(look.pixel ? {} : { line: { color: "D5DBE3", width: 1 } }),
  });
  y += qr + 0.12;
  if (look.pixel) {
    s.addImage({ path: B("px-url.png"), x: COL.x - 0.13, y: y - 0.08, w: 2.6, h: 0.37, altText: "www.arqade.de", objectName: "URL" });
  } else {
    s.addText("www.arqade.de", {
      x: COL.x, y, w: COL.w, h: 0.35, fontFace: FONT, fontSize: 18, bold: true, color: look.accent, margin: 0, isTextBox: true, objectName: "URL",
    });
  }

  // The chair, small, under the video.
  s.addImage({ path: look.chair, x: SCREEN.x, y: 6.4, w: 0.5 * (3374 / 836), h: 0.5, altText: "Chair for Design Automation, Technical University of Munich", objectName: "Chair logo" });

  s.addNotes(
    withVideo
      ? "The trailer (42 s, no sound) starts on the next click. Until then the slide shows its first picture, the ARQADE logo, so there is time to introduce it."
      : "Still version: the trailer's first picture. The next slide is the same with the trailer, which starts on a click.",
  );
}

async function main() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.title = "Munich Quantum Arqade";
  pres.author = "Chair for Design Automation, TUM";
  for (const key of ["arqade", "mqt"]) {
    const look = { key, ...LOOKS[key] };
    pres.addSection({ title: look.section });
    slide(pres, look, false);
    slide(pres, look, true);
  }
  const out = process.argv[2] || B("deck-raw.pptx");
  await pres.writeFile({ fileName: out });
  console.log(out);
}

main();
