"""The Winter Games: every village's sport from the title screen, with nothing to unlock and no
save needed. Two friends (or one, against the villages' champions) play all three for the cup, or
just the one they like.

And the Championship: three cups for each sport, each against a sharper rival than the last, and
once all nine are won, the final, all three sports against the Champions of the North. Where it
has got to is kept beside the saves (it belongs to no slot, like the Winter Games themselves)."""
import math
import os

import pygame

from . import campaign, paths, storage
from .consts import W
from .looks import UI
from .ui import Menu, Scene
from .village import COLOURS, SPOTS, event_for, wrap

EVENTS = tuple(campaign.VILLAGES)
NAMES = {'1-V': 'CURLING', '3-V': 'SKI JUMPING', '4-V': 'BIATHLON'}
CUPS = ('VILLAGE CUP', 'FJORD CUP', 'MOUNTAIN CUP')
SKILL = (1.4, 1.0, 0.7)         # the rival in each cup: above 1 shakier than in the village, below 1 surer
FINAL = 'final'
FINAL_SKILL = 0.5


class Cup:
    """One sitting: which events are played, and who has won them. A cup of the Championship
    knows which rung it is: (village, cup number), or FINAL."""

    def __init__(self, events, friend, skill=1.0, rung=None):
        self.events = list(events)
        self.friend = friend
        self.skill = skill
        self.rung = rung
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

    def home(self, game):
        """Where to go when it is over or given up."""
        return LadderScene(game, self.rung) if self.rung else GamesScene(game)


# ---------------------------------------------------------------- the championship
def ladder_path():
    return os.path.join(paths.data_dir(), 'championship.json')


def load_ladder():
    raw = storage.read_json(ladder_path())
    raw = raw if isinstance(raw, dict) else {}
    cups = raw.get('cups') if isinstance(raw.get('cups'), dict) else {}
    return {'cups': {v: cups[v] if type(cups.get(v)) is int and 0 <= cups[v] <= len(CUPS) else 0 for v in EVENTS},
            'champion': raw.get('champion') is True}


def save_ladder(data):
    try:
        storage.write_json(ladder_path(), data)
    except OSError:
        pass


def final_open(data):
    return all(n == len(CUPS) for n in data['cups'].values())


def can_play(data, rung):
    """A cup already won may be played again; the next one up is open; the rest wait."""
    if rung == FINAL:
        return final_open(data)
    village, i = rung
    return i <= data['cups'][village]


def won(data, rung):
    """A rung of the ladder won: the next cup of that sport opens. True if it was new."""
    if rung == FINAL:
        new = not data['champion']
        data['champion'] = True
        return new
    village, i = rung
    if i == data['cups'][village]:
        data['cups'][village] += 1
        return True
    return False


def cup_for(rung):
    if rung == FINAL:
        return Cup(EVENTS, False, FINAL_SKILL, FINAL)
    village, i = rung
    return Cup([village], False, SKILL[i], rung)


class GamesScene(Scene):
    """Choose what to play."""

    def __init__(self, game):
        super().__init__(game)
        self.menu = Menu(self, ['ALL THREE, WITH A FRIEND', 'ALL THREE, AGAINST THE CHAMPIONS']
                         + [f'ONLY {NAMES[v]}, WITH A FRIEND' for v in EVENTS] + ['THE CHAMPIONSHIP', 'BACK'])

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
            elif s == 2 + len(EVENTS):
                self.game.replace(LadderScene(self.game))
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
        self.menu.draw(surf, 80, 17, 10)
        r.text(surf, 'TWO PLAYERS SHARE THE SAME BUTTONS AND TAKE TURNS', W / 2, 206, UI.SOFT, 'center', 7)


class CupScene(Scene):
    """Between the events: the next one and how it is played, or who has won the cup."""

    def __init__(self, game, cup):
        super().__init__(game)
        self.cup = cup
        self.pages = list(SPOTS[cup.event].HELP) if cup.event else []
        self.page = 0
        self.new = False        # a rung of the Championship won just now
        if cup.rung and not cup.event and cup.winner == 0:
            data = load_ladder()
            self.new = won(data, cup.rung)
            save_ladder(data)

    def who(self, side):
        if self.cup.friend:
            return ('RED', 'BLUE')[side]
        rival = SPOTS[self.cup.events[0]].RIVAL if self.cup.rung and self.cup.rung != FINAL else 'THE CHAMPIONS'
        return ('DAG', rival)[side]

    def enter(self):
        self.game.audio.music(SPOTS[self.cup.event].SONG if self.cup.event else 'ending')
        if not self.cup.event:
            self.sfx('clear')

    def update(self):
        super().update()
        c = self.c
        if c.back():
            self.sfx('menu_back')
            self.game.replace(self.cup.home(self.game))
        elif self.cup.event:
            if c.nav('LEFT') or c.nav('RIGHT'):
                self.page = (self.page + (1 if c.nav('RIGHT') else -1)) % len(self.pages)
                self.sfx('menu_move')
            elif c.confirm():
                self.sfx('menu_ok')
                self.game.replace(event_for(self.game, self.cup.event, self.cup.friend, self.cup))
        elif self.t > 40 and c.confirm():
            self.game.replace(self.cup.home(self.game))

    def draw(self, surf):
        self.backdrop(surf)
        r, cup = self.r, self.cup
        if len(cup.events) > 1:
            for side, x in ((0, W / 2 - 70), (1, W / 2 + 70)):
                r.text(surf, self.who(side), x, 150, COLOURS[side], 'center', 10)
                r.text(surf, str(cup.score[side]), x, 164, (255, 255, 255), 'center', 24)
        if cup.event:
            n = len(cup.wins) + 1
            if cup.rung:
                r.text(surf, 'THE FINAL: CHAMPION OF THE NORTH' if cup.rung == FINAL else f'THE {CUPS[cup.rung[1]]}',
                       W / 2, 6, UI.GOLD, 'center', 8)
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
        if self.new:
            r.text(surf, 'CHAMPION OF THE NORTH!' if cup.rung == FINAL else f'THE {CUPS[cup.rung[1]]} IS YOURS!', W / 2, 186, UI.GOLD, 'center', 10)
        r.text(surf, 'A BACK', W / 2, 212, UI.GREY, 'center', 7.5)


