"""Robert's Christmas Surprise: two Santas sneaking presents past Robert.

Built on the game's own Santa bot (christmas_surprise/src/christmas_surprise/ai.py), the one that
also plays the title demo: one SantaBot sits in each player's seat and its PadInput becomes stick
moves and A presses, exactly what a person's pad gives. It sees what a player sees (Robert's face,
its own Santa, the room) and reacts a beat late, like a person: it hurries behind the nearest
curtain, wardrobe or chair as soon as he stirs, stands still if a glance comes first, and otherwise
fetches a present from the sack and tiptoes it to its spot. See "AI opponents" in
../../../AGENTS.md.

That bot hides so well that, left alone, it never froze in the open in 80 s, and the freeze is the
game's whole joke. So the reel makes P2 the bold one: while it carries a present it stops dead
where it stands when Robert stirs, instead of running for cover. A glance (which only sees movement)
lets it off; a full look catches it, and the NICE TRY! panel is good footage too. P1 plays the
SantaBot as it is.

On the title it sets PLAYERS to 2 (stick right on that row) and goes on with Start, never moving
onto QUIT (the title's last row, where Start quits too). Robert's letter takes two presses after a moment: the first shows all of
its lines, the second goes on. The HOW TO PLAY card takes A after a second. After the match it
presses A through GAME OVER, the initials and the high-score table. If the game is ever paused, B
resumes it; it never presses Start during play.
"""

from christmas_surprise.ai import SantaBot
from christmas_surprise.controls import PadInput
from christmas_surprise.match import GAME_OVER, HISCORES, LETTER, NAME_ENTRY, PLAY, TITLE, TITLE_ROWS, TUTORIAL
from christmas_surprise.robert import ASLEEP

SECONDS = 80.0
SKIP = 3.0
# 2 s windows, best first: P2 frozen with a present as Robert sits up, then NICE TRY! (66.9); a full
# look sweeping the room, both Santas hidden (52.3); P2 frozen under a glance, P1 behind the desk
# (10.0); P1 delivering to the nightstand by Robert's head (7.4); P2 frozen under a glance, P1 behind
# the wardrobe (40.9); deliveries to the desk and the nightstand (20.0); P2 delivering to the desk,
# then a glance (44.9); P2 caught frozen again, by a look (72.2).
HIGHLIGHTS = [66.9, 52.3, 10.0, 7.4, 40.9, 20.0, 44.9, 72.2]

DT = 1 / 60
SEATS = {"p1": 0, "p2": 1}  # each player's pad: the left one and the right one
PLAYERS = 2
BOLD = "p2"  # freezes where it stands instead of hiding while it carries a present


class Bot:
    def __init__(self, pads, rng):
        self.pads, self.rng = pads, rng
        self.night = None
        self.santas = {}
        self.last_press = -10.0

    def update(self, t):
        match = self.pads.loop.get("match")
        if match is None:
            return
        if match.paused:  # never meant to happen; B resumes
            self.hands_off()
            self.press("b", t)
        elif match.state == PLAY and match.night is not None:
            self.sneak(match)
            return
        self.hands_off()
        if match.state == TITLE:
            self.title(match, t)
        elif match.state == LETTER and match.t > 1.2:
            self.press("a", t)  # the first press shows every line, the second goes on
        elif match.state == TUTORIAL and match.t > 1.0:
            self.press("a", t)  # any button goes on
        elif match.state in (GAME_OVER, NAME_ENTRY, HISCORES):
            self.press("a", t, every=0.6)

    def press(self, button, t, every=0.5):
        if t - self.last_press > every:
            self.pads.tap(0, button)
            self.last_press = t

    def hands_off(self):
        for pad in SEATS.values():
            self.pads.stick(pad, 0.0, 0.0)

    def title(self, match, t):
        if match.players == PLAYERS:
            self.press("start", t)  # Start starts from any row but QUIT, which the bot never visits
        elif self.pads.frame % 2 == 0:  # every push needs a let-go before the next
            on_players = match.row == TITLE_ROWS.index("PLAYERS")
            self.pads.stick(0, 1.0 if on_players else 0.0, 0.0 if on_players else -1.0)

    def sneak(self, match):
        if match.night is not self.night:  # a new night: fresh bots
            self.night = match.night
            self.santas = {p: SantaBot(p, self.rng) for p in match.night.santas}
        for player, bot in self.santas.items():
            pad = SEATS[player]
            c = bot.controls(match.night, DT)
            santa = match.night.santas[player]
            if player == BOLD and bot.seen != ASLEEP and santa.carrying and santa.hidden_in is None:
                c = PadInput()  # stands stock-still in the open, present in hand
            self.pads.stick(pad, float(c.dx), -1.0 if c.up else (1.0 if c.down else 0.0))
            if c.a:
                self.pads.tap(pad, "a", frames=1)
