"""How the bots reach Dag's Dash: start a level, hold buttons for a frame, look at what happened.

Nothing in here (or anywhere in playbot) writes into dags_dash/. Saves go to a throwaway folder.
"""
import collections
import copy
import math
import os
import random
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.environ.get('PLAYBOT_DAGSDASH') or os.path.join(ROOT, 'dags_dash')
os.environ['DAGSDASH_DATA'] = os.environ.get('PLAYBOT_DATA') or tempfile.mkdtemp(prefix='playbot-')
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
sys.path.insert(0, GAME)

from game import campaign, level as level_mod  # noqa: E402
from game.consts import FPS, H, ROWS, SOLID, T, W  # noqa: E402,F401
from game.world import Input, World  # noqa: E402

LEFT, RIGHT, UP, DOWN, JUMP, RUN = (1 << n for n in range(6))
NAMES = ('left', 'right', 'up', 'down', 'jump', 'run')
RUN_SPEED = 2.7         # units a frame, flat out
# every level there is, by world: the ordinary ones in order, then the hidden one, the odd ones out (skis, a cart, a chase), the giant
WORLDS = {str(w.num): w.levels + [n for n in [*campaign.SECRETS, *campaign.RUNS] if n.split('-')[0] == str(w.num)] + ([w.boss] if w.boss else [])
          for w in campaign.ALL_WORLDS}


def start(L, checkpoint=False, guest=False, **run):
    """A fresh try at a level (an id, or a Level already read)."""
    L = level_mod.load(L) if isinstance(L, str) else L
    w = World(L, dict({'lives': 3, 'gems': 0, 'score': 0, 'size': 0}, **run), checkpoint)
    w.whole = L             # (w.L is only the map he is on: a floor of a tower, a bonus room)
    w.teachers = []         # (Bestefar only talks)
    w.hits = []             # what hurt Dag: (frame, 'hurt' or 'died', column, area, why)
    w.begun = (L.id, dict(run, checkpoint=True) if checkpoint else run)     # to start it the same way again
    if guest:
        w.add_player()
    return w


def held(mask, was):
    i = Input()
    for n, name in enumerate(NAMES):
        setattr(i, name, bool(mask >> n & 1))
    i.jump_pressed = i.a_pressed = bool(mask & JUMP and not was & JUMP)
    i.run_pressed = bool(mask & RUN and not was & RUN)
    return i


def step(w, mask, was=0, *hers):
    """One frame. hers: (mask, was) for Dagny, when she is along."""
    w.step(held(mask, was), *[held(*h) for h in hers])
    for ev in w.take_events():
        if ev[0] == 'feel' and ev[1] in ('hurt', 'die'):
            why = 'fell' if w.P.y > H else 'out of time' if w.time <= 0 and not w.easy else 'hit'
            w.hits.append((w.frame, 'died' if ev[1] == 'die' else 'hurt', column(w), w.area, why))


PLAIN = {int, float, bool, str, type(None), bytes, type(level_mod.load), type}      # never copied: they cannot change


def _copy(o, memo):
    """copy.deepcopy for the kinds of things a world is made of, several times as fast."""
    kind = o.__class__
    if kind in PLAIN:
        return o
    known = memo.get(id(o))
    if known is not None:
        return known
    if kind is list:
        out = memo[id(o)] = []
        out.extend([x if x.__class__ in PLAIN else _copy(x, memo) for x in o])
    elif kind is dict:
        out = memo[id(o)] = {}
        for k, v in o.items():
            out[k if k.__class__ in PLAIN else _copy(k, memo)] = v if v.__class__ in PLAIN else _copy(v, memo)
    elif kind is tuple:
        out = tuple([x if x.__class__ in PLAIN else _copy(x, memo) for x in o])
        memo[id(o)] = out
    elif kind is random.Random:
        out = memo[id(o)] = random.Random.__new__(random.Random)
        out.setstate(o.getstate())
    elif kind in (set, frozenset, collections.Counter, collections.deque) or not hasattr(o, '__dict__') or hasattr(kind, '__slots__') or hasattr(kind, '__deepcopy__'):
        out = copy.deepcopy(o, memo)
    else:
        out = memo[id(o)] = kind.__new__(kind)
        mine = out.__dict__
        for k, v in o.__dict__.items():
            mine[k] = v if v.__class__ in PLAIN else _copy(v, memo)
    return out


def twin(w):
    """A copy to try things out in. The level itself is never changed by play, so it is shared."""
    memo = {id(o): o for o in (w.whole, *w.whole.storeys)}
    for a in (w.__dict__, w.other or {}, *(s for s in w.storeys if isinstance(s, dict))):
        L, rows = a.get('L'), a.get('rows')
        for o in (L, L and L.room, *(L.storeys if L else ())):
            if o is not None:
                memo[id(o)] = o
        if rows is not None:
            memo[id(rows)] = [r[:] for r in rows]
    return _copy(w, memo)


def height(w):
    """How far down the whole map he is: in a tower, the floors above him count."""
    return w.P.y + (H * (len(w.storeys) - 1 - w.storey) if w.storeys else 0)


def column(w):
    """Where he is, along the level. The floors of a tower are counted on, one after the other: see place()."""
    return (round(w.P.x / T) if math.isfinite(w.P.x) else 0) + w.storey * w.whole.len * bool(w.storeys)


def place(lid, column):
    """A column in words."""
    L = level_mod.load(lid) if lid in campaign.LEVELS else None
    return f'floor {column // L.len + 1}, column {column % L.len}' if L and L.storeys else f'column {column}'


def danger(lid):
    """How hard this level's world is meant to be, 1 to 5 (the game's own scale)."""
    return campaign.DANGER[campaign.world_of(lid).num] if lid in campaign.LEVELS else 1


def alive(w):
    return w.state != 'dying' and w.result != 'died'


def finished(w):
    """At the flag, or the giant is beaten: nothing can go wrong for Dag any more."""
    return w.state in ('flag', 'won') or w.result in ('cleared', 'secret', 'warp')


def see_out(w, frames=3000):
    """Let go of everything after the flag: does the level really end? Returns the result."""
    for _ in range(frames):
        if w.result:
            break
        step(w, 0)
    return w.result


def play(w, spans, each=None):
    """Hold [mask, frames] after [mask, frames]. each(w) is called after every frame."""
    was = 0
    for mask, n in spans:
        for _ in range(n):
            if w.result:
                return w
            step(w, mask, was)
            was = mask
            if each:
                each(w)
    return w
