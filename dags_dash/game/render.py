"""Draws a World: background, tiles, goal, characters, effects and the HUD.

Positions are worked out in game units and turned into whole pixels at the last moment, so
tiles meet without seams at any scale. Nothing here changes the World.
"""
import math

import pygame
import pygame.gfxdraw

from .assets import quick
from .consts import H, ROWS, T, W
from .creatures import (ALL as CREATURES, KETTLE_CYCLE, KETTLE_STEAM, KETTLE_WARN, SHEEP_CYCLE, SHEEP_SPARKS,
                        SHEEP_WARN, STEAM_H)
from .goat import UP as GOAT_UP
from .looks import UI
from .moves import SPIN
from .surprises import HOLD
from .world import BOLT_LAST, BOLT_WARN, RESERVE, SWITCH_TIME

TAU = math.pi * 2


def h1(n):
    x = math.sin(n * 127.1 + 311.7) * 43758.5453
    return x - math.floor(x)


def cut_strips(surf, width):
    """A picture cut into upright strips, each trimmed to what shows in it: [(x, y, strip)]."""
    strips = []
    w, h = surf.get_size()
    for x in range(0, w, width):
        strip = surf.subsurface((x, 0, min(width, w - x), h))
        box = strip.get_bounding_rect()
        if box.w:
            strips.append((x + box.x, box.y, strip.subsurface(box)))
    return strips


FRIEND_COLOUR = (120, 230, 200)          # Dagny's mark
# tiles drawn as shared sprites (the same in every look)
HEROES = ('hero_small', 'hero_big', 'hero_frost')       # by Dag's size


