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

NOWHERE = 4000.0         # as far as it gets: no way known from here
CHUNK = 8               # frames a choice is held
HURT = 400              # frames of detour a blow is worth to the expert
RUN_UP = 3              # columns further than levelcheck allows, for a jump at full speed
GREED = 1.6             # above 1 it settles for a good run instead of proving the best one


# when nothing is found: hurry on without looking for the best way; then finer steps, for the tightest jumps
AGAIN = ((CHUNK, 5, 1), (CHUNK // 2, 2, 2), (CHUNK // 2, 6, 2))


class Field:
    """How many frames, roughly, from anywhere on a map to a goal: over the tiles he can stand on."""

    def __init__(self, L, near):
        """near(x, y) -> frames from that tile to the goal, or None if the goal is not in reach of it."""
        self.L = L
        stand = levelcheck.standable(L)
        high = levelcheck.jump_height(L)
        springs = levelcheck.spring_cells(L)
        cells = [(x, y) for x in range(L.len) for y in range(len(L.rows) - 1) if stand(x, y)]
        there = set(cells)
        back = {c: [] for c in cells}
        for x, y in cells:
            boost = 4 if (x, y) in springs else 0
            top = max(0, y - high - boost)
            left, right = (self.open_to(L, x, way, top, y) for way in (-1, 1))
            for y2 in range(top, len(L.rows) - 1):
                rise = y - y2
                reach = 4 if rise >= high - 1 + boost else 5 if rise > 0 else 5 + min(2, -rise // 2)
                for x2 in range(max(left, x - reach - RUN_UP), min(right, x + reach + RUN_UP) + 1):
                    if (x2, y2) in there:
                        far = 40 if abs(x2 - x) > reach else 0      # only with a run-up: not the first thing to try
                        back[x2, y2].append(((x, y), far + max(abs(x2 - x) * T / D.RUN_SPEED, 22 if rise > 0 else 6 * abs(rise))))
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

    @staticmethod
    def open_to(L, x, way, top, y):
        """The last column that way before one that is walled off all the way from his feet to as high as he jumps."""
        for c in range(x + way, x + way * (8 + RUN_UP), way):
            if not 0 <= c < L.len or all(L.rows[r][c] in D.SOLID and L.rows[r][c] not in 'B%TQ' for r in range(top, y + 1)):
                return c - way
        return c

    def __call__(self, w):
        if w.L is not self.L:
            return NOWHERE           # on the other map
        P = w.P
        tx, ty = int((P.x + P.w / 2) // T), int((P.y + P.h - 1) // T)
        best = None
        for x in range(tx - 3, tx + 4):
            for y, d in self.columns.get(x, ()):
                if y >= ty:
                    d += abs(P.x + P.w / 2 - x * T - T / 2) / D.RUN_SPEED + (y - ty) * 2
                    if best is None or d < best:
                        best = d
        if best is None:            # no way known: towards the nearest place that has one, all the same
            return NOWHERE + min((abs(P.x - x * T) / D.RUN_SPEED for x in self.columns), default=0)
        return best


    def knows(self, w):
        """Is there a way from the very tiles he stands on?"""
        P, y = w.P, int((w.P.y + w.P.h + 1) // T) - 1
        return any((x, y) in self.dist for x in range(int(P.x // T), int((P.x + P.w - 0.01) // T) + 1))


class Errand:
    """Something to get done: done(w), and far(w), a guess at the frames still needed."""

    def __init__(self, name, done, far, extra=(), race=False):
        self.name, self.done, self.far, self.extra = name, done, far, extra
        self.race = race        # worth looking for a faster way, not only the first one found


def to_flag(L, secret=None):
    """secret: the column of the second flag, when L is the room it stands in."""
    flag = secret or L.flag
    way = -1 if L.backwards else 1
    return Errand('secret flag' if secret else 'flag', D.finished,
                  Field(L, lambda x, y: 0 if (x - flag) * way >= -1 else None), race=True)


def to_mitten(L, idx, x, y):
    high = levelcheck.jump_height(L)
    return Errand(f'mitten {idx + 1}', lambda w: idx in w.mittens_found,
                  Field(L, lambda cx, cy: abs(cx - x) * 6 + 12 * max(0, cy - y) if abs(cx - x) <= 2 and cy - high <= y <= cy + 1 else None))


def tiles(L, ch):
    return [(x, y) for y, r in enumerate(L.rows) for x, c in enumerate(r) if c == ch]


def way_in(L):
    """The errands that take Dag into the bonus room or the sky garden."""
    out = []
    if L.room and L.room.sky:
        x, y = tiles(L, 'V')[0]
        out.append(Errand('vine box', lambda w: bool(w.vines), Field(L, lambda cx, cy: abs(cx - x) * 6 if abs(cx - x) <= 1 and y + 2 <= cy <= y + 5 else None)))
        onto = Field(L, lambda cx, cy: 0 if (cx, cy) == (x, y - 1) else None)
        out.append(Errand('up the vine', lambda w: w.area == 'room' and not w.trans,
                          lambda w: 0 if w.area == 'room' else max(0, w.P.y) if w.P.climb else 250 + onto(w), (UP, UP | JUMP)))
    elif L.room:
        x, y = tiles(L, 'K')[0]
        onto = Field(L, lambda cx, cy: 0 if (cx, cy) == (x, y - 1) else None)
        out.append(Errand('down the hatch', lambda w: w.area == 'room' and not w.trans, lambda w: 0 if w.trans or w.area == 'room' else onto(w), (DOWN,)))
    return out


def way_out(R):
    doors = tiles(R, 'D')
    x, y = max(doors, key=lambda c: c[1])
    to_door = Field(R, lambda cx, cy: abs(cx - x) * 6 if abs(cx - x) <= 1 and cy <= y else None)
    return Errand('out again', lambda w: w.area == 'main' and not w.trans, lambda w: 0 if w.trans or w.area == 'main' else to_door(w))


def tour(L, what='flag'):
    """The errands for a whole level. what: 'flag', 'mittens' (all of them, then the flag), 'secret' or 'tunnel'."""
    if what == 'secret':
        return way_in(L) + [to_flag(L.room, L.secret_flag)]
    if what == 'tunnel':
        x, y = tiles(L, 'Z')[0]
        return [Errand('troll tunnel', lambda w: w.warping or w.result == 'warp', Field(L, lambda cx, cy: 0 if (cx, cy) == (x, y - 1) else None), (DOWN,))]
    out = []
    if what == 'mittens':
        spots = [(x, y) for kind, x, y in L.ents if kind == 'mitten']
        todo = [(x, 'm', i, y) for i, (x, y) in enumerate(spots)]
        inside = [(x, y) for kind, x, y in L.room.ents if kind == 'mitten'] if L.room else []
        if inside:
            todo.append(((tiles(L, 'V') or tiles(L, 'K'))[0][0], 'r', 0, 0))
        for x, kind, i, y in sorted(todo, reverse=L.backwards):
            if kind == 'm':
                out.append(to_mitten(L, i, x, y))
            else:
                out += way_in(L) + [to_mitten(L.room, len(spots) + n, rx, ry) for n, (rx, ry) in enumerate(inside)] + [way_out(L.room)]
    return out + [to_flag(L)]


def holds(w, was, mask, CHUNK=CHUNK):
    """What to hold for one choice. A jump from the ground needs the button let go of first."""
    if mask & JUMP and was & JUMP and (w.P.on or w.P.riding):
        return [[mask & ~JUMP, 1], [mask, CHUNK - 1]]
    return [[mask, CHUNK]]


def moment(w):
    """Two moments that look the same here are taken for the same."""
    P = w.P
    return (w.area, w.trans, w.trans_t // 4, P.x // 6, P.y // 8, round(P.vx), round(P.vy / 2), P.on, P.size, P.form, P.climb, bool(P.goat),
            w.frame // 40, len(w.vines))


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
    heap = [(greed * errand.far(w), n, w, was, None)]      # the last is a chain: (hold, its parent)
    seen, tried = {moment(w)}, 0
    nearest = ((errand.far(w), -w.P.x * w.way), w, None)      # (where no way is known, further on is nearer)
    while heap and tried < budget:
        _, _, v, was, chain = heapq.heappop(heap)
        if errand.done(v):
            return Found(v, list(spans) + unroll(chain), tried, True, errand.name)
        for mask in masks:
            u = D.twin(v)
            hold = holds(u, was, mask, chunk)
            last, held, over = was, [], False       # held: what was really held, so that a replay is the same run
            tried += 1
            try:
                for m, frames in hold:
                    held.append([m, 0])
                    while held[-1][1] < frames and not over:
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
            key = moment(u)
            if key in seen and not errand.done(u):
                continue
            seen.add(key)
            if errand.done(u) and not errand.race:
                return Found(u, list(spans) + unroll((hold, chain)), tried, True, errand.name)
            far = 0 if errand.done(u) else errand.far(u)
            if (far, -u.P.x * u.way) < nearest[0]:
                nearest = ((far, -u.P.x * u.way), u, (hold, chain))
            n += 1
            g = u.frame - begun + HURT * (len(u.hits) - hurt0)
            heapq.heappush(heap, (g + greed * far, n, u, last, (hold, chain)))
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


def solve(L, what='flag', budget=6000, mishaps=None, **start):
    """Play a whole level. Returns (the last Found, [(errand, frame it was done, ok)]). Every errand is in the
    list, also those it never got as far as."""
    w = D.start(L, **start)
    L = w.L
    if L.boss:
        got = fight(w, mishaps=mishaps)
        return got, [('giant', got.w.frame, got.ok)]
    log, spans = [], []
    todo = tour(L, what)
    for i, errand in enumerate(todo):
        got = seek(w, errand, spans, budget, mishaps=mishaps)
        for chunk, greed, share in AGAIN:
            if not got.ok:
                more = seek(w, errand, spans, budget * share, chunk, greed, mishaps)
                got = more if more.ok or more.far < got.far else got
        log.append((errand.name, got.w.frame, got.ok))
        if got.ok:
            w, spans = got.w, got.spans
        elif errand.name[:6] != 'mitten':
            return got, log + [(e.name, got.w.frame, False) for e in todo[i + 1:]]
    return got, log
