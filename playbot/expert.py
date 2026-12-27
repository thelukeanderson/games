"""The expert: looks ahead perfectly, so it answers what CAN be done, not what is easy.

A level is played as a string of errands (a mitten, down the hatch, the flag), each found with a
best-first search over real play: from the most promising moment so far, try holding each sensible
set of buttons for a few frames, keep what is new. Giants are fought with a beam of many tries.
Everything is decided by the seed, so the same search gives the same run.
"""
import heapq
import random

from . import checks, dagsdash as D
from .dagsdash import DOWN, JUMP, LEFT, RIGHT, RUN, T, UP
from game import levelcheck
from game.consts import SOLID

NOWHERE = 4000.0         # as far as it gets: no way known from here
WAIT = 40
LIVED = 4
CHUNK = 8               # frames a choice is held
HURT = 400              # frames of detour a blow is worth to the expert
STROKE = 13             # frames to swim a tile
CEILING = 500           # frames held against a jump there seems to be no room for
SWERVE = 60             # frames more for a mitten he can only pass by in the air
DOOR = 60               # frames to go through a door
RUN_UP = 3              # columns further than levelcheck allows, for a jump at full speed
GREED = 1.6             # above 1 it settles for a good run instead of proving the best one


# when nothing is found: hurry on without looking for the best way; then bigger steps, for a long wait; then finer steps, for the tightest jumps
AGAIN = ((CHUNK, 5, 1), (2 * CHUNK, 2, 1), (CHUNK // 2, 2, 2), (CHUNK // 2, 6, 2), (CHUNK, 4.5, 2))


def open_to(L, x, way, top, y):
    """The last column that way before one that is walled off all the way from his feet to as high as he jumps."""
    for c in range(x + way, x + way * int(8 / L.gravity + 3 + RUN_UP), way):
        if not 0 <= c < L.len or all(L.rows[r][c] in D.SOLID and L.rows[r][c] not in 'B%TQ' for r in range(top, y + 1)):
            return c - way
    return c


def clears(L):
    """clear(x, y, x2, y2, top): is there room for a jump from one tile to another, no higher than row `top`?
    Along the ground, up, across, down, and along again. (levelcheck, which this grew out of, looks at no
    ceilings, and only at walls that close a whole column.)"""
    solid = [[c in D.SOLID and c not in '%/\\' for c in r] for r in L.rows]
    before = []             # how many solid tiles there are before each column of a row
    for r in solid:
        n = [0]
        for c in r:
            n.append(n[-1] + c)
        before.append(n)
    roof = [[0] * L.len for _ in solid]         # how high it is open above each tile
    for x in range(L.len):
        y0 = 0
        for y in range(len(solid)):
            if solid[y][x]:
                y0 = y + 1
            roof[y][x] = y0

    def climb(x, y, x2, row):
        """The columns from x towards x2 where he can walk to and get up to a row."""
        way = 1 if x2 >= x else -1
        best = None
        for c in range(x, x2 + way, way):
            if solid[y][c]:
                break
            if roof[y][c] <= row:
                best = c
        return best

    def clear(x, y, x2, y2, top):
        for row in range(min(y, y2), top - 1, -1):
            a = climb(x, y, x2, row)
            if a is None:
                continue
            b = climb(x2, y2, x, row)
            if b is None:
                continue
            lo, hi = min(a, b), max(a, b)
            if (b - a) * (x2 - x) <= 0 or before[row][hi + 1] == before[row][lo]:
                return True
        return False
    return clear


BOARDING = 60           # frames more it takes to hop onto a springboard and be thrown up, than to jump
_ways = {}


def ways(L):
    """(every tile he can stand on, {tile: [(a tile he can come from, frames)]}) of a map. Kept: it takes a while."""
    key = id(L)
    if key not in _ways or _ways[key][0] is not L:
        if len(_ways) > 40:
            _ways.clear()
        _ways[key] = L, _find_ways(L)
    return _ways[key][1]


def _find_ways(L):
    stand, clear = levelcheck.standable(L), clears(L)
    high = levelcheck.jump_height(L)
    springs = levelcheck.spring_cells(L)
    far_jump = 1 / L.gravity
    quick = 3 if L.skis else 1 if L.cart else 0
    cells = [(x, y) for x in range(L.len) for y in range(len(L.rows) - 1) if stand(x, y)]
    there = set(cells)
    back = {c: [] for c in cells}
    sill = {x: max(y for y, r in enumerate(L.rows) if r[x] == 'D') for ab in L.doors.items() for x in ab}
    for a, b in L.doors.items():
        if (b, sill[b]) in there and (a, sill[a]) in there:
            back[b, sill[b]].append(((a, sill[a]), DOOR))
    for x, y in cells:
        if levelcheck.wet(L, x, y):
            # swimming: a tile at a time, any way that is open
            for x2, y2 in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if (x2, y2) in there and levelcheck.wet(L, x2, y2):
                    back[x2, y2].append(((x, y), STROKE))
            if levelcheck.wet(L, x, y - 1):
                continue            # only from the surface can he hop out
        boost = 4 if (x, y) in springs else 0
        top = max(0, y - high - boost)
        left, right = (open_to(L, x, way, top, y) for way in (-1, 1))
        for y2 in range(top, len(L.rows) - 1):
            rise = y - y2
            reach = 4 if rise >= high - 1 + boost else 5 if rise > 0 else 5 + min(2, -rise // 2)
            reach = int((reach + quick) * far_jump)
            for x2 in range(max(left, x - reach - RUN_UP), min(right, x + reach + RUN_UP) + 1):
                if (x2, y2) in there and not (levelcheck.wet(L, x2, y2) and levelcheck.wet(L, x2, y2 - 1)):     # (water stops a fall: from there he swims)
                    cost = 40 if abs(x2 - x) > reach else 0     # only with a run-up: not the first thing to try
                    if rise > high:
                        cost += BOARDING
                    if not clear(x, y, x2, y2, top):
                        cost += CEILING
                    back[x2, y2].append(((x, y), cost + max(abs(x2 - x) * T / D.RUN_SPEED, 14 + 6 * rise if rise > 0 else 6 * abs(rise))))
    return cells, back


class Field:
    """How many frames, roughly, from anywhere on a map to a goal: over the tiles he can stand on."""

    def __init__(self, L, near, map=None):
        """near(x, y) -> frames from that tile to the goal, or None if the goal is not in reach of it.
        map: the same level with other tiles in it (under a troll switch's spell)."""
        self.L = L
        cells, back = ways(map or L)
        self.dist, q = {}, []
        for c in cells:
            d = near(*c)
            if d is not None:
                heapq.heappush(q, (d, c))
        while q:
            d, c = heapq.heappop(q)
            if c in self.dist:
                continue
            self.dist[c] = d
            for c2, cost in back[c]:
                if c2 not in self.dist:
                    heapq.heappush(q, (d + cost, c2))
        self.columns = {}
        for (x, y), d in self.dist.items():
            self.columns.setdefault(x, []).append((y, d))

    def __call__(self, w):
        if w.whole is not self.L if w.storeys else w.L is not self.L:
            return NOWHERE           # on the other map
        P, y0 = w.P, D.height(w)
        tx, ty = int((P.x + P.w / 2) // T), int((y0 + P.h - 1) // T)
        best, low = None, 2 if P.on else .5         # (going up is no way back, in a jump)
        if self.L.water is not None and w.in_water(P):
            for x in range(tx - 1, tx + 2):
                for y, d in self.columns.get(x, ()):
                    if abs(y - ty) <= 1:
                        d += (abs(P.x + P.w / 2 - x * T - T / 2) + abs(y0 + P.h / 2 - y * T - T / 2)) * STROKE / T
                        best = d if best is None else min(best, d)
            if best is not None:
                return best
            low = 0                 # high water, over what is dry land on the map: it carries him
        if P.on:                    # his own tile knows best: one close by may be behind a wall
            y = int((y0 + P.h + 1) // T) - 1
            for x in (tx - 1, tx, tx + 1):
                if (x, y) in self.dist:
                    d = self.dist[x, y] + abs(P.x + P.w / 2 - x * T - T / 2) / D.RUN_SPEED
                    best = d if best is None else min(best, d)
            if best is not None:
                return best
        wide = 3 if P.on else 9     # in the middle of a long jump: what he may still come down on
        for x in range(tx - wide, tx + wide + 1):
            for y, d in self.columns.get(x, ()):
                if y >= ty:
                    under = y - max(ty, self.L.water) if levelcheck.wet(self.L, x, y) else 0     # he falls to the water, and swims from there
                    d += abs(P.x + P.w / 2 - x * T - T / 2) / D.RUN_SPEED + (y - ty) * low + max(0, under) * STROKE
                    if best is None or d < best:
                        best = d
        if best is None:            # no way known: towards the nearest place that has one, all the same
            return NOWHERE + min((abs(P.x - x * T) / D.RUN_SPEED for x in self.columns), default=0)
        return best


    def ahead(self, w):
        """Which way the way on leads from here: 1 to the right, -1 to the left, 0 up, down or unknown."""
        x, y = int((w.P.x + w.P.w / 2) // T), int((D.height(w) + w.P.h + 1) // T) - 1
        here = min(((d, cx) for cx in (x, x - 1, x + 1) for cy, d in self.columns.get(cx, ()) if cy == y), default=None)
        if here is None:
            return 0
        sides = [min((d for k in (1, 2) for cy, d in self.columns.get(x + k * s, ()) if cy == y), default=NOWHERE) for s in (-1, 1)]
        return 0 if min(sides) >= here[0] + 30 or sides[0] == sides[1] else 1 if sides[1] < sides[0] else -1

    def knows(self, w):
        """Is there a way from the very tiles he stands on?"""
        P, y = w.P, int((D.height(w) + w.P.h + 1) // T) - 1
        return any((x, y) in self.dist for x in range(int(P.x // T), int((P.x + P.w - 0.01) // T) + 1))


_spells = {}


def under_spell(L):
    if id(L) not in _spells or _spells[id(L)][0] is not L:
        _spells[id(L)] = L, levelcheck.switched(L)
    return _spells[id(L)][1]


class Spells:
    """A Field for a level with troll switches: some ways are only there while a switch's spell lasts."""

    def __init__(self, L, near):
        self.L = L
        self.plain = Field(L, near)
        self.under = Field(L, near, under_spell(L))
        self.ways = []          # (a Field to a switch, how far it is from there under the spell)
        for kind, x, y in L.ents:
            on = min((self.under.dist[x2, y] for x2 in (x - 1, x, x + 1) if (x2, y) in self.under.dist), default=None)
            if kind == 'switch' and on is not None:
                self.ways.append((Field(L, lambda cx, cy, x=x, y=y: abs(cx - x) * 6 if abs(cx - x) <= 1 and cy == y else None), on + 30))

    def __call__(self, w):
        plain = self.plain(w)
        if w.L is not self.L:
            return plain
        if w.switch_t > 0:
            return min(plain, self.under(w))
        return min([plain] + [to(w) + on for to, on in self.ways])

    def ahead(self, w):
        return self.plain.ahead(w)

    def knows(self, w):
        return self.plain.knows(w) or w.switch_t > 0 and self.under.knows(w) or any(to.knows(w) for to, _ in self.ways)


def field(L, near):
    return (Spells if any(e[0] == 'switch' for e in L.ents) else Field)(L, near)


class Errand:
    """Something to get done: done(w), and far(w), a guess at the frames still needed."""

    def __init__(self, name, done, far, extra=(), race=False):
        self.name, self.done, self.far, self.extra = name, done, far, extra
        self.race = race        # worth looking for a faster way, not only the first one found


def to_flag(L, secret=None):
    """secret: the column of the second flag, when L is the room it stands in."""
    if L.fight:
        return to_last_thrower(L)
    flag = secret or L.flag
    way = -1 if L.backwards else 1
    return Errand('secret flag' if secret else 'flag', D.finished,
                  field(L, lambda x, y: 0 if (x - flag) * way >= -1 and y < D.ROWS else None), doing(L), race=True)


def doing(L):
    """What else a level needs besides running and jumping."""
    return ((UP,) if L.doors else ()) + ((DOWN, 0) if L.water is not None else ())


def to_last_thrower(L):
    """A level without a flag: it is over when the last stone-thrower is knocked out."""
    ways = {}
    for kind, x, y in L.ents:
        if kind == 'thrower':
            ways[x, y] = field(L, lambda cx, cy, x=x, y=y: abs(cx - x) * 6 + 6 * abs(cy - y) if abs(cx - x) <= 2 and -4 <= cy - y <= 1 else None)

    def far(w):
        left = [e for e in w.enemies if e.type == 'thrower' and e.state != 'flip' and not e.dead]
        # each belongs to the nearest place one started from
        return min((min(ways.items(), key=lambda f: abs(f[0][0] * T - e.x) + abs(f[0][1] * T - e.y))[1](w) for e in left), default=0) + 1500 * len(left)
    return Errand('last thrower', D.finished, far)


def to_mitten(L, idx, x, y):
    high = levelcheck.jump_height(L)

    def near(cx, cy):
        if abs(cx - x) <= 2 and cy - high <= y <= cy + 1:
            return abs(cx - x) * 6 + 12 * max(0, cy - y)
        if abs(cx - x) <= 4 and cy - high <= y <= cy + 3:
            return SWERVE + abs(cx - x) * 6         # out over a pit and back, or under what he stands on
        return None
    to = field(L, near)

    def done(w):
        """He has it, and is safe with it: one snatched on the way down a pit is no use."""
        P = w.P
        return idx in w.mittens_found and bool(P.on or P.riding or P.climb or w.in_water(P))
    return Errand(f'mitten {idx + 1}', done, lambda w: 0 if idx in w.mittens_found else to(w), doing(L))


def mittens(L):
    """Where the mittens of a map are, in the order the game numbers them."""
    maps = [(F, (len(L.storeys) - 1 - n) * D.ROWS) for n, F in enumerate(L.storeys)] or [(L, 0)]
    return [(x, y + down) for F, down in maps for kind, x, y in F.ents if kind == 'mitten']


def tiles(L, ch):
    return [(x, y) for y, r in enumerate(L.rows) for x, c in enumerate(r) if c == ch]


def hatches(L):
    """The hatches that lead down (not the one he comes back up by)."""
    return [(x, y) for x, y in tiles(L, 'K') if x != L.exit]


def way_in(L):
    """The errands that take Dag into the bonus room or the sky garden."""
    out = []
    if L.room and L.room.sky:
        x, y = tiles(L, 'V')[0]
        out.append(Errand('vine box', lambda w: bool(w.vines), field(L, lambda cx, cy: abs(cx - x) * 6 if abs(cx - x) <= 1 and y + 2 <= cy <= y + 5 else None)))
        onto = field(L, lambda cx, cy: 0 if (cx, cy) == (x, y - 1) else None)
        out.append(Errand('up the vine', lambda w: w.area == 'room' and not w.trans,
                          lambda w: 0 if w.area == 'room' else max(0, w.P.y) if w.P.climb else 250 + onto(w), (UP, UP | JUMP)))
    elif L.room:
        x, y = hatches(L)[0]
        onto = field(L, lambda cx, cy: 0 if (cx, cy) == (x, y - 1) else None)
        out.append(Errand('down the hatch', lambda w: w.area == 'room' and not w.trans, lambda w: 0 if w.trans or w.area == 'room' else onto(w), (DOWN,)))
    return out


def through_the_wall(L):
    """Bricks at the foot of a wall are broken by kicking a snail's shell at them: the errand for each, where there is a snail."""
    return [with_a_shell(x, y) for x, y in bricks_to_kick(L)]


def bricks_to_kick(L):
    foot = D.ROWS - 3
    if not any(kind == 'snail' for kind, _, _ in L.ents):
        return []
    return [(x, y) for x, y in tiles(L, 'B') if y == foot and L.rows[y - 1][x] in SOLID and L.rows[y + 1][x] in SOLID]


def with_a_shell(x, y):
    def far(w):
        out = NOWHERE
        for e in w.enemies:
            if e.type != 'snail' or e.dead or e.state not in ('walk', 'shell', 'kicked'):
                continue
            side = 1 if x * T > e.x else -1                 # which way it has to go
            flight = abs(x * T - e.x) / 3.6
            if e.state == 'kicked':
                out = min(out, flight if e.vx * side > 0 else 400 + flight)
            else:                                           # stomp it first; then touch it from the side away from the wall
                at = e.x - side * T if e.state == 'shell' else e.x
                out = min(out, flight + abs(w.P.x - at) / D.RUN_SPEED + (30 if e.state == 'shell' else 120))
        return out
    return Errand('a shell through the wall', lambda w: w.rows[y][x] != 'B', far)


def way_out(R):
    doors = tiles(R, 'D')
    x, y = max(doors, key=lambda c: c[1])
    to_door = field(R, lambda cx, cy: abs(cx - x) * 6 if abs(cx - x) <= 1 and cy <= y else None)
    return Errand('out again', lambda w: w.area == 'main' and not w.trans, lambda w: 0 if w.trans or w.area == 'main' else to_door(w))


def tour(L, what='flag'):
    """The errands for a whole level. what: 'flag', 'mittens' (all of them, then the flag), 'secret' or 'tunnel'."""
    if what == 'secret':
        return way_in(L) + through_the_wall(L.room) + [to_flag(L.room, L.secret_flag)]
    if what == 'tunnel':
        x, y = tiles(L, 'Z')[0]
        return [Errand('troll tunnel', lambda w: w.warping or w.result == 'warp', field(L, lambda cx, cy: 0 if (cx, cy) == (x, y - 1) else None), (*doing(L), DOWN))]
    out = []
    if what == 'mittens':
        spots = mittens(L)
        todo = [(-y if L.storeys else x, 'm', i, (x, y)) for i, (x, y) in enumerate(spots)]      # (a tower is climbed)
        inside = mittens(L.room) if L.room else []
        if inside:
            todo.append(((tiles(L, 'V') or hatches(L))[0][0], 'r', 0, (0, 0)))
        for _, kind, i, at in sorted(todo, reverse=L.backwards):
            if kind == 'm':
                out.append(to_mitten(L, i, *at))
            else:
                out += way_in(L) + [to_mitten(L.room, len(spots) + n, rx, ry) for n, (rx, ry) in enumerate(inside)] + [way_out(L.room)]
    return out + [to_flag(L)]


def ledges(L, x, y):
    """The places around a mitten to set off from, to snatch it out of the air: a tile of each, the nearest first."""
    stand = levelcheck.standable(L)
    near = sorted((abs(cx - x) + abs(cy - y), cx, cy) for cx in range(x - 7, x + 8) for cy in range(max(0, y - 4), min(len(L.rows) - 1, y + 5)) if stand(cx, cy))
    out = []
    for _, cx, cy in near:
        if not any(cy == b and all(stand(c, cy) for c in range(min(a, cx), max(a, cx))) for a, b in out):
            out.append((cx, cy))
    return out[:4]


def alone(L, idx, budget=6000, stages=12, mishaps=None, **start):
    """One mitten and nothing else, for one that was missed on a tour. Returns (how, the last Found): 'safe', 'a life'
    (he can touch it, but no way was found to live on; the game lets him keep it) or None."""
    w = D.start(L, **start)
    L = w.whole
    spots = mittens(L)
    if idx < len(spots):
        M, (x, y), first = L, spots[idx], []
    else:
        M, (x, y), first = L.room, mittens(L.room)[idx - len(spots)], way_in(L)
    if M is L and not L.storeys:
        foot = D.ROWS - 3
        first = [with_a_shell(bx, foot) for bx, _ in bricks_to_kick(L) if abs(bx - x) <= 10 and abs(y - foot) <= 1]
    spans = []
    for errand in [*first, to_mitten(M, idx, x, y)]:
        got = seek(w, errand, spans, budget, mishaps=mishaps)
        if not got.ok:
            got = by_stages(w, errand, spans, mishaps, stages, got)
        if not got.ok:
            if errand.name[:6] != 'mitten':
                if errand.name == 'a shell through the wall':
                    continue            # perhaps there is another way
                return None, got
            break
        w, spans = got.w, got.spans
    if got.ok:
        return 'safe', got
    # nobody lives to tell: can it be touched at all?
    straight = Errand('snatch', lambda v: idx in v.mittens_found,
                      lambda v: abs(v.P.x + v.P.w / 2 - (x + .5) * T) / D.RUN_SPEED + abs(D.height(v) + v.P.h / 2 - (y + .5) * T) / 4, doing(M))
    for cx, cy in ledges(M, x, y):
        there = seek(w, Errand('ledge', lambda v: bool(v.P.on) and abs(v.P.x + v.P.w / 2 - (cx + .5) * T) < T and int((D.height(v) + v.P.h + 1) // T) - 1 == cy,
                               field(M, lambda a, b: 0 if (a, b) == (cx, cy) else None), doing(M)), spans, budget, mishaps=mishaps)
        for chunk in (CHUNK, 3) if there.ok else ():
            touched = seek(there.w, straight, there.spans, budget, chunk, mishaps=mishaps)
            if touched.ok:
                return 'a life', touched
    return None, got


def holds(w, was, mask, CHUNK=CHUNK):
    """What to hold for one choice. A jump from the ground needs the button let go of first."""
    if mask & JUMP and was & JUMP and (w.P.on or w.P.riding or w.in_water(w.P)) or mask & UP and was & UP and w.L.doors:
        return [[mask & ~(JUMP | UP), 1], [mask, CHUNK - 1]]
    return [[mask, CHUNK]]


def moment(w, clock=40):
    """Two moments that look the same here, within this many frames, are taken for the same."""
    P = w.P
    return (w.area, w.switch_t > 0, w.trans, w.trans_t // 4, P.x // 6, P.y // 8, round(P.vx), round(P.vy / 2), P.on, P.size, P.form, P.climb, bool(P.goat),
            w.frame // clock, len(w.vines), w.storey, len(w.mittens_found), sum(e.dead or e.state == 'flip' for e in w.enemies if e.type == 'thrower') if w.L.fight else 0)


def unroll(chain):
    """The holds that led to a moment, first to last."""
    out = []
    while chain:
        hold, chain = chain
        out.append(hold)
    return [list(s) for hold in reversed(out) for s in hold]


class Found:
    """How a search ended: the world and the buttons at the goal, or (not ok) at the nearest it came."""

    def __init__(self, w, spans, tried, ok, name, far=0.0):
        self.w, self.spans, self.tried, self.ok, self.name, self.far = w, spans, tried, ok, name, far


def seek(w, errand, spans=(), budget=6000, chunk=CHUNK, greed=GREED, mishaps=None):
    """The buttons that get one errand done from here. What breaks the game goes in mishaps, and the search goes on."""
    way = RIGHT if w.way > 0 else LEFT
    back = LEFT if w.way > 0 else RIGHT
    masks = [way | RUN, way | RUN | JUMP, way, way | JUMP, 0, JUMP, back | RUN, back | RUN | JUMP, *errand.extra]
    begun, hurt0 = w.frame, len(w.hits)
    was = spans[-1][0] if spans else 0
    n = 0
    heap = [(greed * errand.far(w), n, w, was, None, None)]     # a chain is (hold, its parent); the last is where it stands: see safe()
    clock = 40 if greed < 5 else 160        # in a hurry, the same place a little later is nothing new
    seen, tried = {moment(w, clock)}, 0
    nearest = ((errand.far(w), -w.P.x * w.way), w, None)      # (where no way is known, further on is nearer)

    def safe(here):
        """Somewhere to go on from: only when he was still alive a few choices later. here: (how near, world, chain, where from)."""
        nonlocal nearest
        for _ in range(LIVED):
            here = here and here[3]
        if here and here[0] < nearest[0] and (here[1].P.on or here[1].P.riding or here[1].P.climb or here[1].in_water(here[1].P)):
            nearest = here[:3]
    while heap and tried < budget:
        _, _, v, was, chain, place = heapq.heappop(heap)
        if errand.done(v):
            return Found(v, list(spans) + unroll(chain), tried, True, errand.name)
        for mask in masks + [None] * bool(v.P.on or v.P.riding):
            u = D.twin(v)
            hold = holds(u, was, mask, chunk) if mask is not None else [[0, WAIT]]       # for a wall to rise, or a lift to come
            last, held, over = was, [], False       # held: what was really held, so that a replay is the same run
            tried += 1
            try:
                for m, frames in hold:
                    held.append([m, 0])
                    while held[-1][1] < frames and not over and not u.trans:
                        held[-1][1] += 1
                        D.step(u, m, last)
                        last = m
                        over = errand.done(u) or not D.alive(u) or bool(u.result)
                held.append([0, 0])
                while u.trans and not errand.done(u) and not u.result and D.alive(u) and held[-1][1] < 200:
                    held[-1][1] += 1
                    D.step(u, 0, last)      # on the way through a door: nothing to decide
                    last = 0
            except Exception as e:
                if mishaps is not None:
                    mishaps.append(checks.mishap(e, u, list(spans) + unroll(chain) + held))
                continue
            hold = [h for h in held if h[1]]
            if not D.alive(u) or u.result and not errand.done(u):
                continue
            key = moment(u, clock)
            if key in seen and not errand.done(u):
                continue
            seen.add(key)
            if errand.done(u) and not errand.race:
                return Found(u, list(spans) + unroll((hold, chain)), tried, True, errand.name)
            far = 0 if errand.done(u) else errand.far(u)
            here = (far, -u.P.x * u.way), u, (hold, chain), place
            safe(here)
            n += 1
            g = u.frame - begun + HURT * (len(u.hits) - hurt0)
            heapq.heappush(heap, (g + greed * far, n, u, last, (hold, chain), here))
    (far, _), u, chain = nearest
    return Found(u, list(spans) + unroll(chain), tried, False, errand.name, far)


def fight(w, spans=(), seed=0, beam=36, longest=60 * 150, mishaps=None):
    """A giant: many tries side by side, and the best of them go on."""
    r = random.Random(f'{w.L.id}/fight/{seed}')
    front = [(w, None, spans[-1][0] if spans else 0)]
    tried = 0
    while front and front[0][0].frame < longest:
        after = []
        for v, chain, was in front:
            for _ in range(5):
                u, last, hold = D.twin(v), was, []
                for _ in range(2):
                    mask = r.choice((0, LEFT, RIGHT, LEFT, RIGHT)) | RUN * (r.random() < .6) | JUMP * (r.random() < .5)
                    hold.append([mask, r.randrange(6, 18)])
                tried += 1
                held = []
                try:
                    for m, frames in hold:
                        held.append([m, 0])
                        while held[-1][1] < frames and not D.finished(u):
                            held[-1][1] += 1
                            D.step(u, m, last)
                            last = m
                except Exception as e:
                    if mishaps is not None:
                        mishaps.append(checks.mishap(e, u, list(spans) + unroll(chain) + held))
                    continue
                hold = [h for h in held if h[1]]
                if D.finished(u):
                    return Found(u, list(spans) + unroll((hold, chain)), tried, True, 'giant')
                if D.alive(u):
                    b = u.boss
                    near = abs(u.P.x + u.P.w / 2 - b.x - b.w / 2)
                    score = -b.hp * 1000 - len(u.hits) * 700 - (near if b.stompable() else 0) - (0 if b.state != 'wait' else 2000 - u.P.x)
                    after.append((score + r.random() * 60, tried, u, (hold, chain), last))
        after.sort(key=lambda a: (-a[0], a[1]))
        front = [(u, chain, last) for _, _, u, chain, last in after[:beam]] or front
        if not after:
            break
    u, chain, _ = front[0]
    return Found(u, list(spans) + unroll(chain), tried, False, 'giant', u.boss.hp)


STAGE = 2500            # tries from one place, when a level is played bit by bit
STAGES = 40
BACK = 100              # frames to step back


def by_stages(w, errand, spans, mishaps=None, stages=STAGES, first=None):
    """A long or awkward way, bit by bit: go on from the furthest place found, and step back when that leads
    nowhere. first: what a search has found already."""
    path = [(w, spans, 0, errand.far(w))]       # (the world, the buttons, how often tried from there, how far it is)
    best = first or Found(w, list(spans), 0, False, errand.name, errand.far(w))
    if first:
        path.append((first.w, first.spans, 0, first.far))
    begun, back = sum(n for _, n in spans), 0
    for _ in range(stages):
        v, so_far, tried, far = path.pop()
        chunk, greed, share = AGAIN[tried % len(AGAIN)]
        got = seek(v, errand, so_far, STAGE * share, chunk, greed, mishaps)
        if got.ok:
            return got
        if got.far < best.far - 4:
            back = 0
        if got.far < best.far:
            best = got
        if tried + 1 < len(AGAIN):
            path.append((v, so_far, tried + 1, far))
        if got.far < far - 4:
            path.append((got.w, got.spans, 0, got.far))
        elif tried:
            # it may have been too late already, where he stood: from a little earlier in the best run
            back += BACK
            cut, left = [], sum(n for _, n in best.spans) - back
            if left > begun:
                for m, n in best.spans:
                    if left > 0:
                        cut.append([m, min(n, left)])
                    left -= n
                u = D.play(D.start(w.whole, **w.begun[1]), cut)
                path.append((u, cut, 0, errand.far(u)))
        if not path:
            break
    return best


def solve(L, what='flag', budget=6000, mishaps=None, **start):
    """Play a whole level. Returns (the last Found, [(errand, frame it was done, ok)]). Every errand is in the
    list, also those it never got as far as."""
    w = D.start(L, **start)
    L = w.whole
    if L.boss:
        for seed, beam in ((0, 36), (1, 60), (2, 100)):
            got = fight(w, seed=seed, beam=beam, mishaps=mishaps)
            if got.ok:
                break
        return got, [('giant', got.w.frame, got.ok)]
    log, spans = [], []
    todo = tour(L, what)
    for i, errand in enumerate(todo):
        got = seek(w, errand, spans, budget, mishaps=mishaps)
        if not got.ok:
            more = by_stages(w, errand, spans, mishaps, STAGES if budget > STAGE else 2, got)
            got = more if more.ok or more.far < got.far else got
        log.append((errand.name, got.w.frame, got.ok))
        if got.ok:
            w, spans = got.w, got.spans
        elif errand.name[:6] != 'mitten':
            return got, log + [(e.name, got.w.frame, False) for e in todo[i + 1:]]
    return got, log
