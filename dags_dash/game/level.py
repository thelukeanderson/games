"""Level files.

A level is a text file: `key = value` settings, then `[map]` and fifteen rows, one character
per tile, read left to right. Tiles:

    .  empty            G  ground           B  brick (breaks when Dag is big)
    ?  gem box          P  power-up box     M  multi-gem brick    U  used box
    S  stone            I  ice              C  gem
    N  star brick (looks like a brick; holds a Selbu star)
    L  extra-life box (looks like a power-up box; holds Dag's bobble hat)
    H  hidden extra-life box: invisible and see-through until Dag jumps into it from below
    K  a cellar hatch in the ground: press Down on it to climb into the level's bonus room
    D  the bonus room's door out (two tiles tall): walk into it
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

A level can have a bonus room (a root cellar): a second map after the first, under a
`[room]` line, at least 20 columns wide. It needs `exit` (the column of the hatch Dag comes
back out of, further along the main map), a `K` hatch somewhere else in the main map to go
in by, and a `D` door in the room. Optional: room_start (the column Dag drops in at,
default 2), room_theme (the look of its walls, default cave) and room_water (as water, for
a flooded room). Boss levels have no rooms.

Water: `water = <row>` floods every row from that one down (0 is a level entirely under
water), and `shore = <column>` is where the water ends, so a level can finish on dry land.
    m  jellyfish: bobs up and down in the water; it can't be stomped
"""
import os

from . import paths
from .consts import ROWS

ENTITIES = {'l': 'lemming', 's': 'snail', 'h': 'hedgehog', '*': 'mitten', '=': 'platform_h', '|': 'platform_v',
            'y': 'icicle', 'X': 'boss', 'j': 'spring', 'f': 'salmon', 'm': 'jelly'}
TILES = set('GBPMUSI?CLNHKD[]{} ')
THEMES = ('meadow', 'cave', 'dusk', 'night', 'snow')
INT_KEYS = ('time', 'start', 'checkpoint', 'flag', 'hut', 'arena', 'exit', 'room_start', 'water', 'shore',
            'room_water')
ROOM_MIN = 20       # a bonus room is at least a screen wide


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
        self.room = None    # the bonus room: a Level of its own, or None
        self.exit = 0       # the column of the hatch Dag comes out of after the room
        self.room_start = 2
        self.room_theme = 'cave'
        self.water = None   # the row the water's surface is on (everything below is water), or None
        self.shore = 0      # the column the water ends at (0: it never does)
        self.room_water = None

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
        elif k in ('name', 'theme', 'boss', 'room_theme'):
            setattr(L, k, v)
        else:
            raise LevelError(f'{level_id}: unknown setting {k!r}')
    for k in ('theme', 'room_theme'):
        if getattr(L, k) not in THEMES:
            raise LevelError(f'{level_id}: unknown {k} {getattr(L, k)!r}')
    if L.boss is not None:
        from .bosses import BOSSES
        if L.boss not in BOSSES:
            raise LevelError(f'{level_id}: unknown boss {L.boss!r} (one of {", ".join(BOSSES)})')
    r = next((i for i, ln in enumerate(lines) if ln.strip() == '[room]'), None)
    if r is not None and r < m:
        raise LevelError(f'{level_id}: [room] must come after [map]')
    read_grid(L, lines[m + 1:r], level_id, 'map')
    if not L.boss and not 0 < L.flag < L.len:
        raise LevelError(f'{level_id}: the flag column is outside the map')
    if r is not None:
        read_room(L, lines[r + 1:], level_id)
    elif L.exit:
        raise LevelError(f'{level_id}: exit is set but there is no [room]')
    return L


def read_grid(L, lines, level_id, what):
    grid = [ln.rstrip('\n') for ln in lines if ln.strip()]
    if len(grid) != ROWS:
        raise LevelError(f'{level_id}: the {what} has {len(grid)} rows, not {ROWS}')
    L.len = len(grid[0])
    if any(len(r) != L.len for r in grid):
        raise LevelError(f'{level_id}: {what} rows are not all the same length')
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
                raise LevelError(f'{level_id}: unknown {what} character {c!r} at column {x}, row {y}')
            row.append(c)
        L.rows.append(row)
    L.ents = sorted(ents, key=lambda e: (e[1], e[2]))


def read_room(L, lines, level_id):
    """The bonus room: a small Level of its own that shares the main level's id, name and
    clock, with no flag, checkpoint or wind."""
    if L.boss:
        raise LevelError(f'{level_id}: boss levels cannot have a bonus room')
    R = Level()
    R.id, R.name, R.time = L.id, L.name, L.time
    R.theme = L.room_theme
    R.start = L.room_start
    R.water = L.room_water
    read_grid(R, lines, level_id, 'room')
    if R.len < ROOM_MIN:
        raise LevelError(f'{level_id}: the room is {R.len} columns wide; it needs at least {ROOM_MIN}')
    if not any(c == 'D' for row in R.rows for c in row):
        raise LevelError(f'{level_id}: the room has no D door out')
    if not 0 < L.exit < L.len or not any(row[L.exit] == 'K' for row in L.rows):
        raise LevelError(f'{level_id}: exit should be the column of a K hatch on the main map')
    if not any(c == 'K' for row in L.rows for x, c in enumerate(row) if x != L.exit):
        raise LevelError(f'{level_id}: there is no K hatch to go into the room by')
    L.room = R


def load(level_id):
    with open(os.path.join(paths.LEVELS, level_id + '.txt')) as f:
        return parse(f.read(), level_id)


def exists(level_id):
    return os.path.isfile(os.path.join(paths.LEVELS, level_id + '.txt'))
