"""Bestefar's Arcade: the old cabinet in the corner of the cabin. Six games (arcadegames.py), each
with its own table of the five best scores and three letters each, kept beside the saves for
every slot to share. A game costs gems (TOKEN of them); one game a day, today's challenge, is free:
the same game and the same layout for everyone on the same day.
"""
import datetime
import math
import os

import pygame

from . import paths, storage
from .arcadegames import BY_ID, FISH, GAMES, TOP, Pad
from .consts import H, W
from .looks import UI
from .ui import Scene, triangle

TOKEN = 10              # gems a game costs
BOARD = 5               # names on each table
LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
BUTTONS = ('LEFT', 'RIGHT', 'UP', 'DOWN', 'A', 'B')
# the family's scores, there before anyone plays: something to beat
HOUSE = {
    'lights': [['BFR', 6000], ['BMR', 4000], ['STN', 2500], ['TRL', 1200], ['DAG', 500]],
    'sled': [['BFR', 4000], ['STN', 2500], ['BMR', 1500], ['TRL', 800], ['DAG', 300]],
    'cheese': [['BMR', 900], ['BFR', 600], ['STN', 400], ['DAG', 200], ['TRL', 80]],
    'fort': [['STN', 5000], ['BFR', 3000], ['BMR', 2000], ['DAG', 1000], ['TRL', 100]],
    'fish': [['BFR', 400], ['BMR', 300], ['STN', 200], ['DAG', 100], ['TRL', 30]],
    'herd': [['BMR', 3000], ['BFR', 2000], ['STN', 1200], ['DAG', 600], ['TRL', 200]],
}


def today():
    return datetime.date.today().isoformat()


def daily_game(day):
    """Today's challenge: one of the six in turn, and a seed that is the same for everyone."""
    d = datetime.date.fromisoformat(day)
    return GAMES[d.toordinal() % len(GAMES)].id, 'daily-' + day


# ---------------------------------------------------------------- the tables
def path():
    return os.path.join(paths.data_dir(), 'arcade.json')


def tidy(raw):
    """A table read from disk, checked: anything odd in it is put right or left out."""
    raw = raw if isinstance(raw, dict) else {}
    tables = raw.get('tables') if isinstance(raw.get('tables'), dict) else {}
    out = {'tables': {}, 'daily': {'day': '', 'best': 0, 'name': '', 'played': False}, 'name': 'DAG'}
    for gid in BY_ID:
        rows = tables.get(gid)
        good = [[n, s] for n, s in rows if isinstance(n, str) and len(n) == 3 and n.isalpha() and n.isupper()
                and type(s) is int and s >= 0] if isinstance(rows, list) and all(isinstance(x, list) and len(x) == 2 for x in rows) else []
        out['tables'][gid] = sorted(good, key=lambda x: -x[1])[:BOARD] if good else [list(x) for x in HOUSE[gid]]
    d = raw.get('daily')
    if isinstance(d, dict) and isinstance(d.get('day'), str):
        out['daily'] = {'day': d['day'], 'best': d['best'] if type(d.get('best')) is int and d['best'] >= 0 else 0,
                        'name': d['name'] if isinstance(d.get('name'), str) and len(d['name']) == 3 else '',
                        'played': d.get('played') is True}
    if isinstance(raw.get('name'), str) and len(raw['name']) == 3 and raw['name'].isalpha() and raw['name'].isupper():
        out['name'] = raw['name']
    return out


def load():
    return tidy(storage.read_json(path()))


def save(data):
    try:
        storage.write_json(path(), data)
    except OSError:
        pass            # a full or read-only disk: the scores are lost, the game goes on


def place(data, gid, score):
    """Where a score would go on its table (0 is the top), or None if it is not good enough."""
    rows = data['tables'][gid]
    for i, (_, s) in enumerate(rows):
        if score > s:
            return i
    return len(rows) if len(rows) < BOARD and score > 0 else None


