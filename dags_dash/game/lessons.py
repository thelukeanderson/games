"""What Bestefar teaches. He stands by the road where a move is first useful and shows it: a line
or two, the buttons, and a little Dag doing it over and over.

A level places him with `lesson = <column> <name>` (see level.py). A few lessons come without him,
the first time something happens (see moment()). This file knows nothing of drawing: a demo is a
function of time giving what to draw, on a stage 72 units wide. Words in [brackets] are buttons.
"""
import math
from collections import namedtuple

Lesson = namedtuple('Lesson', 'title text demo')
# what a demo shows at one moment: Dag (sprite, frame, x, height above the ground, facing left),
# the buttons held, and the props (sprite or '#tile', frame, x, height above the ground)
Shot = namedtuple('Shot', 'hero keys props')

STAGE = 72
NEAR = 44               # how close Dag comes before Bestefar starts talking
SHOW = 420              # how long a lesson without Bestefar stays up
STILL = 40              # once seen, Dag has to stand this long by him to see it again


def ease(t, a, b):
    """How far t is from a to b, 0 to 1."""
    return max(0.0, min(1.0, (t - a) / (b - a)))


def walk(x, left=False, big=False, h=0):
    return ('hero_big' if big else 'hero_small') + '_walk', int(x / 2.2), x, h, left


def hop(k, high):
    """Height of a jump k of the way through it."""
    return high * 4 * k * (1 - k) if 0 < k < 1 else 0


def run(t):
    t %= 170
    x = 6 + 24 * ease(t, 0, 50) + 34 * ease(t, 50, 85) + 4 * ease(t, 85, 110)
    h = hop(ease(t, 50, 85), 22)
    hero = walk(x) if not h else ('hero_small_jump', 0, x, h, False)
    return Shot(hero, {'RIGHT', 'B'} | ({'A'} if 50 < t < 76 else set()) if t < 110 else set(), [('hole', 0, 46, 0)])


def crouch(t):
    t %= 170
    x = 8 + 24 * ease(t, 0, 36) + 32 * ease(t, 36, 90)
    down = 34 < t < 92
    hero = ('hero_big_crouch', 0, x, 0, False) if down else walk(x, big=True) if t < 110 else ('hero_big_stand', 0, x, 0, False)
    keys = {'RIGHT', 'B'} if t <= 34 else {'DOWN'} if down else set()
    return Shot(hero, keys, [('#S', 0, 40, 16), ('#S', 0, 54, 16)])


def pound(t):
    t %= 170
    up, fall = ease(t, 30, 62), ease(t, 72, 88)
    h = 16 + 8 * math.sin(up * math.pi / 2) if t < 72 else 24 * (1 - fall)
    broken = t >= 81
    pose = 'stand' if t < 30 or t > 100 else 'jump' if t < 66 else 'crouch'
    keys = {'A'} if 30 < t < 60 else {'DOWN'} if 64 < t < 94 else set()
    props = [('#S', 0, 20, 0), ('#S', 0, 52, 0)] + ([] if broken else [('#B', 0, 36, 0)])
    return Shot((f'hero_big_{pose}', 0, 36, h, False), keys, props)


