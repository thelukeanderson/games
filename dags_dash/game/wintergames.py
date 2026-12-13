"""The Winter Games: every village's sport from the title screen, with nothing to unlock and no
save needed. Two friends (or one, against the villages' champions) play all three for the cup, or
just the one they like."""
import math

from . import campaign
from .consts import W
from .looks import UI
from .ui import Menu, Scene
from .village import COLOURS, SPOTS, event_for, wrap

EVENTS = tuple(campaign.VILLAGES)
NAMES = {'1-V': 'CURLING', '3-V': 'SKI JUMPING', '4-V': 'BIATHLON'}


class Cup:
    """One sitting: which events are played, and who has won them."""

    def __init__(self, events, friend):
        self.events = list(events)
        self.friend = friend
        self.wins = []          # 0 for red (Dag), 1 for blue, None for a dead heat: one for each event played

    @property
    def event(self):
        return self.events[len(self.wins)] if len(self.wins) < len(self.events) else None

    @property
    def score(self):
        return self.wins.count(0), self.wins.count(1)

    @property
    def winner(self):
        a, b = self.score
        return None if a == b else 0 if a > b else 1


class GamesScene(Scene):
    """Choose what to play."""

    def __init__(self, game):
        super().__init__(game)
        self.menu = Menu(self, ['ALL THREE, WITH A FRIEND', 'ALL THREE, AGAINST THE CHAMPIONS']
                         + [f'ONLY {NAMES[v]}, WITH A FRIEND' for v in EVENTS] + ['BACK'])

    def enter(self):
        self.game.audio.music('village_race')

    def update(self):
        super().update()
        if self.c.back():
            self.leave()
        elif self.menu.update():
            s = self.menu.sel
            if s < 2:
                self.game.replace(CupScene(self.game, Cup(EVENTS, s == 0)))
            elif s < 2 + len(EVENTS):
                self.game.replace(CupScene(self.game, Cup([EVENTS[s - 2]], True)))
            else:
                self.leave()

    def leave(self):
        from .scenes import TitleScene
        self.sfx('menu_back')
        self.game.replace(TitleScene(self.game))

    def draw(self, surf):
        self.backdrop(surf)
        r = self.r
        r.text(surf, 'THE WINTER GAMES', W / 2, 18, UI.GOLD, 'center', 20)
        for i, name in enumerate(('medal_2', 'medal_3', 'medal_1')):
            r.sprite(surf, name, 0, W / 2 + (i - 1) * 30, 60 - (i == 1) * 5 + math.sin(self.game.frame * 0.05 + i) * 1.5)
        self.menu.draw(surf, 86, 18, 10)
        r.text(surf, 'TWO PLAYERS SHARE THE SAME BUTTONS AND TAKE TURNS', W / 2, 206, UI.SOFT, 'center', 7)


class CupScene(Scene):
    """Between the events: the next one and how it is played, or who has won the cup."""

    def __init__(self, game, cup):
        super().__init__(game)
        self.cup = cup
        self.pages = list(SPOTS[cup.event].HELP) if cup.event else []
        self.page = 0

    def who(self, side):
        return ('RED', 'BLUE')[side] if self.cup.friend else ('DAG', 'THE CHAMPIONS')[side]

    def enter(self):
        self.game.audio.music(SPOTS[self.cup.event].SONG if self.cup.event else 'ending')
        if not self.cup.event:
            self.sfx('clear')

    def update(self):
        super().update()
        c = self.c
        if c.back():
            self.sfx('menu_back')
            self.game.replace(GamesScene(self.game))
        elif self.cup.event:
            if c.nav('LEFT') or c.nav('RIGHT'):
                self.page = (self.page + (1 if c.nav('RIGHT') else -1)) % len(self.pages)
                self.sfx('menu_move')
            elif c.confirm():
                self.sfx('menu_ok')
                self.game.replace(event_for(self.game, self.cup.event, self.cup.friend, self.cup))
        elif self.t > 40 and c.confirm():
            self.game.replace(GamesScene(self.game))

    def draw(self, surf):
        self.backdrop(surf)
        r, cup = self.r, self.cup
        if len(cup.events) > 1:
            for side, x in ((0, W / 2 - 70), (1, W / 2 + 70)):
                r.text(surf, self.who(side), x, 150, COLOURS[side], 'center', 10)
                r.text(surf, str(cup.score[side]), x, 164, (255, 255, 255), 'center', 24)
        if cup.event:
            n = len(cup.wins) + 1
            if len(cup.events) > 1:
                r.text(surf, f'EVENT {n} OF {len(cup.events)}', W / 2, 18, UI.SOFT, 'center', 9)
            r.text(surf, NAMES[cup.event], W / 2, 32, UI.GOLD, 'center', 22)
            for i, line in enumerate(wrap(self.pages[self.page], 54)):
                r.text(surf, line, W / 2, 70 + i * 13, (255, 255, 255), 'center', 8.5)
            r.text(surf, f'<  HOW TO PLAY {self.page + 1}/{len(self.pages)}  >', W / 2, 130, UI.SOFT, 'center', 7)
            r.text(surf, 'A START    B LEAVE', W / 2, 212, UI.GREY, 'center', 7.5)
            return
        win = cup.winner
        hop = abs(math.sin(self.game.frame * 0.08)) * 10
        r.text(surf, f'{self.who(win)} {"WIN" if win and not cup.friend else "WINS"}!' if win is not None else 'A DRAW!', W / 2, 26, UI.GOLD, 'center', 24)
        r.sprite(surf, 'medal_3', 0, W / 2, 74)
        sprite = 'hero_card_jump' if win == 0 else 'hero_frost_jump' if cup.friend else 'hare'
        r.sprite(surf, sprite, 0, W / 2, 136 - hop)
        r.text(surf, 'A BACK', W / 2, 212, UI.GREY, 'center', 7.5)
