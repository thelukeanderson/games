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
    D  the bonus room's door out (two tiles tall): walk into it. On the main map, a door to press Up at
    O  a tørrfisk cannon: fires dried cod at Dag
    V  a vine box (looks like a gem box): bumped from below, a rowan vine grows to the sky
    A  cloud (solid), for sky gardens
    Z  a troll tunnel: press Down on it to take the secret shortcut in the `warp` setting
    E  the mouth of a hollow-log pipe, two side by side (EE); J its trunk below (JJ). A map has
       none or two pipes: Down on one takes Dag through to the other
    < >  a conveyor belt, carrying whatever stands on it left or right (a troll switch turns
       every belt round while its spell lasts)
    / \\  slopes up to the right and down to the right; put ground under them
    T  cracked rock: only the ram's horns break it, and a whole heap goes at once
    Q  a mouse hole: rock to everyone but a Dag shrunk by the trolls' brew
    ^  a warm wind: lifts Dag while he glides with the eagle cloak
    1 2 3  boxes that always hold the eagle cloak, the ram's horns and the trolls' brew
    [ ] { }  the top-left, top-right, left and right halves of a two-wide pillar
    ~  thin ice: it cracks while anyone stands on it, and soon gives way
    %  a snowdrift: Dag digs through it by running into it, jumping into it from below or
       stamping on it, and a kicked shell bursts it too
    W  a stash: looks like ground with a hairline crack; stamp on it and a power-up pops out
    F  a fake wall: looks like stone, but Dag walks straight through it (and then sees through it)

Bestefar, who teaches a move: `lesson = <column> <name>` stands him there (see lessons.py). Give one
line for each; nothing dangerous may be near him.

Once in every level, `surprise = <column> <name>` (see surprises.py).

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

Doors on the main map: `door = <column> <column>` says where the door in the first column leads, one line
for each way, and every door that is led to must lead somewhere too. A door with no line is a false one.

Walls that move: `wall = <column> up|down <row> <row> [frames]`, see walls.py.

