"""Level files.

A level is a text file: `key = value` settings, then `[map]` and fifteen rows, one character
per tile, read left to right. Tiles:

    .  empty            G  ground           B  brick (breaks when Dag is big)
    ?  gem box          P  power-up box     M  multi-gem brick    U  used box
    S  stone            I  ice              C  gem
    N  star brick (looks like a brick; holds a Selbu star)
    L  extra-life box (looks like a power-up box; holds Dag's bobble hat)
    H  hidden extra-life box: invisible and see-through until Dag jumps into it from below
    [ ] { }  the top-left, top-right, left and right halves of a two-wide pillar

Things placed on the map (the tile under them is empty):

    l  lemming          s  snail            h  hedgehog (never stomp it)    *  mitten (three per level)
    =  platform moving left and right       |  platform moving up and down
    y  icicle/stalactite that drops when Dag walks under it
    j  springboard (hold jump as you land on it to go much higher)
    f  salmon: leaps up out of the water below its column from time to time
    X  where a boss starts

An enemy's character marks the tile it stands in. Settings: name, theme, time (seconds on
the clock), start (Dag's starting column), checkpoint (column), flag and hut (columns of the
goal pole and hut), and optionally boss (which boss) with arena (the column where the
camera stops for the fight), dark = yes (only a light around Dag) and wind (a sideways push).
"""
import os

from . import paths
from .consts import ROWS

ENTITIES = {'l': 'lemming', 's': 'snail', 'h': 'hedgehog', '*': 'mitten', '=': 'platform_h', '|': 'platform_v',
            'y': 'icicle', 'X': 'boss', 'j': 'spring', 'f': 'salmon'}
TILES = set('GBPMUSI?CLNH[]{} ')
THEMES = ('meadow', 'cave', 'dusk', 'night', 'snow')
INT_KEYS = ('time', 'start', 'checkpoint', 'flag', 'hut', 'arena')


class LevelError(ValueError):
    pass


class Level:
    def __init__(self):
        self.id = ''
        self.name = ''
        self.theme = 'meadow'
        self.time = 300
        self.start = 3
        self.checkpoint = 0
        self.flag = 0
        self.hut = 0
        self.boss = None
        self.arena = 0
        self.dark = False
        self.wind = 0.0
        self.rows = []      # tile characters, entities removed
        self.ents = []      # (type, x, y) in tiles, left to right
        self.len = 0

    def mittens(self):
        """The mittens' positions, numbered in reading order (left to right)."""
        return [(x, y) for t, x, y in self.ents if t == 'mitten']


def parse(text, level_id=''):
    L = Level()
    L.id = level_id
    lines = text.splitlines()
    try:
        m = next(i for i, ln in enumerate(lines) if ln.strip() == '[map]')
    except StopIteration:
        raise LevelError(f'{level_id}: no [map] line')
    for ln in lines[:m]:
        ln = ln.strip()
        if not ln or ln.startswith('#'):
            continue
        if '=' not in ln:
            raise LevelError(f'{level_id}: cannot read setting {ln!r}')
        k, v = (s.strip() for s in ln.split('=', 1))
        if k in INT_KEYS or k == 'wind':
            try:
                setattr(L, k, int(v) if k in INT_KEYS else float(v))
            except ValueError:
                raise LevelError(f'{level_id}: {k} should be a number, not {v!r}') from None
        elif k == 'dark':
            L.dark = v.lower() in ('yes', 'true', '1')
        elif k in ('name', 'theme', 'boss'):
            setattr(L, k, v)
        else:
            raise LevelError(f'{level_id}: unknown setting {k!r}')
    if L.theme not in THEMES:
        raise LevelError(f'{level_id}: unknown theme {L.theme!r}')
    if L.boss is not None:
        from .bosses import BOSSES
        if L.boss not in BOSSES:
            raise LevelError(f'{level_id}: unknown boss {L.boss!r} (one of {", ".join(BOSSES)})')
    grid = [ln.rstrip('\n') for ln in lines[m + 1:] if ln.strip()]
    if len(grid) != ROWS:
        raise LevelError(f'{level_id}: the map has {len(grid)} rows, not {ROWS}')
    L.len = len(grid[0])
    if any(len(r) != L.len for r in grid):
        raise LevelError(f'{level_id}: map rows are not all the same length')
    ents = []
    for y, r in enumerate(grid):
        row = []
        for x, c in enumerate(r):
            if c == '.':
                c = ' '
            if c in ENTITIES:
                ents.append((ENTITIES[c], x, y))
                c = ' '
            elif c not in TILES:
                raise LevelError(f'{level_id}: unknown map character {c!r} at column {x}, row {y}')
            row.append(c)
        L.rows.append(row)
    L.ents = sorted(ents, key=lambda e: (e[1], e[2]))
    if not L.boss and not 0 < L.flag < L.len:
        raise LevelError(f'{level_id}: the flag column is outside the map')
    return L


def load(level_id):
    with open(os.path.join(paths.LEVELS, level_id + '.txt')) as f:
        return parse(f.read(), level_id)


def exists(level_id):
    return os.path.isfile(os.path.join(paths.LEVELS, level_id + '.txt'))
