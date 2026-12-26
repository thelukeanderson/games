"""Bestefar's lessons on the screen: when one shows, and the panel it shows in (what he teaches is
in lessons.py)."""
import pygame

from . import lessons
from .consts import T, W
from .looks import UI
from .ui import INK

KEYS = {'A': 'Z', 'B': 'X', 'START': 'ENTER'}       # the buttons' names on a keyboard
LINGER = 14             # frames in front of a door before its button shows: not as he runs past
ARROWS = ('LEFT', 'RIGHT', 'UP', 'DOWN')


class Teaching:
    """One level's lessons. Bestefar talks when Dag comes near; once seen, Dag has to stand still by
    him to hear it again. It never stops the game."""
    X, Y, WIDE, HIGH = 36, 37, 248, 62

    def __init__(self, scene):
        self.scene = scene
        self.name = None        # the lesson on show
        self.t = 0              # how long it has been up
        self.left = 0           # frames a lesson without Bestefar stays
        self.fade = 0.0
        self.still = 0
        self.offered = 0        # how long he has been where a button would take him somewhere
        self.on = scene.game.settings['tips']
        if not self.on:
            scene.world.teachers = []
            if scene.world.other:
                scene.world.other['teachers'] = []

    @property
    def seen(self):
        return self.scene.game.slot['lessons']

    def update(self, before):
        """After each step of the world; before is lessons.state() from just before it."""
        w = self.scene.world
        self.offered = self.offered + 1 if self.on and w.offer() else 0
        if not self.on or w.state != 'play':
            self.hide()
            return
        self.still = self.still + 1 if w.P.on and abs(w.P.vx) < 0.1 else 0
        new = lessons.moment(before, w)
        near = next((b.name for b in w.teachers if abs(b.x - w.P.x) < lessons.NEAR), None)
        if new and new not in self.seen:
            self.show(new, lessons.SHOW)
        elif near and near != self.name and not self.left and (near not in self.seen or self.still > lessons.STILL):
            self.show(near, 0)
        elif self.left:
            self.left -= 1
            if not self.left:
                self.hide()
        elif self.name and self.name != near:
            self.hide()
        if self.name:
            self.t += 1
            self.fade = min(1.0, self.fade + 0.1)
            if self.t == 60 and self.name not in self.seen:
                self.seen.append(self.name)

    def show(self, name, left):
        self.name, self.t, self.left = name, 0, left
        self.fade = 0.0
        self.scene.sfx('tick')
        self.scene.game.log.note('lesson', name=name)

    def hide(self):
        self.name, self.left = None, 0

    @property
    def offering(self):
        return self.offered > LINGER

    # ---------- drawing ----------
    def draw_offer(self, surf):
        """Over his head, the button for the door, hatch or pipe he is at."""
        w, r = self.scene.world, self.scene.r
        key = w.offer()
        if not self.offering or not key:
            return
        x = w.P.x + w.P.w / 2 - w.cam
        self.cap(surf, r, key, x - 5.5, w.P.y - 17 - (self.offered // 18) % 2 * 1.5, 11, True)

    def draw(self, surf):
        self.draw_offer(surf)
        if not self.name:
            return
        r = self.scene.r
        lesson = lessons.LESSONS[self.name]
        shot = lesson.demo(self.t)
        big = pygame.Rect(r.px(self.X), r.px(self.Y), r.px(self.WIDE), r.px(self.HIGH))
        panel = pygame.Surface(big.size, pygame.SRCALPHA)
        # everything is drawn on a copy of the picture, so the whole panel can fade in together
        back = surf.subsurface(big).copy()
        ox, oy = r.ox, r.oy
        r.ox = r.oy = 0
        pygame.draw.rect(panel, UI.PANEL + (225,), panel.get_rect(), border_radius=r.px(6))
        surf.blit(panel, big)
        pygame.draw.rect(surf, UI.GOLD, big, width=max(1, r.R // 2), border_radius=r.px(6))
        self.draw_demo(surf, r, shot)
        x = self.X + lessons.STAGE + 14
        r.text(surf, lesson.title, x, self.Y + 5, UI.GOLD, size=9.5)
        self.draw_words(surf, r, lesson.text, x, self.Y + 20, self.X + self.WIDE - 6 - x, shot.keys)
        r.ox, r.oy = ox, oy
        if self.fade < 1:
            back.set_alpha(round(255 * (1 - self.fade)))
            surf.blit(back, big)

    def label(self, key):
        """A button by the name it has on what is being played on."""
        return key if self.scene.c.pad_name() else KEYS.get(key, key)

    def draw_words(self, surf, r, text, x, y, wide, held):
        cx = x
        for is_key, word in lessons.words(text):
            if is_key and word in ARROWS:
                w = 11
            elif is_key:
                word_shown = self.label(word)
                w = r.text_width(word_shown, 7) + 7
            else:
                w = r.text_width(word, 7.5)
            if word[0] in ',.:!' and cx > x:
                cx -= 2.6               # punctuation sits against the button before it
            elif cx + w > x + wide:
                cx, y = x, y + 12
            if is_key:
                self.cap(surf, r, word, cx, y - 0.5, w, word in held)
            else:
                r.text(surf, word, cx, y, (255, 255, 255), size=7.5)
            cx += w + 3

    def cap(self, surf, r, key, x, y, w, lit):
        """A button: gold while the little Dag is pressing it."""
        box = pygame.Rect(r.px(x), r.px(y), r.px(w), r.px(10))
        pygame.draw.rect(surf, INK, box.inflate(2 * r.R, 2 * r.R), border_radius=r.px(3))
        pygame.draw.rect(surf, UI.GOLD if lit else (232, 230, 240), box, border_radius=r.px(2.4))
        if key in ARROWS:
            self.arrow(surf, r, key, x + w / 2, y + 5)
        else:
            img = r.A.text(self.label(key), INK, 7, False)
            surf.blit(img, (box.centerx - img.get_width() // 2, box.centery - img.get_height() // 2))

    @staticmethod
    def arrow(surf, r, key, x, y):
        dx, dy = {'LEFT': (-1, 0), 'RIGHT': (1, 0), 'UP': (0, -1), 'DOWN': (0, 1)}[key]
        pts = [(x + dx * 3.2, y + dy * 3.2), (x - dx * 2.2 + dy * 3, y - dy * 2.2 + dx * 3), (x - dx * 2.2 - dy * 3, y - dy * 2.2 - dx * 3)]
        pygame.draw.polygon(surf, INK, [(r.px(a), r.px(b)) for a, b in pts])

    def draw_demo(self, surf, r, shot):
        x0, floor = self.X + 6, self.Y + self.HIGH - 10
        stage = pygame.Rect(r.px(x0), r.px(self.Y + 5), r.px(lessons.STAGE), r.px(self.HIGH - 10))
        pygame.draw.rect(surf, (126, 184, 232), stage)
        surf.set_clip(stage)
        tiles = r.A.tiles('meadow')
        holes = [x for name, _, x, _ in shot.props if name in ('hole', '#K')]
        for i in range(lessons.STAGE // T + 1):
            if not any(abs(i * T + T / 2 - h) < T / 2 + (2 if len(holes) else 0) for h in holes):
                surf.blit(tiles['Gtop'][i % 3], (r.px(x0 + i * T), r.px(floor)))
        hero = shot.hero
        if hero and hero[3] < 0:
            self.draw_hero(surf, r, hero, x0, floor)        # going down: the hatch is in front of him
        for name, i, x, h in shot.props:
            if name.startswith('#'):
                surf.blit(tiles[name[1]][0], (r.px(x0 + x - T / 2), r.px(floor - h - T)))
            elif name == 'lunchbox':
                r.lunchbox(surf, x0 + x, floor - h, 0)
            elif name not in ('hole', 'water'):
                r.sprite(surf, name, i, x0 + x, floor - h - (6 if name in ('gem', 'snowshot', 'berry') else 0))
        if hero and hero[3] >= 0:
            self.draw_hero(surf, r, hero, x0, floor)
        if any(p[0] == 'water' for p in shot.props):
            sea = pygame.Surface(stage.size, pygame.SRCALPHA)
            sea.fill((20, 90, 160, 110))
            surf.blit(sea, stage)
        surf.set_clip(None)
        pygame.draw.rect(surf, INK, stage, width=max(1, r.R // 2))

    @staticmethod
    def draw_hero(surf, r, hero, x0, floor):
        name, i, x, h, left = hero
        r.sprite(surf, name, i, x0 + x, floor - h, left)


def bubble(surf, r, world, seen, frame):
    """A '!' over Bestefar while he has something new to say."""
    for b in world.teachers:
        x = b.x + b.w / 2 - world.cam
        if b.name not in seen and -20 < x < W + 20:
            r.text(surf, '!', x, b.y - 49 - (frame // 20) % 2 * 1.5, UI.GOLD, 'center', 12)
