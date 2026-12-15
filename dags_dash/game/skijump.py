"""Ski jumping, the second village's event: the hill, the flight, the points and the puffin.

Like curling.py, this knows nothing about drawing or buttons. x runs forward and y down, in
game units, with (0, 0) at the bar where a jumper sits. One jump goes: sit on the bar, slide
down the in-run, spring at the lip, balance through the air, land. Points are the metres
jumped plus up to 20 for style. Two sides jump turn about, twice each, and the wind is the
same for both in a round; if it is level after two, another round is jumped.
"""
import math
import random

METRE = 8               # game units in a metre
LIP = 400               # where the in-run ends
K_POINT = 90            # metres: the red line on the hill, a good jump
STEPS = 60              # how far before the lip a spring still counts for something
DROP = 12               # the hill starts this far below the lip
END = LIP + 1500        # the far end of the flat

GRAVITY = 0.032
LIFT = 0.0165           # what a perfect flight takes off gravity
WIND_LIFT = 0.0018      # ... and what a full headwind adds (a tailwind takes it away)
POP = 0.75              # upward speed from a perfect spring
PUSH = 0.0018           # how hard leaning pulls the balance
TIP = 0.0014           # how fast a jumper off balance tips further
GUST = 0.0013
STEADY = 0.955
READY = 20              # frames on the bar before he can go
TELEMARK = 10           # a telemark this many frames before touching down has full style ...
TOO_SOON = 34           # ... and this many, none
FLAT = 9                # the style points a landing on both feet costs
WARN = 26               # when the screen says to land: time to react and still do it well
ROUNDS = 2
WAVES = 2               # times a jumper may wave to the crowd in one jump ...
WAVE_STYLE = 1.5        # ... the style each wave is worth, if he lands on his feet ...
WAVE_KICK = 0.011       # ... and the knock it gives his balance
JUDGES = ('MOOSE', 'FOX', 'OWL', 'SEAL', 'LYNX')
RECORD = (95.0, 'BESTEFAR, 1961')      # the hill's record, before anyone beats it
BAR, RUN, AIR, SLIDE, DONE = 'bar', 'run', 'air', 'slide', 'done'


def _profile():
    """The hill's height at every whole x."""
    ys, y = [], 0.0
    for x in range(END + 1):
        if x < LIP:
            # steep at the top, nearly level at the lip
            slope = 0.62 if x < 220 else 0.62 + (0.12 - 0.62) * (x - 220) / (LIP - 220)
        else:
            if x == LIP:
                y += DROP
            d = (x - LIP) / METRE
            if d < 45:
                slope = 0.2 + 0.46 * d / 45
            elif d < K_POINT:
                slope = 0.66
            else:
                slope = max(0.0, 0.66 * (1 - (d - K_POINT) / 45))
        ys.append(y)
        y += slope
    return ys


GROUND = _profile()


def ground(x):
    x = max(0.0, min(float(END - 1), x))
    i = int(x)
    if i == LIP - 1:            # the edge itself: no ramp down the step
        return GROUND[i]
    return GROUND[i] + (GROUND[i + 1] - GROUND[i]) * (x - i)


def slope(x):
    """The hill's angle there, in radians, downhill positive."""
    i = max(0, min(END - 2, int(x)))
    if i == LIP - 1:
        i -= 1
    return math.atan(GROUND[i + 1] - GROUND[i])


