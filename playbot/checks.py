"""What must never happen, whoever is playing: looked at after every frame."""
import math
import traceback

from .dagsdash import ROWS, T, W, column

BURIED = 30             # frames inside something solid before it counts (walls move, and push him out)
LOST = 90               # frames off the screen, alone


class Trouble(Exception):
    """Something is wrong with the game. kind is short and stable, so the same trouble is one comment."""

    def __init__(self, kind, text, column=0):
        super().__init__(text)
        self.kind, self.text, self.column = kind, text, column


class Mishap:
    """Trouble, and everything needed to see it again. sig tells it from other trouble in the same place."""

    def __init__(self, kind, text, column, area, level, start, spans, hers=None, sig=''):
        self.kind, self.text, self.column, self.area = kind, text, column, area
        self.level, self.start, self.spans, self.hers = level, start, spans, hers
        self.sig = sig or (area if area != 'main' else '')


def crash(e):
    """(what to say, a signature with no line numbers in it: those move whenever a file is edited)."""
    at = traceback.extract_tb(e.__traceback__)[-1]
    file = at.filename.split('/')[-1]
    return f'{type(e).__name__}: {e} ({file}:{at.lineno}, in {at.name})', f'{type(e).__name__}@{file}:{at.name}'


def mishap(e, w, spans, hers=None):
    """An exception out of the game (or Trouble) while these buttons were played, as a Mishap."""
    level, start = w.begun
    if isinstance(e, Trouble):
        return Mishap(e.kind, e.text, e.column, w.area, level, start, spans, hers)
    text, sig = crash(e)
    return Mishap('crash', text, column(w), w.area, level, start, spans, hers, sig)


def inside(w, p):
    """Is the middle of this player in something solid?"""
    x, y = int((p.x + p.w / 2) // T), int((p.y + p.h / 2) // T)
    return 0 <= y < ROWS and w.stops(p)(x, y)


def look(w):
    """Raises Trouble. Keeps its counts on the world itself, so copies of it carry on counting."""
    if w.state != 'play' or w.trans:
        return
    seen = w.__dict__.setdefault('playbot', {})
    for i, p in enumerate(w.players):
        who = 'Dagny' if p is w.guest else 'Dag'
        col = 0 if math.isnan(p.x) else round(p.x / T)
        if not all(map(math.isfinite, (p.x, p.y, p.vx, p.vy))):
            raise Trouble('not-a-number', f'{who} is at x={p.x}, y={p.y}, moving {p.vx}, {p.vy}', col)
        if not -T <= p.x <= w.L.len * T:
            raise Trouble('off-the-map', f'{who} is off the side of the map', col)
        if p.size not in (0, 1, 2):
            raise Trouble('odd-size', f'{who} is size {p.size}', col)
        carried = p.mount or p.held or p.lifted or p.climb
        for kind, wrong, limit, text in (
                ('buried', not carried and inside(w, p), BURIED, 'has been inside solid ground for half a second'),
                ('off-screen', not w.guest and not carried and not w.cam - 2 * T <= p.x <= w.cam + W + T, LOST, 'has been off the screen for a second and a half')):
            n = seen[kind, i] = seen.get((kind, i), 0) + 1 if wrong else 0
            if n > limit:
                raise Trouble(kind, f'{who} {text}', col)
    if w.time < 0 or w.run['lives'] < 0 or w.run['gems'] < 0:
        raise Trouble('below-zero', f"clock {w.time}, lives {w.run['lives']}, gems {w.run['gems']}", round(w.P.x / T))
