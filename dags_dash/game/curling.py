"""Curling, the first village's event: the ice, the stones, the score and the troll.

Like World, this knows nothing about drawing or buttons. x runs along the ice from Dag to the
house (the rings), y across it with 0 down the middle; both are in game units. Two sides,
0 (red) and 1 (blue), slide three stones each, turn about, in each of two ends. Only the side
with the stone nearest the middle scores: one point for each of its stones nearer than the
other side's best. If it is level after two ends, another is played until it isn't.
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
CURL = 0.0009       # sideways push of a spinning stone
BOUNCE = 0.92       # speed kept in a knock
SWEEP_FOR = 14      # frames one sweep lasts
MAX_ANGLE = 0.12
NEAR, FAR = 320, 920    # how far the softest and the hardest push would slide
PER_END = 3         # stones each side has in an end
ENDS = 2
TEE_POWER = (TEE - START - NEAR) / (FAR - NEAR)     # the push that stops on the middle, unswept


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
    def __init__(self, rand=None):
        self.rand = rand or random.Random()
        self.score = [0, 0]
        self.end = 1
        self.first = 1          # who goes first; the other has the last stone, which is better
        self.events = []        # sounds to play
        self.start_end()

    def start_end(self):
        self.stones = []
        self.thrown = 0
        self.state = 'ready'    # ready (to push) | moving | scored (the end is over) | done
        self.live = None        # the stone just pushed
        self.sweep_t = 0
        self.points = None      # (side, points) once the end is scored; side None if nobody did

    @property
    def turn(self):
        return (self.first + self.thrown) % 2

    def left(self, side):
        """Stones that side has still to push in this end."""
        gone = self.thrown + (self.state == 'moving')
        return PER_END - (gone + (side == self.first)) // 2

    def push(self, angle, power, spin=0):
        if self.state != 'ready':
            return
        s = Stone(self.turn)
        v = math.sqrt(2 * FRICTION * (NEAR + (FAR - NEAR) * max(0.0, min(1.0, power))))
        s.vx, s.vy, s.spin = v * math.cos(angle), v * math.sin(angle), spin
        self.stones.append(s)
        self.live = s
        self.sweep_t = 0
        self.state = 'moving'
        self.events.append('swoop')

    def sweep(self):
        """One stroke of the broom: the pushed stone slides further and straighter for a moment."""
        if self.state == 'moving' and self.live in self.stones and self.live.speed > 0:
            self.sweep_t = SWEEP_FOR
            self.events.append('sweep')

    def step(self):
        if self.state != 'moving':
            return
        for s in self.stones:
            v = s.speed
            if v == 0:
                continue
            swept = s is self.live and self.sweep_t > 0
            drag = FRICTION * (SWEPT if swept else 1)
            if v <= drag:
                s.vx = s.vy = 0.0
                continue
            s.vx -= s.vx / v * drag
            s.vy -= s.vy / v * drag
            if s.spin and v > 0.3:
                s.vy += s.spin * CURL * (0.4 if swept else 1)
            s.x += s.vx
            s.y += s.vy
        if self.sweep_t:
            self.sweep_t -= 1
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
    AIM_OFF = 0.012     # how unsteady the troll's aim is (one standard deviation, in radians)
    PUSH_OFF = 30       # ... and its push, in units of distance

    def troll_push(self):
        """What the troll does with its stone: (angle, power). It knocks a red stone that is
        winning out of the house if it can, and otherwise slides one to the middle."""
        side, _ = self.count()
        if side is not None and side != self.turn and self.rand.random() < 0.75:
            best = min((s for s in self.stones if s.side == side), key=lambda s: s.far)
            tx, ty, dist = best.x, best.y, 800
        else:
            tx, ty = TEE, self.rand.uniform(-12, 12)
            dist = math.hypot(tx - START, ty)
        angle = math.atan2(ty, tx - START) + self.rand.gauss(0, self.AIM_OFF)
        dist += self.rand.gauss(0, self.PUSH_OFF)
        return max(-MAX_ANGLE, min(MAX_ANGLE, angle)), max(0.0, min(1.0, (dist - NEAR) / (FAR - NEAR)))


def medal(score):
    """What side 0 wins for this score: 0 nothing, 1 bronze, 2 silver (by two), 3 gold (by three)."""
    return max(0, min(3, score[0] - score[1]))
