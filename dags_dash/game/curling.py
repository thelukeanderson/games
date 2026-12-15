"""Curling, the first village's event: the ice, the stones, the score and the troll.

Like World, this knows nothing about drawing or buttons. x runs along the ice from Dag to the
house (the rings), y across it with 0 down the middle; both are in game units. Two sides,
0 (red) and 1 (blue), slide three stones each, turn about, in each of two ends. Only the side
with the stone nearest the middle scores: one point for each of its stones nearer than the
other side's best. If it is level after two ends, another is played until it isn't.

Frost lies on the ice in patches, new ones each end, and slows a stone that runs over it. The
broom clears it for good, carries the stone further, and can lean it to either side; but every
stroke costs puff, so where to sweep is the heart of the game.
"""
import math
import random

LENGTH = 680        # the whole sheet of ice
HALF = 52           # from the middle to either side
START = 60          # where a stone is let go
HOG = 400           # a stone that stops short of this is taken off
TEE = 560           # the middle of the house
HOUSE = 46          # the house's radius
RINGS = (46, 31, 17, 6)
R = 7               # a stone's radius
FRICTION = 0.010    # speed lost each frame
SWEPT = 0.65        # how much of that is left while sweeping
CURL = 0.0014       # sideways push of a spinning stone
BOUNCE = 0.92       # speed kept in a knock
SWEEP_FOR = 14      # frames one sweep lasts
LEAN = 0.0018       # sideways push while sweeping to one side
STROKE = 0.09       # puff one stroke costs, of 1
BREATH = 0.0012     # puff that comes back each frame
FROST = 1.9         # how much more frost slows a stone than clean ice
CELL = 8            # frost lies in squares this big
MAX_ANGLE = 0.12
NEAR, FAR = 320, 920    # how far the softest and the hardest push would slide
PER_END = 3         # stones each side has in an end
ENDS = 2
TEE_POWER = (TEE - START - NEAR) / (FAR - NEAR)     # the push that stops on the middle, on clean ice


class Stone:
    def __init__(self, side, x=START, y=0.0):
        self.side, self.x, self.y = side, x, y
        self.vx = self.vy = 0.0
        self.spin = 0

    @property
    def speed(self):
        return math.hypot(self.vx, self.vy)

    @property
    def far(self):
        """How far it lies from the middle of the house."""
        return math.hypot(self.x - TEE, self.y)


