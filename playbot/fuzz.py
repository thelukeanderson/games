"""The careless and the chaotic: random hands on the rules, from moments along the expert's way.

danger() asks how often someone who just runs and jumps comes to harm at each place. chaos() presses
anything at all, for one player or two, and looks for trouble (checks.py), crashes and dead ends.
"""
import random
import traceback
from collections import Counter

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


def danger(L, spans, seed=0, tries=24, **start):
    """[(area, column, share of careless tries that came to harm, {where it happened: how often}, frame)] along a run."""
    out = []
    for frame, w, was in places(L, spans, **start):
        r = random.Random(f'{w.L.id}/danger/{seed}/{frame}')
        way = RIGHT if w.way > 0 else LEFT
        where = Counter()
        for _ in range(tries):
            v, last, before = D.twin(w), was, len(w.hits)
            end = v.frame + AHEAD
            while v.frame < end and len(v.hits) == before and not D.finished(v) and not v.result:
                for mask, n in careless(r, way):
                    for _ in range(n):
                        if v.frame >= end or len(v.hits) > before or v.result:
                            break
                        D.step(v, mask, last)
                        last = mask
            if len(v.hits) > before:
                where[v.hits[-1][2], v.hits[-1][4]] += 1
        out.append((w.area, D.column(w), sum(where.values()) / tries, dict(where), frame))
    return out


def anything(r):
    """[mask, frames] of any buttons at all, moving more often than not."""
    mask = r.choice((LEFT, RIGHT, RIGHT, 0)) | RUN * (r.random() < .5) | JUMP * (r.random() < .45) | DOWN * (r.random() < .25) | UP * (r.random() < .15)
    return [mask, r.randrange(2, 30)]


class Mishap:
    """Trouble, and everything needed to see it again."""

    def __init__(self, kind, text, column, area, level, start, spans, hers=None):
        self.kind, self.text, self.column, self.area = kind, text, column, area
        self.level, self.start, self.spans, self.hers = level, start, spans, hers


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


def dead_end(w, goal):
    """Is there no way on from where Dag stands? The tiles are asked first (cheap); if they see no
    way, the expert has to fail as well, given plenty of time, before it counts."""
    w = D.twin(w)
    for _ in range(90):             # let him land first
        if w.P.on or w.state != 'play':
            break
        D.step(w, 0)
    if w.state != 'play' or w.trans or w.area != 'main' or not w.P.on or w.P.riding or w.P.mount or w.P.held:
        return False
    if w.L is not goal.far.L or goal.far.knows(w):
        return False
    v = D.twin(w)
    v.time = max(v.time, 200)
    return not any(expert.seek(v, goal, budget=n, chunk=c, greed=g).ok for n, c, g in ((1500, 8, 4), (9000, 8, 2), (14000, 4, 2)))


def chaos(L, spans, seed=0, tries=40, length=600, guest=False, **start):
    """Mishaps from random play. spans: a run to start from the middle of. Also returns frames played."""
    r = random.Random(f'{L if isinstance(L, str) else L.id}/chaos/{guest}/{sorted(start.items())}/{seed}')
    lead = frames(spans)
    M = D.level_mod.load(L) if isinstance(L, str) else L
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
        done = [0]

        def each(v):
            done[0] += 1
            checks.look(v)
        try:
            if guest:
                run_pair(w, mine, hers, each)
            else:
                D.play(w, [[m, 1] for m in mine], each)
            if D.finished(w) and not w.result and D.see_out(w) is None:
                raise checks.Trouble('no-end', 'the level never ends after the flag', D.column(w))
            if not guest and w.state == 'play' and goal and dead_end(w, goal):
                raise checks.Trouble('dead-end', 'Dag can get in here, but not out again', D.column(w))
        except checks.Trouble as t:
            trouble = (t.kind, t.text, t.column)
        except Exception as e:                      # the game itself fell over
            at = traceback.extract_tb(e.__traceback__)[-1]
            trouble = ('crash', f'{type(e).__name__}: {e} ({at.filename.split("/")[-1]}:{at.lineno}, in {at.name})', D.column(w))
        else:
            trouble = None
        played += done[0]
        if trouble:
            n = done[0] + 1
            found.append(Mishap(*trouble, w.area, L if isinstance(L, str) else L.id, start, squeezed(mine[:n]), squeezed(hers[:n]) if guest else None))
    return found, played
