"""Loads the exported art (assets/gfx) at the size the game is drawn at.

The art is exported at 4 pixels per game unit; it is scaled once, at load, to `scale`
pixels per unit, so drawing never has to resize anything. Sprites are loaded on first use.
"""
import json
import math
import os

import pygame

from . import looks, paths
from .consts import ART_SCALE, OUT, T

GFX = os.path.join(paths.ASSETS, 'gfx')
FONT = os.path.join(paths.ASSETS, 'fonts', 'Fredoka-SemiBold.ttf')


def quick(img, like=None):
    """The same picture, packed so that drawing it skips what is clear and copies what is solid:
    several times faster for scenery and panels. Only for pictures that are drawn as they are:
    set_alpha unpacks them again. `like` is a picture of the kind it will be drawn on; given one,
    the packing is done now and not at the first drawing."""
    img.set_alpha(255, pygame.RLEACCEL)
    if like is not None:
        like.blit(img, (0, 0))
    return img


def outlined(fill, edge, r):
    """Text `fill` with an outline r pixels wide all round, made of copies of `edge`. The outline
    is a disc of copies; a row of it is one copy of a run of them, and a run is made by doubling,
    which for big letters is far fewer drawings than one for every pixel of the disc."""
    w, h = fill.get_size()
    img = pygame.Surface((w + 2 * r, h + 2 * r), pygame.SRCALPHA)
    run = pygame.Surface((w + 2 * r, h), pygame.SRCALPHA)
    run.blit(edge, (0, 0))
    n = 1                                   # how many copies wide the run is
    for dy in range(r, -1, -1):             # from the top and bottom rows in to the widest
        half = min(r, int(math.sqrt(r * r + 1 - dy * dy)))
        while n < 2 * half + 1:
            step = min(n, 2 * half + 1 - n)
            wider = run.copy()
            wider.blit(run, (step, 0))
            run, n = wider, n + step
        for y in {r - dy, r + dy}:
            img.blit(run, (r - half, y))
    img.blit(fill, (r, r))
    return img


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

    KEEP_TEXT = 600     # how many pieces of text are kept ready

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
            layers = [(quick(self._load(l['file']), sky.copy()), l['f'], l['y0'], l['period']) for l in m['layers']]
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
            while len(self._text) >= self.KEEP_TEXT:
                del self._text[next(iter(self._text))]      # the oldest only: making them all again would stutter
            f = self.font(size)
            fill = f.render(s, True, color)
            if not outline:
                img = fill
            else:
                img = outlined(fill, f.render(s, True, OUT), max(1, round(size * 0.12 * self.scale)))
        else:
            del self._text[key]         # put back last: what is in use is kept longest
        self._text[key] = img
        return img