def shell(t):
    t %= 200
    x = 8 + 18 * ease(t, 0, 40) + 14 * ease(t, 56, 90)
    held = 44 < t < 110
    sx = 36 if t <= 44 else x + 10 if held else x + 10 + 46 * ease(t, 110, 134)
    props = [('shell', t // 3 if t >= 110 else 0, sx, 3 if held else 0)] if sx < 62 else []
    return Shot(walk(x) if t < 40 or 56 < t < 90 else ('hero_small_stand', 0, x, 0, False),
                {'B'} if 30 < t < 110 else set(), props + ([('#B', 0, 64, 0)] if t < 130 else []))


def hatch(t):
    t %= 170
    x = 10 + 26 * ease(t, 0, 50)
    sink = 20 * ease(t, 70, 105)
    hero = walk(x) if t < 50 else ('hero_small_stand', 0, x, -sink, False) if t < 105 else None
    return Shot(hero, {'RIGHT'} if t < 50 else {'DOWN'} if 62 < t < 105 else set(), [('#K', 0, 36, -16)])


def vine(t):
    t %= 190
    x = 10 + 26 * ease(t, 0, 45)
    h = 26 * ease(t, 60, 150)
    hero = walk(x) if t < 45 else ('hero_small_jump', 0, x, h, int(h // 6) % 2 == 1)
    return Shot(hero, {'RIGHT'} if t < 45 else {'UP'} if t > 55 else set(), [('vine', i % 2, 36, i * 16) for i in range(3)])


def swim(t):
    t %= 160
    h, keys = 8.0, {'RIGHT'}
    for start in (10, 45, 80):      # a stroke, then sinking again
        if start < t:
            k = t - start
            h = h + 13 * math.sin(min(1.0, k / 18) * math.pi / 2) - 0.22 * max(0, min(35, k) - 18)
            keys = {'RIGHT', 'A'} if k < 12 else {'RIGHT'}
    return Shot(('hero_small_swim', t // 7, 8 + 56 * ease(t, 0, 160), min(22, h), False), keys, [('water', 0, 36, 0)])


def lunchbox(t):
    t %= 170
    big = t > 105
    return Shot(('hero_big_stand' if big else 'hero_small_stand', 0, 22, 0, False),
                {'START'} if 30 < t < 50 else {'A'} if 85 < t < 105 else set(),
                [('lunchbox', 0, 52, 12)] + ([('berry', 0, 52, 3)] if not big else []))


def snowball(t):
    t %= 100
    k = t - 30
    ball = [('snowshot', k // 4, 30 + k * 1.3, abs(math.sin(k * 0.13)) * 12)] if 0 < k < 32 else []
    return Shot(('hero_frost_stand', 0, 18, 0, False), {'B'} if 26 < t < 40 else set(), ball)


def switch(t):
    t %= 190
    on = 46 < t < 150
    h = hop(ease(t, 20, 46), 30) if t < 46 else 12 + hop(ease(t, 46, 80), 12)
    kind = 'gem' if on else '#B'
    return Shot(('hero_small_jump' if t > 20 else 'hero_small_stand', 0, 20, max(h, 12 if t > 46 else 0), False),
                {'A'} if 20 < t < 36 else set(),
                [('switch', 1 if on else 0, 20, 0)] + [(kind, t // 8, x, 4 if on else 0) for x in (48, 64)])


def spring(t):
    t %= 110
    k = t / 110
    return Shot(('hero_small_jump', 0, 36, 14 + 4 * 16 * k * (1 - k), False), {'A'} if t < 60 else set(),
                [('spring', 2 if t < 8 else 0, 36, 0)])


LESSONS = {
    # where Bestefar stands
    'run': Lesson('RUN AND JUMP', 'Hold [B] to run. A running jump, [A], carries you much further!', run),
    'crouch': Lesson('DUCK AND SLIDE', 'Too big for a gap? Run, then hold [DOWN] and slide right under.', crouch),
    'pound': Lesson('GROUND POUND', 'When you are big: jump with [A], then press [DOWN] in the air. Straight through bricks!', pound),
    'shell': Lesson('CARRY A SHELL', 'Stomp a snail. Hold [B] beside the shell to pick it up, and let go to throw it.', shell),
    'hatch': Lesson('ROOT CELLARS', 'A hatch in the ground! Stand on it and press [DOWN]. There are gems in the cellar.', hatch),
    'vine': Lesson('CLIMB THE VINE', 'Bump the box and a vine grows. Hold [UP] to climb it, all the way to the sky.', vine),
    'swim': Lesson('SWIMMING', 'Press [A] again and again: each press is a stroke. Between them you sink.', swim),
    # the first time it happens
    'lunchbox': Lesson('YOUR LUNCHBOX', 'Spare food is packed for later. Pause the game and open the lunchbox to eat it.', lunchbox),
    'snowball': Lesson('SNOWBALLS', 'A frost crystal! Press [B] to throw a snowball.', snowball),
    'switch': Lesson('TROLL SWITCH', 'For ten seconds bricks are gems, and gems are bricks. Quick!', switch),
    'spring': Lesson('SPRINGBOARD', 'Hold [A] as you land on it to fly much higher.', spring),
}
MOMENTS = ('lunchbox', 'snowball', 'switch', 'spring')


def state(world):
    """What moment() compares: take it before a step, and look again after."""
    return {'lunchbox': world.run.get('reserve', 0) > 0, 'snowball': world.P.size == 2, 'switch': world.switch_t > 0,
            'spring': any(s.t for s in world.springs)}


def moment(before, world):
    """The lesson something new has just called for, or None."""
    now = state(world)
    return next((name for name in MOMENTS if now[name] and not before[name]), None)


def words(text):
    """The text as (is it a button, word) pairs."""
    out = []
    for w in text.split():
        if w.startswith('['):
            key, rest = w[1:].split(']')
            out.append((True, key))
            if rest:
                out.append((False, rest))
        else:
            out.append((False, w))
    return out