class Curling:
    def __init__(self, rand=None, skill=1.0):
        self.rand = rand or random.Random()
        # how sure the troll's hand is: below 1 better than in his village, above 1 worse
        self.AIM_OFF, self.PUSH_OFF = self.AIM_OFF * skill, self.PUSH_OFF * skill
        self.score = [0, 0]
        self.look = 0
        self.want = None        # how far the troll wants his stone to go
        self.end = 1
        self.first = 1          # who goes first; the other has the last stone, which is better
        self.events = []        # sounds to play
        self.start_end()

    def start_end(self):
        self.stones = []
        self.thrown = 0
        self.state = 'ready'    # ready (to push) | moving | scored (the end is over) | done
        self.live = None        # the stone just pushed
        self.sweep_t = self.lean = 0
        self.puff = 1.0
        self.frost = self.new_frost()
        self.points = None      # (side, points) once the end is scored; side None if nobody did

    @property
    def turn(self):
        return (self.first + self.thrown) % 2

    def left(self, side):
        """Stones that side has still to push in this end."""
        gone = self.thrown + (self.state == 'moving')
        return PER_END - (gone + (side == self.first)) // 2

    def new_frost(self):
        """The frosted squares, as (column, row): three patches across the middle, so no push down
        it is free, and three smaller ones out to the sides."""
        u = self.rand.uniform
        patches = [(u(x - 20, x + 20), u(-12, 12), u(22, 30), u(16, 24)) for x in (190, 290, 385)]
        patches += [(u(150, 470), side * u(26, 44), u(15, 24), u(10, 16)) for side in (-1, 1, self.rand.choice((-1, 1)))]
        out = set()
        for cx, cy, rx, ry in patches:
            for i in range(int((cx - rx) // CELL), int((cx + rx) // CELL) + 1):
                for j in range(int((cy - ry) // CELL), int((cy + ry) // CELL) + 1):
                    x, y = (i + 0.5) * CELL, (j + 0.5) * CELL
                    if abs(y) < HALF and ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                        out.add((i, j))
        return out

    def frosty(self, x, y):
        return (int(x // CELL), int(y // CELL)) in self.frost

    @staticmethod
    def pushed(side, angle, power, spin):
        """A stone just let go."""
        s = Stone(side)
        v = math.sqrt(2 * FRICTION * (NEAR + (FAR - NEAR) * max(0.0, min(1.0, power))))
        s.vx, s.vy, s.spin = v * math.cos(angle), v * math.sin(angle), spin
        return s

    def push(self, angle, power, spin=0):
        if self.state != 'ready':
            return
        s = self.pushed(self.turn, angle, power, spin)
        self.stones.append(s)
        self.live = s
        self.sweep_t = self.lean = 0
        self.puff = 1.0
        self.state = 'moving'
        self.events.append('swoop')

    @property
    def sweepable(self):
        return self.state == 'moving' and self.live in self.stones and self.live.speed > 0

    def sweep(self, lean=0):
        """One stroke of the broom: the pushed stone slides further and straighter for a moment, over
        ice swept clean, and leans to one side (-1 up, 1 down) if asked. A tap in the middle of a
        stroke is free and does nothing, so hammering the button is no better than keeping time."""
        if self.sweepable and self.sweep_t <= 4 and self.puff >= STROKE:
            self.sweep_t, self.lean = SWEEP_FOR, lean
            self.puff -= STROKE
            self.events.append('sweep')

    def glide(self, s, swept=False, lean=0, clean=False):
        """One frame of one stone on its own."""
        v = s.speed
        if v == 0:
            return
        drag = FRICTION * (SWEPT if swept else 1)
        if not clean and self.frosty(s.x, s.y):
            drag *= FROST
        if v <= drag:
            s.vx = s.vy = 0.0
            return
        s.vx -= s.vx / v * drag
        s.vy -= s.vy / v * drag
        if s.spin and v > 0.3:
            s.vy += s.spin * CURL * (0.4 if swept else 1)
        if swept and v > 0.3:
            s.vy += lean * LEAN
        s.x += s.vx
        s.y += s.vy

    def stop_of(self, s):
        """Where a sliding stone would stop if nobody swept and nothing was in its way."""
        g = Stone(s.side, s.x, s.y)
        g.vx, g.vy, g.spin = s.vx, s.vy, s.spin
        while g.speed:
            self.glide(g)
        return g.x, g.y

    def path(self, angle, power, spin=0):
        """The line a push would take over clean ice, as points a few frames apart."""
        g = self.pushed(0, angle, power, spin)
        out, n = [], 0
        while g.speed:
            self.glide(g, clean=True)
            n += 1
            if n % 6 == 0:
                out.append((g.x, g.y))
        out.append((g.x, g.y))
        return out

    def step(self):
        if self.state != 'moving':
            return
        if self.sweep_t and self.live:
            x, y = self.live.x, self.live.y
            for i in range(int(x // CELL), int((x + 2 * R) // CELL) + 1):
                for j in range(int((y - R) // CELL), int((y + R) // CELL) + 1):
                    self.frost.discard((i, j))
        for s in self.stones:
            swept = s is self.live and self.sweep_t > 0
            self.glide(s, swept, self.lean if swept else 0)
        if self.sweep_t:
            self.sweep_t -= 1
        self.puff = min(1.0, self.puff + BREATH)
        for i, a in enumerate(self.stones):
            for b in self.stones[i + 1:]:
                self.knock(a, b)
        # over the side or past the back: out of play
        self.stones = [s for s in self.stones if abs(s.y) + R <= HALF and s.x - R <= TEE + HOUSE]
        if all(s.speed == 0 for s in self.stones):
            self.settle()

    def knock(self, a, b):
        """Two equal stones meeting: they swap the part of their speed along the line between them."""
        dx, dy = b.x - a.x, b.y - a.y
        d = math.hypot(dx, dy)
        if d >= 2 * R:
            return
        nx, ny = (dx / d, dy / d) if d else (1.0, 0.0)
        apart = (2 * R - d) / 2
        a.x, a.y, b.x, b.y = a.x - nx * apart, a.y - ny * apart, b.x + nx * apart, b.y + ny * apart
        closing = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny
        if closing <= 0:
            return
        j = closing * (1 + BOUNCE) / 2
        a.vx, a.vy, b.vx, b.vy = a.vx - j * nx, a.vy - j * ny, b.vx + j * nx, b.vy + j * ny
        a.spin = b.spin = 0
        self.events.append('clack')

    def settle(self):
        """Everything has stopped: tidy up, and on to the next stone or the score."""
        self.stones = [s for s in self.stones if s.x >= HOG]
        self.live = None
        self.thrown += 1
        self.state = 'ready'
        if self.thrown == 2 * PER_END:
            self.points = self.count()
            side, n = self.points
            if side is not None:
                self.score[side] += n
                self.first = side       # whoever scored goes first next time
            over = self.end >= ENDS and self.score[0] != self.score[1]
            self.state = 'done' if over else 'scored'

    def count(self):
        """(side, points) as the stones lie now; (None, 0) if the house is empty."""
        house = sorted((s for s in self.stones if s.far <= HOUSE + R), key=lambda s: s.far)
        if not house:
            return None, 0
        side = house[0].side
        n = 0
        for s in house:
            if s.side != side:
                break
            n += 1
        return side, n

    def next_end(self):
        if self.state == 'scored':
            self.end += 1
            self.start_end()

    # ---------- the troll ----------
    AIM_OFF = 0.016     # how unsteady the troll's aim is (one standard deviation, in radians)
    PUSH_OFF = 36       # ... and its push, in units of distance
    GUARD = 95          # how far in front of the middle he lays a guard

    def troll_push(self):
        """What the troll does with its stone: (angle, power, spin). It knocks a red stone that is
        winning out of the house if it can; when it is winning itself it may lay a guard in front;
        otherwise it slides one to the middle, curling round whatever is in the way."""
        side, _ = self.count()
        best = min((s for s in self.stones if s.side == side), key=lambda s: s.far) if side is not None else None
        hard = False
        if best and side != self.turn and self.rand.random() < 0.75:
            tx, ty, hard = best.x, best.y, True
        elif best and side == self.turn and self.left(1 - side) and self.rand.random() < 0.5:
            tx, ty = TEE - self.GUARD, best.y * 0.7
        else:
            tx, ty = TEE, self.rand.uniform(-12, 12)
        self.want = None if hard else tx        # how far he will sweep it
        dist = 800 if hard else math.hypot(tx - START, ty)
        power = (dist - NEAR) / (FAR - NEAR)
        angle, spin = math.atan2(ty, tx - START), 0
        guards = [s for s in self.stones if HOG <= s.x < tx - 3 * R
                  and abs(s.y - ty * (s.x - START) / (tx - START)) < 2 * R]
        if guards and not hard:
            # spun one way and aimed the other, it goes round: on the side with more room
            spin = 1 if guards[0].y >= ty else -1
            angle = math.atan2(ty - self.path(0, power, spin)[-1][1], tx - START)
        angle += self.rand.gauss(0, self.AIM_OFF)
        power += self.rand.gauss(0, self.PUSH_OFF) / (FAR - NEAR)
        return max(-MAX_ANGLE, min(MAX_ANGLE, angle)), max(0.0, min(1.0, power)), spin

    def troll_sweep(self):
        """Called each frame while the troll's stone slides: he sweeps the frost in front of it, and
        sweeps on if it would stop short of where he wants it."""
        s = self.live
        self.look = (self.look + 1) % 6         # working out where it will stop is slow: not every frame
        if self.look or self.sweep_t or not self.sweepable or self.want is None:
            return
        frost = self.frosty(s.x + R + 4, s.y)
        if (frost or self.puff > 0.5) and self.stop_of(s)[0] < self.want + (5 if frost else -20):
            self.sweep()


def medal(score):
    """What side 0 wins for this score: 0 nothing, 1 bronze, 2 silver (by two), 3 gold (by three)."""
    return max(0, min(3, score[0] - score[1]))
