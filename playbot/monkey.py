"""A monkey at the real game: random keys, through the title, the map, the menus, levels and saves.

It has a data folder of its own. What it looks for: crashes, and screens there is no way out of.
"""
import os
import random
import shutil
import traceback
from collections import Counter

from . import dagsdash as D

KEYS = ('RIGHT', 'RIGHT', 'RIGHT', 'LEFT', 'UP', 'DOWN', 'z', 'z', 'z', 'x', 'RETURN', 'ESCAPE', 'SPACE', 'w', 'a', 's', 'd', 'LSHIFT')
ROUND = 60 * 120        # frames before the monkey starts again from the title
STUCK = 60 * 90         # frames on one screen that is not a level before it counts as stuck
CLEAN = ('settings.json', 'slot1.json', 'slot2.json', 'slot3.json')


def fresh():
    """No saves from the last round."""
    from game import paths
    home = paths.data_dir()
    assert 'playbot' in home, home          # never anybody's real saves
    shutil.rmtree(home, ignore_errors=True)
    os.makedirs(home, exist_ok=True)


def open_game():
    from game import settings
    from game.engine import Game
    return Game(settings.load(), 1, False)


def new_round(g, r):
    """At the title, with a save that is some way into the journey in the second slot."""
    from game import campaign, saves, scenes
    fresh()
    s = saves.new_slot(easy=r.random() < .3)
    n = r.randrange(0, len(campaign.LEVELS))
    s['cleared'] = list(campaign.LEVELS[:n])
    s['mittens'] = {lid: [0, 1, 2] for lid in s['cleared'] if lid not in campaign.RUNS and lid not in campaign.GIANTS}
    s['lives'], s['round'], s['at'] = r.randrange(1, 9), r.choice((1, 1, 2)), r.choice(s['cleared'] or ['1-1'])
    saves.save(1, saves.tidy(s))
    g.scenes, g.slot, g.slot_i, g.running, g.friend_kit = [], None, None, True, (0, '')
    g.controls.friend = None
    g.controls.release_all()
    g.push(scenes.TitleScene(g))


def key(g, name, down):
    import pygame
    g.controls.handle(pygame.event.Event(pygame.KEYDOWN if down else pygame.KEYUP, key=getattr(pygame, 'K_' + name)))


def play(seed=0, length=60 * 240, draw_every=15):
    """Rounds of `length` frames in all, a new one whenever the monkey quits or something breaks.
    Returns (mishaps [(kind, text, screen, seed, round, frame)], Counter of screens seen, frames)."""
    g = open_game()
    out, seen, total, n = [], Counter(), 0, 0
    while total < length:
        trouble, frames = one_round(g, seed, n, min(ROUND, length - total), draw_every, seen)
        if trouble:
            out.append(trouble)
        total, n = total + max(frames, 1), n + 1
    return out, seen, total


def one_round(g, seed, n, length, draw_every, seen):
    """(what went wrong or None, frames played). The same seed and round press the same keys."""
    import pygame
    r = random.Random(f'monkey/{seed}/{n}')
    new_round(g, r)
    down, here, since = {}, None, 0
    for f in range(length):
        try:
            if r.random() < .16:
                k = r.choice(KEYS)
                if k not in down:
                    key(g, k, True)
                    # most presses are taps in a menu, and holds in a level
                    down[k] = f + (r.randrange(2, 50) if hasattr(g.scene, 'world') else r.randrange(1, 5))
            for k in [k for k, t in down.items() if t <= f]:
                key(g, k, False)
                del down[k]
            g.step()
            if not g.running or not g.scenes:
                return None, f + 1
            if f % draw_every == 0:
                g.draw()
                pygame.event.clear()
        except Exception as e:
            at = traceback.extract_tb(e.__traceback__)[-1]
            name = type(g.scene).__name__ if g.scenes else here
            return ('crash', f'{type(e).__name__}: {e} ({at.filename.split("/")[-1]}:{at.lineno}, in {at.name})', name, seed, n, f), f + 1
        name = type(g.scene).__name__
        seen[name] += 1
        if name != here:
            here, since = name, f
        elif f - since > STUCK and not hasattr(g.scene, 'world'):
            return ('stuck', f'{STUCK // 60} seconds of random keys did not get off this screen', name, seed, n, f), f + 1
    return None, length
