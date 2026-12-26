"""Bestefar's cabin, above 1-3 on the map: every mitten found hangs on the wall, and the wardrobe
holds the outfits they have earned (outfits.py)."""
import math

import pygame

from . import campaign, outfits
from .consts import H, W
from .looks import UI
from .ui import Scene, triangle
from .worldmap import MapScene

LEVELS = [lid for lid in campaign.LEVELS if campaign.has_mittens(lid)]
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
        elif c.was_pressed('UP'):
            from .arcade import ArcadeScene
            self.sfx('menu_ok')
            self.game.save_slot()
            self.game.replace(ArcadeScene(self.game))
        elif c.was_pressed('DOWN'):
            from .daily import DayScene
            self.sfx('menu_ok')
            self.game.save_slot()
            self.game.replace(DayScene(self.game))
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
        self.arcade(surf, k)
        self.calendar(surf, slot, k)
        r.sprite(surf, 'bestefar', int(k * 0.05), 194, FLOOR + 6)
        self.wardrobe(surf, slot)
        r.text(surf, "LEFT / RIGHT LOOK   A WEAR   UP ARCADE   DOWN TODAY'S THREE   B MAP", W / 2, 227, UI.SOFT, 'center', 6.5)

    def calendar(self, surf, slot, k):
        """The calendar on the wall: Down plays Today's Three. It is ticked off once they are done."""
        from . import daily
        r = self.r
        x, y = 209, 46
        day = daily.today()
        pygame.draw.rect(surf, (244, 238, 222), (r.px(x), r.px(y), r.px(22), r.px(24)), border_radius=r.px(1))
        pygame.draw.rect(surf, (200, 50, 50), (r.px(x), r.px(y), r.px(22), r.px(7)), border_radius=r.px(1))
        if daily.best(slot, day):
            pts = [(x + 5, y + 15), (x + 9.5, y + 20), (x + 17, y + 10)]
            pygame.draw.lines(surf, (40, 150, 70), False, [(r.px(a), r.px(b)) for a, b in pts], r.px(2))
        else:
            r.text(surf, str(int(day[-2:])), x + 11, y + 9, (255, 255, 255), 'center', 10)
            if k % 60 < 42:
                b = y + 27 + math.sin(k * 0.1)
                pygame.draw.polygon(surf, UI.GOLD, [(r.px(x + 7), r.px(b)), (r.px(x + 15), r.px(b)), (r.px(x + 11), r.px(b + 5))])

    def arcade(self, surf, k):
        """Bestefar's arcade cabinet, in the corner: Up plays it."""
        r = self.r
        x, top = 206, 104
        pygame.draw.rect(surf, (70, 30, 90), (r.px(x), r.px(top), r.px(28), r.px(FLOOR - top)), border_radius=r.px(2))
        pygame.draw.rect(surf, (200, 60, 80), (r.px(x - 1), r.px(top - 8), r.px(30), r.px(9)), border_radius=r.px(2))
        r.text(surf, 'ARCADE', x + 14, top - 7, (255, 236, 140), 'center', 5)
        screen = pygame.Rect(r.px(x + 4), r.px(top + 5), r.px(20), r.px(16))
        pygame.draw.rect(surf, (10, 14, 36), screen)
        for i in range(3):          # a game playing to itself on the screen
            y = top + 8 + i * 4 + math.sin(k * 0.05 + i) * 1.5
            pygame.draw.line(surf, ((90, 255, 170), (120, 200, 255), (220, 140, 255))[i], (r.px(x + 6), r.px(y)), (r.px(x + 22), r.px(y)), max(1, r.R))
        pygame.draw.rect(surf, (40, 16, 56), (r.px(x + 2), r.px(top + 25), r.px(24), r.px(8)))
        r.dot(surf, x + 9, top + 29, 1.6, (230, 60, 60, 255))
        r.dot(surf, x + 19, top + 29, 1.6, (60, 160, 240, 255))
        if k % 60 < 42:
            y = top - 12 + math.sin(k * 0.1)
            pygame.draw.polygon(surf, UI.GOLD, [(r.px(x + 10), r.px(y)), (r.px(x + 18), r.px(y)), (r.px(x + 14), r.px(y - 5))])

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


