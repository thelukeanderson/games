"""Steinar's puzzles: twenty trick shots on the curling ice, each laid out by the troll with a
goal and a few stones to do it in. A puzzle done with its par (the fewest stones it needs) earns
three stars, with one stone more two, and any way at all one. Each opens the next.

The rules of the ice are curling.py's; only the stones, the frost and the goal are set here.
"""
from collections import namedtuple

from . import curling
from .curling import CELL, HALF, HOG, HOUSE, R, TEE, Stone

Spec = namedtuple('Spec', 'name goal par stones frost line')
RED, BLUE = 0, 1

GOALS = {
    'shot': 'BE NEAREST THE MIDDLE',
    'clear': 'KNOCK EVERY BLUE OUT OF THE HOUSE',
    'both': 'KNOCK THE BLUES OUT, AND STAY IN',
    'guard': 'LAY A GUARD IN FRONT OF THE HOUSE',
    'button': 'STOP ON THE BUTTON',
    'two': 'TWO OF YOURS NEARER THAN ANY BLUE',
    'three': 'THREE OF YOURS NEARER THAN ANY BLUE',
}

PUZZLES = (
    Spec('A SOFT START', 'shot', 1, (), None, 'Slide one into the house. Any old stone will do. I will wait.'),
    Spec('KNOCK, KNOCK', 'clear', 1, ((BLUE, TEE, 0),), None, 'My stone sits on the middle. Go on, knock it out.'),
    Spec('THE CHEEKY ONE', 'shot', 1, ((BLUE, TEE + 14, 12),), None, 'Mine is near. Be nearer.'),
    Spec('FROSTY ROAD', 'shot', 1, (), ('band', 190, 330), 'Frost right across. A broom is a fine thing.'),
    Spec('BEHIND THE GUARD', 'shot', 1, ((BLUE, 470, 0), (BLUE, TEE + 24, 0)), None,
         'A guard on the line. Curl round him, troll-fashion.'),
    Spec('THE NARROW DOOR', 'shot', 1, ((BLUE, 470, -19), (BLUE, 470, 19), (BLUE, TEE + 20, 0)), None,
         'Two guards and a door between. Mind the paint.'),
    Spec('SET A GUARD', 'guard', 1, ((BLUE, TEE, 6),), None, 'Not in the house this time. In front of it. Softly!'),
    Spec('TWO BLUES', 'clear', 2, ((BLUE, TEE - 12, -14), (BLUE, TEE + 12, 14)), None, 'Two of mine. Get them both.'),
    Spec('HIT AND STAY', 'both', 1, ((BLUE, TEE, 0),), None, 'Knock mine out, and keep yours in. Gently hard.'),
    Spec('ON THE BUTTON', 'button', 2, (), None, 'The little ring in the middle. Nothing else counts.'),
    Spec('THE CROWDED HOUSE', 'shot', 1, ((BLUE, TEE - 14, -16), (BLUE, TEE + 4, 20), (BLUE, TEE + 18, -6)), None,
         'Three of mine, and room for one more. Yours.'),
    Spec('THE FROST WALL', 'shot', 1, ((BLUE, TEE + 26, 6),), ('patches', ((330, 0, 46, 30),)),
         'A wall of frost in the middle. Round it, or through it with the broom.'),
    Spec('TWO NEARER', 'two', 2, ((BLUE, TEE + 34, -28),), None, 'Two of yours nearer than mine. I am far, but not that far.'),
    Spec('CORNER POCKET', 'shot', 1, ((BLUE, 500, -8), (BLUE, 500, 10), (BLUE, TEE + 10, -30)), None,
         'The middle is blocked. The edge of the house is not.'),
    Spec('THE KNOCK-ON', 'clear', 1, ((RED, TEE - 40, 0), (BLUE, TEE + 6, 0)), None,
         'Your own stone is in the way. Use it.'),
    Spec('SWEEP OR WEEP', 'button', 2, (), ('band', 140, 420), 'Frost from here to there. I hope you slept well.'),
    Spec('THE DOUBLE', 'clear', 1, ((BLUE, TEE - 6, -9), (BLUE, TEE + 6, 9)), None, 'Two of mine side by side. One stone. Can it be done?'),
    Spec('GUARD THE GUARD', 'guard', 1, ((BLUE, 470, 0), (BLUE, TEE, 0)), None, 'A guard of your own, beside mine.'),
    Spec('THREE AT HOME', 'three', 3, ((BLUE, TEE + 40, 0),), None, 'All three, nearer than mine. No knocking your own out!'),
    Spec("STEINAR'S BEST", 'both', 2, ((BLUE, TEE, 0), (BLUE, TEE - 16, -18), (BLUE, 480, 12)), ('patches', ((260, -20, 40, 22),)),
         'My very best. If you do this one, I will tell everyone.'),
)
STONES = 3          # what Dag has for any puzzle


