"""One level being played: Dag, the tiles, enemies, items and effects, advanced one frame at a
time at 60 frames a second. All the movement numbers come from the browser version, so the
game feels the same.

World knows nothing about windows, sound or drawing: it records what happened in `events`
(sounds to play, the screen to shake) for the scene to act on, which keeps it easy to test.
"""
import math
import random

from . import campaign
from .consts import H, ROWS, SOLID, T, W

TAU = math.pi * 2
MAX_LIVES = 99
COYOTE = 6          # frames after running off a ledge that a jump still counts
JUMP_BUFFER = 6     # frames a jump pressed just before landing is remembered
STAR_TIME = 600     # frames of the Selbu star's invincibility
CRAWL = 0.6         # top speed crawling while crouched (so a low tunnel never traps him)
SWIM_MAX = 1.3      # top speed swimming
STROKE = -2.4       # the push of one swim stroke
SURFACE_HOP = -5.2  # a stroke at the surface lifts Dag out of the water
HURRY = 100         # seconds left when the clock warns Dag to hurry
STOMP_POINTS = (100, 200, 400, 500, 800, 1000, 2000, 4000, 8000)    # then an extra life each
SHELL_POINTS = (500, 800, 1000, 2000, 4000, 8000)                     # then an extra life each


def sign(v):
    return (v > 0) - (v < 0)


class Body:
    """Anything with a box: x, y is the top-left corner, in game units."""

    def __init__(self, x, y, w, h, **kw):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.vx = self.vy = 0.0
        self.on = False
        self.dead = False
        self.__dict__.update(kw)

    def overlaps(self, o):
        return self.x < o.x + o.w and self.x + self.w > o.x and self.y < o.y + o.h and self.y + self.h > o.y


class Input:
    """What the player is doing this frame: held buttons, and which were pressed just now."""

    def __init__(self):
        self.left = self.right = self.up = self.down = self.jump = self.run = False
        self.jump_pressed = self.run_pressed = False


