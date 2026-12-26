"""The game plays itself when the title is left alone: recorded buttons (assets/demos.json), played
into the real rules. Any press goes back to the title. tools/record_runs.py --demos makes them."""
import os

from . import level as level_mod, paths, storage
from .consts import W
from .looks import UI
from .ui import Scene
from .world import Input, World

FILE = os.path.join(paths.ASSETS, 'demos.json')
IDLE = 60 * 20          # frames at the title with nothing pressed before one starts
LONGEST = 60 * 45
BUTTONS = ('left', 'right', 'up', 'down', 'jump', 'run')


def new_world(lid, start):
    return World(level_mod.load(lid), dict({'lives': 3, 'gems': 0, 'score': 0, 'size': 0}, **start))


def step(w, mask, was):
    """One frame with these buttons held (bits of BUTTONS); a press is a button not held before."""
    i = Input()
    for n, name in enumerate(BUTTONS):
        setattr(i, name, bool(mask >> n & 1))
    i.jump_pressed = i.a_pressed = i.jump and not was >> 4 & 1
    i.run_pressed = i.run and not was >> 5 & 1
    w.step(i)
    w.take_events()


def load():
    """The demos: [{'level', 'start', 'buttons'}, ...]. None at all if the file can't be read."""
    raw = storage.read_json(FILE)
    return raw if isinstance(raw, list) else []


class DemoScene(Scene):
    """One demo over the title, which waits underneath. The title's music plays on."""

    def __init__(self, game, demo):
        super().__init__(game)
        self.world = new_world(demo['level'], demo['start'])
        self.world.teachers = []
        self.buttons = [mask for mask, n in demo['buttons'] for _ in range(n)]

    def update(self):
        w = self.world
        if self.c.any_pressed() or w.result or w.state == 'dying' or self.t >= LONGEST:
            self.game.pop()
            return
        mask, was = (self.buttons[i] if 0 <= i < len(self.buttons) else 0 for i in (self.t, self.t - 1))
        step(w, mask, was)
        super().update()

    def draw(self, surf):
        r = self.r
        r.draw_world(surf, self.world)
        if self.game.frame % 80 < 56:
            r.text(surf, 'PRESS ANY BUTTON', W / 2, 40, UI.GOLD, 'center', 11)