def frost_of(spec):
    """The frosted squares a puzzle lays down."""
    out = set()
    if not spec:
        return out
    if spec[0] == 'band':
        _, x0, x1 = spec
        for i in range(x0 // CELL, x1 // CELL + 1):
            for j in range(-HALF // CELL, HALF // CELL + 1):
                if abs((j + 0.5) * CELL) < HALF:
                    out.add((i, j))
    else:
        for cx, cy, rx, ry in spec[1]:
            for i in range(int((cx - rx) // CELL), int((cx + rx) // CELL) + 1):
                for j in range(int((cy - ry) // CELL), int((cy + ry) // CELL) + 1):
                    x, y = (i + 0.5) * CELL, (j + 0.5) * CELL
                    if abs(y) < HALF and ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                        out.add((i, j))
    return out


class Puzzle(curling.Curling):
    """One puzzle: only red pushes, the stones and the frost are the troll's, and it is done when
    the goal is met or the stones are used up."""

    def __init__(self, number, rand=None):
        self.number = number
        self.spec = PUZZLES[number]
        self.solved = False
        super().__init__(rand)

    def start_end(self):
        super().start_end()
        self.stones = [Stone(side, float(x), float(y)) for side, x, y in self.spec.stones]
        self.frost = frost_of(self.spec.frost)
        self.mine = []          # the stones Dag has pushed

    @property
    def turn(self):
        return RED

    def left(self, side):
        return STONES - self.thrown - (self.state == 'moving') if side == RED else 0

    def push(self, angle, power, spin=0):
        if self.state == 'ready':
            super().push(angle, power, spin)
            self.mine.append(self.live)

    def settle(self):
        self.stones = [s for s in self.stones if s.x >= HOG]
        self.live = None
        self.thrown += 1
        self.state = 'ready'
        if self.met():
            self.solved, self.state = True, 'done'
            self.events.append('clear')
        elif self.thrown >= STONES:
            self.state = 'done'

    def met(self):
        goal = self.spec.goal
        house = [s for s in self.stones if s.far <= HOUSE + R]
        blues = [s.far for s in house if s.side == BLUE]
        reds = [s.far for s in house if s.side == RED]
        near = min(blues, default=HOUSE + R + 1)
        if goal == 'shot':
            return bool(reds) and min(reds) < near
        if goal == 'clear':
            return not blues
        if goal == 'both':
            return not blues and bool(reds)
        if goal == 'button':
            return any(f <= curling.RINGS[-1] + R / 2 for f in reds)
        if goal in ('two', 'three'):
            return sum(f < near for f in reds) >= (2 if goal == 'two' else 3)
        if goal == 'guard':
            return any(HOG + 2 * R <= s.x <= TEE - HOUSE - R and abs(s.y) <= 22 for s in self.mine if s in self.stones)
        raise ValueError(goal)

    @property
    def stars(self):
        if not self.solved:
            return 0
        over = self.thrown - self.spec.par
        return 3 if over <= 0 else 2 if over == 1 else 1


def opened(slot):
    """How many puzzles are open: the first, and one more for each solved in a row."""
    done = (slot or {}).get('puzzles', {})
    n = 1
    while n < len(PUZZLES) and str(n - 1) in done:
        n += 1
    return n


def record(slot, number, stars):
    """Keep the best stars for a puzzle. True if it is better than before."""
    key = str(number)
    if stars <= slot['puzzles'].get(key, 0):
        return False
    slot['puzzles'][key] = stars
    return True