class World:
    def __init__(self, level, run=None, from_checkpoint=False, mittens_known=(), mittens_taken=()):
        self.L = level
        self.rows = [list(r) for r in level.rows]
        self.run = run if run is not None else {'lives': 3, 'gems': 0, 'score': 0, 'size': 0}
        self.events = []
        self.frame = 0
        self.state = 'play'     # play | dying | flag | won (boss beaten) ; then result is set
        self.result = None      # 'died' or 'cleared' once the level is over
        self.time = level.time
        self.checkpoint = from_checkpoint
        self.combo = 0
        self.star_chain = 0     # enemies knocked out by this Selbu star, for the points
        self.bumps = {}
        self.multi = {}
        self.items = []
        self.snowballs = []
        self.parts = []
        self.hazards = []       # boss attacks and falling things that hurt
        self.shake = 0
        self.mittens_known = set(mittens_known)
        self.mittens_found = set()
        self.flag_y = 2 * T + 2
        self.flag_phase = 0
        self.flag_t = 0
        self.die_t = 0
        self.won_t = 0
        self.level_score = 0    # points scored in this attempt, for the level's best
        self.rand = random.Random(level.id)
        sx = level.checkpoint if from_checkpoint else level.start
        if from_checkpoint and self.run['size'] == 0:
            self.run['size'] = 1    # starting again at the checkpoint, Dag has his strength back
        self.P = self.new_player(sx, self.run['size'])
        self.cam = max(0.0, self.P.x - ((W - self.P.w) / 2 - self.LOOK))
        self.boss = None
        self.hurry = level.time <= HURRY       # short levels never warn
        # a level with a bonus room has two maps; the one Dag is in is always self.L and
        # self.rows, and the other waits in self.other until he goes through a hatch or door
        self.area = 'main'
        self.other = None
        self.trans = None       # going through a hatch or door: down, dark, light or up
        self.trans_t = 0
        self.hatch_y = 0
        mi = self.populate(level, level.checkpoint + 10 if from_checkpoint else -1, mittens_taken, 0)
        if level.room:
            main = self.save_area()
            self.L = level.room
            self.rows = [list(r) for r in level.room.rows]
            self.items, self.hazards, self.multi, self.bumps = [], [], {}, {}
            mi = self.populate(level.room, -1, mittens_taken, mi)
            self.other = self.save_area()
            self.load_area(main)
        self.mitten_count = mi      # in the whole level, main map and room together
        self.riding = None
        self.gate = False
        self.coyote = 0
        self.jump_buffer = 0
        self.look = self.LOOK   # how far ahead the camera looks: + right, - left
        self.cp_raise = 1.0 if from_checkpoint else 0.0     # how far up the checkpoint pennant is

    def populate(self, level, skip_to, mittens_taken, mi):
        """Make the things placed on a map (self.L and self.rows must already be that map's).
        Enemies at or before column skip_to are left out (starting from the checkpoint).
        Mittens are numbered from mi; returns the next number."""
        self.enemies = []
        self.platforms = []
        self.mittens = []
        self.springs = []
        for kind, x, y in level.ents:
            if kind == 'mitten':
                m = Body(x * T + 3, y * T + 2, 10, 12, idx=mi, t=x * 7)
                if mi in mittens_taken:     # found before a death earlier in this visit
                    m.dead = True
                    self.mittens_found.add(mi)
                self.mittens.append(m)
                mi += 1
            elif kind in ('lemming', 'snail', 'hedgehog'):
                if x <= skip_to:
                    continue
                self.enemies.append(Body(x * T + 1, (y + 1) * T - 14, 14, 14, type=kind, vx=-0.5, state='walk',
                                         active=False, t=0, grace=0, chain=0))
            elif kind == 'salmon':
                if x <= skip_to:
                    continue
                lo, hi = self.pool(x)
                self.enemies.append(Body(x * T + 1, H + 24, 14, 12, type='salmon', state='wait', active=False,
                                         ox=x * T + 1, lo=lo * T, hi=(hi + 1) * T - 14, t=30 + (x * 37) % 60,
                                         grace=0, chain=0))
            elif kind == 'spring':
                self.springs.append(Body(x * T + 1, (y + 1) * T - 14, 14, 14, t=0))
            elif kind == 'jelly':
                if x <= skip_to:
                    continue
                self.enemies.append(Body(x * T + 2, y * T + 2, 12, 12, type='jelly', state='swim', active=False,
                                         oy=y * T + 2, t=x * 23, grace=0, chain=0))
            elif kind in ('platform_h', 'platform_v'):
                self.platforms.append(Body(x * T, y * T, 48, 8, axis='x' if kind == 'platform_h' else 'y',
                                           ox=x * T, oy=y * T, phase=x * 0.7, dx=0.0, dy=0.0))
            elif kind == 'icicle':
                self.hazards.append(Body(x * T + 4, y * T, 8, 14, kind='icicle', state='hang', t=0))
            elif kind == 'boss':
                from . import bosses
                self.boss = bosses.make(level.boss, x * T, (y + 1) * T)
        return mi

    # ---------- the bonus room ----------
    AREA = ('L', 'rows', 'enemies', 'platforms', 'mittens', 'springs', 'hazards', 'items', 'multi', 'bumps')
    HATCH_T = 30            # frames to sink into a hatch or rise out of one
    FADE_T = 20             # frames to fade to black, and back

    def save_area(self):
        return {k: getattr(self, k) for k in self.AREA}

    def load_area(self, area):
        for k, v in area.items():
            setattr(self, k, v)

    def swap_area(self):
        """Move Dag between the main map and the bonus room. Each keeps its own state."""
        here = self.save_area()
        self.load_area(self.other)
        self.other = here
        self.area = 'room' if self.area == 'main' else 'main'
        self.snowballs = []
        self.parts = []
        self.riding = None
        self.left_ground()
        P = self.P
        P.vx = P.vy = 0
        if P.crouch:
            P.crouch = False
            self.set_height(21)

    def ground_at(self, col):
        """The top of the floor in a column: the lowest solid tile with open space above it."""
        for y in range(ROWS - 1, 0, -1):
            if self.rows[y][col] in SOLID and self.rows[y - 1][col] not in SOLID:
                return y * T
        return ROWS * T

    def try_hatch(self, p, inp):
        """Down on a hatch (not the exit one) takes Dag into the bonus room."""
        if not (inp.down and p.on and self.area == 'main' and self.other):
            return False
        ty = int(round(p.y + p.h) // T)
        tx = int((p.x + p.w / 2) // T)
        if not (0 <= ty < ROWS and 0 <= tx < self.L.len and self.rows[ty][tx] == 'K' and tx != self.L.exit):
            return False
        p.x = tx * T + (T - p.w) / 2
        p.vx = 0
        self.hatch_y = ty * T
        self.trans, self.trans_t = 'down', 0
        self.sfx('hatch')
        return True

    def at_door(self, p):
        if self.area != 'room' or not p.on:
            return False
        for ty in range(int(p.y // T), int((p.y + p.h - 1) // T) + 1):
            for tx in range(int(p.x // T), int((p.x + p.w - 1) // T) + 1):
                if 0 <= ty < ROWS and 0 <= tx < self.L.len and self.rows[ty][tx] == 'D':
                    return True
        return False

    @property
    def fade(self):
        """How dark the screen is (0..1) while going through a hatch or door."""
        if self.trans == 'dark':
            return self.trans_t / self.FADE_T
        if self.trans == 'light':
            return 1 - self.trans_t / self.FADE_T
        return 0.0

    def snap_camera(self):
        P = self.P
        self.cam = P.x - ((W - P.w) / 2 - self.look)
        self.cam = max(self.min_cam(), min(self.cam, self.max_cam()))

    def update_transition(self):
        P = self.P
        self.trans_t += 1
        t = self.trans_t
        if self.trans == 'down':
            P.y += P.h / self.HATCH_T
            if t >= self.HATCH_T:
                self.trans, self.trans_t = 'dark', 0
        elif self.trans == 'dark':
            if t >= self.FADE_T:
                self.swap_area()
                if self.area == 'room':
                    col = self.L.start
                    P.x = col * T + (T - P.w) / 2
                    P.y = self.ground_at(col) - P.h
                    P.on = True
                else:
                    col = self.L.exit
                    P.x = col * T + (T - P.w) / 2
                    self.hatch_y = self.ground_at(col)
                    P.y = self.hatch_y          # inside the hatch, ready to climb out
                P.face = 1
                self.snap_camera()
                self.trans, self.trans_t = 'light', 0
        elif self.trans == 'light':
            if t >= self.FADE_T:
                self.trans, self.trans_t = ('up' if self.area == 'main' else None), 0
                if self.area == 'main':
                    self.sfx('hatch')
        elif self.trans == 'up':
            P.y -= P.h / self.HATCH_T
            if t >= self.HATCH_T:
                P.y = self.hatch_y - P.h
                P.on = True
                self.trans = None

    # ---------- helpers ----------
    def new_player(self, tx, size):
        h = 21 if size else 14
        return Body(tx * T + 2, 13 * T - h, 12, h, face=1, size=size, inv=0, anim=0.0, skid=False, freeze=0,
                    hidden=False, star=0, crouch=False)

    def sfx(self, name):
        self.events.append(('sfx', name))

    def solid_at(self, tx, ty):
        if ty < 0 or ty >= ROWS:
            return False
        if tx < 0 or tx >= self.L.len:
            return True
        return self.rows[ty][tx] in SOLID

    def collide_x(self, e):
        t0, t1 = int(e.y // T), int((e.y + e.h - 1) // T)
        if e.vx > 0:
            c = int((e.x + e.w - 0.01) // T)
            for r in range(t0, t1 + 1):
                if self.solid_at(c, r):
                    e.x = c * T - e.w
                    return 1
        elif e.vx < 0:
            c = int(e.x // T)
            for r in range(t0, t1 + 1):
                if self.solid_at(c, r):
                    e.x = (c + 1) * T
                    return -1
        return 0

    def collide_y(self, e):
        """Stops e against tiles above or below; returns the tile (tx, ty) its head hit, if any."""
        left, right = int(e.x // T), int((e.x + e.w - 0.01) // T)
        e.on = False
        if e.vy > 0:
            rr = int((e.y + e.h - 0.01) // T)
            for c in range(left, right + 1):
                if self.solid_at(c, rr):
                    e.y = rr * T - e.h
                    e.vy = 0
                    e.on = True
                    return None
        elif e.vy < 0:
            rr = int(e.y // T)
            hits = [c for c in range(left, right + 1) if self.solid_at(c, rr)]
            if hits:
                e.y = (rr + 1) * T
                e.vy = 0
                cc = int((e.x + e.w / 2) // T)
                return (cc if cc in hits else hits[0], rr)
        return None

    def add_score(self, n, x=None, y=None):
        self.run['score'] += n
        self.level_score += n
        if x is not None:
            self.parts.append(Body(x, y, 0, 0, k='txt', vy=-0.6, t=45, text=str(n)))

    def add_gem(self):
        self.run['gems'] += 1
        self.sfx('coin')
        self.add_score(200)
        if self.run['gems'] >= 100:
            self.run['gems'] -= 100
            self.one_up()

    def one_up(self, x=None, y=None):
        self.run['lives'] = min(MAX_LIVES, self.run['lives'] + 1)
        self.sfx('oneup')
        if x is not None:
            self.parts.append(Body(x, y, 0, 0, k='txt', vy=-0.6, t=60, text='1UP'))

    def award(self, table, i, x=None, y=None):
        """Points from a chain (stomps without landing, a shell's run): each one is worth more,
        and past the end of the table each one is an extra life."""
        if i < len(table):
            self.add_score(table[i], x, y)
        else:
            self.one_up(x, y)

    def set_height(self, h):
        """Make Dag's box h tall, keeping his feet where they are."""
        p = self.P
        p.y += p.h - h
        p.h = h

    def set_size(self, n):
        p = self.P
        if n == 0:
            p.crouch = False
        self.set_height(14 if n == 0 or p.crouch else 21)
        p.size = n
        self.run['size'] = n

    def headroom(self, p, h):
        """Could Dag's box be h tall here without poking into a solid tile?"""
        top = p.y + p.h - h
        for ty in range(int(top // T), int((p.y - 0.01) // T) + 1):
            for tx in range(int(p.x // T), int((p.x + p.w - 0.01) // T) + 1):
                if self.solid_at(tx, ty):
                    return False
        return True

    def update_crouch(self, p, inp):
        """Big Dag crouches while Down is held on the ground, and stands when it is let go
        and there is room above him."""
        if not p.crouch:
            if inp.down and p.on and p.size > 0:
                p.crouch = True
                self.set_height(14)
        elif not (inp.down and p.size > 0) and self.headroom(p, 21):
            p.crouch = False
            self.set_height(21)

    # ---------- blocks ----------
    def bump_tile(self, tx, ty):
        rows = self.rows
        if not (0 <= ty < ROWS and 0 <= tx < self.L.len):
            return                  # the edge of the map: a wall, but nothing to bump
        c = rows[ty][tx]
        key = (tx, ty)
        if c == '?':
            rows[ty][tx] = 'U'
            self.coin_pop(tx, ty)
        elif c == 'M':
            self.coin_pop(tx, ty)
            self.multi[key] = self.multi.get(key, 0) + 1
            if self.multi[key] >= 6:
                rows[ty][tx] = 'U'
        elif c == 'P':
            rows[ty][tx] = 'U'
            self.items.append(Body(tx * T + 1, ty * T + 1, 14, 14, type='berry' if self.P.size == 0 else 'crystal', rise=16))
            self.sfx('appear')
        elif c in 'LH':
            rows[ty][tx] = 'U'
            self.items.append(Body(tx * T + 1, ty * T + 1, 14, 14, type='life', rise=16))
            self.sfx('appear')
        elif c == 'N':
            rows[ty][tx] = 'U'
            self.items.append(Body(tx * T + 1, ty * T + 1, 14, 14, type='star', rise=16))
            self.sfx('appear')
        elif c == 'B':
            if self.P.size > 0:
                rows[ty][tx] = ' '
                self.sfx('break')
                self.add_score(50)
                for dx, dy, vx, vy in ((0, 0, -1.2, -5), (8, 0, 1.2, -5), (0, 8, -1, -3.5), (8, 8, 1, -3.5)):
                    self.parts.append(Body(tx * T + dx, ty * T + dy, 0, 0, k='debris', vx=vx, vy=vy, t=90))
            else:
                self.sfx('bump')
        else:
            self.sfx('bump')
            return
        if rows[ty][tx] != ' ':
            self.bumps[key] = 8
        for e in self.enemies:
            if e.active and e.state not in ('flip', 'wait') and e.x + e.w > tx * T and e.x < tx * T + T and abs(e.y + e.h - ty * T) < 4:
                self.flip_kill(e)
        for it in self.items:
            if it.rise <= 0 and it.x + it.w > tx * T and it.x < tx * T + T and abs(it.y + it.h - ty * T) < 4:
                it.vy = -4
                it.vx = -1 if it.x + it.w / 2 < tx * T + 8 else 1
        if ty > 0 and rows[ty - 1][tx] == 'C':
            rows[ty - 1][tx] = ' '
            self.coin_pop(tx, ty - 1)

    def coin_pop(self, tx, ty):
        self.parts.append(Body(tx * T + 4, ty * T - 8, 0, 0, k='gem', vy=-5, t=28))
        self.add_gem()

    # ---------- harm ----------
    def flip_kill(self, e, pts=200):
        e.state = 'flip'
        e.vy = -3.5
        e.vx = -1 if e.x < self.P.x else 1
        self.sfx('kick')
        if pts:
            self.add_score(pts, e.x, e.y)

    def hurt(self):
        p = self.P
        if p.inv > 0 or p.star > 0 or self.state != 'play':
            return
        if p.size > 0:
            # one step down: snowball Dag becomes big Dag, big Dag becomes small Dag
            self.set_size(p.size - 1)
            p.inv = 120
            self.sfx('hurt')
        else:
            self.kill(False)

    def kill(self, pit):
        p = self.P
        self.state = 'dying'
        self.run['size'] = 0
        p.crouch = False
        self.set_height(14)
        p.size = 0
        p.star = 0
        self.trans, self.trans_t = None, 0      # out of time mid-hatch: no fade left behind
        p.vx = 0
        p.vy = 0 if pit else -6.5
        p.freeze = 999 if pit else 30
        self.die_t = 110 if pit else 170
        self.sfx('die')

    def left_ground(self):
        """Dag was thrown into the air (a bounce, a spring): no late jump from the ground he
        was on before, and no remembered press."""
        self.coyote = self.jump_buffer = 0

    def bounce(self, inp, x=None, y=None):
        """Dag bounces off something he stomped; each stomp before he lands is worth more."""
        self.P.vy = -6.4 if inp.jump else -4
        self.left_ground()
        self.award(STOMP_POINTS, self.combo, x, y)
        self.combo += 1

    # ---------- Dag ----------
    def on_ice(self, e):
        ty = int((e.y + e.h) // T)
        if ty < 0 or ty >= ROWS:
            return False
        left, right = int(e.x // T), int((e.x + e.w - 0.01) // T)
        row = self.rows[ty]
        return (0 <= left < self.L.len and row[left] == 'I') or (0 <= right < self.L.len and row[right] == 'I')

    def gust(self):
        """The wind's push this frame: it blows in gusts, calm, then stronger, then calm."""
        if not self.L.wind:
            return 0.0
        return self.L.wind * max(0.0, math.sin(self.frame * TAU / 300))

    def update_player(self, inp):
        p = self.P
        run = inp.run
        mx = 2.7 if run else 1.6
        slip = p.on and self.on_ice(p)
        acc = (0.04 if slip else 0.11 if run else 0.08) if p.on else 0.07
        if self.try_hatch(p, inp):
            return
        wet = self.in_water(p)
        if wet:
            mx, acc, slip = SWIM_MAX, 0.05, False
            if p.crouch and self.headroom(p, 21):
                p.crouch = False
                self.set_height(21)
        else:
            self.update_crouch(p, inp)
        d = (1 if inp.right else 0) - (1 if inp.left else 0)
        if p.crouch and p.on:
            mx = CRAWL                  # crouched, he slides on, or crawls slowly
        p.skid = False
        if d:
            if p.vx * d < 0:
                p.vx += d * ((0.06 if slip else 0.22) if p.on else 0.12)
                p.skid = p.on
            elif abs(p.vx) < mx:
                p.vx += d * acc
            if abs(p.vx) > mx:
                p.vx -= sign(p.vx) * 0.05
            if p.on or not p.skid:
                p.face = d
        else:
            f = (0.012 if slip else 0.09) if p.on else 0.02
            p.vx = 0 if abs(p.vx) <= f else p.vx - sign(p.vx) * f
        # forgiving jumps: a press just before landing is remembered, and a jump just after
        # running off a ledge still counts
        if wet:
            # swimming: every press is a stroke, and Dag sinks slowly between them
            self.left_ground()
            if inp.jump_pressed:
                at_surface = p.y + p.h / 2 - self.L.water * T < 10
                p.vy = SURFACE_HOP if at_surface else STROKE
                p.on = False
                self.riding = None
                self.sfx('jump' if at_surface else 'stroke')
            elif p.vy < STROKE:
                p.vy += 0.3                     # the water slows a fast rise (a spring, a hop)
            p.vy = min(p.vy + 0.08, 1.3)
            if self.frame % 50 == 0:
                self.parts.append(Body(p.x + p.w / 2 + p.face * 3, p.y + 4, 0, 0, k='bubble', vy=-0.5,
                                       vx=0.0, t=70 + self.rand.randrange(30)))
        else:
            if p.on:
                self.coyote = COYOTE
            elif self.coyote > 0:
                self.coyote -= 1
            if inp.jump_pressed:
                self.jump_buffer = JUMP_BUFFER
            elif self.jump_buffer > 0:
                self.jump_buffer -= 1
            if self.jump_buffer and (p.on or self.coyote):
                p.vy = -(5.4 + abs(p.vx) * 0.25)
                p.on = False
                self.coyote = self.jump_buffer = 0
                self.riding = None
                self.sfx('jump')
            p.vy += 0.22 if (inp.jump and p.vy < 0) else 0.6
            if p.vy > 5.5:
                p.vy = 5.5
        if p.size == 2 and inp.run_pressed and len(self.snowballs) < 2 and not p.crouch:
            ball = Body(p.x + p.w if p.face > 0 else p.x - 6, p.y + 5, 6, 6, t=0, bounces=0)
            ball.vx, ball.vy = p.face * 3.4, 1.0
            self.snowballs.append(ball)
            self.sfx('snowball')
        # ride a moving platform
        if self.riding:
            p.x += self.riding.dx
            p.y += self.riding.dy
        old_vx = p.vx
        p.vx += self.gust()
        p.x += p.vx
        if self.collide_x(p):
            old_vx = 0
        p.vx = old_vx
        # the left edge of the level stops him (as a wall); in a boss arena, so does the screen
        left = self.cam if self.gate else 0
        if p.x < left:
            p.x = left
            if p.vx < 0:
                p.vx = 0
        right = self.L.len * T - p.w        # a boss can shove him, but never off the map
        if p.x > right:
            p.x = right
            if p.vx > 0:
                p.vx = 0
        self.push_out_of_springs(p)
        bottom_before = p.y + p.h
        p.y += p.vy
        if p.vy < 0:
            self.find_hidden_box(p, bottom_before - p.h)
        hit = self.collide_y(p)
        if hit:
            self.bump_tile(*hit)
        self.land_on_platforms(p, bottom_before)
        self.land_on_springs(p, bottom_before, inp)
        if p.on:
            self.combo = 0
        if self.at_door(p):
            self.trans, self.trans_t = 'dark', 0
            self.sfx('door')
            return
        # gems
        for ty in range(int(p.y // T), int((p.y + p.h - 1) // T) + 1):
            for tx in range(int(p.x // T), int((p.x + p.w - 1) // T) + 1):
                if 0 <= ty < ROWS and 0 <= tx < self.L.len and self.rows[ty][tx] == 'C':
                    self.rows[ty][tx] = ' '
                    self.add_gem()
        for m in self.mittens:
            if not m.dead and p.overlaps(m):
                m.dead = True
                self.mittens_found.add(m.idx)
                self.sfx('mitten')
                self.add_score(1000, m.x, m.y)
                self.parts.append(Body(m.x + 5, m.y + 6, 0, 0, k='sparkle', t=24))
        if p.inv > 0:
            p.inv -= 1
        if p.star > 0:
            p.star -= 1
            if self.frame % 4 == 0:
                self.parts.append(Body(p.x + self.rand.random() * p.w, p.y + self.rand.random() * p.h, 0, 0, k='sparkle', t=14))
            if p.star == 0:
                self.star_chain = 0
        p.anim += abs(p.vx) * 0.12
        if p.y > H + 8:
            self.kill(True)
            return
        if not self.checkpoint and self.L.checkpoint and p.x > self.L.checkpoint * T:
            self.checkpoint = True
            self.sfx('checkpoint')
            if p.size == 0:
                # passing the checkpoint gives small Dag his strength back
                self.set_size(1)
                self.sfx('power')
                self.parts.append(Body(p.x + p.w / 2, p.y + 4, 0, 0, k='sparkle', t=24))
            self.events.append(('checkpoint',))
        if self.L.flag and p.x + p.w >= self.L.flag * T + 7 and self.state == 'play':
            self.start_flag()

    def find_hidden_box(self, p, top_before):
        """A hidden box (H) is found by jumping up into it from underneath."""
        ty = int(p.y // T)
        if not 0 <= ty < ROWS or top_before < (ty + 1) * T - 0.01:
            return
        cols = range(int(p.x // T), int((p.x + p.w - 1) // T) + 1)
        hits = [tx for tx in cols if 0 <= tx < self.L.len and self.rows[ty][tx] == 'H']
        if hits:
            cc = int((p.x + p.w / 2) // T)
            self.bump_tile(cc if cc in hits else hits[0], ty)
            p.y = (ty + 1) * T
            p.vy = 0

    def push_out_of_springs(self, p):
        """A springboard is a little obstacle from the side."""
        for s in self.springs:
            if p.overlaps(s) and p.y + p.h > s.y + 4:
                if p.x + p.w / 2 < s.x + s.w / 2:
                    p.x = s.x - p.w
                else:
                    p.x = s.x + s.w
                p.vx = 0

    def land_on_springs(self, p, bottom_before, inp):
        if p.vy < 0:
            return
        for s in self.springs:
            if p.x + p.w > s.x and p.x < s.x + s.w and bottom_before <= s.y + 4 and p.y + p.h >= s.y:
                p.y = s.y - p.h
                p.vy = -8.2 if inp.jump else -7.0
                p.on = False
                self.riding = None
                self.left_ground()
                s.t = 14
                self.sfx('spring')
                return

    def land_on_platforms(self, p, bottom_before):
        self.riding = None
        if p.vy < 0:
            return
        for pl in self.platforms:
            if p.x + p.w > pl.x and p.x < pl.x + pl.w and bottom_before <= pl.y + 1 and p.y + p.h >= pl.y:
                p.y = pl.y - p.h
                p.vy = 0
                p.on = True
                self.riding = pl
                return

    def update_platforms(self):
        for pl in self.platforms:
            k = math.sin(self.frame * TAU / 240 + pl.phase) * 40
            nx, ny = (pl.ox + k, pl.oy) if pl.axis == 'x' else (pl.ox, pl.oy + k)
            pl.dx, pl.dy = nx - pl.x, ny - pl.y
            pl.x, pl.y = nx, ny

    # ---------- everything else ----------
    def update_enemies(self, inp):
        P = self.P
        for e in self.enemies:
            if not e.active:
                if e.x < self.cam + W + 24:
                    e.active = True
                else:
                    continue
            # Dag can walk back, so enemies are never thrown away for being behind him:
            # anything well off either side of the screen just waits where it is
            if e.state != 'flip' and not self.cam - 96 < e.x < self.cam + W + 96:
                continue
            if e.state == 'flip':
                e.vy += 0.35
                e.y += e.vy
                e.x += e.vx
                if e.y > H + 32:
                    e.dead = True
                continue
            if e.state == 'flat':
                e.t -= 1
                if e.t <= 0:
                    e.dead = True
                continue
            if e.type == 'salmon':
                self.update_salmon(e)
                if self.state == 'play' and P.overlaps(e):
                    self.touch_enemy(e, inp)
                continue
            if e.type == 'jelly':
                # bobs from where it was placed up to three tiles higher, and back
                e.t += 1
                e.y = e.oy - 24 * (1 - math.cos(e.t * TAU / 240))
                if self.state == 'play' and P.overlaps(e):
                    self.touch_enemy(e, inp)
                continue
            e.vy = min(e.vy + 0.4, 5)
            e.x += e.vx
            if self.collide_x(e):
                e.vx = -e.vx
                if e.state == 'kicked' and self.cam - 16 < e.x < self.cam + W:
                    self.sfx('bump')
            e.y += e.vy
            self.collide_y(e)
            if e.y > H + 32:
                e.dead = True
            if e.grace > 0:
                e.grace -= 1
            if e.state == 'shell':
                e.t -= 1
                if e.t <= 0:
                    e.state = 'walk'
                    e.vx = -0.5 if e.x > P.x else 0.5
            if e.state == 'kicked':
                for o in self.enemies:
                    if o is not e and o.active and o.state not in ('flip', 'wait') and not o.dead and e.overlaps(o):
                        self.flip_kill(o, 0)
                        self.award(SHELL_POINTS, e.chain, o.x, o.y)
                        e.chain += 1
                if self.boss and self.boss.vulnerable() and e.overlaps(self.boss):
                    self.boss.hit(self, 1)
                    e.dead = True
            if self.state == 'play' and P.overlaps(e):
                self.touch_enemy(e, inp)
        en = self.enemies
        for i, a in enumerate(en):
            if not a.active or a.state != 'walk':
                continue
            for b in en[i + 1:]:
                if not b.active or b.state not in ('walk', 'shell') or not a.overlaps(b):
                    continue
                if a.x < b.x:
                    a.vx = -abs(a.vx)
                    if b.state == 'walk':
                        b.vx = abs(b.vx)
                else:
                    a.vx = abs(a.vx)
                    if b.state == 'walk':
                        b.vx = -abs(b.vx)
        self.enemies = [e for e in en if not e.dead]

    def in_water(self, e):
        """Is the middle of this body under the water?"""
        L = self.L
        if L.water is None or (L.shore and e.x + e.w / 2 >= L.shore * T):
            return False
        return e.y + e.h / 2 > L.water * T

    def pool(self, x):
        """The first and last columns of the open water around column x (where a salmon leaps)."""
        def open_(c):
            return 0 <= c < self.L.len and self.rows[13][c] not in SOLID
        lo = hi = x
        while open_(lo - 1):
            lo -= 1
        while open_(hi + 1):
            hi += 1
        return lo, hi

    def update_salmon(self, e):
        """A salmon waits under the water, then leaps up in an arc when Dag is near."""
        if e.state == 'wait':
            e.t -= 1
            if e.t <= 0 and abs(self.P.x - e.ox) < 150:
                e.state = 'leap'
                e.x, e.y = e.ox, H + 8
                e.vx = -0.7 if self.P.x < e.ox else 0.7
                e.vy = -7.6
                self.sfx('splash')
            return
        e.vy += 0.2
        e.x += e.vx
        if not e.lo <= e.x <= e.hi:          # it leaps and lands in its own stretch of water
            e.x = max(e.lo, min(e.x, e.hi))
            e.vx = 0
        e.y += e.vy
        if e.y > H + 16:
            e.state = 'wait'
            e.t = 80 + self.rand.randrange(80)

    def touch_enemy(self, e, inp):
        P = self.P
        stomp = P.vy > 0 and (P.y + P.h - e.y) < 10
        if P.star > 0:
            # nothing stands up to a Selbu star
            self.flip_kill(e, 0)
            self.award(STOMP_POINTS, self.star_chain, e.x, e.y)
            self.star_chain += 1
            return
        if e.type == 'jelly' or self.in_water(P):
            # nothing can be stomped under water, and a jellyfish stings from any side
            if e.state != 'kicked' or e.grace <= 0:
                self.hurt()
            return
        if e.type == 'salmon':
            if stomp:
                self.bounce(inp, e.x, e.y)
                self.sfx('stomp')
                e.state = 'flip'
                e.vy, e.vx = -2, 0
            else:
                self.hurt()
            return
        if e.type == 'hedgehog':
            self.hurt()
            return
        if e.state == 'walk':
            if stomp:
                self.bounce(inp, e.x, e.y)
                self.sfx('stomp')
                if e.type == 'lemming':
                    e.state = 'flat'
                    e.t = 30
                else:
                    e.state = 'shell'
                    e.vx = 0
                    e.t = 480
            else:
                self.hurt()
        elif e.state == 'shell':
            e.state = 'kicked'
            e.chain = 0
            e.vx = 3.6 if P.x + P.w / 2 < e.x + e.w / 2 else -3.6
            e.grace = 14
            self.sfx('kick')
            self.add_score(400, e.x, e.y)
            if stomp:
                P.vy = -4
                self.left_ground()
            else:
                P.x = min(P.x, e.x - P.w) if e.vx > 0 else max(P.x, e.x + e.w)
        elif e.state == 'kicked':
            if stomp:
                e.state = 'shell'
                e.vx = 0
                e.t = 480
                self.bounce(inp)
                self.sfx('stomp')
            elif e.grace <= 0:
                self.hurt()

    def update_items(self):
        P = self.P
        for it in self.items:
            if it.rise > 0:
                it.y -= 0.5
                it.rise -= 0.5
                if it.rise <= 0 and it.type in ('berry', 'life'):
                    it.vx = 1.1
                elif it.rise <= 0 and it.type == 'star':
                    it.vx = 1.3
                continue
            wet = self.in_water(it)
            if it.type == 'star':
                # the star bounds along, bouncing off the ground
                it.vy = min(it.vy + 0.3, 5) if not wet else min(it.vy + 0.08, 1.2)
                it.x += it.vx
                if self.collide_x(it):
                    it.vx = -it.vx
                it.y += it.vy
                self.collide_y(it)
                if it.on:
                    it.vy = -2.2 if wet else -4.6
                if it.y > H + 16:
                    it.dead = True
            if it.type in ('berry', 'life'):
                it.vy = min(it.vy + 0.4, 5) if not wet else min(it.vy + 0.08, 1.2)
                it.x += it.vx
                if self.collide_x(it):
                    it.vx = -it.vx
                it.y += it.vy
                self.collide_y(it)
                if it.y > H + 16:
                    it.dead = True
            if P.overlaps(it):
                it.dead = True
                if it.type == 'life':
                    self.one_up(it.x, it.y)
                    continue
                self.sfx('power')
                self.add_score(1000, it.x, it.y)
                if it.type == 'star':
                    P.star = STAR_TIME
                    self.star_chain = 0
                elif it.type == 'berry':
                    if P.size == 0:
                        self.set_size(1)
                else:
                    self.set_size(2)
        self.items = [i for i in self.items if not i.dead]

    SNOWBALL_BOUNCES = 6

    def update_snowballs(self):
        """Snowballs fly forward and bounce along the ground until they hit a wall, a ceiling or
        an enemy, leave the screen, or run out of bounce."""
        for f in self.snowballs:
            f.t += 1
            if self.in_water(f):
                # under water a snowball glides straight and soon melts away
                f.vy = 0
                f.vx = 2.2 if f.vx > 0 else -2.2
                if f.t > 60:
                    self.snowball_done(f)
                    continue
            else:
                f.vy = min(f.vy + 0.35, 4.5)
            f.x += f.vx
            if self.collide_x(f):
                self.snowball_done(f)
                continue
            bottom = f.y + f.h
            f.y += f.vy
            if self.collide_y(f):            # a ceiling
                self.snowball_done(f)
                continue
            if not f.on and f.vy > 0:
                # moving platforms are ground to bounce on too
                for pl in self.platforms:
                    if f.x + f.w > pl.x and f.x < pl.x + pl.w and bottom <= pl.y + 1 and f.y + f.h >= pl.y:
                        f.y = pl.y - f.h
                        f.on = True
                        break
            if f.on and self.in_water(f):
                f.on = False
            elif f.on:
                f.vy = -3.4
                f.bounces += 1
                self.sfx('pat')
                if f.bounces > self.SNOWBALL_BOUNCES:
                    self.snowball_done(f)
                    continue
            if f.x < self.cam - 16 or f.x > self.cam + W + 16 or f.y > H:
                f.dead = True
            for e in self.enemies:
                if not f.dead and e.active and e.state not in ('flip', 'wait') and f.overlaps(e):
                    self.flip_kill(e)
                    self.snowball_done(f)
            if not f.dead and self.boss and self.boss.vulnerable() and f.overlaps(self.boss):
                self.boss.hit(self, 1)
                self.snowball_done(f)
        self.snowballs = [f for f in self.snowballs if not f.dead]

    def snowball_done(self, f):
        f.dead = True
        self.parts.append(Body(f.x + 3, f.y + 3, 0, 0, k='puff', t=10))

    def update_hazards(self):
        P = self.P
        for h in self.hazards:
            if h.kind == 'icicle':
                if h.state == 'hang':
                    if abs(P.x + P.w / 2 - (h.x + h.w / 2)) < 30 and P.y > h.y:
                        h.state = 'shake'
                        h.t = 30
                        self.sfx('crack')
                elif h.state == 'shake':
                    h.t -= 1
                    if h.t <= 0:
                        h.state = 'fall'
                elif h.state == 'fall':
                    h.vy = min(h.vy + 0.35, 6)
                    h.y += h.vy
                    if self.solid_at(int((h.x + h.w / 2) // T), int((h.y + h.h) // T)) or h.y > H:
                        h.dead = True
                        self.parts.append(Body(h.x + 4, h.y + h.h - 2, 0, 0, k='puff', t=10))
                        self.sfx('crack')
                if h.state != 'hang' and self.state == 'play' and P.overlaps(h):
                    self.hurt()
            else:
                h.update(self)
                if not h.dead and self.state == 'play' and P.overlaps(h):
                    h.touch(self)
        self.hazards = [h for h in self.hazards if not h.dead]

    def update_parts(self):
        for p in self.parts:
            p.t -= 1
            if p.k == 'debris':
                p.vy += 0.3
                p.x += p.vx
                p.y += p.vy
            elif p.k == 'gem':
                p.vy += 0.4
                p.y += p.vy
                if p.t == 0:
                    self.parts.append(Body(p.x - 2, p.y, 0, 0, k='txt', vy=-0.6, t=35, text='200'))
            elif p.k == 'txt':
                p.y += p.vy
            elif p.k == 'bubble':
                p.y += p.vy
                p.x += math.sin(p.t * 0.2) * 0.2
                if self.L.water is None or p.y < self.L.water * T:
                    p.t = 0                     # popped at the surface
        self.parts = [p for p in self.parts if p.t > 0]
        for k in list(self.bumps):
            if self.bumps[k] <= 1:
                del self.bumps[k]
            else:
                self.bumps[k] -= 1
        for m in self.mittens:
            m.t += 1
        for s in self.springs:
            if s.t > 0:
                s.t -= 1
        if self.checkpoint and self.cp_raise < 1:
            self.cp_raise = min(1.0, self.cp_raise + 0.03)

    def checkpoint_ground(self):
        """Where the checkpoint pole stands: the top of the ground in the checkpoint's column."""
        return self.ground_at(self.L.checkpoint)

    def max_cam(self):
        if self.L.boss:
            return self.L.arena * T
        return self.L.len * T - W

    def arena_locked(self):
        return bool(self.L.boss) and self.cam >= self.L.arena * T

    def min_cam(self):
        return self.L.arena * T if self.gate else 0

    LOOK = 20           # how far ahead of Dag the camera looks, in units
    LOOK_RATE = 0.25    # how fast the look-ahead swings round when he turns, in units a frame
    CAM_SLACK = 12      # how far Dag can move either way before the camera follows
    CAM_EDGE = 40       # never closer than this to either edge

    def update_camera(self):
        """Show a little more of the level ahead of Dag. When he turns, the look-ahead swings
        round slowly, and only while he keeps running the new way, so a quick turn barely
        moves the view."""
        P = self.P
        x = P.x
        if abs(P.vx) > 1:
            want = self.LOOK if P.vx > 0 else -self.LOOK
            self.look += max(-self.LOOK_RATE, min(self.LOOK_RATE, want - self.look))
        spot = (W - P.w) / 2 - self.look        # where Dag sits on the screen
        target = self.cam
        if x - self.cam > spot + self.CAM_SLACK:
            target = x - spot - self.CAM_SLACK
        elif x - self.cam < spot - self.CAM_SLACK:
            target = x - spot + self.CAM_SLACK
        limit = max(3.0, abs(P.vx) + 1.5)
        self.cam += max(-limit, min(limit, target - self.cam))
        self.cam = max(x - (W - self.CAM_EDGE - P.w), min(x - self.CAM_EDGE, self.cam))
        self.cam = max(self.min_cam(), min(self.cam, self.max_cam()))
        if self.L.boss and not self.gate and self.arena_locked():
            # a stone wall rises just off the left of the screen, shutting Dag in with the boss
            self.gate = True
            for y in range(13):
                self.rows[y][self.L.arena - 1] = 'S'
            self.shake = 12
            self.sfx('thud')

    # ---------- the goal ----------
    def start_flag(self):
        P = self.P
        self.state = 'flag'
        self.flag_phase = 0
        if P.crouch:
            P.crouch = False
            self.set_height(21)
        P.vx = P.vy = 0
        P.x = self.L.flag * T + 8 - P.w
        P.face = 1
        h = 12 * T - (P.y + P.h)
        pts = 5000 if h > 150 else 2000 if h > 110 else 800 if h > 70 else 400 if h > 35 else 100
        self.add_score(pts, P.x + 14, P.y)
        self.sfx('flag')

    def update_flag(self):
        P = self.P
        if self.flag_phase == 0:
            done = True
            if P.y + P.h < 12 * T:
                P.y = min(P.y + 2, 12 * T - P.h)
                done = False
            if self.flag_y < 11 * T - 2:
                self.flag_y += 2
                done = False
            if done:
                self.flag_phase = 1
                self.flag_t = 24
        elif self.flag_phase == 1:
            self.flag_t -= 1
            if self.flag_t <= 0:
                self.flag_phase = 2
                P.face = 1
        elif self.flag_phase == 2:
            P.vx = 1.2
            P.vy = min(P.vy + 0.6, 5)
            P.x += P.vx
            self.collide_x(P)
            P.y += P.vy
            self.collide_y(P)
            P.anim += 0.15
            if P.x + P.w / 2 > self.L.hut * T + 32:
                P.hidden = True
                self.flag_phase = 3
        elif self.flag_phase == 3:
            if self.time > 0:
                d = min(self.time, 2)
                self.time -= d
                self.add_score(50 * d)
                if self.frame % 3 == 0:
                    self.sfx('tick')
            else:
                self.flag_phase = 4
                self.flag_t = 90
        elif self.flag_phase == 4:
            self.flag_t -= 1
            if self.flag_t <= 0:
                self.result = 'cleared'
        self.update_parts()
        self.update_camera()

    def boss_beaten(self):
        self.state = 'won'
        self.won_t = 200
        self.hazards = [h for h in self.hazards if h.kind == 'icicle' and h.state == 'hang']
        self.add_score(5000, self.boss.x, self.boss.y)

    # ---------- one frame ----------
    def step(self, inp):
        self.frame += 1
        if self.shake > 0:
            self.shake -= 1
        if self.state == 'play':
            if self.frame % 24 == 0:
                self.time -= 1
                if self.time <= HURRY and not self.hurry:
                    self.hurry = True
                    self.sfx('hurry')
                    self.events.append(('banner', 'HURRY!'))
                if self.time <= 0:
                    self.time = 0
                    self.kill(False)
            if self.trans and self.state == 'play':
                # going through a hatch or door: only the clock keeps going
                self.update_transition()
                self.update_parts()
                return
            self.update_platforms()
            self.update_player(inp)
            if self.state in ('play', 'dying'):
                self.update_enemies(inp)
                self.update_items()
                self.update_snowballs()
                self.update_hazards()
                if self.boss:
                    self.boss.update(self)
            self.update_parts()
            self.update_camera()
        elif self.state == 'dying':
            P = self.P
            if P.freeze > 0:
                P.freeze -= 1
            else:
                P.vy += 0.3
                P.y += P.vy
            self.update_parts()
            self.die_t -= 1
            if self.die_t <= 0:
                self.result = 'died'
        elif self.state == 'flag':
            self.update_flag()
        elif self.state == 'won':
            # the boss is beaten: Dag celebrates with a few hops, then the stage is cleared
            P = self.P
            self.update_platforms()
            if self.boss:
                self.boss.update(self)
            P.vx *= 0.8
            P.vy = min(P.vy + 0.6, 5.5)
            if P.on and self.won_t % 40 == 0 and self.won_t < 160:
                P.vy = -5
            P.x += P.vx
            self.collide_x(P)
            bottom = P.y + P.h
            P.y += P.vy
            self.collide_y(P)
            self.land_on_platforms(P, bottom)
            self.update_parts()
            self.won_t -= 1
            if self.won_t <= 0:
                self.result = 'cleared'

    def take_events(self):
        ev, self.events = self.events, []
        return ev

    @property
    def is_boss(self):
        return campaign.is_boss(self.L.id) if self.L.id else bool(self.L.boss)