def enter(data, gid, name, score):
    i = place(data, gid, score)
    if i is not None:
        data['tables'][gid].insert(i, [name, score])
        del data['tables'][gid][BOARD:]
        data['name'] = name
    return i


def the_day(data, day):
    """Today's challenge as far as it has gone; a new day starts afresh."""
    if data['daily']['day'] != day:
        data['daily'] = {'day': day, 'best': 0, 'name': '', 'played': False}
    return data['daily']


def pay(slot, data, day, daily):
    """Pay for a game: today's challenge is free the first time, the rest cost TOKEN gems (the
    challenge's game played from its own line too: that is not the challenge's layout). False if
    there are not enough."""
    if daily and not the_day(data, day)['played']:
        return True
    if slot is None or slot.get('gems', 0) < TOKEN:
        return False
    slot['gems'] -= TOKEN
    return True


# ---------------------------------------------------------------- scenes
class ArcadeScene(Scene):
    """The cabinet: choose a game. Up and Down choose, A plays, B goes back to the cabin."""

    def __init__(self, game, day=None, sel=0):
        super().__init__(game)
        self.day = day or today()
        self.data = load()
        self.daily_id, self.seed = daily_game(self.day)
        self.sel = sel          # 0 is today's challenge, then the six
        self.shake = 0

    def enter(self):
        self.game.audio.music('star')

    @property
    def chosen(self):
        return self.daily_id if self.sel == 0 else GAMES[self.sel - 1].id

    def free(self):
        return self.sel == 0 and not the_day(self.data, self.day)['played']

    def update(self):
        super().update()
        c = self.c
        self.shake = max(0, self.shake - 1)
        for key, d in (('UP', -1), ('DOWN', 1)):
            if c.nav(key):
                self.sel = (self.sel + d) % (len(GAMES) + 1)
                self.sfx('menu_move')
        if c.confirm():
            gid = self.chosen
            daily = self.sel == 0
            if pay(self.game.slot, self.data, self.day, daily):
                if daily:
                    the_day(self.data, self.day)['played'] = True
                save(self.data)
                self.game.save_slot()
                self.sfx('coin')
                self.game.replace(PlayScene(self.game, gid, self.seed if daily else None, daily, self.day, self.sel))
            else:
                self.sfx('bump')
                self.shake = 20
        elif c.back():
            from .cabin import CabinScene
            self.sfx('menu_back')
            self.game.replace(CabinScene(self.game))

    def draw(self, surf):
        r, k = self.r, self.game.frame
        cabinet(r, surf, k)
        r.text(surf, "BESTEFAR'S ARCADE", W / 2, 12, UI.GOLD, 'center', 14)
        gems = (self.game.slot or {}).get('gems', 0)
        dx = math.sin(self.shake * 1.3) * 3 if self.shake else 0
        r.sprite(surf, 'gem', k // 6, 36 + dx, 42)
        r.text(surf, f'{gems}   A GAME IS {TOKEN} GEMS', 44 + dx, 34, (255, 120, 120) if self.shake else (255, 255, 255), size=7.5)
        d = the_day(self.data, self.day)
        rows = [("TODAY'S CHALLENGE: " + BY_ID[self.daily_id].title, 'FREE!' if not d['played'] else f'BEST {d["best"]}')]
        rows += [(g.title, str(self.data['tables'][g.id][0][1])) for g in GAMES]
        for i, (name, right) in enumerate(rows):
            y = 54 + i * 15 + (6 if i else 0)
            on = i == self.sel
            col = UI.GOLD if on else UI.GREY
            if on:
                triangle(r, surf, 30 + math.sin(k * 0.15), y + 4.5, 3.5, UI.GOLD, 1)
            r.text(surf, name, 38, y, col, size=7.5 if i == 0 else 8.5)
            r.text(surf, right, W - 30, y, (140, 255, 160) if right == 'FREE!' else col, 'right', 7.5)
        g = BY_ID[self.chosen]
        for i, line in enumerate(g.help):
            r.text(surf, line, W / 2, 172 + i * 10, (255, 255, 255), 'center', 6.5)
        top = self.data['tables'][g.id][0]
        r.text(surf, f'BEST: {top[0]} {top[1]}', W / 2, 196, UI.SOFT, 'center', 7)
        r.text(surf, 'UP / DOWN CHOOSE    A PLAY    B BACK', W / 2, 214, UI.SOFT, 'center', 7)


class PlayScene(Scene):
    """One game, until it is over. Start (or Down + A + B on a pad without one) pauses."""

    def __init__(self, game, gid, seed=None, daily=False, day=None, sel=0):
        super().__init__(game)
        self.gid, self.daily, self.day, self.sel = gid, daily, day or today(), sel
        self.g = BY_ID[gid](seed)
        self.paused = False
        self.done_t = 0

    def enter(self):
        self.game.audio.music(self.g.song)

    def focus_lost(self):
        self.paused = True

    def update(self):
        super().update()
        c = self.c
        if c.was_pressed('START') or c.was_pressed('BACK'):
            self.paused = not self.paused
            self.sfx('pause')
            return
        if self.paused:
            if c.was_pressed('A'):
                self.paused = False
                self.sfx('pause')
            elif c.was_pressed('B'):
                self.paused = False
                self.g.over = True          # giving up: the score so far still counts
            return
        if self.g.over:
            self.done_t += 1
            if self.done_t > 100 or self.done_t > 30 and c.confirm():
                self.game.replace(ResultScene(self.game, self.gid, self.g.score, self.daily, self.day, self.sel))
            return
        held = {a for a in BUTTONS if c.held(a)}
        pressed = {a for a in BUTTONS if c.was_pressed(a)}
        self.g.step(Pad(held, pressed))
        for name in self.g.events:
            self.sfx(name)
        self.g.events.clear()

    def draw(self, surf):
        r, g, k = self.r, self.g, self.game.frame
        DRAW[g.id](r, surf, g, k)
        for words, x, y, left in g.pops:
            r.text(surf, words, x, y, UI.GOLD if left > 12 or k % 4 < 2 else (255, 255, 255), 'center', 8)
        pygame.draw.rect(surf, (12, 10, 28), (0, 0, W * r.R, r.px(TOP - 4)))
        r.text(surf, f'{g.score:06d}', 8, 3, (255, 255, 255), size=10)
        r.text(surf, g.title + ("  (TODAY'S CHALLENGE)" if self.daily else ''), W / 2, 5, UI.GOLD, 'center', 7)
        hud = HUD.get(g.id)
        if hud:
            r.text(surf, hud(g), W - 8, 5, (255, 255, 255), 'right', 7.5)
        if g.over:
            r.shade(surf, 120)
            r.text(surf, 'GAME OVER' if g.id != 'fish' or g.left else "TIME'S UP!", W / 2, 100, UI.GOLD, 'center', 20)
            r.text(surf, f'SCORE {g.score}', W / 2, 130, (255, 255, 255), 'center', 10)
        elif self.paused:
            r.shade(surf, 150)
            r.text(surf, 'PAUSED', W / 2, 96, UI.GOLD, 'center', 18)
            r.text(surf, 'A PLAY ON    B STOP HERE', W / 2, 126, (255, 255, 255), 'center', 8)


class ResultScene(Scene):
    """The score: three letters for it if it made the table, then the table."""

    def __init__(self, game, gid, score, daily=False, day=None, sel=0):
        super().__init__(game)
        self.gid, self.score, self.daily, self.day, self.sel = gid, score, daily, day or today(), sel
        self.data = load()
        self.at = place(self.data, gid, score)
        self.letters = list(self.data['name'])
        self.cur = 0
        self.row = None         # where the new name went on the table, once it is in
        if daily:
            d = the_day(self.data, self.day)
            if score > d['best']:
                d['best'] = score
                d['name'] = self.data['name']
            save(self.data)
        if self.at is None:
            self.sfx('menu_back')
        else:
            self.sfx('clear')

    @property
    def naming(self):
        return self.at is not None and self.row is None

    def update(self):
        super().update()
        c = self.c
        if self.naming:
            for key, d in (('UP', 1), ('DOWN', -1)):
                if c.nav(key):
                    i = LETTERS.index(self.letters[self.cur])
                    self.letters[self.cur] = LETTERS[(i + d) % len(LETTERS)]
                    self.sfx('menu_move')
            if c.nav('RIGHT') and self.cur < 2:
                self.cur += 1
                self.sfx('menu_move')
            elif (c.nav('LEFT') or c.was_pressed('B')) and self.cur > 0:
                self.cur -= 1
                self.sfx('menu_back')
            elif c.was_pressed('A') or c.was_pressed('START'):
                if self.cur < 2:
                    self.cur += 1
                    self.sfx('menu_ok')
                else:
                    name = ''.join(self.letters)
                    self.row = enter(self.data, self.gid, name, self.score)
                    if self.daily and the_day(self.data, self.day)['best'] == self.score:
                        self.data['daily']['name'] = name
                    save(self.data)
                    self.sfx('power')
            return
        if self.t > 30 and (c.confirm() or c.back()):
            self.sfx('menu_ok')
            self.game.replace(ArcadeScene(self.game, self.day, self.sel))

    def draw(self, surf):
        r, k = self.r, self.game.frame
        cabinet(r, surf, k)
        g = BY_ID[self.gid]
        r.text(surf, g.title, W / 2, 14, UI.GOLD, 'center', 12)
        r.text(surf, f'YOUR SCORE  {self.score}', W / 2, 34, (255, 255, 255), 'center', 10)
        if self.naming:
            r.text(surf, 'A NEW BEST! YOUR LETTERS:', W / 2, 62, UI.GOLD, 'center', 9)
            for i, ch in enumerate(self.letters):
                x = W / 2 + (i - 1) * 26
                on = i == self.cur
                r.text(surf, ch, x, 84, UI.GOLD if on else (255, 255, 255), 'center', 22)
                if on and k % 40 < 30:
                    for side in (-1, 1):
                        y = 80 if side < 0 else 116
                        pygame.draw.polygon(surf, UI.GOLD, [(r.px(x - 5), r.px(y)), (r.px(x + 5), r.px(y)), (r.px(x), r.px(y + side * 6))])
            r.text(surf, 'UP / DOWN LETTER    A NEXT    B BACK', W / 2, 136, UI.SOFT, 'center', 7)
            return
        rows = self.data['tables'][self.gid]
        for i, (name, s) in enumerate(rows):
            y = 62 + i * 16
            mine = i == self.row
            col = UI.GOLD if mine and k % 30 < 22 else (255, 255, 255) if mine else UI.GREY
            r.text(surf, f'{i + 1}.', 96, y, col, 'right', 10)
            r.text(surf, name, 108, y, col, size=10)
            r.text(surf, str(s), 224, y, col, 'right', 10)
        if self.daily:
            d = the_day(self.data, self.day)
            r.text(surf, f"TODAY'S BEST: {d['name'] or '---'} {d['best']}", W / 2, 154, (140, 255, 160), 'center', 8)
        if self.at is None:
            r.text(surf, 'NOT ON THE TABLE THIS TIME. AGAIN?', W / 2, 172, UI.SOFT, 'center', 7.5)
        r.text(surf, 'A BACK TO THE CABINET', W / 2, 212, UI.SOFT, 'center', 7)


# ---------------------------------------------------------------- drawing
def cabinet(r, surf, k):
    """The cabinet's screen: dark glass with a faint scanline glow."""
    surf.fill((14, 12, 34))
    R = r.R
    for y in range(0, H, 4):
        pygame.draw.line(surf, (20, 18, 46), (0, y * R), (W * R, y * R), max(1, R // 2))
    pygame.draw.rect(surf, (120, 70, 200), (r.px(3), r.px(3), r.px(W - 6), r.px(H - 6)), width=max(1, R), border_radius=r.px(8))


_small = {}


def small(r, surf, name, i, x, y, scale, flip_x=False):
    """A sprite drawn smaller than in the levels, standing at (x, y): the arcade's fields are
    small worlds. The shrunk frames are kept."""
    sp = r.A.sprite(name)
    key = (name, i % sp.n, flip_x, scale, r.R, id(r.A))
    got = _small.get(key)
    if got is None:
        if len(_small) > 300:
            _small.clear()
        img, ax, ay = sp.get(i, flip_x)
        img = pygame.transform.smoothscale(img, (max(1, round(img.get_width() * scale)), max(1, round(img.get_height() * scale))))
        got = _small[key] = (img, ax * scale, ay * scale)
    img, ax, ay = got
    surf.blit(img, (round(x * r.R - ax), round(y * r.R - ay)))


def box(r, surf, col, x, y, w, h, width=0, round_=0):
    pygame.draw.rect(surf, col, (r.px(x), r.px(y), max(1, r.px(w)), max(1, r.px(h))), width=width and max(1, r.px(width)),
                     border_radius=r.px(round_))


def lights_draw(r, surf, g, k):
    surf.fill((8, 12, 30))
    for i in range(5):          # the lights themselves, waving behind the bricks
        pts = [(r.px(x), r.px(30 + i * 8 + math.sin(x * 0.03 + k * 0.02 + i) * 8)) for x in range(0, W + 1, 10)]
        pygame.draw.lines(surf, (30 + i * 6, 120 + i * 20, 110 - i * 8), False, pts, max(1, r.px(3)))
    for b in g.bricks:
        hue = (90, 255, 170) if b.row % 3 == 0 else (120, 200, 255) if b.row % 3 == 1 else (220, 140, 255)
        col = hue if b.hits == 1 else tuple(c // 2 + 40 for c in hue)
        box(r, surf, col, b.x + 0.5, b.y + 0.5, g.BW - 1, g.BH - 1, round_=1)
        if b.hits > 1:
            box(r, surf, (255, 255, 255), b.x + 2, b.y + 2, g.BW - 5, 1)
        if b.prize:
            r.dot(surf, b.x + g.BW / 2, b.y + g.BH / 2, 1.5, (255, 230, 120, 255))
    for kind, x, y in g.prizes:
        r.sprite(surf, {'W': 'berry', 'M': 'snowball', 'S': 'star', 'L': 'life'}[kind], k // 6, x, y + 6)
    # the sled
    box(r, surf, (180, 40, 40), g.px - g.pw / 2, g.PADDLE_Y, g.pw, 5, round_=2)
    box(r, surf, (230, 220, 200), g.px - g.pw / 2 + 2, g.PADDLE_Y + 5, g.pw - 4, 1.5)
    r.sprite(surf, 'hero_card_stand', 0, g.px, g.PADDLE_Y + 1)
    if g.stuck:
        r.dot(surf, g.px, g.PADDLE_Y - 18, 3, (255, 255, 255, 255))
        if k % 50 < 35:
            r.text(surf, 'A: LET IT GO', W / 2, 180, UI.GOLD, 'center', 8)
    for x, y, _, _ in g.balls:
        r.dot(surf, x, y, 3.2, (255, 255, 255, 255))


def sled_draw(r, surf, g, k):
    surf.fill((236, 242, 250))
    scroll = g.dist % 24
    for i in range(12):         # tracks in the snow, going by
        y = i * 24 - scroll + TOP
        for lane in g.LANES:
            box(r, surf, (214, 224, 238), lane - 12, y, 2, 10)
            box(r, surf, (214, 224, 238), lane + 10, y, 2, 10)
    for side in (0, 1):         # the forest edges
        x0 = 6 if side == 0 else 262
        for i in range(8):
            y = (i * 34 - g.dist * 1.0) % 260 + TOP - 10
            pine(r, surf, x0 + 16 + (i % 2) * 18, y)
    for kind, lane, y in sorted(g.things, key=lambda t: t[2]):
        x = g.LANES[lane]
        if kind == 'tree':
            pine(r, surf, x, y + 6)
        elif kind == 'rock':
            r.ellipse(surf, x, y, 11, 7, (120, 124, 136, 255))
            r.ellipse(surf, x - 3, y - 2, 5, 3, (160, 164, 176, 255))
        elif kind == 'snowman':
            r.dot(surf, x, y, 8, (250, 250, 255, 255))
            r.dot(surf, x, y - 10, 5.5, (250, 250, 255, 255))
            r.dot(surf, x + 2, y - 10, 1.2, (240, 120, 40, 255))
        elif kind == 'log':
            r.sprite(surf, 'log', 0, x, y + 6)
        elif kind == 'gem':
            r.sprite(surf, 'gem', k // 6, x, y + 6)
        elif kind == 'ramp':
            pygame.draw.polygon(surf, (180, 210, 240), [(r.px(x - 14), r.px(y + 6)), (r.px(x + 14), r.px(y + 6)), (r.px(x), r.px(y - 8))])
    lift = math.sin(min(1.0, g.air / max(1, g.AIR)) * math.pi) * 10 if g.air else 0
    if lift:
        r.ellipse(surf, g.x, g.Y + 6, 10, 3, (200, 210, 226, 255))
    blink = g.ouch and k % 6 < 3
    if not blink:
        box(r, surf, (170, 40, 40), g.x - 9, g.Y - 2 - lift, 18, 6, round_=2)
        r.sprite(surf, 'hero_big_crouch' if g.tuck else 'hero_card_stand', 0, g.x, g.Y - 1 - lift)
    # the avalanche, close behind
    edge = TOP + max(0.0, 46 - g.gap * 0.46)
    for i in range(18):
        r.dot(surf, i * 19 + 6, edge + math.sin(k * 0.2 + i) * 3, 13, (255, 255, 255, 230))
    box(r, surf, (255, 255, 255), 0, TOP - 4, W, edge - TOP + 4)


def pine(r, surf, x, y):
    box(r, surf, (110, 70, 40), x - 1.5, y - 4, 3, 5)
    for i, w in enumerate((11, 8, 5)):
        top = y - 6 - i * 6
        pygame.draw.polygon(surf, (30, 100 + i * 12, 60), [(r.px(x - w), r.px(top)), (r.px(x + w), r.px(top)), (r.px(x), r.px(top - 10))])


def cheese_draw(r, surf, g, k):
    surf.fill((250, 226, 180))
    for i in range(0, W, 20):
        box(r, surf, (240, 212, 160), i, TOP, 10, H)
    base = 222                                  # the top of the board; slice i lies on slice i - 1
    view = max(0, g.height - 12) * g.SLICE      # the tower scrolls down as it grows
    box(r, surf, (110, 70, 40), 100, base + view, 120, 6, round_=2)       # the board
    at = lambda i: base - (i + 1) * g.SLICE + view
    for i, (left, w) in enumerate(g.stack):
        if at(i) < H:
            cheese_slice(r, surf, left, at(i), w, i)
    if not g.over:
        cheese_slice(r, surf, g.x, at(g.height + 1), g.w, g.height + 1, g.hold > 0)
    for x, y, w, _ in g.chips:
        cheese_slice(r, surf, x, at(y), w, round(y))
    r.sprite(surf, 'bestefar', k // 12, 40, 226)
    r.text(surf, f'{g.height}', 40, 150, (120, 70, 30), 'center', 20)
    r.text(surf, 'SLICES', 40, 172, (120, 70, 30), 'center', 7)
    for i in range(g.hands):
        r.dot(surf, 282 + i * 10, 40, 3.5, (240, 190, 140, 255))
    r.text(surf, 'HANDS', 292, 48, (120, 70, 30), 'center', 6)


def cheese_slice(r, surf, x, y, w, i, held=False):
    col = (186, 112, 52) if i % 2 else (204, 132, 64)
    box(r, surf, col, x, y, w, 10, round_=2)
    box(r, surf, (226, 160, 90), x + 1, y + 1, max(0, w - 2), 2)
    if held:
        box(r, surf, (255, 255, 255), x, y, w, 10, width=1, round_=2)


def fort_draw(r, surf, g, k):
    surf.fill((150, 190, 230))
    box(r, surf, (240, 246, 252), 0, 150, W, 90)
    # the trolls' fort
    box(r, surf, (226, 234, 246), 14, 46, 292, 44, round_=3)
    for i in range(15):
        box(r, surf, (226, 234, 246), 14 + i * 20, 40, 12, 8)
    for i, wx in enumerate(g.WINDOWS):
        box(r, surf, (60, 70, 100), wx - 13, 54, 26, 24, round_=4)
        u = g.up.get(i)
        if u:
            if u[0] == 'bestemor':
                small(r, surf, 'bestemor', k // 10, wx, 78, 0.62)
            else:
                small(r, surf, 'troll_raise', k // 10, wx, 79, 0.5)
            if u[0] == 'gold':
                cy = 60
                pygame.draw.polygon(surf, (255, 210, 60), [(r.px(wx - 6), r.px(cy)), (r.px(wx + 6), r.px(cy)), (r.px(wx + 8), r.px(cy - 8)),
                                                           (r.px(wx + 3), r.px(cy - 4)), (r.px(wx), r.px(cy - 10)), (r.px(wx - 3), r.px(cy - 4)), (r.px(wx - 8), r.px(cy - 8))])
    for x, y, _, _ in g.shots:
        r.dot(surf, x, y, 3, (255, 255, 255, 255))
        r.dot(surf, x - 0.8, y - 0.8, 1.2, (210, 220, 240, 255))
    for x, y in g.balls:
        r.dot(surf, x, y, 3, (255, 255, 255, 255))
    if not (g.ouch and k % 6 < 3):
        r.sprite(surf, 'hero_big_crouch' if g.duck else 'hero_big_stand', 0, g.x, g.DAG_Y)
    # Dag's own wall, in front of him
    box(r, surf, (250, 252, 255), 0, g.DAG_Y - 12, W, 14, round_=4)
    for i in range(0, W, 16):
        box(r, surf, (226, 234, 246), i, g.DAG_Y - 12, 1, 14)


def fish_draw(r, surf, g, k):
    surf.fill((170, 200, 236))
    box(r, surf, (30, 70, 120), 0, g.ICE, W, H)
    for i in range(6):
        box(r, surf, (40 + i * 2, 84 + i * 3, 136 + i * 3), 0, g.ICE + 30 + i * 30, W, 30)
    box(r, surf, (230, 240, 250), 0, g.ICE - 10, g.HOLE - 10, 12)
    box(r, surf, (230, 240, 250), g.HOLE + 10, g.ICE - 10, W, 12)
    r.sprite(surf, 'hero_card_stand', 0, g.HOLE - 24, g.ICE - 10)
    pygame.draw.line(surf, (110, 70, 40), (r.px(g.HOLE - 18), r.px(g.ICE - 26)), (r.px(g.HOLE + 2), r.px(g.ICE - 40)), max(1, r.R))
    pygame.draw.line(surf, (240, 240, 240), (r.px(g.HOLE + 2), r.px(g.ICE - 40)), (r.px(g.HOLE), r.px(g.hook)), max(1, r.R // 2))
    bob = g.ICE - 2 + (3 if g.state == 'bite' and k % 8 < 4 else 0)
    r.dot(surf, g.HOLE, bob, 2.4, (230, 50, 50, 255))
    r.dot(surf, g.HOLE, g.hook, 1.5, (200, 200, 210, 255))
    for f in g.fish:
        x, y, kind = f['x'], f['y'], f['kind']
        flip = f['dir'] < 0
        if kind == 'boot':
            box(r, surf, (90, 60, 40), x - 6, y - 6, 7, 10)
            box(r, surf, (90, 60, 40), x - 6, y + 1, 13, 4)
        else:
            size = FISH[kind][1]
            col = {'perch': (120, 170, 90), 'trout': (170, 150, 170), 'salmon': (220, 130, 110), 'golden': (255, 210, 60)}[kind]
            r.ellipse(surf, x, y, size, size * 0.45, col + (255,))
            tail = x - size if not flip else x + size
            d = -1 if not flip else 1
            pygame.draw.polygon(surf, col, [(r.px(tail), r.px(y)), (r.px(tail + d * 5), r.px(y - 4)), (r.px(tail + d * 5), r.px(y + 4))])
            r.dot(surf, x + (size * 0.6 if not flip else -size * 0.6), y - 1, 1, (20, 20, 30, 255))
            if kind == 'golden' and k % 20 < 10:
                r.dot(surf, x + 3, y - 4, 1, (255, 255, 255, 255))
    if g.state == 'reel':
        box(r, surf, (20, 20, 40), 280, 70, 10, 120, round_=3)
        t = min(1.0, g.tension)
        col = (90, 220, 120) if t < 0.6 else (250, 210, 60) if t < 0.8 else (240, 60, 60)
        box(r, surf, col, 282, 72 + 116 * (1 - t), 6, 116 * t, round_=2)
        r.text(surf, 'LINE', 285, 194, (255, 255, 255), 'center', 6)


def herd_draw(r, surf, g, k):
    surf.fill((120, 170, 90))
    for i in range(40):
        r.dot(surf, (i * 83) % W, TOP + (i * 47) % (H - TOP), 1.5, (100, 150, 74, 255))
    l, t, rt, b = g.PEN
    box(r, surf, (150, 190, 110), l, t, rt - l, b - t)
    wood = (130, 86, 50)
    for x0, y0, x1, y1 in ((l, t, rt, t), (l, b, rt, b), (rt, t, rt, b), (l, t, l, g.GATE[0]), (l, g.GATE[1], l, b)):
        pygame.draw.line(surf, wood, (r.px(x0), r.px(y0)), (r.px(x1), r.px(y1)), max(1, r.px(2)))
    r.text(surf, 'PEN', (l + rt) / 2, t - 10, (255, 255, 255), 'center', 6.5)
    for d in sorted(g.deer, key=lambda d: d['y']):
        moving = abs(d['vx']) + abs(d['vy']) > 0.3
        small(r, surf, 'reindeer', (k // 6) if moving else 0, d['x'], d['y'] + 6, 0.45, d['vx'] < 0)
    small(r, surf, 'hero_card_walk', k // 5, g.x, g.y + 8, 0.6)


DRAW = {'lights': lights_draw, 'sled': sled_draw, 'cheese': cheese_draw, 'fort': fort_draw, 'fish': fish_draw, 'herd': herd_draw}
HUD = {
    'lights': lambda g: f'WAVE {g.wave}   LIVES {g.lives}',
    'sled': lambda g: f'{int(g.dist / 16)} M',
    'cheese': lambda g: f'STREAK {g.streak}',
    'fort': lambda g: f'LIVES {g.lives}',
    'fish': lambda g: f'{g.left // 60 // 60}:{g.left // 60 % 60:02d}',
    'herd': lambda g: f'ROUND {g.round}   {sum(d["in"] for d in g.deer)}/{len(g.deer)}   {g.left // 60}',
}