class Jump:
    def __init__(self, wind=0.0, rand=None):
        self.rand = rand or random.Random()
        self.wind = wind            # -1 a full tailwind ... 1 a full headwind
        self.state = BAR
        self.x = self.y = 0.0
        self.vx = self.vy = 0.0
        self.t = 0
        self.spring = None          # how well the spring was timed, 0 to 1; None: not yet
        self.lean = self.lean_v = 0.0       # balance: 0 is perfect, -1 falls back, 1 falls forward
        self.gust = 0.0
        self.wobble = 0.0           # how much he was off balance, all told
        self.air_t = 0
        self.telemark = None        # how well the landing was timed, 0 to 1; None: both feet
        self.fell = False
        self.metres = 0.0
        self.style = 0.0
        self.waves = 0
        self.cards = []             # the five judges' style marks, in JUDGES order
        self.events = []

    @property
    def height(self):
        return ground(self.x) - self.y

    @property
    def to_go(self):
        """Frames until he touches the snow, going on as he is."""
        closing = self.vy - self.vx * math.tan(slope(self.x))
        return max(0.0, self.height) / closing if closing > 0.05 else math.inf

    @property
    def points(self):
        return round(self.metres + self.style, 1)

    def press(self):
        """The one button: let go of the bar, spring, and land."""
        if self.state == BAR and self.t >= READY:
            self.state = RUN
            self.vx = 0.8
            self.events.append('swoop')
        elif self.state == RUN and self.spring is None:
            left = LIP - self.x
            if left <= 2 * STEPS:       # a press further up is a slip of the thumb
                self.spring = max(0.0, 1 - left / STEPS)
                self.events.append('jump')
        elif self.state == AIR and self.telemark is None and self.air_t > 30:
            self.telemark = max(0.0, min(1.0, 1 - (self.to_go - TELEMARK) / (TOO_SOON - TELEMARK)))

    def wave(self):
        """Wave to the crowd: the judges love it, but it rocks the balance."""
        if self.state == AIR and self.air_t > 20 and self.waves < WAVES and self.telemark is None:
            self.waves += 1
            self.lean_v += self.rand.choice((-1, 1)) * WAVE_KICK
            self.events.append('ding')

    def step(self, push=0):
        """One frame; push is -1 to lean back, 1 to lean forward."""
        self.t += 1
        if self.state in (RUN, SLIDE):
            self.slide()
        elif self.state == AIR:
            self.fly(push)

    def slide(self):
        a = slope(self.x)
        if self.state == RUN:
            v = self.vx + 0.0235 * math.sin(a) + 0.002
        else:
            v = self.vx - (0.05 if self.fell else 0.028) + 0.012 * math.sin(a)
            if v <= 0.05 or self.x >= END - 40:
                self.vx = 0.0
                self.state = DONE
                return
        self.vx = v
        x = self.x + v * math.cos(a)
        if self.state == RUN and x >= LIP:
            self.take_off(x, v)
        else:
            self.x, self.y = x, ground(x)

    def take_off(self, x, v):
        a = slope(LIP - 2)
        self.x, self.y = x, GROUND[LIP - 1]
        self.vx = v * math.cos(a)
        self.vy = v * math.sin(a) - POP * (self.spring or 0.0)
        self.state = AIR
        self.lean_v = self.rand.uniform(-0.004, 0.004)

    def fly(self, push):
        self.air_t += 1
        # the wind comes in gusts, each lasting a moment
        if self.air_t % 25 == 1:
            self.gust = self.rand.uniform(-1, 1) * GUST * (0.6 + 0.8 * abs(self.wind))
        self.lean_v = (self.lean_v + self.lean * TIP + self.gust + push * PUSH) * STEADY
        self.lean += self.lean_v
        if abs(self.lean) >= 1:
            self.lean = math.copysign(1.0, self.lean)
            self.lean_v = 0.0
        self.wobble += abs(self.lean)
        lift = (LIFT + WIND_LIFT * self.wind) * (1 - 0.9 * self.lean ** 2)
        if self.telemark is not None:
            lift *= 0.35                # he has stood up to land
        self.vy += GRAVITY - lift
        self.x += self.vx
        self.y += self.vy
        if self.y >= ground(self.x):
            self.land()

    def land(self):
        self.y = ground(self.x)
        self.state = SLIDE
        self.metres = round(max(0.0, self.x - LIP) / METRE * 2) / 2     # to the half metre
        self.fell = abs(self.lean) > 0.75
        style = 20 - 8 * self.wobble / max(1, self.air_t)
        style -= FLAT * (1 - (self.telemark or 0.0))
        if self.fell:
            style -= 10
        else:
            style += WAVE_STYLE * self.waves
        self.style = max(0.0, min(20.0, round(style * 2) / 2))
        self.cards = judge(self.style, random.Random(round(self.x * 10) + self.air_t))
        self.events.append('thud' if self.fell else 'pat')