Water: `water = <row>` floods every row from that one down (0 is a level entirely under
water), and `shore = <column>` is where the water ends, so a level can finish on dry land.
    m  jellyfish: bobs up and down in the water; it can't be stomped
    v  an arctic fox den: the fox pops out from time to time (never while Dag is right by it)
    w  winged lemming: hops along; a stomp knocks its wings off
    g  herring gull: follows Dag along the top of the screen, throwing sea urchins
    r R  will-o'-the-wisps circling a stone (r clockwise, R anticlockwise); leaves a stone (S)
    _  falling platform: drops soon after Dag lands on it, and comes back later
    t  troll switch: land on it and for ten seconds bricks (B) are gems and gems (C) are bricks
    p  a troll press (two tiles wide): hangs from what is above it and stamps down every so often
    !  a thunder drum: bumped, pounded or hit by a shell, it knocks out every enemy on the ground
    (  a rowan ring: through it, and its eight rowan berries (a) show for a while; all eight earn a
       power-up. One ring to a map
    i  a gjenganger: a ghost that follows Dag through walls, but only while his back is turned
    $  a music block: bounces whoever lands on it (hold jump to go higher), a note at a time
    z  Garm, a hound on a chain five tiles long: a ground pound on his post sets him free
    +  a stone-thrower: a troll that strolls by its post and lobs stones at Dag
    &  a powder keg: a stomp lights it, and it blows open bricks and cracked rock
    n  Bukken the goat, to ride (not to a giant's, on skis or in the cart)
    b  balance lift: two b's on a row, 3 to 12 columns apart, hang on one rope

The outer realms' own creatures (see creatures.py):
    e eel   c crab   d storm petrel   u thunder sheep   x moon hare   o moon calf   k clockwork troll   q kettle

The outer realms bend the rules, each with a setting of its own:
    current = <push>   water that carries Dag along (below 0 to the left)
    tide = <rows>      the water rises this many rows above `water`, and sinks again, over and over
    storm = yes        lightning strikes where Dag stands under open sky, after a warning
    gravity = <share>  how hard things fall: 1 as usual, 0.5 for great floating leaps

Levels that are played another way:
    fight = yes        one screen and no flag: over when no stone-thrower is left (the map's trolls, see trolls.py)
    skis = yes         Dag is on skis: slopes speed him up, Down tucks, Run in the air spins
    cart = yes         Dag rides a mine cart that never stops; he can only jump
    chase = <what>     an avalanche or a cavein follows him at chase_speed until near the flag

A sky garden: a `[sky]` map instead of a `[room]`, reached by climbing the vine from a V
box off the top of the screen. It needs a `D` gate out, `sky_exit` (the column Dag drops
back into the main map at); optional sky_start (default 2) and sky_theme (default meadow).

A secret exit: `secret = <level>` (a hidden level, see campaign.py) with a second flag pole in
the room or sky garden, at `secret_flag`, and a hut at `secret_hut`. Its pole stands on an S
on row 12, like the main one. The room still needs its ordinary door or gate.

A secret shortcut: a Z tunnel and `warp = <level>`, the first level of a later world.

A tower: `floors = <n>` (2 to 8) stacks n screens of fifteen rows, written top floor first, so the
map has 15 x n rows. Dag starts on the bottom floor; climbing off the top of a floor takes him
to the one above, and falling off the bottom of one drops him into the one below (only off the
bottom floor is it a fall to his doom). The flag is on the top floor. A tower has no
checkpoint, room, sky garden, water, boss, skis, cart or chase. `backwards = yes` turns a level
round: Dag starts at the right and runs left, to a flag with its hut on the left of it.

`scroll = <speed>` (0.3 to 2) moves the screen on by itself, that many units a frame, until the
end of the map: Dag cannot fall behind it, and a wall that pushes him off the left edge squashes
him. `flood = <column> <row>`: once Dag passes the column, water rises from below the screen
until it is up to that row (from 2 to 13); a flooding level has no other water.
"""
import os

from . import campaign, lessons, paths
from .consts import ROWS, SOLID

ENTITIES = {'l': 'lemming', 's': 'snail', 'h': 'hedgehog', '*': 'mitten', '=': 'platform_h', '|': 'platform_v',
            'y': 'icicle', 'X': 'boss', 'j': 'spring', 'f': 'salmon', 'm': 'jelly', 'v': 'fox',
            'w': 'winglemming', 'g': 'gull', 'r': 'wisps', 'R': 'wisps_ccw', '_': 'platform_fall',
            'b': 'platform_pair', 't': 'switch', 'p': 'press',
            'e': 'eel', 'c': 'crab', 'd': 'petrel', 'u': 'sheep', 'x': 'hare', 'o': 'calf', 'k': 'clock', 'q': 'kettle',
            '(': 'ring', 'a': 'rowan', 'i': 'shade', 'z': 'garm', '&': 'keg', 'n': 'goat', '+': 'thrower'}
LEAVES = {'r': 'S', 'R': 'S'}       # entities that leave a tile behind them (the wisps' stone)
TILES = set('GBPMUSI?CLNHKD[]{}OVAZEJ<>QT123^/\\~%WF!$ ')
PAIR_GAP = (3, 12)  # how far apart the two planks of a balance lift may be, in columns
THEMES = ('meadow', 'cave', 'dusk', 'night', 'snow', 'gold', 'deep', 'storm', 'moon', 'work', 'church')
INT_KEYS = ('time', 'start', 'checkpoint', 'flag', 'hut', 'arena', 'exit', 'room_start', 'water', 'shore',
            'room_water', 'room_shore', 'sky_start', 'sky_exit', 'secret_flag', 'secret_hut', 'floors')
FLOAT_KEYS = {'scroll': (0.3, 2), 'wind': (-2, 2), 'current': (-0.9, 0.9), 'tide': (0, 8), 'gravity': (0.35, 1), 'chase_speed': (0.5, 4.5)}     # and how far each may go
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
        self.current = 0.0  # how the water pushes Dag sideways
        self.tide = 0.0     # how many rows the water rises above `water`, and back
        self.gravity = 1.0  # how hard things fall
        self.storm = False  # lightning
        self.skis = False   # Dag is on skis all the way
        self.fight = False  # over when the last stone-thrower is knocked out
        self.cart = False   # Dag rides a mine cart all the way
        self.chase = None   # what comes after him: see moves.Chase
        self.chase_speed = 2.0
        self.surprise = None    # (column, name): see surprises.py
        self.doors = {}     # column -> the column its door leads to (main map only)
        self.walls = []     # (column, 'up' or 'down', row, row, frames): see walls.py
        self.lessons = []   # (column, name): where Bestefar stands, and what he teaches
        self.floors = 1     # a tower's floors, each a screen tall
        self.storeys = []   # a tower's floors as Levels of their own, the bottom one first
        self.backwards = False  # run right to left, to a flag on the left
        self.scroll = 0.0   # the screen moves on by itself this fast
        self.flood = None   # (column, row): past the column, water rises to the row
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
        if k in INT_KEYS or k in FLOAT_KEYS:
            try:
                setattr(L, k, int(v) if k in INT_KEYS else float(v))
            except ValueError:
                raise LevelError(f'{level_id}: {k} should be a number, not {v!r}') from None
            if k in FLOAT_KEYS and not FLOAT_KEYS[k][0] <= getattr(L, k) <= FLOAT_KEYS[k][1]:
                raise LevelError(f'{level_id}: {k} should be from {FLOAT_KEYS[k][0]} to {FLOAT_KEYS[k][1]}')
        elif k == 'lesson':
            col, _, name = v.partition(' ')
            if not col.isdigit() or name.strip() not in lessons.LESSONS:
                raise LevelError(f'{level_id}: lesson should be a column and one of {", ".join(lessons.LESSONS)}, not {v!r}')
            L.lessons.append((int(col), name.strip()))
        elif k == 'door':
            a, _, b = v.partition(' ')
            if not (a.isdigit() and b.strip().isdigit()) or int(a) in L.doors:
                raise LevelError(f'{level_id}: door should be a column and the column it leads to, once for each door, not {v!r}')
            L.doors[int(a)] = int(b)
        elif k == 'wall':
            w = v.split()
            if len(w) not in (4, 5) or w[1] not in ('up', 'down') or not all(n.isdigit() for n in w[:1] + w[2:]) or not all(2 <= int(r) <= 13 for r in w[2:4]):
                raise LevelError(f'{level_id}: wall should be a column, up or down, two rows from 2 to 13 and perhaps a start, not {v!r}')
            L.walls.append((int(w[0]), w[1], int(w[2]), int(w[3]), int(w[4]) if len(w) == 5 else 0))
        elif k == 'surprise':
            from .surprises import SURPRISES
            col, _, name = v.partition(' ')
            if not col.isdigit() or name.strip() not in SURPRISES:
                raise LevelError(f'{level_id}: surprise should be a column and the name of one, not {v!r}')
            L.surprise = (int(col), name.strip())
        elif k in ('dark', 'storm', 'skis', 'cart', 'backwards', 'fight'):
            setattr(L, k, v.lower() in ('yes', 'true', '1'))
        elif k == 'flood':
            col, _, row = v.partition(' ')
            if not (col.isdigit() and row.strip().isdigit() and 2 <= int(row) <= 13):
                raise LevelError(f'{level_id}: flood should be a column and a row from 2 to 13, not {v!r}')
            L.flood = (int(col), int(row))
        elif k == 'chase':
            from .moves import Chase
            if v not in Chase.KINDS:
                raise LevelError(f'{level_id}: chase should be one of {", ".join(Chase.KINDS)}, not {v!r}')
            L.chase = v
        elif k in ('name', 'theme', 'boss', 'room_theme', 'sky_theme', 'warp', 'secret'):
            setattr(L, k, v)
        else:
            raise LevelError(f'{level_id}: unknown setting {k!r}')
    if L.flood:
        if L.water is not None or L.boss:
            raise LevelError(f'{level_id}: a flooding level has no other water and no boss')
        L.water = ROWS          # just under the screen, until the flood comes
    if L.scroll and (L.boss or L.backwards or L.skis or L.cart or L.chase or L.floors > 1):
        raise LevelError(f'{level_id}: a level that scrolls by itself has no boss, chase, skis, cart, floors or backwards')
    if L.backwards and (L.skis or L.cart or L.chase or L.boss):
        raise LevelError(f'{level_id}: a backwards level has no skis, cart, chase or boss')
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
    if (L.current or L.tide) and L.water is None:
        raise LevelError(f'{level_id}: a current or a tide needs water')
    second = r if r is not None else s
    if not 1 <= L.floors <= 8:
        raise LevelError(f'{level_id}: floors should be from 1 to 8')
    read_grid(L, lines[m + 1:second], level_id, 'map', ROWS * L.floors)
    if L.floors > 1:
        stack(L, level_id, r if r is not None else s)
    if L.walls and (L.floors > 1 or any(not 0 < x < L.len - 2 or L.rows[12][x] in SOLID for x, *_ in L.walls)):
        raise LevelError(f'{level_id}: a wall that moves needs open room on the map, and no tower')
    for a, b in L.doors.items():
        if L.floors > 1 or any(not 0 < x < L.len or not any(row[x] == 'D' for row in L.rows) for x in (a, b)) or b not in L.doors:
            raise LevelError(f'{level_id}: door {a} {b} needs a D door at each end, the far one leading somewhere too')
    if any(not 0 < x < L.len for x, _ in L.lessons):
        raise LevelError(f'{level_id}: a lesson is outside the map')
    if L.fight and not any(kind == 'thrower' for kind, _, _ in L.ents):
        raise LevelError(f'{level_id}: a fight needs a stone-thrower (+)')
    if not L.boss and not L.fight and not 0 < L.flag < L.len:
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
    firsts = campaign.FIRSTS
    if L.warp not in firsts:
        raise LevelError(f'{level_id}: a Z tunnel needs warp = the first level of a world (one of {", ".join(firsts)})')
    if level_id and campaign.TUNNELS.get(level_id) != L.warp:
        raise LevelError(f'{level_id}: the map (campaign.TUNNELS) has no tunnel from here to {L.warp}')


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


def stack(L, level_id, extra):
    """A tower: its floors as Levels of their own, the bottom one first. Only the top one has
    the flag; only the bottom one has the lessons and the surprise."""
    import copy
    if extra is not None or L.boss or L.skis or L.cart or L.chase or L.water is not None or L.checkpoint or L.backwards:
        raise LevelError(f'{level_id}: a tower has no room, sky, boss, skis, cart, chase, water, checkpoint or backwards')
    n = L.floors
    for i in range(n):
        top = (n - 1 - i) * ROWS
        F = copy.copy(L)
        F.rows = L.rows[top:top + ROWS]
        F.ents = [(k, x, y - top) for k, x, y in L.ents if top <= y < top + ROWS]
        F.floors, F.storeys = 1, []
        if i < n - 1:
            F.flag = F.hut = 0
        if i:
            F.lessons, F.surprise = [], None
        L.storeys.append(F)


def read_grid(L, lines, level_id, what, want=ROWS):
    grid = [ln.rstrip('\n') for ln in lines if ln.strip()]
    if len(grid) != want:
        raise LevelError(f'{level_id}: the {what} has {len(grid)} rows, not {want}')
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
