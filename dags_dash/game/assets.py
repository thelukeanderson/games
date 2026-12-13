"""Loads the exported art (assets/gfx) at the size the game is drawn at.

The art is exported at 4 pixels per game unit; it is scaled once, at load, to `scale`
pixels per unit, so drawing never has to resize anything. Sprites are loaded on first use.
"""
import json
import os

import pygame

from . import looks, paths
from .consts import ART_SCALE, OUT, T

GFX = os.path.join(paths.ASSETS, 'gfx')
FONT = os.path.join(paths.ASSETS, 'fonts', 'Fredoka-SemiBold.ttf')


class Sprite:
    """A strip of equal frames with an anchor: the point placed at the thing's feet or centre."""

    def __init__(self, frames, ax, ay):
        self.frames = frames
        self.n = len(frames)
        self.ax, self.ay = ax, ay
        self.w, self.h = frames[0].get_size()
        self._flipped = {}

    def get(self, i, flip_x=False, flip_y=False):
        """The frame (wrapping), mirrored as asked, and where its anchor is."""
        i %= self.n
        img = self.frames[i]
        if flip_x or flip_y:
            key = (i, flip_x, flip_y)
            if key not in self._flipped:
                self._flipped[key] = pygame.transform.flip(img, flip_x, flip_y)
            img = self._flipped[key]
        ax = self.w - self.ax if flip_x else self.ax
        ay = self.h - self.ay if flip_y else self.ay
        return img, ax, ay


class Assets:
    """Art for one look at a time. Sprites that are the same in every look (enemies, bosses,
    items) are shared; Dag, flags, huts, platforms, tiles and backgrounds come from the look."""

    def __init__(self, scale, look=looks.DEFAULT):
        self.scale = scale
        with open(os.path.join(GFX, 'manifest.json')) as f:
            self.manifest = json.load(f)
        self._sprites = {}
        self.use_look(look)
        self._fonts = {}
        self._text = {}

    def use_look(self, look):
        """Switch to another look's art. What the look changes is reloaded on next use."""
        self.look = looks.valid(look)
        self.style = self.manifest['styles'][self.look]
        self.themes = self.style['themes']
        for name in self.style['sprites']:
            self._sprites.pop(name, None)
        self._tiles = {}
        self._bgs = {}

    def _entry(self, name):
        return self.style['sprites'].get(name) or self.manifest['sprites'][name]

    def _load(self, rel, size=None):
        img = pygame.image.load(os.path.join(GFX, rel)).convert_alpha()
        k = self.scale / ART_SCALE
        if size is None:
            size = (max(1, round(img.get_width() * k)), max(1, round(img.get_height() * k)))
        if size != img.get_size():
            img = pygame.transform.smoothscale(img, size)
        return img

    def sprite(self, name):
        s = self._sprites.get(name)
        if s is None:
            m = self._entry(name)
            strip = pygame.image.load(os.path.join(GFX, m['file'])).convert_alpha()
            k = self.scale / ART_SCALE
            fw, fh = max(1, round(m['w'] * k)), max(1, round(m['h'] * k))
            frames = []
            for i in range(m['frames']):
                f = strip.subsurface((i * m['w'], 0, m['w'], m['h']))
                frames.append(pygame.transform.smoothscale(f, (fw, fh)) if (fw, fh) != (m['w'], m['h']) else f.copy())
            s = self._sprites[name] = Sprite(frames, m['ax'] * k, m['ay'] * k)
        return s

    def has_sprite(self, name):
        return name in self.manifest['sprites'] or name in self.style['sprites']

    def tiles(self, theme):
        t = self._tiles.get(theme)
        if t is None:
            size = (T * self.scale, T * self.scale)
            src = self.style['tiles'][theme]
            t = {k: [self._load(f, size) for f in files] for k, files in src.items()}
            # the JS names pillar halves by their map characters
            self._tiles[theme] = t
        return t

    def background(self, theme):
        b = self._bgs.get(theme)
        if b is None:
            m = self.style['backgrounds'][theme]
            sky = self._load(m['sky']).convert()
            layers = [(self._load(l['file']), l['f'], l['y0'], l['period']) for l in m['layers']]
            b = self._bgs[theme] = {'sky': sky, 'layers': layers, 'live_first': m['liveFirst']}
        return b

    def preload(self):
        for name in list(self.manifest['sprites']) + list(self.style['sprites']):
            if '_hero_' in name:
                continue            # Dag's outfits are loaded when he puts one on
            self.sprite(name)
        for theme in self.themes:
            self.tiles(theme)
            self.background(theme)

    # ---------- text ----------
    def font(self, size):
        px = max(6, round(size * self.scale * 1.1))
        f = self._fonts.get(px)
        if f is None:
            f = self._fonts[px] = pygame.font.Font(FONT, px)
        return f

    def text(self, s, color=(255, 255, 255), size=8, outline=True):
        """A rendered string with the game's dark outline, cached."""
        key = (s, tuple(color), size, outline)
        img = self._text.get(key)
        if img is None:
            if len(self._text) > 600:
                self._text.clear()
            f = self.font(size)
            fill = f.render(s, True, color)
            if not outline:
                img = fill
            else:
                r = max(1, round(size * 0.12 * self.scale))
                edge = f.render(s, True, OUT)
                w, h = fill.get_width() + 2 * r, fill.get_height() + 2 * r
                img = pygame.Surface((w, h), pygame.SRCALPHA)
                for dx in range(-r, r + 1):
                    for dy in range(-r, r + 1):
                        if dx * dx + dy * dy <= r * r + 1 and (dx or dy):
                            img.blit(edge, (r + dx, r + dy))
                img.blit(fill, (r, r))
            self._text[key] = img
        return img
