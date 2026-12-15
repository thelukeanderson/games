"""Bestefar's Arcade: the six games in the cabinet. Only their rules live here, as in curling.py:
nothing here draws or reads buttons. Each is told what is held and pressed once a frame (a Pad),
and keeps a score until it is over. A seed makes the same game twice: the daily challenge gives
everyone the same seed on the same day.

The screen is 320 x 240, as everywhere; a band at the top (TOP high) is left for the score.
"""
import math
import random

W, H = 320, 240
TOP = 22


class Pad:
    """The buttons, for one frame: what is held, and what was pressed just now."""

    def __init__(self, held=(), pressed=()):
        self.held, self.pressed = set(held), set(pressed)

    def __getattr__(self, name):        # pad.left, pad.a: held; pad.a_now: pressed this frame
        if name.endswith('_now'):
            return name[:-4].upper() in self.pressed
        if name in ('left', 'right', 'up', 'down', 'a', 'b'):
            return name.upper() in self.held
        raise AttributeError(name)


class Cabinet:
    """What every arcade game has."""
    id = title = ''
    song = 'star'
    help = ()

    def __init__(self, seed=None):
        self.rand = random.Random(seed)
        self.score = 0
        self.t = 0
        self.over = False
        self.events = []        # the names of sounds to play
        self.pops = []          # words that float up a moment: [words, x, y, frames left]

    def sfx(self, name):
        self.events.append(name)

    def pop(self, words, x, y):
        self.pops.append([words, x, y, 50])

    def add(self, points):
        self.score = max(0, self.score + points)

    def step(self, pad):
        self.t += 1
        for p in self.pops:
            p[2] -= 0.4
            p[3] -= 1
        self.pops = [p for p in self.pops if p[3] > 0]
        if not self.over:
            self.play(pad)

    def play(self, pad):
        raise NotImplementedError

    def end(self):
        if not self.over:
            self.over = True
            self.sfx('die')


# ---------------------------------------------------------------- northern lights
class Brick:
    __slots__ = ('x', 'y', 'hits', 'prize', 'row')

    def __init__(self, x, y, hits, prize, row):
        self.x, self.y, self.hits, self.prize, self.row = x, y, hits, prize, row