class LadderScene(Scene):
    """The Championship: a column of three cups for each sport, and the final below them all."""

    def __init__(self, game, at=None):
        super().__init__(game)
        self.data = load_ladder()
        if at == FINAL:
            self.col, self.row = 1, len(CUPS)
        elif at:
            self.col, self.row = EVENTS.index(at[0]), at[1]
        else:
            self.col, self.row = 0, min(self.data['cups'][EVENTS[0]], len(CUPS) - 1)

    @property
    def rung(self):
        return FINAL if self.row == len(CUPS) else (EVENTS[self.col], self.row)

    def enter(self):
        self.game.audio.music('village_race')

    def update(self):
        super().update()
        c = self.c
        for key, dc, dr in (('LEFT', -1, 0), ('RIGHT', 1, 0), ('UP', 0, -1), ('DOWN', 0, 1)):
            if c.nav(key):
                self.col = (self.col + dc) % len(EVENTS)
                self.row = max(0, min(len(CUPS), self.row + dr))
                self.sfx('menu_move')
        if c.confirm():
            if can_play(self.data, self.rung):
                self.sfx('menu_ok')
                self.game.replace(CupScene(self.game, cup_for(self.rung)))
            else:
                self.sfx('bump')
        elif c.back():
            self.sfx('menu_back')
            self.game.replace(GamesScene(self.game))

    def draw(self, surf):
        self.backdrop(surf)
        r, k, data = self.r, self.game.frame, self.data
        r.text(surf, 'THE CHAMPIONSHIP', W / 2, 8, UI.GOLD, 'center', 16)
        for c, v in enumerate(EVENTS):
            x = W / 2 + (c - 1) * 96
            r.text(surf, NAMES[v], x, 32, (255, 255, 255), 'center', 8)
            for i, name in enumerate(CUPS):
                y = 46 + i * 34
                self.rung_box(surf, x, y, 84, 28, (v, i), name, f'v {SPOTS[v].RIVAL}', i < data['cups'][v])
        self.rung_box(surf, W / 2, 152, 180, 34, FINAL, 'CHAMPION OF THE NORTH', 'ALL THREE v THE CHAMPIONS', data['champion'])
        if data['champion']:
            r.sprite(surf, 'medal_3', 0, W / 2 - 104, 170 + math.sin(k * 0.08) * 2)
            r.sprite(surf, 'medal_3', 0, W / 2 + 104, 170 + math.sin(k * 0.08 + 1) * 2)
        hint = 'WIN ALL NINE CUPS TO OPEN THE FINAL' if self.rung == FINAL and not final_open(data) else \
            'WIN THE CUP BELOW IT FIRST' if not can_play(data, self.rung) else 'A PLAY'
        r.text(surf, hint + '    B BACK', W / 2, 214, UI.SOFT, 'center', 7)

    def rung_box(self, surf, x, y, w, h, rung, name, sub, done):
        r = self.r
        on = rung == self.rung
        open_ = can_play(self.data, rung)
        box = pygame.Rect(r.px(x - w / 2), r.px(y), r.px(w), r.px(h))
        pygame.draw.rect(surf, UI.PANEL, box, border_radius=r.px(4))
        edge = UI.GOLD if on else (110, 230, 130) if done else UI.GREY if open_ else (70, 60, 90)
        pygame.draw.rect(surf, edge, box, width=max(1, r.R * (2 if on else 1)), border_radius=r.px(4))
        col = (255, 255, 255) if open_ else (100, 90, 120)
        r.text(surf, name, x, y + 4, UI.GOLD if done else col, 'center', 7.5)
        r.text(surf, 'WON!' if done else sub, x, y + h - 12, (110, 230, 130) if done else UI.SOFT if open_ else (100, 90, 120), 'center', 6.5)
