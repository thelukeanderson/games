"""How the bots reach Dag's Dash: start a level, hold buttons for a frame, look at what happened.

Nothing in here (or anywhere in playbot) writes into dags_dash/. Saves go to a throwaway folder.
"""
import copy
import math
import os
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
WORLDS = {'1': ['1-1', '1-2', '1-3', '1-4', '1-S', '1-B']}


def start(L, checkpoint=False, guest=False, **run):
    """A fresh try at a level (an id, or a Level already read)."""
    L = level_mod.load(L) if isinstance(L, str) else L
    w = World(L, dict({'lives': 3, 'gems': 0, 'score': 0, 'size': 0}, **run), checkpoint)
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


def twin(w):
    """A copy to try things out in. The level itself is never changed by play, so it is shared."""
    memo = {}
    for a in (w.__dict__, w.other or {}, *(s for s in w.storeys if isinstance(s, dict))):
        L, rows = a.get('L'), a.get('rows')
        for o in (L, L and L.room, *(L.storeys if L else ())):
            if o is not None:
                memo[id(o)] = o
        if rows is not None:
            memo[id(rows)] = [r[:] for r in rows]
    return copy.deepcopy(w, memo)


def column(w):
    return round(w.P.x / T) if math.isfinite(w.P.x) else 0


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
