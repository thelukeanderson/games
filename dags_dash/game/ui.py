"""What every screen is built from: the Scene base class, menus and a few shared drawings."""
import math

import pygame

from .consts import H, W
from .looks import UI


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


class Menu:
    """A vertical list of choices. Items are labels, or functions returning a label."""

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
            r.text(surf, ('›  ' + s + '  ‹') if on and blink else s, W / 2, y + i * gap, UI.GOLD if on else UI.GREY, 'center', size)


def mitten_row(surf, r, found, cx, y, bright=None):
    """The level's three mittens, centred on cx: found ones solid, others faint. `bright`, if
    given, is the ones found this time (the rest of `found` were found before)."""
    for i in range(3):
        on = i in found
        alpha = 255 if on and (bright is None or i in bright) else 150 if on else 45
        r.sprite(surf, 'mitten', 0, cx - 14 + i * 14, y, alpha=alpha)