class Lights(Cabinet):
    """A breakout: Dag's sled knocks a snowball up into the northern lights, brick by coloured brick."""
    id, title, song = 'lights', 'NORTHERN LIGHTS', 'star'
    help = ('LEFT / RIGHT MOVE THE SLED, B TO HURRY.', 'A LETS THE SNOWBALL GO. CATCH WHAT FALLS!')
    COLS, ROWS = 13, 8
    BW, BH = 22, 8
    X0, Y0 = 160 - 13 * 22 / 2, 42
    PADDLE_Y = 220
    PRIZES = 'WMSL'         # wider, more balls, slower, a life

    def __init__(self, seed=None):
        super().__init__(seed)
        self.lives = 3
        self.wave = 0
        self.px, self.pw = 160.0, 40
        self.wide_t = self.slow_t = 0
        self.prizes = []        # [kind, x, y]
        self.new_wave()

    def new_wave(self):
        self.wave += 1
        self.bricks = self.layout(self.wave)
        self.balls = []
        self.stuck = True       # the ball waits on the sled until A
        self.prizes = []

    def layout(self, wave):
        """Bricks for a wave: a shape picked by the seed, mirrored so it looks made, with tougher
        ice higher up as the waves go on, and a few bricks that hold a prize."""
        r = self.rand
        shape = r.choice(('wall', 'checks', 'diamond', 'arches', 'stripes', 'pillars'))
        half = self.COLS // 2
        out = []
        rows = min(self.ROWS, 4 + wave)
        for j in range(rows):
            for i in range(half + 1):
                d = abs(i - half)
                keep = {'wall': True, 'checks': (i + j) % 2 == 0, 'diamond': d + abs(j - rows / 2) < rows / 2 + 2,
                        'arches': not (j > 1 and 1 < d % 4 < 3), 'stripes': j % 2 == 0 or d % 3 == 0,
                        'pillars': d % 3 != 1 or j < 2}[shape]
                if not keep:
                    continue
                hits = 2 if j < min(wave, 3) and r.random() < 0.6 else 1
                for col in {i, self.COLS - 1 - i}:
                    prize = r.choice(self.PRIZES) if r.random() < 0.09 else ''
                    out.append(Brick(self.X0 + col * self.BW, self.Y0 + j * self.BH, hits, prize, j))
        return out

    @property
    def speed(self):
        return min(4.4, 2.3 + 0.25 * self.wave) * (0.7 if self.slow_t else 1.0)

    def launch(self):
        self.stuck = False
        a = self.rand.uniform(-0.5, 0.5)
        self.balls = [[self.px, self.PADDLE_Y - 4, self.speed * math.sin(a), -self.speed * math.cos(a)]]
        self.sfx('kick')

    def play(self, pad):
        self.pw = 64 if self.wide_t else 40
        self.wide_t = max(0, self.wide_t - 1)
        self.slow_t = max(0, self.slow_t - 1)
        v = 5.0 if pad.b else 3.2
        self.px = max(8 + self.pw / 2, min(W - 8 - self.pw / 2, self.px + v * (pad.right - pad.left)))
        if self.stuck:
            if pad.a_now:
                self.launch()
            return
        for ball in self.balls:
            for _ in range(2):
                self.move_ball(ball)
        self.balls = [b for b in self.balls if b[1] < H + 6]
        for p in self.prizes:
            p[2] += 1.2
            if self.PADDLE_Y - 4 < p[2] < self.PADDLE_Y + 6 and abs(p[1] - self.px) < self.pw / 2 + 5:
                self.catch(p[0])
                p[2] = H + 20
        self.prizes = [p for p in self.prizes if p[2] < H + 10]
        if not self.balls:
            self.lives -= 1
            self.sfx('hurt')
            if self.lives <= 0:
                self.end()
            else:
                self.stuck = True
        elif not self.bricks:
            self.add(500 * self.wave)
            self.pop(f'WAVE {self.wave} CLEAR!', 160, 140)
            self.sfx('clear')
            self.new_wave()

    def catch(self, kind):
        self.sfx('power')
        if kind == 'W':
            self.wide_t = 900
        elif kind == 'S':
            self.slow_t = 600
        elif kind == 'L':
            self.lives = min(5, self.lives + 1)
            self.sfx('oneup')
        elif kind == 'M' and self.balls:
            x, y, vx, vy = self.balls[0]
            for a in (-0.5, 0.5):
                c, s = math.cos(a), math.sin(a)
                self.balls.append([x, y, vx * c - vy * s, vx * s + vy * c])
        self.add(50)

    def move_ball(self, ball):
        x, y, vx, vy = ball
        x, y = x + vx / 2, y + vy / 2
        if x < 10 or x > W - 10:
            vx = abs(vx) if x < 10 else -abs(vx)
            x = max(10, min(W - 10, x))
        if y < TOP + 4:
            vy, y = abs(vy), TOP + 4
        # the sled: where on it the ball lands says where it goes
        if vy > 0 and self.PADDLE_Y - 3 <= y <= self.PADDLE_Y + 3 and abs(x - self.px) <= self.pw / 2 + 3:
            off = max(-1.0, min(1.0, (x - self.px) / (self.pw / 2)))
            if abs(off) < 0.15:         # never quite straight up: it would bounce in one place for ever
                off = 0.15 if off >= 0 else -0.15
            sp = self.speed
            vx, vy = sp * math.sin(off * 1.1), -sp * math.cos(off * 1.1)
            y = self.PADDLE_Y - 3
            self.sfx('bump')
        for b in self.bricks:
            if b.x - 3 <= x <= b.x + self.BW + 3 and b.y - 3 <= y <= b.y + self.BH + 3:
                px, py = ball[0], ball[1]
                if b.x - 3 <= px <= b.x + self.BW + 3:
                    vy = -vy
                else:
                    vx = -vx
                self.hit(b)
                break
        ball[:] = [x, y, vx, vy]

    def hit(self, b):
        b.hits -= 1
        self.add(10)
        if b.hits > 0:
            self.sfx('clack')
            return
        self.bricks.remove(b)
        self.add(40 + 10 * (self.ROWS - b.row))
        self.sfx('break')
        if b.prize:
            self.prizes.append([b.prize, b.x + self.BW / 2, b.y + self.BH])


