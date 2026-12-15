"""Biathlon, the third village's event: the course, the skiing, the shooting and the hare.

Like curling.py and skijump.py, this knows nothing about drawing or buttons. A race is three legs
on skis with five shots after each of the first two, and everything hangs on one number, the
pulse. Every stroke raises it, resting and tucking let it sink, and it decides how much the sight
sways on the range. So the fastest skier is not the winner: a missed target costs a lap of the
penalty loop.

x runs along the course in game units and y down; time is counted in frames.
"""
import math
import random

TAU = math.pi * 2
LEG = 1700              # one leg, in game units
LEGS = 3
FINISH = LEG * LEGS
SHOTS = 5
COUNTDOWN = 150         # frames before the start

RIPE = 26               # frames of glide before another stroke is worth its full push
PUSH = 0.82             # speed from a full stroke
EFFORT = 0.072          # what any stroke, good or bad, adds to the pulse
DRAG = 0.982            # speed kept each frame, standing ...
TUCK_DRAG = 0.9885      # ... and in a tuck
HILL = 0.085            # how hard a slope pulls
REST = 0.0015          # how fast the pulse sinks while skiing ...
TUCK_REST = 0.0030      # ... in a tuck ...
RANGE_REST = 0.0026     # ... and standing on the range
WINDED = 0.9            # over this pulse a stroke has little left in it

SWAY = (4.0, 46.0)      # how far the sight sways, at rest and at full pulse
TARGET = 6.0            # a target's radius, in the sight's units
RELOAD = 26             # frames between shots
PENALTY = 165           # frames one lap of the penalty loop takes
HOLD = 100              # frames a breath can be held on the range ...
STILL = 0.35            # ... how much of the sway is left while it is ...
GASP = 50               # ... and frames of gasping when it runs out, the sway worse
GASP_SWAY = 1.6
MOVE = 8.0              # how far the targets on the last range slide to either side
DRAFT = 0.0025          # less drag right behind another skier ...
DRAFT_GAP = (6, 44)     # ... this far behind

WAIT, SKI, AIM, LOOP, DONE = 'wait', 'ski', 'aim', 'loop', 'done'


def ground(x):
    """The height of the snow: long hills, flat at the start, at the ranges and at the finish."""
    k = min(1.0, abs((x + LEG / 2) % LEG - LEG / 2) / 260)      # 0 at each end of a leg
    k = k * k * (3 - 2 * k)
    return -k * (30 + 22 * math.sin(x * TAU / 620 + 0.6) + 13 * math.sin(x * TAU / 270))


def slope(x):
    """Uphill is below 0, downhill above."""
    return (ground(x + 2) - ground(x - 2)) / 4


class Racer:
    def __init__(self, rand=None):
        self.rand = rand or random.Random()
        self.state = WAIT
        self.x = 0.0
        self.v = 0.0
        self.pulse = 0.1
        self.t = 0              # frames since the start
        self.since = RIPE       # frames since the last stroke
        self.strokes = 0
        self.tucked = False
        self.leg = 0
        self.hits = []          # one list of True / False for each visit to the range
        self.reload = 0
        self.phase = self.rand.uniform(0, 100)
        self.loops = 0          # laps of the penalty loop still to ski
        self.loop_t = 0
        self.time = None        # the finishing time
        self.breath = 1.0       # how much longer a breath can be held, 0 to 1
        self.holding = False
        self.gasp = 0
        self.draft = False      # right behind someone: the air is easier
        self.events = []

    @property
    def y(self):
        return ground(self.x)

    @property
    def ripe(self):
        """How good a stroke would be now, 0 to 1."""
        return min(1.0, self.since / RIPE) ** 2

    @property
    def sway(self):
        """How far the sight wanders: the pulse, steadied by a held breath, worse in a gasp."""
        a = SWAY[0] + (SWAY[1] - SWAY[0]) * self.pulse
        return a * (STILL if self.holding else GASP_SWAY if self.gasp else 1.0)

    @property
    def drift(self):
        """How far the targets have slid to the side: on the last range they move."""
        return MOVE * math.sin(self.t * 0.035) if len(self.hits) == LEGS - 1 and self.state == AIM else 0.0

    @property
    def sight(self):
        """Where the sight is, measured from the middle of the target being aimed at."""
        a, p = self.sway, self.phase
        return (a * (0.75 * math.sin(p * 0.061) + 0.25 * math.sin(p * 0.143 + 1)) - self.drift,
                a * (0.7 * math.sin(p * 0.083 + 2) + 0.3 * math.sin(p * 0.031)))

    @property
    def target(self):
        """Which target is being aimed at, 0 to 4."""
        return len(self.hits[-1]) if self.state == AIM else None

    def press(self):
        """The one button: a stroke on the snow, a shot on the range."""
        if self.state == SKI:
            weak = 0.6 if self.pulse > WINDED else 1.0
            self.v += PUSH * self.ripe * weak
            self.pulse = min(1.0, self.pulse + EFFORT)
            self.since = 0
            self.strokes += 1
            self.events.append('glide')
        elif self.state == AIM and not self.reload:
            hit = math.hypot(*self.sight) <= TARGET
            self.hits[-1].append(hit)
            self.reload = RELOAD
            self.events += ['shot', 'ding'] if hit else ['shot']
            if len(self.hits[-1]) == SHOTS:
                self.loops = self.hits[-1].count(False)
                self.state, self.loop_t = LOOP, 0
                self.v = 0.0

    def step(self, tuck=False, hold=False):
        if self.state in (WAIT, DONE):
            return
        self.t += 1
        self.tucked = tuck and self.state == SKI
        self.breathe(hold and self.state == AIM)
        if self.state == SKI:
            self.ski()
        elif self.state == AIM:
            # a racing heart jerks the sight about; a held breath slows it
            self.phase += (0.9 + 1.7 * self.pulse) * (0.5 if self.holding else 1.0)
            self.reload = max(0, self.reload - 1)
            self.rest(RANGE_REST)
        elif self.state == LOOP:
            self.loop_t += 1
            if self.loop_t >= RELOAD + self.loops * PENALTY:
                self.loops = 0
                self.state = SKI
                self.since = RIPE

    def breathe(self, hold):
        """Hold the breath to steady the sight, but not for long: then a gasp, and it is worse."""
        self.gasp = max(0, self.gasp - 1)
        if hold and self.breath > 0 and not self.gasp:
            if not self.holding:
                self.events.append('hiss')
            self.holding = True
            self.breath = max(0.0, self.breath - 1 / HOLD)
            if not self.breath:
                self.holding, self.gasp = False, GASP
                self.events.append('pat')
        else:
            self.holding = False
            self.breath = min(1.0, self.breath + 1 / (HOLD * 1.5))

    def rest(self, rate):
        """The pulse sinks, quickly at first and then more and more slowly."""
        self.pulse = max(0.0, self.pulse - rate * (0.4 + 1.6 * self.pulse))

    def ski(self):
        self.since += 1
        self.v += slope(self.x) * HILL
        drag = (TUCK_DRAG if self.tucked else DRAG) + (DRAFT if self.draft else 0.0)
        self.v = max(0.12, self.v * drag)
        self.x += self.v
        self.rest(TUCK_REST if self.tucked else REST)
        end = (self.leg + 1) * LEG
        if self.x >= end:
            self.x = float(end)
            self.leg += 1
            if self.leg == LEGS:
                self.state, self.time = DONE, self.t
                self.events.append('flag')
            else:
                self.state = AIM
                self.v = 0.0
                self.hits.append([])
                self.reload = RELOAD


