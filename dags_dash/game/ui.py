"""What every screen is built from: the Scene base class, menus and a few shared drawings."""
import math

import pygame

from .consts import H, W
from .looks import UI

INK = (28, 16, 48)       # the game's dark outline


class Scene:
    def __init__(self, game):
        self.game = game
        self.t = 0

    @property
    def c(self):
        return self.game.controls

    @property
    def r(self):
        return self.game.renderer

    def sfx(self, name):
        self.game.audio.play(name)

    def enter(self):
        pass

    def resume(self):
        pass

    def focus_lost(self):
        pass

    def quitting(self):
        """The game is closing with this scene on top."""
        pass

    def update(self):
        self.t += 1

    def draw(self, surf):
        pass

    # shared drawing
    def backdrop(self, surf):
        """The starry purple card behind menus and level cards."""
        bg = getattr(self.game, '_backdrop', None)
        R = self.r.R
        if bg is None or bg[0] != (UI.name, R):
            img = pygame.Surface((W * R, H * R))
            img.fill(UI.BG)
            steps = 40
            for i in range(steps):
                k = i / steps
                col = [round(a + (b - a) * k) for a, b in zip(UI.BG, UI.GLOW)]
                pygame.draw.circle(img, col, (W * R // 2, H * R // 2), round(220 * R * (1 - k)))
            bg = self.game._backdrop = ((UI.name, R), img)
        surf.blit(bg[1], (0, 0))
        k = self.game.frame
        for i in range(30 if UI.STARS else 0):
            a = 0.15 + 0.3 * abs(math.sin(k / 50 + i))
            self.r.dot(surf, (i * 97) % W, (i * 57) % H, 0.6, (255, 255, 255, round(a * 255)))

    def shade(self, surf, alpha=180):
        s = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        s.fill(UI.BG + (alpha,))
        surf.blit(s, (0, 0))


def triangle(r, surf, x, y, size, col, side):
    """A little arrow pointing left (side -1) or right (1), its middle at (x, y)."""
    for s, c in ((size + 1.2, INK), (size, col)):
        pts = [(x + side * s, y), (x - side * s * 0.7, y - s), (x - side * s * 0.7, y + s)]
        pygame.draw.polygon(surf, c, [(r.px(a), r.px(b)) for a, b in pts])


class Bar:
    """A menu item that is a level from 0 to 10, drawn as ten pips. (Drawn, not written: the
    game's font has no blocks or arrows in it.)"""
    PIP, GAP = 5, 2.5

    def __init__(self, name, get):
        self.name, self.get = name, get

    def __call__(self):
        return f'{self.name}   {self.get()}'

    def draw(self, r, surf, y, col, size):
        wide = 10 * (self.PIP + self.GAP)
        x = W / 2 + (r.text_width(self.name, size) + 10 - wide) / 2
        r.text(surf, self.name, x - 10, y, col, 'right', size)
        line = max(1, r.R // 2)
        for i in range(10):
            box = pygame.Rect(r.px(x + i * (self.PIP + self.GAP)), r.px(y + 1), r.px(self.PIP), r.px(size * 0.95))
            pygame.draw.rect(surf, INK, box.inflate(2 * r.R, 2 * r.R), border_radius=r.R)
            if i < self.get():
                pygame.draw.rect(surf, col, box)
            else:
                pygame.draw.rect(surf, UI.GLOW, box)
                pygame.draw.rect(surf, col, box, width=line)


class Choice:
    """A menu item Left and Right change, with an arrow on each side of what is chosen."""

    def __init__(self, name, get):
        self.name, self.get = name, get

    def __call__(self):
        return f'{self.name}   {self.get()}'

    def draw(self, r, surf, y, col, size):
        value = self.get()
        wide = r.text_width(value, size) + 22
        x = W / 2 + (r.text_width(self.name, size) + 10 - wide) / 2
        r.text(surf, self.name, x - 10, y, col, 'right', size)
        r.text(surf, value, x + wide / 2, y, col, 'center', size)
        for side, ax in ((-1, x + 4), (1, x + wide - 4)):
            triangle(r, surf, ax, y + size * 0.62, size * 0.3, col, side)


class Menu:
    """A vertical list of choices. Items are labels, functions returning a label, or Bars and
    Choices, which draw themselves."""

    def __init__(self, scene, items, sel=0):
        self.scene = scene
        self.items = items
        self.sel = sel

    def label(self, i):
        it = self.items[i]
        return it() if callable(it) else it

    def update(self):
        c = self.scene.c
        if c.nav('UP'):
            self.sel = (self.sel - 1) % len(self.items)
            self.scene.sfx('menu_move')
        elif c.nav('DOWN'):
            self.sel = (self.sel + 1) % len(self.items)
            self.scene.sfx('menu_move')
        elif c.confirm():
            self.scene.sfx('menu_ok')
            return True
        return False

    def draw(self, surf, y, gap=16, size=10):
        r = self.scene.r
        blink = self.scene.game.frame % 60 < 44
        for i in range(len(self.items)):
            s = self.label(i)
            on = i == self.sel
            if hasattr(self.items[i], 'draw'):
                self.items[i].draw(r, surf, y + i * gap, UI.GOLD if on else UI.GREY, size)
                if on and blink:
                    r.text(surf, '›', 34, y + i * gap, UI.GOLD, 'center', size)
                    r.text(surf, '‹', W - 34, y + i * gap, UI.GOLD, 'center', size)
                continue
            r.text(surf, ('›  ' + s + '  ‹') if on and blink else s, W / 2, y + i * gap, UI.GOLD if on else UI.GREY, 'center', size)


def mitten_row(surf, r, found, cx, y, bright=None):
    """The level's three mittens, centred on cx: found ones solid, others faint. `bright`, if
    given, is the ones found this time (the rest of `found` were found before)."""
    for i in range(3):
        on = i in found
        alpha = 255 if on and (bright is None or i in bright) else 150 if on else 45
        r.sprite(surf, 'mitten', 0, cx - 14 + i * 14, y, alpha=alpha)
