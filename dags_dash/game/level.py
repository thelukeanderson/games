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
    O  a tørrfisk cannon: fires dried cod at Dag
    V  a vine box (looks like a gem box): bumped from below, a rowan vine grows to the sky
    A  cloud (solid), for sky gardens
    Z  a troll tunnel: press Down on it to take the secret shortcut in the `warp` setting
    E  the mouth of a hollow-log pipe, two side by side (EE); J its trunk below (JJ). A map has
       none or two pipes: Down on one takes Dag through to the other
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
a flooded room) and room_shore (as shore). Boss levels have no rooms.

Water: `water = <row>` floods every row from that one down (0 is a level entirely under
water), and `shore = <column>` is where the water ends, so a level can finish on dry land.
    m  jellyfish: bobs up and down in the water; it can't be stomped
    v  an arctic fox den: the fox pops out from time to time (never while Dag is right by it)
    w  winged lemming: hops along; a stomp knocks its wings off
    g  herring gull: follows Dag along the top of the screen, throwing sea urchins
    r R  will-o'-the-wisps circling a stone (r clockwise, R anticlockwise); leaves a stone (S)
    _  falling platform: drops soon after Dag lands on it, and comes back later
    t  troll switch: land on it and for ten seconds bricks (B) are gems and gems (C) are bricks
    b  balance lift: two b's on a row, 3 to 12 columns apart, hang on one rope

A sky garden: a `[sky]` map instead of a `[room]`, reached by climbing the vine from a V
box off the top of the screen. It needs a `D` gate out, `sky_exit` (the column Dag drops
back into the main map at); optional sky_start (default 2) and sky_theme (default meadow).

A secret exit: `secret = <level>` (a hidden level, see campaign.py) with a second flag pole in
the room or sky garden, at `secret_flag`, and a hut at `secret_hut`. Its pole stands on an S
on row 12, like the main one. The room still needs its ordinary door or gate.

A secret shortcut: a Z tunnel and `warp = <level>`, the first level of a later world.
"""
import os

from . import campaign, paths
from .consts import ROWS

ENTITIES = {'l': 'lemming', 's': 'snail', 'h': 'hedgehog', '*': 'mitten', '=': 'platform_h', '|': 'platform_v',
            'y': 'icicle', 'X': 'boss', 'j': 'spring', 'f': 'salmon', 'm': 'jelly', 'v': 'fox',
            'w': 'winglemming', 'g': 'gull', 'r': 'wisps', 'R': 'wisps_ccw', '_': 'platform_fall',
            'b': 'platform_pair', 't': 'switch'}
LEAVES = {'r': 'S', 'R': 'S'}       # entities that leave a tile behind them (the wisps' stone)
TILES = set('GBPMUSI?CLNHKD[]{}OVAZEJ ')
PAIR_GAP = (3, 12)  # how far apart the two planks of a balance lift may be, in columns
THEMES = ('meadow', 'cave', 'dusk', 'night', 'snow', 'gold')
INT_KEYS = ('time', 'start', 'checkpoint', 'flag', 'hut', 'arena', 'exit', 'room_start', 'water', 'shore',
            'room_water', 'room_shore', 'sky_start', 'sky_exit', 'secret_flag', 'secret_hut')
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
        self.room_shore = 0
        self.sky = False    # this map is a sky garden (only ever true of a level's second map)
        self.sky_start = 2
        self.sky_exit = 0
        self.sky_theme = 'meadow'
        self.secret = None  # the hidden level the secret exit opens
        self.secret_flag = 0
        self.secret_hut = 0
        self.warp = None    # where the Z troll tunnel leads

    def pairs(self):
        """The balance lifts: ((x1, y), (x2, y)) for each pair of b's."""
        return pairs_of(self.ents)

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
        elif k in ('name', 'theme', 'boss', 'room_theme', 'sky_theme', 'warp', 'secret'):
            setattr(L, k, v)
        else:
            raise LevelError(f'{level_id}: unknown setting {k!r}')
    for k in ('theme', 'room_theme', 'sky_theme'):
        if getattr(L, k) not in THEMES:
            raise LevelError(f'{level_id}: unknown {k} {getattr(L, k)!r}')
    if L.boss is not None:
        from .bosses import BOSSES
        if L.boss not in BOSSES:
            raise LevelError(f'{level_id}: unknown boss {L.boss!r} (one of {", ".join(BOSSES)})')
    r = next((i for i, ln in enumerate(lines) if ln.strip() == '[room]'), None)
    s = next((i for i, ln in enumerate(lines) if ln.strip() == '[sky]'), None)
    if r is not None and s is not None:
        raise LevelError(f'{level_id}: a level can have a [room] or a [sky], not both')
    if r is not None and r < m:
        raise LevelError(f'{level_id}: [room] must come after [map]')
    if s is not None and s < m:
        raise LevelError(f'{level_id}: [sky] must come after [map]')
    second = r if r is not None else s
    read_grid(L, lines[m + 1:second], level_id, 'map')
    if not L.boss and not 0 < L.flag < L.len:
        raise LevelError(f'{level_id}: the flag column is outside the map')
    if r is not None:
        read_room(L, lines[r + 1:], level_id)
    elif L.exit:
        raise LevelError(f'{level_id}: exit is set but there is no [room]')
    if s is not None:
        read_sky(L, lines[s + 1:], level_id)
    elif L.sky_exit:
        raise LevelError(f'{level_id}: sky_exit is set but there is no [sky]')
    read_secret(L, level_id)
    read_warp(L, level_id)
    return L