class Hare:
    """Harald skis like the wind and shoots like a hare: as soon as the sight is nearly there."""
    STROKE = 30         # frames between strokes
    NERVES = 7.5        # how wide of the middle he is content to fire

    def __init__(self, rand=None, skill=1.0):
        self.rand = rand or random.Random()
        # below 1 a calmer, quicker hare than the one in the village, above 1 a slower one
        self.NERVES = self.NERVES * skill
        self.STROKE = max(RIPE, round(RIPE + (self.STROKE - RIPE) * skill))
        self.next = self.STROKE
        self.good = self.NERVES

    def step(self, r):
        tuck = False
        if r.state == SKI:
            tuck = slope(r.x) > 0.1
            if not tuck and r.since >= self.next and r.pulse < 0.86:
                r.press()
                self.next = self.STROKE + self.rand.randrange(-5, 6)
        elif r.state == AIM and not r.reload:
            x, y = r.sight
            if math.hypot(x, y) < self.good:
                r.press()
                self.good = max(2.0, self.rand.gauss(self.NERVES, 3.5))
            elif self.rand.random() < 0.006:
                r.press()               # a twitch
        r.step(tuck)


class Ghost:
    """A race skied before, skied again: what the second of two friends chases."""

    def __init__(self, trace, time):
        self.trace, self.time = trace, time
        self.racer = Racer()
        self.racer.state = SKI

    def step(self, r):
        r.t += 1
        i = min(r.t, len(self.trace) - 1)
        r.x, r.state, r.strokes, r.tucked, r.leg = self.trace[i]
        r.since = 0 if i and self.trace[i - 1][2] != r.strokes else r.since + 1
        if r.t >= self.time:
            r.state, r.time = DONE, self.time


class Race:
    """Dag (or the player on the snow) against the hare, a friend's ghost, or only the clock."""

    def __init__(self, rand=None, ghost=None, alone=False, skill=1.0):
        self.rand = rand or random.Random()
        self.me = Racer(self.rand)
        self.driver = None if alone else ghost or Hare(self.rand, skill)
        self.other = None if alone else Racer(self.rand)
        self.wait = COUNTDOWN
        self.trace = []
        self.events = []

    @property
    def over(self):
        return self.me.state == DONE

    def step(self, press=False, tuck=False, hold=False):
        if self.wait:
            self.wait -= 1
            if self.wait in (120, 80, 40):
                self.events.append('tick')
            if not self.wait:
                self.events.append('checkpoint')
                for r in (self.me, self.other):
                    if r:
                        r.state = SKI
                self.note()
            return
        if self.over:
            return
        if press:
            self.me.press()
        if isinstance(self.driver, Hare):       # (a ghost has no wake to ski in)
            for a, b in ((self.me, self.other), (self.other, self.me)):
                a.draft = a.state == b.state == SKI and DRAFT_GAP[0] < b.x - a.x < DRAFT_GAP[1]
        self.me.step(tuck, hold)
        self.note()
        if self.other and self.other.state != DONE:
            self.driver.step(self.other)
        self.events += self.me.events
        self.me.events.clear()
        if self.over:
            self.finish()

    def note(self):
        m = self.me
        self.trace.append((m.x, m.state, m.strokes, m.tucked, m.leg))

    def finish(self):
        """The other one skis in too, so there is a time to compare."""
        while self.other and self.other.state != DONE:
            self.driver.step(self.other)

    @property
    def lead(self):
        """Seconds this player won by (below 0: lost by)."""
        return round((self.other.time - self.me.time) / 60, 1)


def medal(lead):
    """What winning by this many seconds brings: 0 nothing, 1 bronze, 2 silver (by 4), 3 gold (by 10)."""
    return 0 if lead <= 0 else 1 if lead < 4 else 2 if lead < 10 else 3


def clock(frames):
    return f'{frames // 3600}:{frames // 60 % 60:02d}.{frames % 60 * 10 // 60}'
