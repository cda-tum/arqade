# Robert's Christmas Surprise: design

A one- or two-player co-op stealth game for the ARQADE cabinet. Santa hands out
presents in Robert's bedroom while Robert sleeps. From time to time he looks
over, and Santa has to freeze or hide. Robert is the professor of the chair and
will play it himself, so he is the star and looks cool.

- Folder `christmas-surprise/`, package `christmas_surprise`, ROM
  `christmas_surprise`, menu name **Robert's Christmas Surprise**.
- Decided with the user on 2026-12-02. The mockups are in
  `.superpowers/brainstorm/` (camera, style, character sheet).

## 1. The room and the controls

**Camera:** side view, the bedroom as a dollhouse cross-section, one screen.

- **Left:** Robert's bed and his nightstand with the lamp.
- **Right:** the fireplace with Santa's sack. Santa enters there, down the
  chimney.
- **In between:** hiding spots (wardrobe, Christmas tree, a curtain, an
  armchair) and delivery spots (stocking on the fireplace, under the tree, his
  desk, his nightstand).
- Positions are a 1-D x along the floor. Each spot is an x range. Santas walk
  through each other.

**Controls:** stick and A only, the same for both players.

| Input | Effect |
|---|---|
| Stick left/right | walk (one speed) |
| Stick up at a hiding spot | slip behind it; Santa can't walk while hidden |
| Stick left/right/down while hidden | come back out |
| A at the sack | take a present (one at a time) |
| A at the present's spot | put it down |
| Start | pause |

- Each present shows a tag icon of its delivery spot over Santa's head. Its spot
  glows faintly.
- A at the wrong spot does nothing. A at the sack while carrying puts the
  present back.

## 2. Robert

He cycles through these states. All durations are starting values in
`config.py`, tuned by playtest.

| State | What you see and hear | Rule |
|---|---|---|
| ASLEEP | lying down, Zzz bubbles, snoring | anything goes |
| WARNING | snoring stops, he stirs, a "?" burst | anything goes; the warning lasts 1.0 s on night 1 and shrinks each night to 0.45 s |
| GLANCE | one eye cracked open, a dim beam | any Santa who moves is caught (freezing anywhere is safe); 1.5 s |
| FULL LOOK | sits bolt upright, lamp on, a bright beam over the room | any Santa not hidden is caught, frozen or not; 2.5 s |
| FAKE STIR | a warning that ends in rolling over | nothing; it starts appearing on night 2 |

- **Moving** means Santa's x changed this frame, or Santa came out of hiding.
  Putting down or picking up a present while standing still is not moving.
- **Grace:** the first 6 frames (0.1 s) of a GLANCE or FULL LOOK don't catch, so
  a reaction at the edge isn't punished.
- **The look schedule** is seeded per night: time asleep between looks,
  glance/look mix, fake stirs. Later nights are shorter asleep, have more full
  looks and more fakes. A full look never comes directly after another without
  at least 2 s asleep.
- **The squeaky floorboard:** from night 3, one board is marked (a faint crack
  line). Stepping on it starts a WARNING at once, unless he is already awake.

## 3. A night, lives and score

- **A night** has N presents to deliver before dawn (night 1: 3 presents, 75 s;
  each later night +1 present, with the clock rising less than the extra work
  needs).
- **The dawn clock** is shown as the sky in the window going from deep blue to
  pink. If it reaches dawn before every present is down, a life is lost and the
  night restarts.
- **Lives:** 3 for the whole game, shared by both players. A caught Santa:
  1. The game freezes for ~1.2 s: Robert's finger-gun with "NICE TRY!".
  2. That Santa puffs up the chimney, losing the present they carried (it goes
     back in the sack).
  3. They come back down 3 s later. The other Santa plays on, and Robert goes
     back to sleep after the panel.
- **Game over** at 0 lives.
- **Score:**
  - 100 per present;
  - +100 for the nightstand (next to his head);
  - +50 for the desk;
  - at the night's end, +10 per whole second left before dawn.
- **High scores:** top 10 with initials, as in the other games, and also sent to
  the website (`web.post_score`).

## 4. Characters and look: bold cartoon

Saturday-morning animation: thick dark ink lines, two-tone cel shading, comic
bursts with Impact-style lettering, a purple night wall with halftone dots.

**Robert:**
- a blue cap with the white TUM logo;
- blond hair swept to the side under it;
- a slim face with light stubble;
- a white polo with collar and buttons, and ordinary trousers (dark).

He has five poses:
- **asleep:** lying, cap askew;
- **stir:** turns over, "?";
- **glance:** one eye open under a narrowed brow;
- **full look:** sitting upright, both eyes open;
- **caught:** wink, smirk, finger-gun, "NICE TRY!".

Plus a game-over pose: arms crossed, smirking, "SEE YOU NEXT YEAR". He breathes
while asleep (2-frame loop) and blinks when awake.

**Santa:**
- a classic red suit with cel shading, a white beard and a sack;
- a walk cycle (tiptoe, 4 frames), frozen (wide eyes, sweat drops), hidden (an
  eye and the bobble peeking out from behind the spot), carrying (the present in
  his hand), puffing up the chimney;
- **P1 has a blue bobble on the hat, P2 a red one,** plus a small P1/P2 arrow
  over the head.

**Presents** are wrapped boxes, with icons of light research-group things: an
MQT mug, a qubit plushie, a tiny dilution-fridge model, a TUM scarf. They are
decoration only.

**Art pipeline:**
- Everything is drawn as SVG sources in `christmas_surprise/art/`.
- `tools/render_art.py` uses pygame-ce's SVG loader to make PNG sprites, and the
  PNGs are committed in `assets/`.