def read_secret(L, level_id):
    """The secret exit: a flag pole and hut inside the level's room or sky garden."""
    if not L.secret:
        if L.secret_flag or L.secret_hut:
            raise LevelError(f'{level_id}: secret_flag and secret_hut need secret = the level they open')
        return
    if L.secret not in campaign.SECRETS:
        raise LevelError(f'{level_id}: secret should be a hidden level (one of {", ".join(campaign.SECRETS)})')
    if level_id and campaign.SECRETS[L.secret].parent != level_id:
        raise LevelError(f'{level_id}: {L.secret} is found from {campaign.SECRETS[L.secret].parent}, not here')
    if not L.room:
        raise LevelError(f'{level_id}: a secret exit needs a [room] or a [sky] to hide in')
    if not 0 < L.secret_flag < L.secret_hut < L.room.len:
        raise LevelError(f'{level_id}: secret_flag and secret_hut should be columns of the room, the flag first')
    L.room.flag, L.room.hut = L.secret_flag, L.secret_hut


def read_warp(L, level_id):
    has_z = any(c == 'Z' for row in L.rows for c in row)
    if not has_z:
        if L.warp:
            raise LevelError(f'{level_id}: warp is set but there is no Z tunnel')
        return
    firsts = [w.levels[0] for w in campaign.WORLDS]
    if L.warp not in firsts:
        raise LevelError(f'{level_id}: a Z tunnel needs warp = the first level of a world (one of {", ".join(firsts)})')
    if level_id in campaign.ORDER and campaign.ORDER.index(L.warp) <= campaign.ORDER.index(level_id):
        raise LevelError(f'{level_id}: a shortcut must lead further on, not to {L.warp}')


def pairs_of(ents):
    rows = {}
    for kind, x, y in ents:
        if kind == 'platform_pair':
            rows.setdefault(y, []).append(x)
    out = []
    for y, xs in rows.items():
        xs.sort()
        if len(xs) % 2:
            return None
        for a, b in zip(xs[::2], xs[1::2]):
            if not PAIR_GAP[0] <= b - a <= PAIR_GAP[1]:
                return None
            out.append(((a, y), (b, y)))
    return out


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
                c = LEAVES.get(c, ' ')
            elif c not in TILES:
                raise LevelError(f'{level_id}: unknown {what} character {c!r} at column {x}, row {y}')
            row.append(c)
        L.rows.append(row)
    L.ents = sorted(ents, key=lambda e: (e[1], e[2]))
    if pairs_of(L.ents) is None:
        raise LevelError(f'{level_id}: the {what}\'s balance lifts (b) must come in pairs on a row, '
                         f'{PAIR_GAP[0]} to {PAIR_GAP[1]} columns apart')
    mouths = []
    for y, row in enumerate(L.rows):
        run = ''.join('E' if c == 'E' else ' ' for c in row).split()
        if any(len(m) != 2 for m in run):
            raise LevelError(f'{level_id}: a pipe\'s mouth is two E tiles side by side (row {y} of the {what})')
        mouths += run
    if len(mouths) not in (0, 2):
        raise LevelError(f'{level_id}: the {what} has {len(mouths)} pipes; pipes come in a linked pair')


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
    R.shore = L.room_shore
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


def read_sky(L, lines, level_id):
    """The sky garden: like a bonus room, but up a vine and out through a gate, dropping
    Dag back into the main map at sky_exit."""
    if L.boss:
        raise LevelError(f'{level_id}: boss levels cannot have a sky garden')
    R = Level()
    R.id, R.name, R.time = L.id, L.name, L.time
    R.theme = L.sky_theme
    R.start = L.sky_start
    R.sky = True
    read_grid(R, lines, level_id, 'sky')
    if R.len < ROOM_MIN:
        raise LevelError(f'{level_id}: the sky is {R.len} columns wide; it needs at least {ROOM_MIN}')
    if not any(c == 'D' for row in R.rows for c in row):
        raise LevelError(f'{level_id}: the sky has no D gate out')
    if not 0 < L.sky_exit < L.len:
        raise LevelError(f'{level_id}: sky_exit should be a column of the main map')
    if not any(c == 'V' for row in L.rows for c in row):
        raise LevelError(f'{level_id}: there is no V vine box to climb to the sky by')
    L.room = R


def load(level_id):
    with open(os.path.join(paths.LEVELS, level_id + '.txt')) as f:
        return parse(f.read(), level_id)


def exists(level_id):
    return os.path.isfile(os.path.join(paths.LEVELS, level_id + '.txt'))
