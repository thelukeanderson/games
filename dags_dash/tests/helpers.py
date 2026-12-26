"""Shared set-up for the tests: headless SDL, a scratch data folder, and small builders."""
import os
import tempfile

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
os.environ.setdefault('DAGSDASH_DATA', tempfile.mkdtemp(prefix='dagsdash-tests-'))

import pygame  # noqa: E402

from game import level as level_mod  # noqa: E402
from game.consts import T  # noqa: E402
from game.world import Body, Input, World  # noqa: E402


def flat_level(width=60, extra='', rows=None, **settings):
    """A plain level: flat ground all the way, flag near the end. `rows` replaces map rows by index."""
    grid = ['.' * width for _ in range(13)] + ['G' * width] * 2
    flag = settings.pop('flag', width - 12)
    for y, s in (rows or {}).items():
        grid[y] = s.ljust(width, '.')[:width]
    r12 = list(grid[12])
    if r12[flag] == '.':
        r12[flag] = 'S'
    grid[12] = ''.join(r12)
    hdr = {'name': 'T-1', 'theme': 'meadow', 'time': 300, 'start': 3, 'checkpoint': 20, 'flag': flag, 'hut': flag + 4}
    hdr.update(settings)
    text = '\n'.join(f'{k} = {v}' for k, v in hdr.items()) + '\n' + extra + '[map]\n' + '\n'.join(grid)
    return level_mod.parse(text, '')


def world(L=None, **kw):
    return World(L or flat_level(), **kw)


def inp(**held):
    i = Input()
    for k, v in held.items():
        setattr(i, k, v)
    return i


def run(w, frames, **held):
    for _ in range(frames):
        w.step(inp(**held))


def stand(w, tx, size=0):
    """Put Dag on the ground at column tx."""
    P = w.P
    w.set_size(size)
    P.x = tx * T + 2
    P.y = 13 * T - P.h
    P.vx = P.vy = 0
    P.on = True
    return P


def critter(x, y, kind='lemming'):
    return Body(x, y, 14, 14, type=kind, vx=-0.5, state='walk', active=True, t=0, grace=0, chain=0)


_game = None


def game():
    """A real Game on the dummy display, shared by the scene tests (pygame can only open one)."""
    global _game
    if _game is None:
        from game import settings
        from game.engine import Game
        _game = Game(settings.load(), scale=2, fullscreen=False)
    _game.scenes = []
    _game.slot = None
    _game.slot_i = None
    _game.controls.part()
    _game.controls.dags_pad = _game.controls.last_pad = _game.controls.asked = None
    _game.friend_kit = (0, '')
    _game.controls.pressed.clear()
    return _game


def past_results(g):
    """The card after a cleared level is up: wait for it to take a press, and press on."""
    from game.results import ResultsScene
    assert isinstance(g.scene, ResultsScene), g.scene
    for _ in range(11):
        g.step()
    g.controls.pressed.add('A')
    g.scene.update()
    g.controls.pressed.clear()