# ---------------------------------------------------------------- sled run
class Sled(Cabinet):
    """Down the mountain on a sled, three lanes wide, with an avalanche behind: trees and rocks
    knock speed off, logs and rocks can be jumped, gems are for the taking."""
    id, title, song = 'sled', 'SLED RUN', 'ski'
    help = ('LEFT / RIGHT CHANGE LANE. A JUMPS LOGS AND ROCKS.', 'HOLD B TO TUCK: FASTER, AND DOUBLE POINTS.')
    LANES = (110, 160, 210)
    Y = 86                  # where Dag rides on the screen; the hill comes up from below
    AIR = 34                # frames a jump lasts
    TALL = ('tree', 'snowman')

    def __init__(self, seed=None):
        super().__init__(seed)
        self.lane = 1
        self.x = float(self.LANES[1])
        self.air = 0
        self.gap = 100.0        # how far behind the avalanche is
        self.dist = 0.0
        self.things = []        # [kind, lane, y]
        self.next_row = 120.0
        self.ouch = 0
        self.tuck = False
        self.gems = 0

    @property
    def speed(self):
        v = min(5.5, 2.0 + self.dist / 2500)
        if self.ouch:
            v *= 0.55
        return v * (1.3 if self.tuck else 1.0)

    def row(self):
        """A row of things across the hill: never three you cannot jump."""
        r = self.rand
        kinds = []
        for lane in range(3):
            roll = r.random()
            hard = min(0.55, 0.25 + self.dist / 20000)
            kinds.append(r.choice(('tree', 'rock', 'snowman', 'log')) if roll < hard else 'gem' if roll < hard + 0.18 else
                         'ramp' if roll < hard + 0.22 else None)
        if all(k in ('tree', 'snowman') for k in kinds):
            kinds[r.randrange(3)] = 'gem'
        return [(k, lane) for lane, k in enumerate(kinds) if k]

    def play(self, pad):
        if pad.left_now and self.lane > 0:
            self.lane -= 1
            self.sfx('swoop')
        if pad.right_now and self.lane < 2:
            self.lane += 1
            self.sfx('swoop')
        self.x += (self.LANES[self.lane] - self.x) * 0.25
        if pad.a_now and not self.air:
            self.air = self.AIR
            self.sfx('jump')
        self.air = max(0, self.air - 1)
        self.ouch = max(0, self.ouch - 1)
        self.tuck = pad.b and not self.air
        v = self.speed
        self.dist += v
        self.add(int(v * (2 if self.tuck else 1) * 10) // 10 if self.t % 3 == 0 else 0)
        # the avalanche: it keeps coming, and gains on a slow sled
        self.gap = min(100.0, self.gap + (v - 2.6) * 0.03)
        if self.gap <= 0:
            self.end()
            return
        self.next_row -= v
        if self.next_row <= 0:
            self.next_row += self.rand.uniform(70, 130) - min(40, self.dist / 400)
            self.things += [[k, lane, H + 20.0] for k, lane in self.row()]
        for th in self.things:
            th[2] -= v
            if abs(th[2] - self.Y) < 9 and abs(self.LANES[th[1]] - self.x) < 18:
                self.meet(th)
        self.things = [th for th in self.things if th[2] > -30]

    def meet(self, th):
        kind = th[0]
        if kind == 'gem':
            self.gems += 1
            self.add(25)
            self.sfx('coin')
            th[2] = -99
        elif kind == 'ramp':
            if not self.air:
                self.air = self.AIR * 2
                self.add(100)
                self.pop('BIG AIR! +100', self.x, self.Y - 20)
                self.sfx('spring')
        elif kind in self.TALL or not self.air:      # a log or a rock can be jumped; a tree cannot
            self.crash(th)

    def crash(self, th):
        if self.ouch:
            return
        self.ouch = 70
        self.gap -= 30
        self.sfx('thud' if th[0] != 'snowman' else 'crunch')
        if th[0] == 'snowman':
            th[2] = -99         # it goes to pieces
        self.pop('OOF!', self.x, self.Y - 18)


# ---------------------------------------------------------------- brown cheese tower
class Cheese(Cabinet):
    """Stack slices of brown cheese as high as they go: what hangs over the edge is sliced off, so
    the tower gets thinner, unless the drops are perfect."""
    id, title, song = 'cheese', 'BROWN CHEESE TOWER', 'village_curl'
    help = ('A DROPS THE SLICE. WHAT HANGS OVER IS CUT OFF.', 'THREE PERFECT DROPS GROW IT BACK. B: BESTEFAR HOLDS IT STILL (3).')
    SLICE = 10
    WIDE = 100
    PERFECT = 2.5

    def __init__(self, seed=None):
        super().__init__(seed)
        self.stack = [(160 - self.WIDE / 2, self.WIDE)]      # (left, width), from the plate up
        self.streak = 0
        self.hands = 3
        self.hold = 0
        self.chips = []         # pieces cut off: [x, y, w, vy]
        self.new_slice()

    def new_slice(self):
        _, w = self.stack[-1]
        self.w = w
        self.dir = self.rand.choice((-1, 1))
        self.x = 20.0 if self.dir > 0 else W - 20.0 - w

    @property
    def height(self):
        return len(self.stack) - 1

    @property
    def speed(self):
        return min(4.6, 1.5 + self.height * 0.09)

    def play(self, pad):
        for c in self.chips:        # (counted in slices, from the plate up)
            c[3] += 0.03
            c[1] -= c[3]
        self.chips = [c for c in self.chips if c[1] > -40]
        if pad.b_now and self.hands and not self.hold:
            self.hands -= 1
            self.hold = 45
            self.sfx('pat')
        if self.hold:
            self.hold -= 1
        else:
            self.x += self.dir * self.speed
            if self.x < 10 or self.x + self.w > W - 10:
                self.dir = -self.dir
                self.x = max(10, min(W - 10 - self.w, self.x))
        if pad.a_now:
            self.drop()

    def drop(self):
        left, w = self.stack[-1]
        lo, hi = max(left, self.x), min(left + w, self.x + self.w)
        y = self.height + 1
        if hi - lo <= 0:
            self.chips.append([self.x, y, self.w, 0.0])
            self.end()
            return
        if abs(self.x - left) <= self.PERFECT:
            self.streak += 1
            lo, hi = left, left + w
            grow = 6 if self.streak >= 3 and w < self.WIDE else 0
            lo, hi = lo - grow / 2, hi + grow / 2
            self.add(10 + 15 * self.streak)
            self.pop('PERFECT!' if not grow else 'PERFECT! IT GROWS!', 160, 120)
            self.sfx('ding' if not grow else 'power')
        else:
            self.streak = 0
            cut = (self.x, lo - self.x) if self.x < lo else (hi, self.x + self.w - hi)
            self.chips.append([cut[0], y, cut[1], 0.0])
            self.add(10)
            self.sfx('snap')
        self.stack.append((lo, hi - lo))
        if self.height % 10 == 0:
            self.add(100)
            self.pop(f'{self.height} SLICES HIGH!', 160, 100)
        self.new_slice()


# ---------------------------------------------------------------- snowball fort
class Fort(Cabinet):
    """A snowball fight: trolls pop up in the windows of their fort and throw. Dag throws back
    from behind his wall, and ducks behind it."""
    id, title, song = 'fort', 'SNOWBALL FORT', 'chase'
    help = ('LEFT / RIGHT MOVE. A THROWS. HOLD DOWN TO DUCK.', 'GOLD TROLLS ARE WORTH THREE. NEVER HIT BESTEMOR!')
    WINDOWS = (40, 100, 160, 220, 280)
    WIN_Y = 74
    DAG_Y = 206

    def __init__(self, seed=None):
        super().__init__(seed)
        self.x = 160.0
        self.lives = 3
        self.duck = False
        self.balls = []         # Dag's: [x, y]
        self.shots = []         # the trolls': [x, y, vx, vy]
        self.up = {}            # window -> [who, frames left, has thrown]
        self.wait = 60
        self.hits = 0
        self.ouch = 0
        self.combo = 0
        self.combo_t = 0

    @property
    def pace(self):
        return min(2.2, 1.0 + self.hits / 40)

    def play(self, pad):
        self.duck = pad.down
        self.ouch = max(0, self.ouch - 1)
        self.combo_t = max(0, self.combo_t - 1)
        if not self.combo_t:
            self.combo = 0
        if not self.duck:
            self.x = max(16, min(W - 16, self.x + 2.4 * (pad.right - pad.left)))
            if pad.a_now and len(self.balls) < 2:
                self.balls.append([self.x, self.DAG_Y - 20])
                self.sfx('throw')
        self.wait -= self.pace
        free = [i for i in range(5) if i not in self.up]
        if self.wait <= 0 and free:
            i = self.rand.choice(free)
            roll = self.rand.random()
            who = 'gold' if roll < 0.1 else 'bestemor' if roll < 0.18 else 'troll'
            self.up[i] = [who, int(self.rand.uniform(70, 130) / self.pace), False]
            self.wait = self.rand.uniform(30, 70)
            self.sfx('appear')
        for i, u in list(self.up.items()):
            u[1] -= 1
            if u[0] != 'bestemor' and not u[2] and u[1] < 40:
                u[2] = True
                self.throw_at(self.WINDOWS[i])
            if u[1] <= 0:
                del self.up[i]
        for b in self.balls:
            b[1] -= 5
            if abs(b[1] - self.WIN_Y) < 6:
                for i, u in list(self.up.items()):
                    if abs(self.WINDOWS[i] - b[0]) < 13:
                        self.knock(i, u)
                        b[1] = -99
                        break
        self.balls = [b for b in self.balls if b[1] > TOP]
        for s in self.shots:
            s[0] += s[2]
            s[1] += s[3]
            s[3] += 0.06
            if not self.duck and not self.ouch and abs(s[0] - self.x) < 9 and abs(s[1] - (self.DAG_Y - 10)) < 12:
                s[1] = 999
                self.ouch = 60
                self.lives -= 1
                self.sfx('hurt')
                self.pop('SPLAT!', self.x, self.DAG_Y - 30)
                if self.lives <= 0:
                    self.end()
            if s[1] > self.DAG_Y - 8 and self.duck and abs(s[0] - self.x) < 20:
                s[1] = 999      # it hits the wall he is behind
        self.shots = [s for s in self.shots if s[1] < H]

    def throw_at(self, wx):
        """A lob from the window that comes down about where Dag is now."""
        frames = 60
        dx = self.x + self.rand.uniform(-14, 14) - wx
        dy = self.DAG_Y - 10 - self.WIN_Y
        vy = (dy - 0.5 * 0.06 * frames * frames) / frames
        self.shots.append([float(wx), float(self.WIN_Y), dx / frames, vy])
        self.sfx('snowball')

    def knock(self, i, u):
        del self.up[i]
        if u[0] == 'bestemor':
            self.add(-200)
            self.combo = 0
            self.pop('NOT BESTEMOR! -200', self.WINDOWS[i], self.WIN_Y - 10)
            self.sfx('squawk')
            return
        self.hits += 1
        self.combo += 1
        self.combo_t = 90
        pts = (300 if u[0] == 'gold' else 100) * self.combo
        self.add(pts)
        self.pop(f'+{pts}' + (f' x{self.combo}' if self.combo > 1 else ''), self.WINDOWS[i], self.WIN_Y - 10)
        self.sfx('stomp')


# ---------------------------------------------------------------- ice fishing
FISH = {        # kind: (points, size, depth from, depth to, speed, how hard it pulls, how rare)
    'perch': (10, 8, 90, 140, 0.7, 0.006, 5),
    'trout': (25, 11, 120, 180, 0.9, 0.009, 3),
    'salmon': (60, 15, 160, 220, 1.1, 0.013, 2),
    'boot': (0, 9, 200, 226, 0.25, 0.004, 1),
    'golden': (200, 10, 140, 220, 1.6, 0.016, 0.4),
}


class Fish(Cabinet):
    """Ice fishing, with a clock: let the line down, wait for the bob, strike with A, then reel
    by holding A, letting go before the line snaps."""
    id, title, song = 'fish', 'ICE FISHING', 'underwater'
    help = ('UP / DOWN: THE LINE. A WHEN IT BITES, THEN HOLD A TO REEL.', 'LET GO BEFORE THE LINE GOES RED, OR IT SNAPS!')
    ICE = 62
    HOLE = 160
    TIME = 90 * 60

    def __init__(self, seed=None):
        super().__init__(seed)
        self.hook = float(self.ICE + 20)
        self.fish = []          # dicts
        self.state = 'line'     # line | bite | reel
        self.on = None          # the fish biting or hooked
        self.bite_t = 0
        self.tension = 0.0
        self.left = self.TIME
        self.caught = []
        for _ in range(5):
            self.spawn(anywhere=True)

    def spawn(self, anywhere=False):
        kinds = list(FISH)
        kind = self.rand.choices(kinds, [FISH[k][6] for k in kinds])[0]
        pts, size, d0, d1, sp, pull, _ = FISH[kind]
        d = self.rand.choice((-1, 1))
        x = self.rand.uniform(20, W - 20) if anywhere else (-20 if d > 0 else W + 20)
        self.fish.append({'kind': kind, 'x': x, 'y': self.rand.uniform(d0, d1), 'dir': d, 'speed': sp * self.rand.uniform(0.8, 1.2),
                          'shy': 0})

    def play(self, pad):
        self.left -= 1
        if self.left <= 0:
            self.left = 0
            self.over = True
            self.sfx('clear')
            return
        if len(self.fish) < 6 and self.t % 50 == 0:
            self.spawn()
        for f in self.fish:
            if f is self.on:
                continue
            f['x'] += f['dir'] * f['speed']
            f['shy'] = max(0, f['shy'] - 1)
            if self.t % 97 == 0 and self.rand.random() < 0.3:
                f['dir'] = -f['dir']
        self.fish = [f for f in self.fish if -40 < f['x'] < W + 40]
        getattr(self, 'do_' + self.state)(pad)

    def do_line(self, pad):
        self.hook = max(self.ICE + 6, min(228, self.hook + 1.6 * (pad.down - pad.up)))
        for f in self.fish:
            if not f['shy'] and abs(f['x'] - self.HOLE) < 6 and abs(f['y'] - self.hook) < 8 and self.rand.random() < 0.35:
                self.on, self.state, self.bite_t = f, 'bite', 40
                f['x'], f['y'] = self.HOLE, self.hook
                self.sfx('splash')
                self.pop('BITE!', self.HOLE + 24, self.ICE - 12)
                return

    def do_bite(self, pad):
        self.bite_t -= 1
        if pad.a_now:
            self.state, self.tension = 'reel', 0.2
            self.sfx('snap')
        elif self.bite_t <= 0:
            self.let_go('TOO SLOW')

    def do_reel(self, pad):
        f = self.on
        pull = FISH[f['kind']][5]
        if pad.a:
            self.hook -= 0.9
            self.tension += pull * 1.6 + 0.004
            if self.t % 8 == 0:
                self.sfx('tick')
        else:
            self.hook = min(228, self.hook + 0.35 + pull * 25)
            self.tension = max(0.0, self.tension - 0.02)
        f['y'] = self.hook
        f['x'] = self.HOLE + math.sin(self.t * 0.3) * 3
        if self.tension >= 1:
            self.let_go('SNAP!')
            self.sfx('break')
        elif self.hook <= self.ICE + 2:
            self.land(f)

    def let_go(self, words):
        self.on['shy'] = 120
        self.on['dir'] = self.rand.choice((-1, 1))
        self.on = None
        self.state = 'line'
        self.tension = 0.0
        self.pop(words, self.HOLE, self.ICE - 12)

    def land(self, f):
        pts = FISH[f['kind']][0]
        self.add(pts)
        self.caught.append(f['kind'])
        self.fish.remove(f)
        self.on = None
        self.state = 'line'
        self.tension = 0.0
        self.hook = self.ICE + 20
        words = {'boot': 'AN OLD BOOT...', 'golden': 'THE GOLDEN FISH! +200'}.get(f['kind'], f'{f["kind"].upper()}! +{pts}')
        self.pop(words, self.HOLE, self.ICE - 14)
        self.sfx('mitten' if f['kind'] == 'golden' else 'bump' if f['kind'] == 'boot' else 'coin')


# ---------------------------------------------------------------- reindeer herding
class Herd(Cabinet):
    """The reindeer have got out. Walk round behind them to drive them into the pen before the
    clock runs down: they run from Dag, more so when he runs, and stay near each other."""
    id, title, song = 'herd', 'REINDEER ROUND-UP', 'meadow'
    help = ('MOVE WITH THE ARROWS. HOLD B TO RUN: THEY RUN TOO.', 'DRIVE THEM ALL THROUGH THE GATE, ON THE RIGHT.')
    PEN = (262, 92, 310, 172)       # left, top, right, bottom
    GATE = (102, 162)               # the opening in its left side
    FIELD = (10, TOP + 6, W - 10, H - 8)
    TIME = 60 * 60

    def __init__(self, seed=None):
        super().__init__(seed)
        self.round = 0
        self.new_round()

    def new_round(self):
        self.round += 1
        self.x, self.y = 40.0, 130.0
        self.left = max(30 * 60, self.TIME - (self.round - 1) * 5 * 60)      # less time each round
        r = self.rand
        self.deer = [{'x': r.uniform(60, 200), 'y': r.uniform(50, 210), 'vx': 0.0, 'vy': 0.0, 'in': False}
                     for _ in range(3 + 2 * self.round)]

    def penned(self, d):
        l, t, rt, b = self.PEN
        return l + 4 < d['x'] < rt - 2 and t + 2 < d['y'] < b - 2

    def play(self, pad):
        self.left -= 1
        run = pad.b
        sp = 2.4 if run else 1.5
        dx, dy = pad.right - pad.left, pad.down - pad.up
        if dx and dy:
            sp *= 0.72
        l, t, rt, b = self.FIELD
        self.x = max(l, min(rt, self.x + dx * sp))
        self.y = max(t, min(b, self.y + dy * sp))
        self.x = min(self.x, self.PEN[0] - 8)         # Dag stays out of the pen
        free = [d for d in self.deer if not d['in']]
        cx = sum(d['x'] for d in free) / len(free) if free else 0
        cy = sum(d['y'] for d in free) / len(free) if free else 0
        for d in self.deer:
            self.steer(d, free, cx, cy, run)
            if not d['in'] and self.penned(d):
                d['in'] = True
                self.add(100)
                self.pop('+100', d['x'], d['y'] - 10)
                self.sfx('ding')
        if all(d['in'] for d in self.deer):
            bonus = self.left // 60 * 10
            self.add(bonus)
            self.pop(f'ALL HOME! +{bonus}', 160, 110)
            self.sfx('clear')
            self.new_round()
        elif self.left <= 0:
            self.end()

    def steer(self, d, free, cx, cy, run):
        r = self.rand
        ax = ay = 0.0
        if d['in']:
            # inside: wander about, kept in by the fence
            ax, ay = r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05)
        else:
            ddx, ddy = d['x'] - self.x, d['y'] - self.y
            dist = math.hypot(ddx, ddy) or 1
            scare = 70 if run else 50
            if dist < scare:
                push = (scare - dist) / scare * (0.55 if run else 0.35)
                ax += ddx / dist * push
                ay += ddy / dist * push
            ax += (cx - d['x']) * 0.002
            ay += (cy - d['y']) * 0.002
            for o in free:
                if o is not d:
                    ox, oy = d['x'] - o['x'], d['y'] - o['y']
                    od = math.hypot(ox, oy)
                    if 0 < od < 14:
                        ax += ox / od * 0.08
                        ay += oy / od * 0.08
            ax += r.uniform(-0.04, 0.04)
            ay += r.uniform(-0.04, 0.04)
            # they keep off the fences, so none is lost in a corner for good
            l, t, rt, b = self.FIELD
            for edge, far, sign in ((d['x'] - l, 1, 1), (rt - d['x'], 1, -1)):
                if edge < 24:
                    ax += sign * (24 - edge) * 0.012
            for edge, sign in ((d['y'] - t, 1), (b - d['y'], -1)):
                if edge < 24:
                    ay += sign * (24 - edge) * 0.012
            # and the moss inside the gate draws them, once they are close and being driven
            gx, gy = self.PEN[0], sum(self.GATE) / 2
            gd = math.hypot(gx - d['x'], gy - d['y'])
            if gd < 36 and dist < 90:
                ax += (gx + 10 - d['x']) / (gd or 1) * 0.03
                ay += (gy - d['y']) / (gd or 1) * 0.03
        d['vx'] = (d['vx'] + ax) * 0.92
        d['vy'] = (d['vy'] + ay) * 0.92
        top = 2.3 if run else 1.7
        v = math.hypot(d['vx'], d['vy'])
        if v > top:
            d['vx'], d['vy'] = d['vx'] / v * top, d['vy'] / v * top
        nx, ny = d['x'] + d['vx'], d['y'] + d['vy']
        l, t, rt, b = self.FIELD
        pl, pt, pr, pb = self.PEN
        if d['in']:
            nx, ny = max(pl + 6, min(pr - 4, nx)), max(pt + 4, min(pb - 4, ny))
        else:
            if not l <= nx <= rt:
                d['vx'] = -d['vx']
                nx = max(l, min(rt, nx))
            if not t <= ny <= b:
                d['vy'] = -d['vy']
                ny = max(t, min(b, ny))
            # the pen's fence: only the gate lets them in
            inside = pl - 3 < nx < pr and pt - 3 < ny < pb + 3
            if inside and not (self.GATE[0] < ny < self.GATE[1] and d['x'] <= pl + 4 or self.penned(d)):
                if d['x'] <= pl - 3:
                    nx, d['vx'] = pl - 3, -abs(d['vx']) * 0.5
                else:
                    ny, d['vy'] = (pt - 3, -abs(d['vy'])) if d['y'] < (pt + pb) / 2 else (pb + 3, abs(d['vy']))
        d['x'], d['y'] = nx, ny


GAMES = (Lights, Sled, Cheese, Fort, Fish, Herd)
BY_ID = {g.id: g for g in GAMES}