- The game itself only loads PNGs, so it also runs on the cabinet's pygame
  2.5.2.
- SVG features are limited to what nanosvg draws: flat fills, linear and radial
  gradients, strokes. No filters, no `<use>` and no `<text>`: the source files
  repeat the shapes, and all lettering (bursts, HUD) is drawn by the game with
  a bundled font. Checked: pygame-ce 2.5.8 (SDL_image 2.8.12)
  `load_sized_svg` renders gradients.
- **Resolution:** internal 960x540, `SCALED` x2 to the 1920x1080 panel. The
  upscale may be smooth here, since the art is not pixel art.

## 5. Screens

1. **Title:** the room with Robert asleep and a demo Santa (the AI) sneaking
   about. The logo goes on top. The menu: PLAYERS 1/2, START, QUIT (QUIT quits
   at once, Start begins from any row).
1b. **Robert's letter to Santa** (added 2026-12-02 at the user's request): after Start on
   the title and before the HOW TO PLAY card, on every match started from the title.
   - It is a full-screen Christmas list from Robert to Santa: lined cream notepaper on the
     night-purple wall, with Robert's TUM cap doodled in a corner. The lines appear one
     after another, like being written.
   - The text: Robert complains that Santa isn't efficient enough and wants a meeting
     about more pragmatic approaches to delivery. The P.S. ties it to the game: being
     caught means the meeting happens on the spot. The text lives in `letter.py`.
   - Any button skips to the HOW TO PLAY card after a 0.5 s lock. A first press while
     lines are still appearing shows the whole letter; the next press goes on. It goes on
     by itself 4 s after the last line has appeared.
2. **HOW TO PLAY card:**
   - the goal: "Deliver every present before dawn. Don't let Robert see you!";
   - a scripted demo made with the game's own code: Santa walks, Robert glances
     and Santa freezes, Robert sits up and Santa ducks behind the tree;
   - STICK and A lit on the `L X R / Y B A` cluster;
   - presses in the first 0.3 s are ignored, then any button starts.
3. **Night intro:** "NIGHT n", the present count.
4. **Play:** the HUD has lives (Santa hats), presents left, the dawn clock
   (the window sky plus a small bar) and the score.
5. **Night cleared:** dawn light and the tally (presents, risk bonus, time
   bonus), then the next night.
6. **Game over:** Robert's game-over pose, the final score, then initials if it
   makes the table, then the title.

**Pause:** Start opens RESUME and QUIT TO TITLE. Stick and A pick, Start or B
resumes.

## 6. Sound

Synthesized in `audio.py`, like the other games:
- snoring (a looping breath noise);
- the stir (the snore cut off, a creak);
- a gasp on GLANCE;
- the lamp click on FULL LOOK;
- footsteps (soft ticks);
- the squeaky board;
- a present set down (a jingle);
- caught (a comic sting);
- the chimney puff;
- night cleared (a short fanfare).

## 7. Cabinet conventions (from AGENTS.md)

- A confirms, B goes back, Start starts and pauses, Start + Select quits.
- The QUIT row, the HOW TO PLAY card, the 20 s idle exit (from the loader) and
  `--no-keyboard` on the cabinet.
- P1 is blue, P2 red (the bobbles).
- The async main loop and pygame-ce / 2.5.2 compatibility, through
  `arqade_common`.
- `main(argv)` takes the shared flags. It appears in the PC launcher
  automatically.
- **One AI, `ai.py`.** It reads the night state and returns the controls a
  person's input becomes. It is used by the title demo, the attract bot
  (`batocera/attract/bots/christmas_surprise.py`) and the tests. It has no
  levels: there are no CPU opponents, so the EASY/TOUGH/BRUTAL rule doesn't
  apply.
- **A logo module** `batocera/logos/logo_christmas_surprise.py` with its own
  identity: a Christmas card / gift-tag look that no other game uses. It shows
  Robert's sly glance and Santa frozen. The game list gets the wide tile, the
  marquee and a `batocera/gamelist.xml` entry.
- **A `game.json` and the web build:** the game is added to the ported list in
  AGENTS.md.

## 8. Deployment: public, and a 4x4 game list

- The game is public: the loader goes in `/userdata/roms/pygame/` with its
  gamelist entry, via `deploy_batocera.sh` and `batocera/deploy_ui.sh`.
- **The game list has 12 games and shows 12** (`autoLayout` 4 3). `install.py`
  changes `views/icons.xml` to `<autoLayout>4 4</autoLayout>`, so 16 fit on one
  screen. Taking effect needs an ES restart; ask the user before restarting (see
  the black-screen incident).
- Update the `autoLayout` note in AGENTS.md.

## 9. Testing

- **`robert.py`:**
  - the state machine and timings;
  - seeded schedules are reproducible;
  - the rules on full looks and fake stirs per night;
  - the floorboard starts a warning.
- **`night.py`:**
  - moving in a GLANCE catches, standing still doesn't;
  - in the open during a FULL LOOK catches, hidden doesn't;
  - grace frames;
  - pick-up and put-down, a wrong spot, carrying back to the sack;
  - dawn costs a life;
  - scoring;
  - shared lives in 2P.
- **`ai.py`:** the bot clears night 1 on at least 90% of 50 seeds, and night 3
  on more than half.
- **Screens:** render smoke tests of every screen. A snapshot tool
  (`tools/snapshot.py`) writes PNGs of every pose and screen for checking by
  eye.
- The test suite runs on pygame-ce and pygame 2.5.2, as in CI.

## 10. Out of scope

- More rooms (his TUM office, ...).
- A versus mode where a person plays Robert.
- Difficulty levels.
- Music. Snoring and the room tone are the soundtrack, plus the jingles.
