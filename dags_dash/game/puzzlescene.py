"""Steinar's puzzles on the screen: the board of twenty, and the ice for one (puzzles.py has the rules)."""
import math

import pygame

from . import puzzles
from .looks import UI
from .consts import W
from .ui import Scene
from .village import COLOURS, CurlingScene, VillageScene, wrap

ACROSS = 5
SAYS = {        # what Steinar says, by stars (0: not done)
    0: 'Steinar chuckles into his beard. "Again?"',
    1: 'Steinar grunts. Done is done.',
    2: 'Steinar nods slowly. That was not bad at all.',
    3: 'Steinar drops his broom. Three stars!',
}


class PuzzleListScene(Scene):
    """The twenty puzzles in a grid: the arrows choose, A plays an open one, B goes back."""

    def __init__(self, game, sel=None):
        super().__init__(game)
        self.slot = game.slot
        self.open = puzzles.opened(self.slot)
        self.sel = self.open - 1 if sel is None else sel

    def enter(self):
        self.game.audio.music('village_curl')

    def update(self):
        super().update()
        c = self.c
        n = len(puzzles.PUZZLES)
        for key, d in (('LEFT', -1), ('RIGHT', 1), ('UP', -ACROSS), ('DOWN', ACROSS)):
            if c.nav(key):
                self.sel = (self.sel + d) % n
                self.sfx('menu_move')
        if c.confirm():
            if self.sel < self.open:
                self.sfx('menu_ok')
                self.game.replace(PuzzleScene(self.game, self.sel))
            else:
                self.sfx('bump')
        elif c.back():
            self.sfx('menu_back')
            self.game.replace(VillageScene(self.game, '1-V'))

    def draw(self, surf):
        r, k = self.r, self.game.frame
        self.backdrop(surf)
        r.text(surf, "STEINAR'S PUZZLES", W / 2, 10, UI.GOLD, 'center', 15)
        stars = sum(self.slot['puzzles'].values()) if self.slot else 0
        r.text(surf, f'{stars} OF {3 * len(puzzles.PUZZLES)} STARS', W / 2, 30, (255, 255, 255), 'center', 8)
        for i, spec in enumerate(puzzles.PUZZLES):
            x, y = 44 + i % ACROSS * 58, 48 + i // ACROSS * 34
            got = self.slot['puzzles'].get(str(i), 0) if self.slot else 0
            locked = i >= self.open
            on = i == self.sel
            box = pygame.Rect(r.px(x - 22), r.px(y), r.px(44), r.px(28))
            pygame.draw.rect(surf, UI.PANEL, box, border_radius=r.px(4))
            pygame.draw.rect(surf, UI.GOLD if on else UI.GREY if not locked else (70, 60, 90), box,
                             width=max(1, r.R * (2 if on else 1)), border_radius=r.px(4))
            r.text(surf, str(i + 1), x, y + 3, (255, 255, 255) if not locked else (90, 80, 110), 'center', 10)
            for s in range(3):
                star(r, surf, x - 10 + s * 10, y + 21, 3.4, UI.GOLD if s < got else (60, 52, 80))
        spec = puzzles.PUZZLES[self.sel]
        if self.sel < self.open:
            r.text(surf, spec.name, W / 2, 186, UI.GOLD, 'center', 10)
            r.text(surf, puzzles.GOALS[spec.goal], W / 2, 200, (255, 255, 255), 'center', 7.5)
        else:
            r.text(surf, 'SOLVE THE ONE BEFORE TO OPEN THIS', W / 2, 192, UI.SOFT, 'center', 8)
        r.text(surf, 'ARROWS CHOOSE    A PLAY    B BACK', W / 2, 222, UI.SOFT, 'center', 7)


def star(r, surf, x, y, size, col):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        d = size if i % 2 == 0 else size * 0.45
        pts.append((r.px(x + math.cos(a) * d), r.px(y + math.sin(a) * d)))
    pygame.draw.polygon(surf, col, pts)


class PuzzleScene(CurlingScene):
    """One of Steinar's puzzles on the ice: Dag pushes every stone, and Steinar only watches."""

    def __init__(self, game, number, rand=None):
        super().__init__(game, '1-V', rand=rand)
        self.number = number
        self.match = puzzles.Puzzle(number, rand)
        self.better = False
        self.ready()

    @property
    def trolls_turn(self):
        return False

    def update(self):
        m = self.match
        if m.state == 'done' and not self.stopped and self.t > 30 and self.c.back():
            self.sfx('menu_back')
            self.game.replace(PuzzleListScene(self.game, self.number))
            return
        super().update()

    def finish(self):
        m, slot = self.match, self.game.slot
        if m.solved and slot is not None:
            self.better = puzzles.record(slot, self.number, m.stars)
            self.game.save_slot()
        self.sfx('clear' if m.solved else 'hurt')

    def leave(self):
        """A after it is over: the next puzzle if this one is solved, or this one again."""
        nxt = self.number + 1 if self.match.solved and self.number + 1 < len(puzzles.PUZZLES) else self.number
        self.game.replace(PuzzleScene(self.game, nxt))

    def give_up(self):
        self.game.replace(PuzzleListScene(self.game, self.number))

    def draw_top(self, surf, r, m):
        spec = m.spec
        r.text(surf, f'PUZZLE {self.number + 1}: {spec.name}', 10, 4, UI.GOLD, size=8.5)
        r.text(surf, puzzles.GOALS[spec.goal], 10, 16, (255, 255, 255), size=7.5)
        r.text(surf, f'PAR {spec.par}', W - 10, 4, UI.SOFT, 'right', 8)
        for i in range(m.left(0) if m.state in ('ready', 'moving') else 0):
            r.dot(surf, W - 14 - i * 9, 20, 3, COLOURS[0] + (255,))
        self.draw_map(surf, r, m)

    def draw_bottom(self, surf, r, m, mine):
        if m.state != 'done':
            if m.state == 'ready' and m.thrown == 0 and self.t < 200:
                for i, line in enumerate(wrap(m.spec.line, 56)):
                    r.text(surf, line, W / 2, 190 + i * 10, (200, 230, 255), 'center', 7)
                return
            super().draw_bottom(surf, r, m, mine)
            return
        y = 200
        if m.solved:
            r.text(surf, 'SOLVED!', W / 2 - 30, y - 6, UI.GOLD, 'center', 14)
            for s in range(3):
                star(r, surf, W / 2 + 26 + s * 16, y + 2, 6, UI.GOLD if s < m.stars else (60, 52, 80))
        else:
            r.text(surf, 'NOT THIS TIME', W / 2, y - 6, (255, 160, 140), 'center', 13)
        r.text(surf, SAYS[m.stars], W / 2, y + 12, (200, 230, 255), 'center', 7.5)
        nxt = 'A NEXT PUZZLE' if m.solved and self.number + 1 < len(puzzles.PUZZLES) else 'A TRY AGAIN'
        r.text(surf, nxt + '    B ALL PUZZLES', W / 2, 224, UI.SOFT, 'center', 7)
