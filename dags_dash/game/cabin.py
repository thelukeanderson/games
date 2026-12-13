"""Bestefar's cabin, above 1-3 on the map: every mitten found hangs on the wall, and the wardrobe
holds the outfits they have earned (outfits.py)."""
import math

import pygame

from . import campaign, outfits
from .consts import H, W
from .looks import UI
from .ui import Scene, triangle
from .worldmap import MapScene

LEVELS = [lid for lid in campaign.LEVELS if not campaign.is_boss(lid)]
ACROSS = 13             # levels side by side on the wall, each with its mittens one under another
X0, Y0, DX, DY = 18, 50, 15, 12
FLOOR = 184


def peg(i, j):
    """Where on the wall mitten j of the i-th level hangs."""
    return X0 + i % ACROSS * DX, Y0 + (i // ACROSS) * (3 * DY + 6) + j * DY


class CabinScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        slot = game.slot
        self.sel = outfits.IDS.index(outfits.wearing(slot))
        self.new = outfits.news(slot)
        slot['wardrobe'] = outfits.unlocked(slot)
        self._small = None

    def enter(self):
        self.game.audio.music('map')

    def update(self):
        super().update()
        c, slot = self.c, self.game.slot
        for key, d in (('LEFT', -1), ('RIGHT', 1)):
            if c.nav(key):
                self.sel = (self.sel + d) % len(outfits.OUTFITS)
                self.sfx('menu_move')
        if c.confirm():
            if outfits.wear(slot, self.sel):
                self.sfx('power')
                self.game.save_slot()
            else:
                self.sfx('bump')
        elif c.back():
            self.sfx('menu_back')
            self.game.save_slot()
            self.game.replace(MapScene(self.game))

    # ---------- drawing ----------
    def draw(self, surf):
        r, R, k = self.r, self.r.R, self.game.frame
        slot = self.game.slot
        surf.fill((94, 58, 34))
        for i in range(11):         # log walls
            y = r.px(i * 18)
            pygame.draw.rect(surf, (112, 70, 40), (0, y + r.px(1.5), W * R, r.px(13)))
            pygame.draw.line(surf, (62, 36, 22), (0, y + r.px(17)), (W * R, y + r.px(17)), max(1, R))
        pygame.draw.rect(surf, (70, 44, 28), (0, r.px(FLOOR - 6), W * R, H * R))
        for i in range(5):
            pygame.draw.line(surf, (48, 28, 18), (0, r.px(FLOOR - 6 + i * 13)), (W * R, r.px(FLOOR - 6 + i * 13)), max(1, R // 2))
        r.text(surf, "BESTEFAR'S CABIN", W / 2, 8, UI.GOLD, 'center', 14)
        n = campaign.mitten_count(slot)
        r.text(surf, f'{n} OF {campaign.TOTAL_MITTENS} MITTENS HOME AGAIN', X0 - 4, 30, (255, 255, 255), size=7.5)
        self.wall(surf, slot)
        r.sprite(surf, 'bestefar', int(k * 0.05), 222, FLOOR + 6)
        self.wardrobe(surf, slot)
        r.text(surf, 'LEFT / RIGHT LOOK    A WEAR    B BACK TO THE MAP', W / 2, 227, UI.SOFT, 'center', 7)

    def wall(self, surf, slot):
        r = self.r
        if self._small is None or self._small[0] != r.R:
            img, _, _ = r.A.sprite('mitten').get(0)
            self._small = (r.R, pygame.transform.smoothscale(img, (round(img.get_width() * 0.78), round(img.get_height() * 0.78))))
        small = self._small[1]
        for i, lid in enumerate(LEVELS):
            found = slot['mittens'].get(lid, [])
            for j in range(campaign.MITTENS_PER_LEVEL):
                x, y = peg(i, j)
                r.dot(surf, x, y - 5, 1.1, (40, 24, 16, 255))
                if j in found:
                    surf.blit(small, (r.px(x) - small.get_width() // 2, r.px(y) - small.get_height() // 2))

    def wardrobe(self, surf, slot):
        r, k = self.r, self.game.frame
        o = outfits.OUTFITS[self.sel]
        mine = self.sel < outfits.unlocked(slot)
        x, worn = 274, outfits.wearing(slot)
        box = pygame.Rect(r.px(x - 34), r.px(98), r.px(68), r.px(FLOOR - 92))
        pygame.draw.rect(surf, (52, 32, 22), box, border_radius=r.px(4))
        pygame.draw.rect(surf, UI.GOLD if mine else UI.GREY, box, width=max(1, r.R), border_radius=r.px(4))
        # shown in the outfit he is looking at, whatever he has on
        r.dress(o.id)
        r.sprite(surf, 'hero_card_walk' if mine else 'hero_card_stand', int(k * 0.15) if mine else 0, x, FLOOR - 2, alpha=None if mine else 70)
        r.dress(worn)
        for side in (-1, 1):
            triangle(r, surf, x + side * (28 + math.sin(k * 0.12)), 140, 4, UI.GOLD, side)
        name = o.name if r.text_width(o.name, 7) < 96 else o.name.replace(' ', '\n', 1)
        for i, line in enumerate(reversed(name.split('\n'))):
            r.text(surf, line, x, 86 - i * 10, UI.GOLD if mine else UI.SOFT, 'center', 7.5)
        state = 'WEARING IT' if o.id == worn else 'PRESS A' if mine else f'{o.mittens} MITTENS'
        r.text(surf, state, x, FLOOR + 8, (255, 255, 255) if mine else (255, 150, 130), 'center', 8)
        if self.new and self.t < 240:
            r.text(surf, 'A NEW OUTFIT FOR YOU, DAG!', 224, FLOOR + 24, UI.GOLD, 'center', 7.5)