def hero_pose(w, k, P=None):
    """How Dag (or P) looks at frame k: (pose, frame of it, facing left)."""
    P = P or w.P
    if P.climb:         # the jumping pose, turning side to side as he goes
        return 'jump', 0, (P.face < 0) != bool(int(P.y // 6) % 2)
    if P.crouch or (P.pound and P.size) or P.charge and P.on:
        pose, i = 'crouch', 0
    elif w.state == 'play' and not P.on and w.in_water(P) and not P.goat:
        pose, i = 'swim', k // 7
    elif w.state == 'dying' or (not P.on and not P.goat and (w.state != 'flag' or P is w.late)):
        pose, i = 'jump', k // 6
    elif P.mount or w.L.cart or P.goat:
        pose, i = 'stand', int(k / 3.14)
    elif w.L.skis:
        pose, i = ('crouch' if P.tuck and P.size else 'skid' if P.skid else 'stand'), 0
    elif P.skid:
        pose, i = 'skid', 0
    elif abs(P.vx) > 0.1:
        pose, i = 'walk', int(P.anim * 2)
    else:
        pose, i = ('blink', 0) if k % 220 < 6 else ('stand', int(k / 3.14))
    return pose, i, P.face < 0


SPRITE_TILES = {'O': 'cannon', 'A': 'cloud_tile', 'Z': 'rune_hatch', 'T': 'cracked', 'Q': 'mousehole',
                '1': 'box_cloak', '2': 'box_horns', '3': 'box_brew', '!': 'drum', '$': 'fiddle'}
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
        quick(self.cave_shade)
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
        if self.outfit and name.startswith(('hero_small_', 'hero_big_', 'hero_card_')) or self.outfit == 'dagny' and name.startswith('hero_frost_'):
            return self.outfit + '_' + name
        return name

    def restyle(self):
        """Redraw what depends on the look's colours."""
        R = self.R
        self.hud = pygame.Surface((round((W - 8) * R), round(27 * R)), pygame.SRCALPHA)
        pygame.draw.rect(self.hud, UI.PANEL + (107,), self.hud.get_rect(), border_radius=round(7 * R))
        quick(self.hud)
        self.life_icon = None       # Dag's look changed too
        self._shaded = {}
        self._shades = {}
        self._squashed = {}
        self._tilted = {}
        self._rot = {}

    def make_aurora(self, seed):
        """One curtain of the northern lights, two screens wide so it can scroll and wrap:
        green light hanging from a wavy top edge, fading downwards, with a purple fringe.
        Cut into strips, each no taller than its light: [(x, y, strip)] and the width of it all."""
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
        return cut_strips(surf, 20 * R), w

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

    def shade(self, surf, alpha):
        """Dim the whole picture, so that a menu over it stands out."""
        got = self._shades.get(alpha)
        if got is None:
            got = pygame.Surface((W * self.R, H * self.R), pygame.SRCALPHA)
            got.fill(UI.BG + (alpha,))
            self._shades[alpha] = quick(got)
        surf.blit(got, (0, 0))

    def shaded(self, name):
        """A block that every look shares; the dark look dims its own blocks, so dim this too."""
        if self.A.look != 'dark' or name not in ('cracked', 'mousehole', 'cloud_tile'):
            return self.A.sprite(name).get(0)
        got = self._shaded.get(name)
        if got is None:
            img, ax, ay = self.A.sprite(name).get(0)
            img = img.copy()
            img.fill((118, 122, 138), special_flags=pygame.BLEND_RGB_MULT)
            got = self._shaded[name] = (img, ax, ay)
        return got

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
            right = W * self.R
            for j, (strips, span) in enumerate(self.aurora):
                x = -((cam * 0.04 * self.R + k * (0.25 + j * 0.15) * self.R) % span)
                glow = round(255 * (0.55 + 0.35 * math.sin(k / (90 + j * 40) + j * 2)))
                while x < right:
                    for dx, y, strip in strips:
                        at = round(x) + dx
                        if -strip.get_width() < at < right:
                            strip.set_alpha(glow)
                            surf.blit(strip, (at, y))
                    x += span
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
        bodies = [p for p in w.players if p.on and not p.hidden] if w.state != 'dying' else []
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
        high = w.L.sky or (len(w.storeys) > 2 and w.storey >= 2)      # a sky garden, or high up a tower
        self.background(surf, theme, cam, k, w.gust() if w.L.wind else 0, sky_only=high)
        if w.shake:
            amp = min(3, w.shake / 6)
            self.ox = round(math.sin(k * 2.1) * amp * R)
            self.oy = round(math.cos(k * 2.7) * amp * R)
        if self.tier and not high:
            self.ambient(surf, theme, cam, k, w.gust() if w.L.wind else 0)
        self.items(surf, w, cam, behind=True, k=k)
        if w.walls:
            self.restless(surf, w, cam, k)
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
        self.rowan(surf, w, cam, k)
        for sp in w.springs:
            if -20 < sp.x - cam < W + 20:
                self.sprite(surf, 'spring', (0, 2, 1)[min(2, (14 - sp.t) // 5)] if sp.t else 0, sp.x + sp.w / 2 - cam, sp.y + sp.h)
        for s in w.switches:
            if -20 < s.x - cam < W + 20:
                self.sprite(surf, 'switch', 1 if w.switch_t else 0, s.x + s.w / 2 - cam, s.y + s.h)
        for b in w.teachers:
            if -30 < b.x - cam < W + 30:
                self.sprite(surf, 'bestefar', int(k * 0.05), b.x + b.w / 2 - cam, b.y, w.P.x < b.x)
        for g in w.goats:
            if -30 < g.x - cam < W + 30:
                self.sprite(surf, 'goat_walk' if g.on else 'goat_jump', int(k * 0.35) if g.vx else 0, g.x + g.w / 2 - cam, g.y + g.h, g.left)
        self.surprise(surf, w, cam, k)
        self.enemies(surf, w, cam, k)
        self.hazards(surf, w, cam, k)
        if ghost and ghost.room == w.where():
            self.sprite(surf, f'{HEROES[ghost.size]}_{ghost.pose}', ghost.i, ghost.x - cam, ghost.y, ghost.flip, alpha=95)
        if w.boss:
            self.boss(surf, w, cam, k)
        if w.trans and w.area == 'main' and w.door_to is None and not w.stepped_out:
            # going into or out of a hatch: only the part of Dag above the hatch shows
            surf.set_clip((0, 0, surf.get_width(), self.px(w.hatch_y) + self.oy))
            self.player(surf, w, cam, k)
            surf.set_clip(None)
        else:
            self.player(surf, w, cam, k)
        if w.guest:
            self.others(surf, w, cam, k)
        self.fx(surf, w, cam, k)
        if w.chase:
            self.chase(surf, w, cam, k)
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
            if not -60 < pl.x - cam < W + 10 or pl.state == 'gone' or pl.axis in ('lift', 'wall'):
                continue
            if pl.axis == 'fall':
                jig = math.sin(k * 2.3) * 0.8 if pl.state == 'shake' else 0
                self.sprite(surf, 'plank', 0, pl.x - cam + jig, pl.y)
            elif pl.axis == 'pair':
                self.sprite(surf, 'crate_plank', 0, pl.x - cam, pl.y)
            else:
                self.sprite(surf, 'platform_' + theme, 0, pl.x - cam, pl.y)

    def restless(self, surf, w, cam, k):
        """The walls that move: a carved face on the moving edge, and boards all the way behind it."""
        for wall in w.walls:
            x = wall.x + T - cam
            if not -20 < x < W + 20 or wall.h < 1:
                continue
            jig = math.sin(k * 2.1) * 0.9 if w.shaking(wall) else 0
            top = self.px(wall.y) + self.oy
            surf.set_clip((0, top, surf.get_width(), self.px(wall.y + wall.h) + self.oy - top))
            for i in range(1, int(wall.h // T) + 2):
                self.sprite(surf, 'wall_boards', i % 2, x + jig, wall.y + (i + 1) * T if wall.up else wall.y + wall.h - i * T)
            self.sprite(surf, 'wall_face', 1 if wall.dy or w.shaking(wall) else 0, x + jig, wall.y + T if wall.up else wall.y + wall.h)
            surf.set_clip(None)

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
        winds = []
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
                    img = tiles['G' if above in ('G', 'I', '/', '\\', 'W', '$') else 'Gtop'][v]
                elif c in '?PL':
                    img = tiles['Q'][qf]
                elif c in 'MN':
                    img = tiles['B'][0]
                elif c == 'H':
                    continue                # hidden until found
                elif c in '/\\':
                    surf.blit(self.slope_tile(w.L.theme, c), (round((tx * T - cam) * R) + self.ox, round(ty * T * R) + self.oy))
                    continue
                elif c == '^':
                    winds.append((tx, ty))
                    continue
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
                elif c in '~%WF':
                    img = self.ground_trick(w, c, tx, ty, tiles, k)
                    if img is None:
                        continue
                else:
                    img = tiles[c][0]
                b = w.bumps.get((tx, ty))
                oy = -math.sin((8 - b) / 8 * math.pi) * 5 if b else 0
                surf.blit(img, (round((tx * T - cam) * R) + self.ox, round((ty * T + oy) * R) + self.oy))
        for tx, ty in winds:                # a warm wind: pale wisps always going up
            for j in range(2):
                y = (ty * T + (j * 9 + tx * 5 - k * 1.3) % T)
                x = tx * T + 4 + j * 8 + math.sin((y + k) * 0.07 + tx) * 2 - cam
                self.ellipse(surf, x, y, 0.5, 3.2, (255, 244, 200, 120))
        step = int(k * 0.7 / 4) % 4         # the belts' art runs as fast as they carry
        for c, tx, ty in belts:
            left = (c == '<') != bool(w.switch_t)
            self.sprite(surf, 'belt', step, tx * T + 8 - cam, (ty + 1) * T, left)
        for name, tx, ty in pipes:
            self.sprite(surf, name, 0, tx * T + T - cam, (ty + 1) * T)
        for c, tx, ty in sprites:
            b = w.bumps.get((tx, ty))
            oy = -math.sin((8 - b) / 8 * math.pi) * 5 if b else 0
            img, ax, ay = self.shaded(SPRITE_TILES.get(c, 'sky_gate'))
            surf.blit(img, (round((tx * T + 8 - cam) * self.R - ax) + self.ox, round(((ty + 1) * T + oy) * self.R - ay) + self.oy))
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
            elif it.type in ('cloak', 'horns', 'brew'):
                self.sprite(surf, it.type, 0, it.x + it.w / 2 - cam, it.y + it.h)
            elif it.type == 'gem':
                if it.life > 90 or (k // 4) % 2:
                    self.sprite(surf, 'gem', frame_of(k * 0.1, 12), it.x + it.w / 2 - cam, it.y + it.h - 7)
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

    def rowan(self, surf, w, cam, k):
        """The rowan ring, or once Dag has been through it, the berries still to find."""
        ring = w.ring
        if not ring or ring.dead:
            return
        if not w.ring_t:
            if -30 < ring.x - cam < W + 30:
                self.sprite(surf, 'rowan_ring', frame_of(k * 0.12, 8), ring.x + ring.w / 2 - cam, ring.y + ring.h / 2)
            return
        if w.ring_t < 150 and k % 10 < 4:
            return                      # nearly gone
        for b in w.berries:
            if not b.dead and -20 < b.x - cam < W + 20:
                self.sprite(surf, 'rowan_berry', frame_of(k * 0.1 + b.x, 6), b.x + b.w / 2 - cam, b.y + b.h / 2 + math.sin(k * 0.08 + b.x) * 1.2)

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
            if e.type in CREATURES:
                self.creature(surf, w, e, x, y, cam, k, flip)
                continue
            if e.type == 'garm':
                self.garm(surf, w, e, x, y, cam, k, flip)
                continue
            if e.type == 'thrower':
                up = w.lifting(e)
                self.sprite(surf, 'thrower_throw' if up else 'thrower_walk', 0 if up else frame_of(k * 0.2, 6), x, y, e.left, flip)
                continue
            if e.type == 'keg':
                lit = e.state != 'walk' and e.fuse
                fast = 3 if lit and e.fuse < 70 else 8
                self.sprite(surf, 'keg_lit' if lit else 'keg_walk', (k // 3) % 3 + (3 if (k // fast) % 2 else 0) if lit else frame_of(k * 0.25, 6), x, y, face, flip)
                continue
            if e.type == 'shade':
                left = w.P.x + w.P.w / 2 < e.x + e.w / 2
                y += math.sin(e.t * 0.06) * 1.5
                self.sprite(surf, 'shade_shy' if e.shy else 'shade', frame_of(k * 0.1, 6), x, y, left, flip, alpha=150 if e.shy else None)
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
            elif kind == 'stone':
                self.sprite(surf, 'stone', frame_of(h.t * 0.25, 6), x, h.y + h.h, h.vx < 0)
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

    def others(self, surf, w, cam, k):
        """The one self.player did not draw, whoever is in a snow globe, and a mark over Dagny."""
        if w.state != 'dying' and (not w.trans or w.leaving):
            for P in w.players:
                if P is not w.P:
                    self.player(surf, w, cam, k, P)
        for P in w.globes:
            x, y = P.x + P.w / 2 - cam, P.y + P.h / 2 + math.sin(P.globe * 0.07) * 2
            self.dot(surf, x, y, 16, (190, 225, 255, 70))
            at, P.x, P.y = (P.x, P.y), x + cam - P.w / 2, y + 7 - P.h / 2
            self.player(surf, w, cam, k, P)
            P.x, P.y = at
            for i in range(9):          # the snow in it
                a = i * 2.4 + P.globe * 0.03
                d = (i * 37 % 13)
                self.dot(surf, x + math.cos(a) * d, y + (P.globe * 0.3 + i * 5) % 22 - 11, 0.8, (255, 255, 255, 230))
            for i in range(max(1, self.R // 2)):
                pygame.gfxdraw.aacircle(surf, self.px(x) + self.ox, self.px(y) + self.oy, self.px(16) - i, (235, 248, 255, 255))
            self.dot(surf, x - 7, y - 8, 2.2, (255, 255, 255, 190))
        G = w.guest
        if w.late:                      # seconds left to get to the flag
            P = w.late
            self.text(surf, str(-(-w.late_t // 60)), max(10, min(P.x + P.w / 2 - cam, W - 10)), max(34, P.y - 32), UI.GOLD, 'center', 14)
        if G.hidden or w.state != 'play' and not w.late or w.trans:
            return
        for P in w.players:             # off the screen: an arrow at the edge shows where
            side = -1 if P.x + P.w < cam else 1 if P.x > cam + W else 0
            if side:
                self.arrow(surf, 8 if side < 0 else W - 8, max(40, min(P.y + 6, H - 20)), side, FRIEND_COLOUR if P is G else (255, 224, 90))
        if G in w.players and k % 240 < 200:
            x, y = self.px(G.x + G.w / 2 - cam), self.px(G.y - 12)
            s = self.px(3)
            pygame.draw.polygon(surf, (24, 16, 50), [(x - s - self.R, y - self.R), (x + s + self.R, y - self.R), (x, y + s + self.R)])
            pygame.draw.polygon(surf, FRIEND_COLOUR, [(x - s, y), (x + s, y), (x, y + s)])

    def arrow(self, surf, x, y, side, col):
        for s, c in ((6.5, (24, 16, 50)), (4.5, col)):
            pygame.draw.polygon(surf, c, [(self.px(x + side * s), self.px(y)), (self.px(x - side * s * 0.6), self.px(y - s)), (self.px(x - side * s * 0.6), self.px(y + s))])

    def player(self, surf, w, cam, k, P=None):
        P = P or w.P
        if P is w.guest:
            was, self.outfit = self.outfit, 'dagny'         # (her pictures are kept as an outfit is)
            try:
                self.figure(surf, w, cam, k, P)
            finally:
                self.outfit = was
        else:
            self.figure(surf, w, cam, k, P)

    def figure(self, surf, w, cam, k, P):
        if P.hidden or (P.inv > 0 and (k // 3) % 2):
            return
        if P.star > 0 and w.state == 'play':
            # the star's glow: steady, then flickering as it runs out
            if P.star > 120 or (k // 4) % 2:
                self.sprite(surf, 'glow_gold', 0, P.x + P.w / 2 - cam, P.y + P.h / 2,
                            alpha=round((0.65 + 0.3 * math.sin(k * 0.4)) * 255))

        pose, i, left = hero_pose(w, k, P)
        base = 'hero_big' if P.form in ('cloak', 'horns') else HEROES[P.size]
        if P.form == 'mouse':
            self.small(surf, f'{base}_{pose}', i, P.x + P.w / 2 - cam, P.y if w.state == 'dying' else P.y + P.h, left)
            return
        if P.goat:                      # Dag sits this much higher, for everything drawn of him
            P.h -= GOAT_UP
            self.gear(surf, w, P, cam, k, behind=True)
            self.hero(surf, w, P, base, pose, i, left, cam)
            self.gear(surf, w, P, cam, k, behind=False)
            P.h += GOAT_UP
            name = 'goat_bite' if P.bite > 5 else 'goat_walk' if P.on or w.in_water(P) else 'goat_jump'
            self.sprite(surf, name, int(P.anim * 1.6), P.x + P.w / 2 - cam, P.y + P.h, left)
            return
        self.gear(surf, w, P, cam, k, behind=True)
        self.hero(surf, w, P, base, pose, i, left, cam)
        self.gear(surf, w, P, cam, k, behind=False)

    def hero(self, surf, w, P, base, pose, i, left, cam):
        if P.climb:
            self.sprite(surf, f'{base}_{pose}', i, P.x + P.w / 2 - cam, P.y + P.h, left)
            return
        flip = w.state == 'dying' and P.freeze < 999
        turn = self.lean(w, P)
        if turn and not flip:
            self.tilted(surf, f'{base}_{pose}', i, P.x + P.w / 2 - cam, P.y + P.h, P.h, P.face < 0, turn)
            return
        if pose == 'swim' and abs(P.tilt) >= 2.5:
            self.tilted(surf, f'{base}_{pose}', i, P.x + P.w / 2 - cam, P.y + P.h, P.h, P.face < 0, P.tilt)
            return
        if P.squash and not flip and pose != 'crouch':
            self.squashed(surf, f'{base}_{pose}', i, P.x + P.w / 2 - cam, P.y + P.h, P.face < 0, P.squash)
            return
        self.sprite(surf, f'{base}_{pose}', i, P.x + P.w / 2 - cam, P.y if flip else P.y + P.h, P.face < 0, flip)

    @staticmethod
    def lean(w, P):
        """How far Dag is tipped over: along the hill on skis or in a cart, and right round in a spin."""
        if P.spin:
            return 360 * (1 - P.spin / SPIN) * P.face
        if w.L.skis or w.L.cart:
            return -38 * P.slope if P.on else max(-25, min(30, P.vy * 5)) * P.face if w.L.skis else 0
        return 0

    def gear(self, surf, w, P, cam, k, behind):
        """What Dag has on over his clothes, and what he stands on."""
        x, y, left = P.x + P.w / 2 - cam, P.y + P.h, P.face < 0
        turn = self.lean(w, P)
        if behind:
            if P.form == 'cloak':
                if P.glide:
                    self.sprite(surf, 'worn_wings', frame_of(k * 0.3, 4), x, y, left)
                else:
                    self.sprite(surf, 'worn_cloak', frame_of(k * 0.1, 4), x, y + (7 if P.crouch else 0), left)
        elif P.form == 'horns' and w.state != 'dying':
            self.sprite(surf, 'worn_horns', 0, x + (P.face * 3 if P.charge else 0), y + (8 if P.crouch or P.charge and P.on else 0), left)
        if behind or w.state == 'dying':
            return
        if w.L.skis:
            self.tilted(surf, 'worn_skis', 0, x, y, P.h, left, turn)
        elif w.L.cart and w.state in ('play', 'dying'):
            self.tilted(surf, 'minecart', frame_of(P.x * 0.3, 4), x, y, P.h, False, turn)

    def small(self, surf, name, i, x, y, flip_x):
        """Dag shrunk by the trolls' brew."""
        name = self.dressed(name)
        key = (name, i % self.A.sprite(name).n, flip_x, 'mouse')
        got = self._squashed.get(key)
        if got is None:
            img, ax, ay = self.A.sprite(name).get(i, flip_x)
            got = self._squashed[key] = (pygame.transform.smoothscale(img, (max(1, round(img.get_width() * 0.55)), max(1, round(img.get_height() * 0.55)))), ax * 0.55, ay * 0.55)
        img, ax, ay = got
        surf.blit(img, (round(x * self.R - ax) + self.ox, round(y * self.R - ay) + self.oy))

    def garm(self, surf, w, e, x, y, cam, k, flip):
        """The hound, his post, and the chain between them hanging a little."""
        px, py = e.px - cam, e.foot - 9
        self.sprite(surf, 'garm_post', 0, px, e.foot)
        if e.state not in ('free', 'flip'):
            for i in range(1, 9):
                f = i / 9
                sag = 0 if e.state in ('lunge', 'taut') else math.sin(f * math.pi) * 7
                self.sprite(surf, 'garm_link', 0, px + (x - px) * f, min(py + (e.y + 8 - py) * f + sag, e.foot - 2))
        mode = {'warn': 'warn', 'lunge': 'lunge', 'taut': 'lunge'}.get(e.state, 'walk')
        self.sprite(surf, 'garm_' + mode, frame_of(k * 0.25, 4), x, y, e.left, flip)

    def ground_trick(self, w, c, tx, ty, tiles, k):
        """The tiles that are not what they seem: thin ice (cracking as it is stood on), a
        snowdrift, a stash (ground with a hairline crack) and a fake wall (stone, seen through
        once Dag is close)."""
        if c == '~':
            crack = w.cracks.get((tx, ty), 0)
            return self.made_tile('ice', min(3, crack * 4 // w.ICE_HOLDS + (crack > 0)))
        if c == '%':
            return self.made_tile('drift', (tx * 5 + ty * 3) % 2)
        if c == 'W':
            above = w.rows[ty - 1][tx] if ty > 0 else ' '
            ground = tiles['G' if above in ('G', 'I', '/', '\\', 'W', '$') else 'Gtop'][(tx * 7 + ty * 13) % 3]
            return self.made_tile('stash', w.L.theme, ground, k % 150 < 12)
        P = w.P
        near = abs(P.x + P.w / 2 - tx * T - 8) < 2.5 * T and abs(P.y + P.h / 2 - ty * T - 8) < 2.5 * T
        return self.made_tile('fake', w.L.theme, tiles['S'][0], near)

    def made_tile(self, kind, *how):
        """A tile drawn here rather than from the art, kept once made."""
        key = ('made', kind) + tuple(id(h) if isinstance(h, pygame.Surface) else h for h in how)
        got = self._rot.get(key)
        if got is not None:
            return got
        R, n = self.R, T * self.R
        got = pygame.Surface((n, n), pygame.SRCALPHA)
        if kind == 'ice':
            stage = how[0]
            got.fill((176, 226, 250, 170))
            pygame.draw.rect(got, (236, 250, 255, 235), (0, 0, n, 3 * R))
            pygame.draw.rect(got, (120, 180, 220, 200), (0, 0, n, n), max(1, R // 2))
            for j in range(3):
                pygame.draw.line(got, (255, 255, 255, 150), ((3 + j * 5) * R, 5 * R), ((1 + j * 5) * R, 12 * R), max(1, R // 2))
            lines = [((8, 3), (5, 9), (7, 15)), ((5, 9), (1, 12)), ((8, 3), (12, 8), (15, 10)), ((12, 8), (11, 15))]
            for line in lines[:stage + (stage > 0)]:
                pygame.draw.lines(got, (60, 90, 130, 255), False, [(x * R, y * R) for x, y in line], max(1, R * 2 // 3))
        elif kind == 'drift':
            base, shade = (246, 250, 255), (196, 214, 238)
            pygame.draw.rect(got, shade, (0, 5 * R, n, n - 5 * R))
            for x, y, r in ((4, 6, 5), (11, 5, 5), (8, 9, 6), (2 + how[0] * 9, 12, 4)):
                pygame.draw.circle(got, base, (x * R, y * R), r * R)
            for x, y in ((5, 4), (12, 3)):
                pygame.draw.circle(got, (255, 255, 255), (x * R, y * R), max(1, R))
        elif kind == 'stash':
            got.blit(how[1], (0, 0))
            pts = [(6, 3), (8, 6), (7, 9), (10, 12)]
            pygame.draw.lines(got, (30, 20, 14, 150), False, [(x * R, y * R) for x, y in pts], max(1, R // 2))
            if how[2]:          # now and then the crack glints
                pygame.draw.circle(got, (255, 246, 200, 230), (8 * R, 6 * R), max(1, R))
        else:
            got.blit(how[1], (0, 0))
            if how[2]:          # seen through, with a ghost of its edge
                got.fill((255, 255, 255, 105), special_flags=pygame.BLEND_RGBA_MULT)
                pygame.draw.rect(got, (255, 255, 255, 70), (0, 0, n, n), max(1, R // 2))
        self._rot[key] = got
        return got

    def slope_tile(self, theme, c):
        """The theme's own ground, cut off along the slope, with its top edge laid along the cut."""
        key = ('slope', theme, c)
        got = self._rot.get(key)
        if got is None:
            R, n = self.R, T * self.R
            tiles = self.A.tiles(theme)
            got = pygame.Surface((n, n), pygame.SRCALPHA)
            got.blit(tiles['G'][0], (0, 0))
            cut = pygame.Surface((n, n), pygame.SRCALPHA)
            pts = [(0, n), (n, 0), (n, n)] if c == '/' else [(0, 0), (n, n), (0, n)]
            pygame.draw.polygon(cut, (255, 255, 255), pts)
            got.blit(cut, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            top = tiles['Gtop'][0]
            a, b = ((-R, n + R), (n + R, -R)) if c == '/' else ((-R, -R), (n + R, n + R))
            for depth in range(4 * R, -1, -max(1, R // 2)):     # the grass or snow, deepest first
                col = top.get_at((n // 2, min(n - 1, depth)))
                if col[3] > 200:
                    pygame.draw.line(got, col[:3], (a[0], a[1] + depth), (b[0], b[1] + depth), max(2, R))
            self._rot[key] = got
        return got

    def creature(self, surf, w, e, x, y, cam, k, flip):
        left = e.vx < 0
        kind = e.type
        if kind == 'eel':
            hole = e.ox + 8 - cam
            if e.state in ('peek', 'hide') and not flip:
                if e.state == 'peek' and (k // 4) % 2:
                    for d in (-2.5, 2.5):
                        self.dot(surf, hole + d, e.y + 4, 1.1, (240, 250, 120, 255))
                self.ellipse(surf, hole, e.y + 6, 9, 5, (14, 24, 30, 190))
                return
            self.ellipse(surf, hole, e.y + 6, 9, 5, (14, 24, 30, 190))
            self.sprite(surf, 'eel', frame_of(k * 0.4, 6), x, e.y + e.h, e.way < 0, flip)
        elif kind == 'petrel':
            self.sprite(surf, 'petrel', frame_of(k * (0.12 if e.swoop else 0.35), 6), x, e.y + e.h, left, flip)
        elif kind == 'calf':
            self.sprite(surf, 'calf', frame_of(k * 0.06, 6), x, e.y + e.h, left, flip)
        elif kind == 'kettle':
            hot = w.steaming(e)
            near = e.t >= KETTLE_CYCLE - KETTLE_STEAM - KETTLE_WARN
            self.sprite(surf, 'kettle_hot' if near else 'kettle', frame_of(k * 0.4, 4), x, y, False, flip)
            if hot and not flip:
                for j in range(9):
                    t = (k * 0.035 + j / 9) % 1
                    self.ellipse(surf, x + math.sin(t * 7 + j) * 3, e.y - t * STEAM_H, 3 + t * 5, 3 + t * 4, (245, 248, 255, round(150 * (1 - t))))
        elif kind == 'sheep':
            spark = w.crackling(e)
            if not spark and e.t % SHEEP_CYCLE > SHEEP_CYCLE - SHEEP_SPARKS - SHEEP_WARN:
                spark = (k // 5) % 2
            self.sprite(surf, 'sheep_spark' if spark else 'sheep', frame_of(k * 0.1, 6), x, y, left, flip)
        elif kind == 'hare':
            self.sprite(surf, 'moonhare', 0 if e.on else 1, x, y, left if not e.on else w.P.x < e.x, flip)
        elif kind == 'clock':
            self.sprite(surf, 'clock_wound' if e.state == 'wound' else 'clock_walk', frame_of(k * (0.8 if e.state == 'kicked' else 0.2), 6),
                        x, y, (e.way if e.state == 'wound' else e.vx) < 0, flip)
        else:
            self.sprite(surf, 'crab', frame_of(k * 0.5, 4) if e.vx else 0, x, y, False, flip)

    def surprise(self, surf, w, cam, k):
        s = w.surprise
        if not s or w.area != 'main':
            return
        name = s.spec.sprite
        for j, a in enumerate(s.actors):
            x = a.x - cam
            if not -80 < x < W + 80:
                continue
            y = a.y - math.sin(getattr(a, 'hop', 0) * math.pi) * 12
            moving = s.state == 'on' and s.kind in ('ride', 'parade', 'catch', 'rain', 'sky', 'lift')
            i = int(k * (0.25 if moving else 0.08)) + j
            if s.kind == 'launch':
                i = int(s.state == 'on' and s.t < HOLD + 16)
            if name == 'iron_walk':
                i = 0
            self.sprite(surf, name, i, x, y, a.left)

    def chase(self, surf, w, cam, k):
        c = w.chase
        x = c.x - cam
        if x < -40:
            return
        if x > 40:                      # solid all the way back
            col = (236, 243, 252) if c.kind == 'avalanche' else (40, 32, 28)
            surf.fill(col, (0, 0, self.px(x - 36) + self.ox, surf.get_height()))
        for row in (H, H - 92):
            self.sprite(surf, c.kind, frame_of(k * 0.35 + row, 6), x, row)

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
            elif p.k == 'hit':
                k2 = 1 - p.t / 12
                for j in range(8):
                    a = p.a + j * TAU / 8
                    r0, r1 = 4 + k2 * 12, 8 + k2 * (19 if j % 2 else 13)
                    x, y, c, s = p.x - cam, p.y, math.cos(a), math.sin(a)
                    pygame.draw.line(surf, (255, 250, 200) if j % 2 else (255, 196, 70), (self.px(x + c * r0) + self.ox, self.px(y + s * r0) + self.oy),
                                     (self.px(x + c * r1) + self.ox, self.px(y + s * r1) + self.oy), max(1, round(self.R * 2.2 * (1 - k2))))
            elif p.k == 'blast':
                f = 1 - p.t / 22
                for r, col in ((40, (255, 120, 40)), (30, (255, 200, 80)), (18, (255, 250, 220))):
                    self.ellipse(surf, p.x - cam, p.y, r * (0.4 + 0.6 * f), r * (0.4 + 0.6 * f), col + (round(210 * (1 - f)),))
            elif p.k == 'ring':
                k2 = 1 - p.t / 16
                pygame.draw.ellipse(surf, (255, 246, 214), (self.px(p.x - cam - 6 - k2 * 28) + self.ox, self.px(p.y - 2 - k2 * 3) + self.oy, self.px(12 + k2 * 56), self.px(3 + k2 * 5)),
                                    max(1, round(self.R * 1.6 * (1 - k2))))
            elif p.k == 'streak':
                y = self.px(p.y) + self.oy
                pygame.draw.line(surf, (236, 244, 255), (self.px(p.x - cam) + self.ox, y), (self.px(p.x - cam - p.vx * p.t * 0.7) + self.ox, y), max(1, self.R // 2))
            elif p.k == 'splash':
                self.dot(surf, p.x - cam, p.y, 1.2, (214, 240, 255, round(p.t / 16 * 220)))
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
            quick(self._water)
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
        for P in w.players + w.globes:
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
        if w.ring and not w.ring.dead:
            for b in [b for b in w.berries if not b.dead] if w.ring_t else [w.ring]:
                light(b.x + b.w / 2 - cam, b.y + b.h / 2, 14)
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
        self.text(surf, f'FLOOR {w.storey + 1}/{len(w.storeys)}' if w.storeys else 'WORLD', 176, 7, lab, size=6.5)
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
        if w.ring_t and (w.ring_t > 150 or k % 20 < 14):
            got = w.berries_got()
            for i in range(len(w.berries)):
                self.sprite(surf, 'rowan_berry', 0, W / 2 + (i - 3.5) * 14, 50, alpha=None if i < got else 70)
        b = w.boss
        if b and b.state != 'wait':
            self.text(surf, b.name, W / 2, 34, (255, 224, 90), 'center', 8)
            bw = 120
            x, y = self.px(W / 2 - bw / 2), self.px(45)
            pygame.draw.rect(surf, UI.PANEL, (x - R, y - R, self.px(bw) + 2 * R, self.px(5) + 2 * R), border_radius=R * 2)
            fill = round(self.px(bw) * b.hp / b.hp_max)
            if fill:
                pygame.draw.rect(surf, (255, 90, 90) if b.inv % 6 < 3 else (255, 255, 255), (x, y, fill, self.px(5)), border_radius=R)
