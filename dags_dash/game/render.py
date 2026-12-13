"""Draws a World: background, tiles, goal, characters, effects and the HUD.

Positions are worked out in game units and turned into whole pixels at the last moment, so
tiles meet without seams at any scale. Nothing here changes the World.
"""
import math

import pygame
import pygame.gfxdraw

from .consts import H, ROWS, T, W
from .looks import UI
from .world import BOLT_LAST, BOLT_WARN, RESERVE, SWITCH_TIME

TAU = math.pi * 2


def h1(n):
    x = math.sin(n * 127.1 + 311.7) * 43758.5453
    return x - math.floor(x)


# tiles drawn as shared sprites (the same in every look)
HEROES = ('hero_small', 'hero_big', 'hero_frost')       # by Dag's size


def hero_pose(w, k):
    """How Dag looks at frame k: (pose, frame of it, facing left)."""
    P = w.P
    if P.climb:         # the jumping pose, turning side to side as he goes
        return 'jump', 0, (P.face < 0) != bool(int(P.y // 6) % 2)
    if P.crouch or (P.pound and P.size):
        pose, i = 'crouch', 0
    elif w.state == 'play' and not P.on and w.in_water(P):
        pose, i = 'swim', k // 7
    elif w.state == 'dying' or (not P.on and w.state not in ('flag',)):
        pose, i = 'jump', k // 6
    elif P.skid:
        pose, i = 'skid', 0
    elif abs(P.vx) > 0.1:
        pose, i = 'walk', int(P.anim * 2)
    else:
        pose, i = ('blink', 0) if k % 220 < 6 else ('stand', int(k / 3.14))
    return pose, i, P.face < 0


SPRITE_TILES = {'O': 'cannon', 'A': 'cloud_tile', 'Z': 'rune_hatch'}
# fireworks in the Norwegian flag's red, white and blue, and the northern lights' green
FIREWORK_COLOURS = [(239, 43, 45), (255, 255, 255), (60, 110, 230), (110, 240, 170)]


def frame_of(t, n):
    """Which of n frames shows phase t (radians, one full turn per loop)."""
    return int(t / TAU * n) % n


class Renderer:
    def __init__(self, assets):
        self.A = assets
        self.R = assets.scale
        R = self.R
        # how much extra to draw: 0 at 1-2x (light, for a Raspberry Pi), 1 at 3-4x, 2 at 5-6x
        self.tier = 0 if R <= 2 else 1 if R <= 4 else 2
        self.shadow = None
        self.restyle()
        self.cave_shade = pygame.Surface((W * R, 32 * R), pygame.SRCALPHA)
        for y in range(32 * R):
            pygame.draw.line(self.cave_shade, (10, 8, 24, round(255 * (1 - y / (32 * R)))), (0, y), (W * R, y))
        self.dark = pygame.Surface((W * R, H * R), pygame.SRCALPHA)
        self.aurora = [self.make_aurora(seed) for seed in (0, 1)]
        self._holes = {}
        self._water = None
        self._rot = {}
        self.ox = self.oy = 0
        self.life_icon = None
        self.outfit = ''

    def dress(self, outfit):
        """What Dag has on from now on (an outfits.py id). The frost crystal's clothes stay as they
        are: they show what he can do."""
        if outfit != self.outfit:
            self.outfit = outfit
            self.life_icon = None

    def dressed(self, name):
        """A sprite's name with Dag's outfit on, if it is one of Dag."""
        if self.outfit and name.startswith(('hero_small_', 'hero_big_', 'hero_card_')):
            return self.outfit + '_' + name
        return name

    def restyle(self):
        """Redraw what depends on the look's colours."""
        R = self.R
        self.hud = pygame.Surface((round((W - 8) * R), round(27 * R)), pygame.SRCALPHA)
        pygame.draw.rect(self.hud, UI.PANEL + (107,), self.hud.get_rect(), border_radius=round(7 * R))
        self.life_icon = None       # Dag's look changed too
        self._squashed = {}
        self._tilted = {}

    def make_aurora(self, seed):
        """One curtain of the northern lights, two screens wide so it can scroll and wrap:
        green light hanging from a wavy top edge, fading downwards, with a purple fringe."""
        R = self.R
        w, h = 2 * W * R, 130 * R
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        green, purple = (90, 255, 170) if seed == 0 else (120, 240, 210), (190, 110, 255)
        tau = 2 * math.pi
        for x in range(0, w, max(1, R // 2)):
            u = x / w
            top = (16 + seed * 14 + 10 * math.sin(u * tau * 2 + seed * 2) + 6 * math.sin(u * tau * 5 + seed)) * R
            length = (40 + 22 * math.sin(u * tau * 3 + seed * 4) + 10 * math.sin(u * tau * 7)) * R
            bright = 0.45 + 0.55 * max(0.0, math.sin(u * tau * 4 + seed * 1.7)) ** 0.6
            for y in range(int(top) - 4 * R, int(top + length), max(1, R // 2)):
                if y < 0:
                    continue
                if y < top:
                    a, col = 0.35 * bright * (1 - (top - y) / (4 * R)), purple
                else:
                    a, col = bright * (1 - (y - top) / length) ** 1.6, green
                pygame.draw.rect(surf, col + (round(150 * max(0.0, min(1.0, a))),), (x, y, max(1, R // 2), max(1, R // 2)))
        return surf

    # ---------- small helpers ----------
    def px(self, v):
        return round(v * self.R)

    def sprite(self, surf, name, i, x, y, flip_x=False, flip_y=False, alpha=None):
        """Draw a sprite frame with its anchor at screen position (x, y) in game units."""
        name = self.dressed(name)
        img, ax, ay = self.A.sprite(name).get(i, flip_x, flip_y)
        if alpha is not None:
            img.set_alpha(alpha)
        surf.blit(img, (round(x * self.R - ax) + self.ox, round(y * self.R - ay) + self.oy))
        if alpha is not None:
            img.set_alpha(255)        # not None: on pygame 2.6 that strips the art's own transparency

    def squashed(self, surf, name, i, x, y, flip_x, k):
        """A sprite standing at (x, y) pulled taller (k above 0) or squashed flatter (below 0),
        keeping its bulk."""
        k = round(k * 25) / 25          # a few steps are plenty, and can be kept
        if not k:
            self.sprite(surf, name, i, x, y, flip_x)
            return
        name = self.dressed(name)
        key = (name, i % self.A.sprite(name).n, flip_x, k)
        got = self._squashed.get(key)
        if got is None:
            if len(self._squashed) > 200:
                self._squashed.clear()
            img, ax, ay = self.A.sprite(name).get(i, flip_x)
            sx, sy = 1 - k * 0.8, 1 + k
            img = pygame.transform.smoothscale(img, (max(1, round(img.get_width() * sx)), max(1, round(img.get_height() * sy))))
            got = self._squashed[key] = (img, ax * sx, ay * sy)
        img, ax, ay = got
        surf.blit(img, (round(x * self.R - ax) + self.ox, round(y * self.R - ay) + self.oy))

    def tilted(self, surf, name, i, x, y, h, flip_x, deg):
        """A sprite standing at (x, y) and h tall, leaned deg degrees to the right (below 0: left)
        about its middle."""
        deg = round(deg / 5) * 5
        name = self.dressed(name)
        key = (name, i % self.A.sprite(name).n, flip_x, h, deg)
        got = self._tilted.get(key)
        if got is None:
            if len(self._tilted) > 200:
                self._tilted.clear()
            img, ax, ay = self.A.sprite(name).get(i, flip_x)
            # from the middle of the body to the middle of the picture, turned along with it
            mid = pygame.Vector2(img.get_width() / 2 - ax, img.get_height() / 2 - ay + h / 2 * self.R).rotate(deg)
            img = pygame.transform.rotozoom(img, -deg, 1)
            got = self._tilted[key] = (img, img.get_width() / 2 - mid.x, img.get_height() / 2 - mid.y)
        img, ax, ay = got
        surf.blit(img, (round(x * self.R - ax) + self.ox, round((y - h / 2) * self.R - ay) + self.oy))

    def dot(self, surf, x, y, r, color):
        pygame.gfxdraw.filled_circle(surf, self.px(x) + self.ox, self.px(y) + self.oy, max(1, self.px(r)), color)

    def ellipse(self, surf, x, y, rx, ry, color):
        pygame.gfxdraw.filled_ellipse(surf, self.px(x) + self.ox, self.px(y) + self.oy, max(1, self.px(rx)), max(1, self.px(ry)), color)

    def text(self, surf, s, x, y, color=(255, 255, 255), align='left', size=8):
        img = self.A.text(s, color, size)
        X = self.px(x)
        if align == 'center':
            X -= img.get_width() // 2
        elif align == 'right':
            X -= img.get_width()
        surf.blit(img, (X, self.px(y) - round(size * 0.12 * self.R)))

    def text_width(self, s, size=8):
        return self.A.font(size).size(s)[0] / self.R

    def hole(self, r):
        """A soft round cut-out for the darkness: strongest in the middle, fading out at r."""
        h = self._holes.get(r)
        if h is None:
            n = self.px(r)
            h = pygame.Surface((2 * n, 2 * n), pygame.SRCALPHA)
            steps = 24
            for i in range(steps):
                k = 1 - i / steps
                pygame.draw.circle(h, (0, 0, 0, round(255 * min(1, (1 - k) * 1.6))), (n, n), max(1, round(n * k)))
            h = self._holes[r] = h
        return h

    # ---------- background ----------
    def copies(self, cam, span, f, m, fn):
        o = cam * f
        n0 = math.floor(o / span)
        i = -1
        while i * span - o % span < W + span:
            fn(i * span - o % span, (n0 + i) % m)
            i += 1

    def background(self, surf, theme, cam, k, wind=0.0, sky_only=False):
        b = self.A.background(theme)
        surf.blit(b['sky'], (0, 0))
        if theme == 'night':
            for i in range(40):
                x = (i * 73 - cam * 0.05) % (W + 20) - 10
                y = 8 + (i * 41) % 120
                a = 0.4 + 0.6 * abs(math.sin(k / 40 + i * 2))
                self.dot(surf, x, y, 0.5 if i % 5 else 0.9, (255, 255, 240, round(a * 255)))
            # the northern lights: two curtains drifting slowly and breathing in and out
            for j, img in enumerate(self.aurora):
                span = img.get_width()
                x = -((cam * 0.04 * self.R + k * (0.25 + j * 0.15) * self.R) % span)
                img.set_alpha(round(255 * (0.55 + 0.35 * math.sin(k / (90 + j * 40) + j * 2))))
                while x < W * self.R:
                    surf.blit(img, (round(x), 0))
                    x += span
                img.set_alpha(255)        # not None: on pygame 2.6 that strips the art's own transparency
        if sky_only:
            # a sky garden: high above the hills, only clouds drifting by below
            for i in range(7):
                x = (i * 83 - cam * 0.3 - k * 0.05) % (W + 80) - 40
                y = 150 + (i * 37) % 70
                self.ellipse(surf, x, y, 30 + (i * 13) % 20, 9, (255, 255, 255, 90 if theme == 'night' else 150))
            return
        for i, (img, f, y0, period) in enumerate(b['layers']):
            if i == b['live_first']:
                self.live(surf, theme, cam, k, wind)
            o = (cam * f) % period
            x = -o
            while x < W:
                surf.blit(img, (round(x * self.R), round(y0 * self.R)))
                x += period
        if b['live_first'] is None:
            self.live(surf, theme, cam, k, wind)

    def live(self, surf, theme, cam, k, wind):
        if theme == 'cave':
            def drip(x, idx):
                dt = (k * 0.006 + h1(idx)) % 1
                if dt < 0.8:
                    self.ellipse(surf, x + 13, 24 + 26 + h1(idx) * 34 + dt * 120, 0.7, 1.1, (140, 220, 255, 178))
            self.copies(cam, 56, 0.35, 6, drip)
            surf.blit(self.cave_shade, (0, 0))

            def glow(x, idx):
                cx, by = x + 50, H - 30
                a = 0.25 + math.sin(k * 0.04 + idx) * 0.1
                img, ax, ay = self.A.sprite('glow_crystal').get(0)
                img.set_alpha(round(a * 255))
                surf.blit(img, (self.px(cx) - ax, self.px(by - 10) - ay), pygame.Rect(0, 0, img.get_width(), round(ay + 10 * self.R)))
                img.set_alpha(255)        # not None: on pygame 2.6 that strips the art's own transparency
            self.copies(cam, 110, 0.5, 3, glow)
            for i in range(16):
                x = (i * 97 - cam * 0.5) % (W + 40) - 20
                y = 40 + (i * 53) % 140
                tw = (math.sin(k / 20 + i) + 1) / 2
                self.dot(surf, x, y, 1.4, (160, 255, 235, round(tw * 0.5 * 255)))
                self.dot(surf, x, y, 0.6, (220, 255, 250, round(tw * 255)))
        elif theme == 'dusk':
            # gulls wheeling in front of the low midnight sun
            for i in range(3):
                bx = (k * 0.3 + i * 90 - cam * 0.15) % (W + 40) - 20
                by = 60 + i * 14 + math.sin(k * 0.05 + i) * 3
                f = math.sin(k * 0.2 + i) * 2
                pts = [(bx - 4, by - f), (bx - 2, by - 1), (bx, by), (bx + 2, by - 1), (bx + 4, by - f)]
                pygame.draw.lines(surf, (250, 250, 255), False, [(self.px(x), self.px(y)) for x, y in pts], max(1, self.px(0.7)))
        elif theme == 'night':
            for i in range(10):
                x = (i * 113 - cam * 0.6 + math.sin(k / 40 + i) * 10) % (W + 20) - 10
                y = 110 + (i * 37) % 80 + math.cos(k / 30 + i) * 6
                on = (math.sin(k / 25 + i * 3) + 1) / 2
                self.sprite(surf, 'glow_firefly', 0, x, y, alpha=round(on * 0.9 * 255))
        elif theme == 'gold':
            # golden leaves on the wind
            for i in range(14):
                x = (i * 79 + math.sin(k / 40 + i) * 14 - cam * 0.55 + k * 0.25) % (W + 20) - 10
                y = (i * 43 + k * (0.22 + (i % 3) * 0.08)) % H
                self.ellipse(surf, x, y, 0.5 + 1.3 * abs(math.sin(k * 0.06 + i)), 1.0, (255, 226, 110, 220))
        elif theme == 'deep':
            # motes of light drifting down, and bubbles going up
            for i in range(22):
                x = (i * 67 + math.sin(k / 45 + i) * 9 - cam * 0.5) % (W + 20) - 10
                up = i % 3 == 0
                y = (i * 41 + k * (-0.5 if up else 0.12)) % H
                self.dot(surf, x, y, 1.2 if up else 0.6, (200, 255, 250, 120 if up else 90))
        elif theme == 'storm':
            # slanting rain
            for i in range(46):
                x = (i * 43 - k * 2.2 - cam * 0.8) % (W + 20) - 10
                y = (i * 71 + k * 6.5) % (H + 20) - 10
                pygame.draw.line(surf, (170, 190, 214), (self.px(x), self.px(y)), (self.px(x - 2.6), self.px(y + 8)), max(1, self.R // 2))
        elif theme == 'work':
            # sparks from the furnaces
            for i in range(16):
                x = (i * 89 + math.sin(k / 20 + i) * 8 - cam * 0.5) % (W + 20) - 10
                y = H - (i * 47 + k * (0.6 + i % 3 * 0.25)) % (H - 30)
                self.dot(surf, x, y, 0.8, (255, 170 + i % 4 * 20, 80, round(230 * max(0.0, y / H))))
        elif theme == 'snow':
            for i in range(40):
                x = (i * 67 + math.sin(k / 50 + i) * 12 - cam * 0.5 + k * wind * 1.5) % W
                y = (i * 29 + k * (0.3 + (i % 3) * 0.15)) % H
                self.dot(surf, x, y, 0.7 if i % 4 else 1.2, (255, 255, 255, 230))

    # ---------- extra detail (3x and up) ----------
    def ambient(self, surf, theme, cam, k, wind):
        """Life in the air between the far scenery and the level: more of it at higher detail."""
        n = 1 if self.tier == 1 else 2
        if theme == 'meadow':
            # butterflies fluttering by, and pollen drifting in the sun
            for i in range(2 * n):
                x = (i * 157 + k * 0.35 - cam * 0.7) % (W + 40) - 20
                y = 120 + (i * 41) % 60 + math.sin(k * 0.04 + i * 2) * 10
                f = abs(math.sin(k * 0.35 + i))
                col = ((255, 220, 90), (255, 255, 255), (250, 150, 190), (150, 200, 255))[i % 4]
                for d in (-1, 1):
                    self.ellipse(surf, x + d * 1.6 * f, y, 1.5 * f + 0.3, 1.2, col + (230,))
                self.dot(surf, x, y, 0.5, (60, 40, 30, 255))
            for i in range(10 * n):
                x = (i * 71 + math.sin(k / 60 + i) * 14 - cam * 0.8 + k * 0.1) % W
                y = (i * 37 - k * 0.08) % (H - 40) + 20
                a = round((0.5 + 0.5 * math.sin(k / 30 + i)) * 160)
                self.dot(surf, x, y, 0.6, (255, 250, 210, a))
        elif theme == 'cave':
            # dust motes glinting in the crystals' light
            for i in range(12 * n):
                x = (i * 89 + math.sin(k / 70 + i) * 8 - cam * 0.6) % W
                y = 50 + (i * 47 + k * 0.05) % 160
                a = round((0.5 + 0.5 * math.sin(k / 25 + i * 1.7)) * 120)
                self.dot(surf, x, y, 0.5, (200, 255, 240, a))
        elif theme == 'dusk':
            # more gulls far off, and the low sun glittering on the sea
            for i in range(2 * n):
                bx = (k * 0.18 + i * 130 - cam * 0.08) % (W + 40) - 20
                by = 40 + i * 11 + math.sin(k * 0.04 + i) * 2
                f = math.sin(k * 0.18 + i * 2) * 1.2
                pts = [(bx - 2.4, by - f), (bx - 1.2, by - 0.6), (bx, by), (bx + 1.2, by - 0.6), (bx + 2.4, by - f)]
                pygame.draw.lines(surf, (230, 220, 240), False, [(self.px(x), self.px(y)) for x, y in pts], max(1, self.px(0.5)))
            for i in range(14 * n):
                x = (i * 53 - cam * 0.3) % W
                y = 150 + (i * 23) % 30
                on = math.sin(k / 9 + i * 2.3)
                if on > 0.6:
                    self.ellipse(surf, x, y, 1.6, 0.4, (255, 240, 200, round((on - 0.6) * 400)))
        elif theme == 'night':
            # more fireflies, and now and then a shooting star
            for i in range(5 * n):
                x = (i * 131 + 40 - cam * 0.75 + math.sin(k / 33 + i) * 12) % (W + 20) - 10
                y = 120 + (i * 29) % 90 + math.cos(k / 27 + i) * 7
                on = (math.sin(k / 21 + i * 2) + 1) / 2
                self.sprite(surf, 'glow_firefly', 0, x, y, alpha=round(on * 0.8 * 255))
            t = k % 400
            if t < 30:
                sx = (k // 400 * 97) % (W - 80) + 60 - t * 3
                sy = 20 + (k // 400 * 31) % 50 + t * 1.2
                for j in range(8):
                    self.dot(surf, sx + j * 1.5, sy - j * 0.6, 0.7 - j * 0.07, (255, 255, 240, round(255 * (1 - j / 8) * (1 - t / 30))))
        elif theme == 'snow':
            # a heavier fall, with big soft flakes close by
            for i in range(25 * n):
                x = (i * 47 + math.sin(k / 45 + i) * 16 - cam * 0.9 + k * wind * 2) % W
                y = (i * 31 + k * (0.45 + (i % 4) * 0.12)) % H
                big = i % 6 == 0
                self.dot(surf, x, y, 1.6 if big else 0.9, (255, 255, 255, 150 if big else 200))

    def shadows(self, surf, w, cam):
        """Soft shadows under Dag, enemies and items standing on something."""
        if self.shadow is None:
            R = self.R
            self.shadow = pygame.Surface((16 * R, 4 * R), pygame.SRCALPHA)
            for j in range(4):
                pygame.draw.ellipse(self.shadow, (0, 0, 0, 28), (j * 2 * R, j * R // 2, (16 - j * 4) * R, (4 - j) * R))
        bodies = [w.P] if w.P.on and not w.P.hidden and w.state != 'dying' else []
        bodies += [e for e in w.enemies if e.active and e.on and e.state not in ('flip', 'wait', 'hide')]
        bodies += [it for it in w.items if it.on]
        for b in bodies:
            x = b.x + b.w / 2 - cam
            if -20 < x < W + 20:
                surf.blit(self.shadow, (self.px(x - 8) + self.ox, self.px(b.y + b.h - 2) + self.oy))

    # ---------- the world ----------
    def draw_world(self, surf, w, hud=True, ghost=None):
        """The whole picture of a level. ghost is an earlier run's trials.Moment to show as well."""
        R = self.R
        cam = round(w.cam * R) / R
        k = w.frame
        theme = w.L.theme
        self.ox = self.oy = 0
        self.background(surf, theme, cam, k, w.gust() if w.L.wind else 0, sky_only=w.L.sky)
        if w.shake:
            amp = min(3, w.shake / 6)
            self.ox = round(math.sin(k * 2.1) * amp * R)
            self.oy = round(math.cos(k * 2.7) * amp * R)
        if self.tier and not w.L.sky:
            self.ambient(surf, theme, cam, k, w.gust() if w.L.wind else 0)
        self.items(surf, w, cam, behind=True, k=k)
        self.tiles(surf, w, cam, k)
        if self.tier:
            self.shadows(surf, w, cam)
        self.checkpoint(surf, w, cam, k)
        self.goal(surf, w, cam, k)
        self.platforms(surf, w, cam, k)
        self.vines(surf, w, cam)
        self.dens(surf, w, cam)
        self.items(surf, w, cam, behind=False, k=k)
        self.mittens(surf, w, cam)
        for sp in w.springs:
            if -20 < sp.x - cam < W + 20:
                self.sprite(surf, 'spring', (0, 2, 1)[min(2, (14 - sp.t) // 5)] if sp.t else 0, sp.x + sp.w / 2 - cam, sp.y + sp.h)
        for s in w.switches:
            if -20 < s.x - cam < W + 20:
                self.sprite(surf, 'switch', 1 if w.switch_t else 0, s.x + s.w / 2 - cam, s.y + s.h)
        for b in w.teachers:
            if -30 < b.x - cam < W + 30:
                self.sprite(surf, 'bestefar', int(k * 0.05), b.x + b.w / 2 - cam, b.y, w.P.x < b.x)
        self.enemies(surf, w, cam, k)
        self.hazards(surf, w, cam, k)
        if ghost and ghost.room == (w.area != 'main'):
            self.sprite(surf, f'{HEROES[ghost.size]}_{ghost.pose}', ghost.i, ghost.x - cam, ghost.y, ghost.flip, alpha=95)
        if w.boss:
            self.boss(surf, w, cam, k)
        if w.trans and w.area == 'main':
            # going into or out of a hatch: only the part of Dag above the hatch shows
            surf.set_clip((0, 0, surf.get_width(), self.px(w.hatch_y) + self.oy))
            self.player(surf, w, cam, k)
            surf.set_clip(None)
        else:
            self.player(surf, w, cam, k)
        self.fx(surf, w, cam, k)
        self.ox = self.oy = 0
        if w.L.water is not None:
            self.water(surf, w, cam, k)
        if w.L.dark:
            self.darkness(surf, w, cam)
        if w.bolt_t:
            self.lightning(surf, w, cam, k)
        if w.fade > 0:
            self.dark.fill((0, 0, 0, round(255 * w.fade)))
            surf.blit(self.dark, (0, 0))
        if hud:
            self.draw_hud(surf, w, k)

    def platforms(self, surf, w, cam, k):
        theme = w.L.theme
        R = self.R
        for pl in w.platforms:
            if pl.axis == 'pair' and pl.lead and pl.state == 'rope':
                # the rope: up from each plank to its pulley, and across between them
                b = pl.mate
                ax, bx = pl.x + 24 - cam, b.x + 24 - cam
                top = self.ROPE_Y
                col = (232, 214, 160)
                for x, y in ((ax, pl.y), (bx, b.y)):
                    pygame.draw.line(surf, col, (self.px(x) + self.ox, self.px(top) + self.oy),
                                     (self.px(x) + self.ox, self.px(y) + self.oy), max(1, R // 2 + 1))
                pygame.draw.line(surf, col, (self.px(ax) + self.ox, self.px(top - 5) + self.oy),
                                 (self.px(bx) + self.ox, self.px(top - 5) + self.oy), max(1, R // 2 + 1))
                for x in (ax, bx):
                    self.sprite(surf, 'pulley', 0, x, top)
            if not -60 < pl.x - cam < W + 10 or pl.state == 'gone':
                continue
            if pl.axis == 'fall':
                jig = math.sin(k * 2.3) * 0.8 if pl.state == 'shake' else 0
                self.sprite(surf, 'plank', 0, pl.x - cam + jig, pl.y)
            elif pl.axis == 'pair':
                self.sprite(surf, 'crate_plank', 0, pl.x - cam, pl.y)
            else:
                self.sprite(surf, 'platform_' + theme, 0, pl.x - cam, pl.y)

    ROPE_Y = 3 * T - 10     # where the balance lifts' pulleys hang: just under the HUD

    def vines(self, surf, w, cam):
        for v in w.vines:
            x = v.x + v.w / 2 - cam
            if not -20 < x < W + 20 or v.bottom - v.top < 2:
                continue
            surf.set_clip((0, 0, surf.get_width(), self.px(v.bottom) + self.oy))
            y = v.bottom - T
            i = 0
            while y > v.top:
                self.sprite(surf, 'vine', i % 2, x, y)
                y -= T
                i += 1
            self.sprite(surf, 'vine_top', 0, x, v.top - 1)
            surf.set_clip(None)

    def dens(self, surf, w, cam):
        for kind, x, y in w.L.ents:
            if kind == 'fox' and -20 < x * T - cam < W + 20:
                self.sprite(surf, 'den', 0, x * T + 8 - cam, (y + 1) * T)

    def tiles(self, surf, w, cam, k):
        tiles = self.A.tiles(w.L.theme)
        R = self.R
        x0 = int(cam // T)
        x1 = min(w.L.len - 1, x0 + W // T + 1)
        qf = (0, 0, 1, 2, 1, 0)[(k // 8) % 6]
        rows = w.rows
        gems = []
        sprites = []
        pipes = []
        belts = []
        for ty in range(ROWS):
            row = rows[ty]
            for tx in range(x0, x1 + 1):
                c = row[tx]
                if c == ' ':
                    continue
                if c == 'C':
                    gems.append((tx, ty))
                    continue
                if c == 'G':
                    v = (tx * 7 + ty * 13) % 3
                    above = rows[ty - 1][tx] if ty > 0 else ' '
                    img = tiles['G' if above in ('G', 'I') else 'Gtop'][v]
                elif c in '?PL':
                    img = tiles['Q'][qf]
                elif c in 'MN':
                    img = tiles['B'][0]
                elif c == 'H':
                    continue                # hidden until found
                elif c in '<>':
                    belts.append((c, tx, ty))
                    continue
                elif c in SPRITE_TILES:
                    sprites.append((c, tx, ty))
                    continue
                elif c in 'EJ':
                    # a pipe is two tiles wide: drawn once, from its left tile
                    name = 'pipe_top' if c == 'E' else 'pipe_trunk'
                    if tx == 0 or row[tx - 1] != c:
                        pipes.append((name, tx, ty))
                    elif tx == x0:
                        pipes.append((name, tx - 1, ty))     # its left half is just off screen
                    continue
                elif c == 'V':
                    img = tiles['Q'][qf]    # a vine box looks like any other box
                elif c == 'D' and w.L.sky:
                    if ty + 1 < ROWS and rows[ty + 1][tx] != 'D':
                        sprites.append(('gate', tx, ty))
                    continue
                elif c == 'D':
                    img = tiles['Dt' if ty == 0 or rows[ty - 1][tx] != 'D' else 'D'][0]
                else:
                    img = tiles[c][0]
                b = w.bumps.get((tx, ty))
                oy = -math.sin((8 - b) / 8 * math.pi) * 5 if b else 0
                surf.blit(img, (round((tx * T - cam) * R) + self.ox, round((ty * T + oy) * R) + self.oy))
        step = int(k * 0.7 / 4) % 4         # the belts' art runs as fast as they carry
        for c, tx, ty in belts:
            left = (c == '<') != bool(w.switch_t)
            self.sprite(surf, 'belt', step, tx * T + 8 - cam, (ty + 1) * T, left)
        for name, tx, ty in pipes:
            self.sprite(surf, name, 0, tx * T + T - cam, (ty + 1) * T)
        for c, tx, ty in sprites:
            b = w.bumps.get((tx, ty))
            oy = -math.sin((8 - b) / 8 * math.pi) * 5 if b else 0
            self.sprite(surf, SPRITE_TILES.get(c, 'sky_gate'), 0, tx * T + 8 - cam, (ty + 1) * T + oy)
        for tx, ty in gems:
            t = k * 0.07 + tx * 0.6
            self.sprite(surf, 'gem', frame_of(t, 12), tx * T + 8 - cam, ty * T + 8 + math.sin(k * 0.06 + tx) * 0.8)

    def checkpoint(self, surf, w, cam, k):
        """A short pole at the checkpoint; its pennant runs up once Dag has passed."""
        L = w.L
        if not L.checkpoint:
            return
        x = L.checkpoint * T + 8 - cam
        if not -40 < x < W + 40:
            return
        ground = w.checkpoint_ground()
        self.sprite(surf, 'cp_pole', 0, x, ground)
        lift = w.cp_raise * (2 - w.cp_raise)            # eases out at the top
        self.sprite(surf, 'vimpel_' + L.theme, frame_of(k * 0.12, 8) if lift > 0 else 0, x, ground - 12 - lift * 38)

    def goal(self, surf, w, cam, k):
        L = w.L
        if not L.flag:
            return
        px = L.flag * T + 8 - cam
        if -80 < px < W + 80:
            self.sprite(surf, 'pole', 0, px, 12 * T)
            self.sprite(surf, 'pennant_' + L.theme, frame_of(k * 0.12, 8), px, w.flag_y)
        hx = L.hut * T - cam
        if -90 < hx < W + 90:
            for i in range(4):
                t = (k * 0.008 + i / 4) % 1
                self.ellipse(surf, hx + 48 + math.sin(t * 6 + i) * 3, 13 * T - 74 - t * 34, 2.5 + t * 5, 2.2 + t * 4,
                             (235, 235, 245, round((1 - t) * 0.5 * 255)))
            self.sprite(surf, 'hut_' + L.theme, 0, hx, 13 * T)

    def items(self, surf, w, cam, behind, k=0):
        for it in w.items:
            if (it.rise > 0) != behind:
                continue
            if it.type == 'berry':
                self.sprite(surf, 'berry', 0, it.x + it.w / 2 - cam, it.y + it.h)
            elif it.type == 'life':
                self.sprite(surf, 'life', 0, it.x + it.w / 2 - cam, it.y + it.h)
            elif it.type == 'star':
                self.sprite(surf, 'star', frame_of(k * 0.25, 8), it.x + it.w / 2 - cam, it.y + it.h)
            else:
                self.sprite(surf, 'crystal', w.frame // 3, it.x + it.w / 2 - cam, it.y + it.h)

    def mittens(self, surf, w, cam):
        for m in w.mittens:
            if m.dead or not -20 < m.x - cam < W + 20:
                continue
            known = m.idx in w.mittens_known
            self.sprite(surf, 'mitten', m.t // 6, m.x + 5 - cam, m.y + 6 + math.sin(m.t * 0.08) * 1.5,
                        alpha=110 if known else None)

    def enemies(self, surf, w, cam, k):
        for e in w.enemies:
            # enemies left behind are kept (Dag can walk back), so skip any off screen
            if not e.active or not -24 < e.x - cam < W + 24:
                continue
            face = e.vx < 0
            flip = e.state == 'flip'
            x, y = e.x + e.w / 2 - cam, (e.y if flip else e.y + e.h)
            if e.type == 'jelly':
                self.sprite(surf, 'jelly', frame_of(k * 0.1, 4), x, e.y + e.h / 2, False, flip)
                continue
            if e.type == 'fox':
                if e.state == 'hide':
                    continue
                if not flip:
                    # half out of its den: what is still underground doesn't show
                    surf.set_clip((0, 0, surf.get_width(), self.px(e.den) + self.oy))
                left = w.P.x + w.P.w / 2 < e.x + e.w / 2
                self.sprite(surf, 'fox', frame_of(k * 0.05, 4), x, y, left, flip)
                surf.set_clip(None)
                continue
            if e.type == 'fish':
                self.sprite(surf, 'fish', frame_of(k * 0.2, 2), x, e.y + e.h / 2, e.vx < 0, flip)
                continue
            if e.type == 'gull':
                self.sprite(surf, 'gull', frame_of(k * 0.15, 4), x, e.y + e.h / 2, e.vx < 0, flip)
                continue
            if e.type == 'urchin':
                self.sprite(surf, 'urchin', frame_of(e.x * 0.12, 8), x, y, False, flip)
                continue
            if getattr(e, 'wings', False):
                self.sprite(surf, 'wings', frame_of(k * 0.3, 4), x, y, face, flip)
            if e.type == 'salmon':
                if e.state != 'wait':
                    up = e.vy < 0 and e.state != 'flip'
                    self.sprite(surf, 'salmon_up' if up else 'salmon_down', frame_of(k * 0.3, 4),
                                x, e.y + e.h / 2, e.vx < 0, e.state == 'flip')
                continue
            if e.type == 'lemming':
                if e.state == 'flat':
                    self.sprite(surf, 'lemming_flat', 0, x, y, face)
                else:
                    self.sprite(surf, 'lemming_walk', frame_of(k * 0.3, 6), x, y, face, flip)
            elif e.type == 'snail':
                if e.state == 'walk':
                    self.sprite(surf, 'snail_walk', frame_of(k * 0.2, 6), x, y, face, flip)
                elif e.state == 'shell' and e.t < 100 and (k // 4) % 2:
                    self.sprite(surf, 'shell_twitch', 0, x, y, False, flip)
                else:
                    self.sprite(surf, 'shell', frame_of(e.x * 0.25, 8) if e.state == 'kicked' else 0, x, y, False, flip)
            else:
                self.sprite(surf, 'hedgehog_walk', frame_of(k * 0.3, 6), x, y, face, flip)

    def hazards(self, surf, w, cam, k):
        theme = w.L.theme
        for h in w.hazards:
            x = h.x + h.w / 2 - cam
            if not -40 < x < W + 40:
                continue
            kind = h.kind
            if kind == 'wisps':
                for lx, ly in h.lights():
                    self.sprite(surf, 'wisp', frame_of(k * 0.25 + lx, 4), lx - cam, ly)
                continue
            if kind == 'tentacle':
                if h.h > 1:
                    surf.set_clip((0, 0, surf.get_width(), self.px(13 * T + 2) + self.oy))
                    self.sprite(surf, 'tentacle', frame_of(h.t / 5, 8), x, 13 * T + h.TALL - h.h)
                    surf.set_clip(None)
                continue
            if kind == 'icicle':
                jig = math.sin(k * 1.7) * 0.8 if h.state == 'shake' else 0
                self.sprite(surf, 'icicle_cave' if theme in ('cave', 'night', 'moon', 'work', 'deep') else 'icicle_snow', 0, x + jig, h.y)
            elif kind == 'press':
                jig = math.sin(k * 2.1) * 0.9 if h.shuddering else 0
                y0, y1 = self.px(h.top) + self.oy, self.px(h.y - 2) + self.oy
                if y1 > y0:
                    pygame.draw.line(surf, (40, 32, 28), (self.px(x) + self.ox, y0), (self.px(x) + self.ox, y1), max(2, 3 * self.R))
                    pygame.draw.line(surf, (150, 138, 124), (self.px(x) + self.ox, y0), (self.px(x) + self.ox, y1), max(1, self.R))
                self.sprite(surf, 'press', 0, x + jig, h.y + h.h)
            elif kind == 'shard':
                self.sprite(surf, 'shard', h.t // 3, x, h.y + h.h / 2)
            elif kind == 'log':
                self.sprite(surf, 'log', frame_of(-h.x / 6, 8), x, h.y + h.h)
            elif kind == 'gear':
                self.sprite(surf, 'gear', frame_of(h.x / 2.5, 8), x, h.y + h.h, h.vx < 0)
            elif kind == 'snowball':
                self.sprite(surf, 'snowball', frame_of(h.x / 5, 6), x, h.y + h.h)
            elif kind.startswith('wave'):
                self.sprite(surf, kind, h.t // 4, x, h.y + h.h, h.vx < 0)
            else:
                self.sprite(surf, kind, 0, x, h.y + h.h)

    def boss(self, surf, w, cam, k):
        b = w.boss
        if b.inv > 0 and (k // 3) % 2:
            return
        name, i, face, flip, yoff = b.sprite(w)
        x = b.x + b.w / 2 - cam
        if flip:
            self.sprite(surf, name, i, x, b.y, face < 0, True)
            return
        if name.startswith('mole') and yoff:
            # half out of its hole: hide what is still underground
            surf.set_clip(pygame.Rect(0, 0, W * self.R, self.px(13 * T) + self.oy))
            self.sprite(surf, name, i, x, b.y + b.h + yoff, face < 0)
            surf.set_clip(None)
            return
        self.sprite(surf, name, i, x + (yoff if name.startswith('moose') else 0),
                    b.y + b.h + (yoff if name.startswith('mound') else 0), face < 0)

    def player(self, surf, w, cam, k):
        P = w.P
        if P.hidden or (P.inv > 0 and (k // 3) % 2):
            return
        if P.star > 0 and w.state == 'play':
            # the star's glow: steady, then flickering as it runs out
            if P.star > 120 or (k // 4) % 2:
                self.sprite(surf, 'glow_gold', 0, P.x + P.w / 2 - cam, P.y + P.h / 2,
                            alpha=round((0.65 + 0.3 * math.sin(k * 0.4)) * 255))

        pose, i, left = hero_pose(w, k)
        base = HEROES[P.size]
        if P.climb:
            self.sprite(surf, f'{base}_{pose}', i, P.x + P.w / 2 - cam, P.y + P.h, left)
            return
        flip = w.state == 'dying' and P.freeze < 999
        if pose == 'swim' and abs(P.tilt) >= 2.5:
            self.tilted(surf, f'{base}_{pose}', i, P.x + P.w / 2 - cam, P.y + P.h, P.h, P.face < 0, P.tilt)
            return
        if P.squash and not flip and pose != 'crouch':
            self.squashed(surf, f'{base}_{pose}', i, P.x + P.w / 2 - cam, P.y + P.h, P.face < 0, P.squash)
            return
        self.sprite(surf, f'{base}_{pose}', i, P.x + P.w / 2 - cam, P.y if flip else P.y + P.h, P.face < 0, flip)

    def fx(self, surf, w, cam, k):
        for f in w.snowballs:
            self.sprite(surf, 'snowshot', frame_of(f.t * 0.25, 8), f.x + 3 - cam, f.y + 3, f.vx < 0)
        for p in w.parts:
            if p.k == 'debris':
                deg = round(math.degrees(p.t * 0.2 * (1 if p.vx >= 0 else -1)) / 15) * 15 % 360
                key = (w.L.theme, deg)
                img = self._rot.get(key)
                if img is None:
                    base, _, _ = self.A.sprite('debris_' + w.L.theme).get(0)
                    img = self._rot[key] = pygame.transform.rotate(base, -deg)
                surf.blit(img, (self.px(p.x + 3 - cam) - img.get_width() // 2 + self.ox, self.px(p.y + 3) - img.get_height() // 2 + self.oy))
            elif p.k == 'gem':
                self.sprite(surf, 'gem', frame_of(k * 0.4, 12), p.x + 4 - cam, p.y + 6)
            elif p.k == 'puff':
                r = (12 - p.t) * 0.8 + 2
                self.dot(surf, p.x - cam, p.y, r, (255, 230, 170, round(p.t / 10 * 0.8 * 255)))
            elif p.k == 'sparkle':
                r = (24 - p.t) * 0.9
                for j in range(6):
                    a = j * TAU / 6 + p.t * 0.1
                    self.dot(surf, p.x - cam + math.cos(a) * r, p.y + math.sin(a) * r, 1.2, (255, 240, 200, round(p.t / 24 * 255)))
            elif p.k == 'txt':
                self.text(surf, p.text, p.x - cam, p.y, size=8)
            elif p.k == 'dust':
                if self.tier:
                    r = 1.2 + (20 - p.t) * 0.12
                    self.dot(surf, p.x - cam, p.y, r, (235, 225, 205, round(p.t / 20 * 140)))
            elif p.k == 'firework':
                age = 50 - p.t
                r = 34 * (1 - (1 - min(age, 30) / 30) ** 2)        # flies out fast, then slows
                col = FIREWORK_COLOURS[p.col]
                a = round(255 * min(1, p.t / 20))
                for j in range(24):
                    ang = j * TAU / 24
                    self.dot(surf, p.x - cam + math.cos(ang) * r, p.y + math.sin(ang) * r + age * 0.15, 1.4, col + (a,))
            elif p.k == 'bubble':
                r = 1.4 if p.t > 40 else 1.0
                pygame.draw.circle(surf, (220, 240, 255), (self.px(p.x - cam) + self.ox, self.px(p.y) + self.oy),
                                   max(1, self.px(r)), max(1, self.R // 2))

    def water(self, surf, w, cam, k):
        """A blue wash over everything under the water line, and a bright, wavy surface."""
        R = self.R
        top = w.surface()
        right = W if not w.L.shore else min(W, w.L.shore * T - cam)
        if right <= 0 or w.drain and top > 13 * T - 4:      # the Kraken has drunk it all
            return
        if self._water is None:
            self._water = pygame.Surface((W * R, H * R), pygame.SRCALPHA)
            for y in range(H * R):
                a = 70 + 50 * y / (H * R)
                pygame.draw.line(self._water, (30, 100, 170, round(a)), (0, y), (W * R, y))
        y0 = self.px(top)
        surf.blit(self._water, (0, y0), (0, 0, self.px(right), H * R - y0))
        if top > 0:
            pts = [(self.px(x), self.px(top + math.sin((x + cam) * 0.09 + k * 0.05) * 1.2))
                   for x in range(0, int(right) + 4, 4)]
            if len(pts) > 1:
                pygame.draw.lines(surf, (210, 236, 255), False, pts, max(1, R))
        if w.L.current:
            # streaks running with the current show which way it pulls, and how hard
            for i in range(18):
                x = (i * 61 + k * w.L.current * 3 * (0.8 + (i % 3) * 0.2) - cam) % (W + 40) - 20
                y = top + 8 + (i * 37) % max(1, H - round(top) - 44)
                if x < right and y > top:
                    self.ellipse(surf, x, y, 4 + i % 3 * 2, 0.4, (220, 250, 255, 90))

    def lightning(self, surf, w, cam, k):
        """The air crackling where a bolt will come down, then the bolt and its flash."""
        x, foot = w.bolt_x - cam, w.bolt_foot(w.bolt_x)
        if w.bolt_t > BOLT_LAST:
            near = 1 - (w.bolt_t - BOLT_LAST) / BOLT_WARN
            if (k // 3) % 2:
                self.ellipse(surf, x, foot - 1, 5 + 7 * near, 2 + near, (255, 244, 150, round(110 + 130 * near)))
            for i in range(5):
                y = foot - 4 - (i * 23 + k * 3) % 46
                self.dot(surf, x + math.sin(k * 0.9 + i * 2) * (9 - 4 * near), y, 0.9, (255, 250, 200, round(120 + 120 * near)))
            return
        pts = [(self.px(x + (h1(i * 7 + w.bolt_t // 3) - 0.5) * 16 * (foot - y > 4)), self.px(y))
               for i, y in enumerate(range(int(foot), -20, -16))]
        if len(pts) > 1:
            pygame.draw.lines(surf, (150, 190, 255), False, pts, self.px(5))
            pygame.draw.lines(surf, (255, 255, 240), False, pts, self.px(2))
        self.dark.fill((235, 240, 255, round(9 * w.bolt_t)))
        surf.blit(self.dark, (0, 0))

    def darkness(self, surf, w, cam):
        d = self.dark
        d.fill((6, 4, 20, 228))

        def light(x, y, r):
            h = self.hole(r)
            d.blit(h, (self.px(x - r), self.px(y - r)), special_flags=pygame.BLEND_RGBA_SUB)
        P = w.P
        if not P.hidden:
            light(P.x + P.w / 2 - cam, P.y + P.h / 2, 76)
        x0 = int(cam // T)
        for ty in range(ROWS):
            for tx in range(x0, min(w.L.len, x0 + W // T + 2)):
                if w.rows[ty][tx] == 'C':
                    light(tx * T + 8 - cam, ty * T + 8, 14)
        for e in w.enemies:
            if e.active and -24 < e.x - cam < W + 24:
                light(e.x + e.w / 2 - cam, e.y + e.h / 2, 12)
        for s in w.switches:
            light(s.x + s.w / 2 - cam, s.y + 4, 16)
        for m in w.mittens:
            if not m.dead:
                light(m.x + 5 - cam, m.y + 6, 12)
        for f in w.snowballs:
            light(f.x + 3 - cam, f.y + 3, 20)
        if w.L.flag:
            light(w.L.flag * T + 8 - cam, 7 * T, 40)
            light(w.L.hut * T + 32 - cam, 12 * T, 50)
        if w.boss and w.boss.state != 'wait':
            light(w.boss.x + w.boss.w / 2 - cam, w.boss.y + w.boss.h / 2, 40)
        surf.blit(d, (0, 0))

    def lunchbox(self, surf, x, y, item):
        """Dag's lunchbox, centred on (x, y), with the power-up kept in it."""
        self.sprite(surf, 'lunchbox', 0, x, y)
        if item:
            self.sprite(surf, RESERVE[item], 0, x, y + (8.5 if item == 3 else 8))

    def draw_hud(self, surf, w, k):
        R = self.R
        surf.blit(self.hud, (4 * R, 4 * R))
        run = w.run
        lab = (216, 208, 240)
        self.text(surf, 'SCORE', 12, 7, lab, size=6.5)
        self.text(surf, str(run['score']).rjust(6, '0'), 12, 15, size=10)
        self.sprite(surf, 'gem', frame_of(k * 0.06, 12), 84, 18)
        self.text(surf, '×' + str(run['gems']).rjust(2, '0'), 92, 12, size=11)
        if self.life_icon is None:
            img, ax, ay = self.A.sprite(self.dressed('hero_small_stand')).get(0)
            self.life_icon = (pygame.transform.smoothscale(img, (round(img.get_width() * 0.8), round(img.get_height() * 0.8))),
                              round(ax * 0.8), round(ay * 0.8))
        icon, ax, ay = self.life_icon
        surf.blit(icon, (self.px(136) - ax, self.px(29) - ay))
        self.text(surf, '×' + str(run['lives']), 144, 12, size=11)
        self.text(surf, 'WORLD', 176, 7, lab, size=6.5)
        self.text(surf, w.L.name, 176, 15, size=10)
        for i in range(3):
            found = i in w.mittens_found
            known = i in w.mittens_known
            if i >= w.mitten_count:
                break
            self.sprite(surf, 'mitten', 0, 214 + i * 12, 18, alpha=255 if found else 140 if known else 50)
        self.lunchbox(surf, 300, 17.5, run.get('reserve', 0))
        self.text(surf, 'TIME', 260, 7, lab, size=6.5)
        low = (w.time < 60 or (w.hurry and w.start_time > 100)) and k % 30 < 15
        self.text(surf, '--' if w.easy else str(w.time).rjust(3, '0'), 260, 15, (255, 122, 112) if low else (255, 255, 255), size=10)
        if w.switch_t and (w.switch_t > 180 or k % 20 < 14):
            # how long the troll switch's spell has left
            x, y = self.px(W / 2 - 40), self.px(36)
            pygame.draw.rect(surf, UI.PANEL, (x - R, y - R, self.px(80) + 2 * R, self.px(4) + 2 * R), border_radius=R * 2)
            pygame.draw.rect(surf, (154, 122, 224), (x, y, max(1, round(self.px(80) * w.switch_t / SWITCH_TIME)), self.px(4)), border_radius=R)
        b = w.boss
        if b and b.state != 'wait':
            self.text(surf, b.name, W / 2, 34, (255, 224, 90), 'center', 8)
            bw = 120
            x, y = self.px(W / 2 - bw / 2), self.px(45)
            pygame.draw.rect(surf, UI.PANEL, (x - R, y - R, self.px(bw) + 2 * R, self.px(5) + 2 * R), border_radius=R * 2)
            fill = round(self.px(bw) * b.hp / b.hp_max)
            if fill:
                pygame.draw.rect(surf, (255, 90, 90) if b.inv % 6 < 3 else (255, 255, 255), (x, y, fill, self.px(5)), border_radius=R)