def judge(style, rand):
    """Five judges' marks for a jump worth `style`: they never quite agree, but with the highest
    and lowest set aside, the three in the middle come to `style` exactly."""
    half = lambda v: round(v * 2) / 2
    near = min(half(abs(rand.gauss(0, 0.6))), style, 20 - style)
    low = max(0.0, style - near - half(abs(rand.gauss(0, 1.0))))
    high = min(20.0, style + near + half(abs(rand.gauss(0, 1.0))))
    cards = [low, style - near, style, style + near, high]
    rand.shuffle(cards)
    return cards


class Pilot:
    """The puffin on skis: it uses the same one button and the same lean as Dag, but it is a
    little late to everything."""
    LATE = 24            # how unsure it is of the lip, in game units
    SLOW = 27           # frames between looks at its balance
    HASTE = 9           # how unsure it is of the ground, in frames

    def __init__(self, rand=None, skill=1.0):
        self.rand = rand or random.Random()
        # below 1 a surer puffin than the one in the village, above 1 a shakier one
        self.LATE, self.HASTE = self.LATE * skill, self.HASTE * skill
        self.SLOW = max(1, round(self.SLOW * skill))
        self.go = self.rand.randrange(40, 80)
        self.at = LIP - 12 - abs(self.rand.gauss(0, self.LATE))
        self.land_at = TELEMARK - 3 + self.rand.gauss(0, self.HASTE)
        self.lean = 0

    def step(self, jump):
        if jump.state == BAR and jump.t >= self.go:
            jump.press()
        elif jump.state == RUN and jump.x >= self.at:
            jump.press()
        elif jump.state == AIR:
            if jump.air_t % self.SLOW == 0:
                seen = jump.lean + 14 * jump.lean_v
                self.lean = 0 if abs(seen) < 0.08 else -1 if seen > 0 else 1
            if jump.air_t > 60 and jump.to_go <= self.land_at:
                jump.press()
        jump.step(self.lean)


class Contest:
    """Side 1 always jumps first, so side 0 knows what there is to beat."""

    def __init__(self, rand=None):
        self.rand = rand or random.Random()
        self.points = [[], []]      # each side's jumps
        self.events = []
        self.new_wind()
        self.start_jump()

    def new_wind(self):
        self.wind = round(self.rand.uniform(-1, 1), 1)

    def start_jump(self):
        self.jump = Jump(self.wind, self.rand)

    @property
    def turn(self):
        return 1 if len(self.points[0]) == len(self.points[1]) else 0

    @property
    def round(self):
        return len(self.points[0]) + 1

    @property
    def totals(self):
        return [round(sum(p), 1) for p in self.points]

    @property
    def over(self):
        a, b = self.points
        return len(a) == len(b) >= ROUNDS and self.totals[0] != self.totals[1]

    def record(self):
        """Write down the jump just finished and get the next ready."""
        if self.jump.state != DONE or self.over:
            return
        self.points[self.turn].append(self.jump.points)
        if not self.over:
            if self.turn == 1:
                self.new_wind()
            self.start_jump()


def medal(totals):
    """What side 0 wins: 0 nothing, 1 bronze, 2 silver (by 15 points), 3 gold (by 40)."""
    lead = round(totals[0] - totals[1], 1)
    return 0 if lead <= 0 else 1 if lead < 15 else 2 if lead < 40 else 3
