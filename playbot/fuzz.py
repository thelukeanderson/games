"""The careless and the chaotic: random hands on the rules, from moments along the expert's way.

danger() asks how often someone who just runs and jumps comes to harm at each place. chaos() presses
anything at all, for one player or two, and looks for trouble (checks.py), crashes and dead ends.
"""
import random
from collections import Counter, namedtuple

from . import checks, dagsdash as D, expert
from .dagsdash import DOWN, JUMP, LEFT, RIGHT, RUN, T, UP

EVERY = 30              # frames of the expert's way between two places looked at
AHEAD = 120             # frames each careless try lasts


def places(L, spans, every=EVERY, **start):
    """The world as it was every so often along a run: [(frames in, world, last mask)]."""
    w, out, was = D.start(L, **start), [], 0
    for mask, n in spans:
        for _ in range(n):
            if D.finished(w) or not D.alive(w):
                return out
            if w.frame % every == 0 and not w.trans:
                out.append((w.frame, D.twin(w), was))
            D.step(w, mask, was)
            was = mask
    return out


def careless(r, way):
    """Someone in a hurry who jumps when they feel like it: [mask, frames]."""
    go = way | RUN * (r.random() < .5)
    return [[go, r.randrange(8, 40)], [go | JUMP, r.randrange(6, 26)]]


class Place(namedtuple('Place', 'area column frame tries harmed how')):
    """A moment on the expert's way. harmed: {(column, why): how many tries}; how: the buttons of one of each."""
    @property
    def share(self):
        return sum(self.harmed.values()) / self.tries


def danger(L, spans, seed=0, tries=24, mishaps=None, **start):
    """A Place for every so often along a run: what becomes of careless players who go on from there."""
    out = []
    for frame, w, was in places(L, spans, **start):
        r = random.Random(f'{w.L.id}/danger/{seed}/{frame}')
        way = RIGHT if w.way > 0 else LEFT
        harmed, how = Counter(), {}
        for _ in range(tries):
            v, last, before, held = D.twin(w), was, len(w.hits), []
            end = v.frame + AHEAD
            try:
                while v.frame < end and len(v.hits) == before and not D.finished(v) and not v.result:
                    for mask, n in careless(r, way):
                        held.append([mask, 0])
                        while held[-1][1] < n and v.frame < end and len(v.hits) == before and not v.result:
                            held[-1][1] += 1
                            D.step(v, mask, last)
                            last = mask
            except Exception as e:
                if mishaps is not None:
                    mishaps.append(checks.mishap(e, v, cut(spans, frame) + held))
                continue
            if len(v.hits) > before:
                at = v.hits[-1][2], v.hits[-1][4]
                harmed[at] += 1
                how.setdefault(at, [h for h in held if h[1]])
        out.append(Place(w.area, D.column(w), frame, tries, dict(harmed), how))
    return out


def pooled(runs):
    """The same places seen with several seeds, as one."""
    out = []
    for same in zip(*runs):
        a = same[0]
        out.append(Place(a.area, a.column, a.frame, sum(p.tries for p in same), dict(sum((Counter(p.harmed) for p in same), Counter())),
                         {k: v for p in reversed(same) for k, v in p.how.items()}))
    return out


def cut(spans, n):
    """The first n frames of a run."""
    return squeezed(frames(spans)[:n])


def anything(r):
    """[mask, frames] of any buttons at all, moving more often than not."""
    mask = r.choice((LEFT, RIGHT, RIGHT, 0)) | RUN * (r.random() < .5) | JUMP * (r.random() < .45) | DOWN * (r.random() < .25) | UP * (r.random() < .15)
    return [mask, r.randrange(2, 30)]


def run_pair(w, dag, dagny, each=None):
    """Two lists of single-frame masks, played side by side."""
    was = [0, 0]
    for a, b in zip(dag, dagny):
        if w.result:
            break
        D.step(w, a, was[0], (b, was[1]))
        was = [a, b]
        if each:
            each(w)
    return w


def frames(spans):
    return [m for m, n in spans for _ in range(n)]


def squeezed(masks):
    """Single-frame masks back into [mask, frames]."""
    out = []
    for m in masks:
        if out and out[-1][0] == m:
            out[-1][1] += 1
        else:
            out.append([m, 1])
    return out


# how hard the expert tries before a place counts as a dead end: (choices, frames each is held, greed)
PATIENCE = ((1500, 8, 4), (9000, 8, 2), (14000, 4, 2))


def dead_end(w, goal, spans=(), mishaps=None):
    """Is there no way on from where Dag stands? The tiles are asked first (cheap); if they see no
    way, the expert has to fail as well, given plenty of time, before it counts."""
    w, landing = D.twin(w), 0
    while not w.P.on and w.state == 'play' and landing < 90:        # let him land first
        D.step(w, 0)
        landing += 1
    if w.state != 'play' or w.trans or w.area != 'main' or not w.P.on or w.P.riding or w.P.mount or w.P.held:
        return False
    if w.L is not getattr(goal.far, 'L', None) or goal.far.knows(w):
        return False
    w.time = max(w.time, 200)
    return not any(expert.seek(w, goal, list(spans) + [[0, landing]], n, c, g, mishaps).ok for n, c, g in PATIENCE)


def chaos(L, spans, seed=0, tries=40, length=600, guest=False, **start):
    """Mishaps from random play. spans: a run to start from the middle of. Also returns frames played."""
    M = D.level_mod.load(L) if isinstance(L, str) else L
    r = random.Random(f'{M.id}/chaos/{guest}/{sorted(start.items())}/{seed}')
    lead = frames(spans)
    goal = None if M.boss or guest else expert.to_flag(M)
    found, played = [], 0
    for _ in range(tries):
        w = D.start(M, guest=guest, **start)
        mine = lead[:r.randrange(0, max(1, len(lead) - 30))]
        hers = [r.choice((m, m, RIGHT if w.way > 0 else LEFT)) for m in mine]
        end = len(mine) + length
        for masks in (mine, hers):
            while len(masks) < end:
                m, n = anything(r)
                masks += [m] * n
        done = 0

        def each(v):
            nonlocal done
            done += 1
            checks.look(v)

        def go(a, b):
            if guest:
                run_pair(w, a, b, each)
            else:
                D.play(w, [[m, 1] for m in a], each)
        try:
            go(mine[:end], hers[:end])
            if D.finished(w) and not w.result:
                mine[done:], hers[done:] = [0] * 3000, [0] * 3000      # let go of everything: does it end?
                go(mine[done:], hers[done:])
                if not w.result:
                    raise checks.Trouble('no-end', 'the level never ends after the flag', D.column(w))
            if goal and w.state == 'play' and dead_end(w, goal, squeezed(mine[:done]), found):
                raise checks.Trouble('dead-end', 'Dag can get in here, but not out again', D.column(w))
        except Exception as e:                      # trouble, or the game itself fell over
            # (a crash comes before the frame is counted; one frame too many does no harm)
            found.append(checks.mishap(e, w, squeezed(mine[:done + 1]), squeezed(hers[:done + 1]) if guest else None))
        played += done
    return found, played
