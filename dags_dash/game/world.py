"""One level being played: Dag, the tiles, enemies, items and effects, advanced one frame at a
time at 60 frames a second. All the movement numbers come from the browser version, so the
game feels the same.

World knows nothing about windows, sound or drawing: it records what happened in `events`
(sounds to play, the screen to shake) for the scene to act on, which keeps it easy to test.
"""
import math
import random

from . import campaign
from .body import Body, sign
from .classics import Classics, FUSE
from .consts import H, ROWS, SOLID, T, W
from .goat import Goats, UP as GOAT_UP
from .creatures import ALL as CREATURES, Creatures, FREE, SHEEP_CYCLE, SHEEP_SPARKS, WALKERS
from .doors import Doors
from .trolls import Throwers
from .walls import Walls
from .surprises import Surprises
from .partners import Partners
from .together import Together
from .moves import Chase, Moves, MOUSE_H, SKI_BASH

TAU = math.pi * 2
MAX_LIVES = 99
COYOTE = 6          # frames after running off a ledge that a jump still counts
JUMP_BUFFER = 6     # frames a jump pressed just before landing is remembered
STAR_TIME = 600     # frames of the Selbu star's invincibility
CRAWL = 0.6         # top speed crawling while crouched (so a low tunnel never traps him)
SWIM_MAX = 1.3      # top speed swimming
STROKE = -2.4       # the push of one swim stroke
SWIM_LEAN = 60      # degrees Dag leans into a swim at full speed (the picture only, not his body)
SURFACE_HOP = -5.2  # a stroke at the surface lifts Dag out of the water
HURRY = 100         # seconds left when the clock warns Dag to hurry
STOMP_POINTS = (100, 200, 400, 500, 800, 1000, 2000, 4000, 8000)    # then an extra life each
SHELL_POINTS = (500, 800, 1000, 2000, 4000, 8000)                     # then an extra life each
HARD_PACE = 1.3     # in the second round, enemies move this much faster
FOX_RISE = 16       # frames for the fox to come out of its den, or go back in
FOX_UP = 70         # frames it stays out
FOX_DOWN = 100      # frames it stays hidden
FISH_EVERY = 180    # frames between a cannon's shots
GULL_EVERY = 150    # frames between a gull's urchins
CLIMB = 1.0         # climbing speed on a vine
FIREWORK_POINTS = 500
POUND_HANG = 9      # frames Dag hangs in the air before a ground pound drops
POUND_SPEED = 6.5   # how fast he drops
POUND_REACH = 32    # a pound's thump flips hedgehogs this close to either side
SHELL_TIME = 480    # frames before a snail wakes up in its shell
BELT = 0.7          # how fast a conveyor belt carries things
TIDE_TIME = 900     # frames from low water to high and back
BOLT_EVERY = 300    # frames between lightning strikes
BOLT_WARN = 70      # of which the air crackles this long first, where it will strike
BOLT_LAST = 10      # frames the strike itself lasts
PRESS_EVERY = 150   # frames between a troll press's stamps
SWITCH_TIME = 600   # frames a troll switch's spell lasts
RESERVE = (None, 'berry', 'crystal', 'star', 'cloak', 'horns')      # what the lunchbox can hold
RANK = (0, 1, 2, 3, 2, 2)       # how good each is: a better one is never thrown out for a worse
FORM_BOX = {'1': 'cloak', '2': 'horns', '3': 'brew'}    # the boxes that always hold one power-up


class Input:
    """What the player is doing this frame: held buttons, and which were pressed just now."""

    def __init__(self):
        self.left = self.right = self.up = self.down = self.jump = self.run = False
        self.jump_pressed = self.run_pressed = False
        self.a_pressed = False      # a jump from the A button itself (Up also jumps, but grabs a vine)


class Wisps(Body):
    """Will-o'-the-wisps: a chain of small lights circling a stone. Each light hurts."""
    N = 5           # lights in the chain
    GAP = 8         # units between them, outward from the stone's middle
    PERIOD = 240    # frames for one turn
    R = 3           # each light's reach

    def __init__(self, cx, cy, d, a=0.0):
        r = self.N * self.GAP + self.R
        super().__init__(cx - r, cy - r, 2 * r, 2 * r, kind='wisps', cx=cx, cy=cy, d=d, a=a)

    def lights(self):
        c, s = math.cos(self.a), math.sin(self.a)
        return [(self.cx + c * i * self.GAP, self.cy + s * i * self.GAP) for i in range(1, self.N + 1)]

    def update(self, w):
        self.a = (self.a + self.d * TAU / self.PERIOD * w.pace) % TAU

    def touch(self, w):
        P = w.P
        r = self.R
        for x, y in self.lights():
            if P.x - r < x < P.x + P.w + r and P.y - r < y < P.y + P.h + r:
                w.hurt()
                return


class Press(Body):
    """A troll press: hangs two tiles wide from its beam, shudders, stamps down, and is hauled
    slowly up again. Only its stamp and its landing hurt: while it rises Dag can slip under."""
    SHUDDER = 30        # frames of warning
    REST = 24           # frames it stays down

    def __init__(self, x, y, t):
        super().__init__(x, y, 2 * T - 2, 20, kind='press', state='up', top=y, t=t)

    def update(self, w):
        self.t += 1
        if self.state == 'up':
            if self.t >= PRESS_EVERY:
                self.state, self.vy = 'fall', 1.0
        elif self.state == 'fall':
            self.vy = min(self.vy + 0.5, 7)
            self.y += self.vy
            ty = int((self.y + self.h) // T)
            if any(w.solid_at(int(x // T), ty) for x in (self.x + 1, self.x + self.w - 1)) or ty >= ROWS:
                self.y = ty * T - self.h
                self.state, self.t = 'down', 0
                if -32 < self.x - w.cam < W + 8:
                    w.sfx('thud')
                    w.shake = max(w.shake, 6)
        elif self.state == 'down':
            if self.t >= self.REST:
                self.state = 'rise'
        else:
            self.y -= 0.8
            if self.y <= self.top:
                self.y, self.state, self.t = self.top, 'up', 0

    @property
    def shuddering(self):
        return self.state == 'up' and self.t > PRESS_EVERY - self.SHUDDER

    def touch(self, w):
        if self.state in ('fall', 'down'):
            w.hurt()


class World(Together, Partners, Moves, Creatures, Surprises, Classics, Goats, Doors, Throwers, Walls):
    def __init__(self, level, run=None, from_checkpoint=False, mittens_known=(), mittens_taken=(), hard=False, easy=False):
        self.L = level
        self.rows = self.harden([list(r) for r in level.rows]) if hard else [list(r) for r in level.rows]
        self.run = run if run is not None else {'lives': 3, 'gems': 0, 'score': 0, 'size': 0}
        self.events = []
        self.frame = 0
        self.state = 'play'     # play | dying | flag | won (boss beaten) ; then result is set
        self.result = None      # 'died', 'cleared', 'warp' or 'secret' once the level is over
        self.hard = hard        # the second round: faster enemies, fewer power-ups, less time
        self.easy = easy        # the relaxed way to play: no clock, and gentler giants
        self.drain = 0.0        # rows of water the Kraken has drunk
        self.risen = 0.0        # rows a flood has risen
        self.pull = 0.0         # how it drags Dag towards its mouth
        self.pace = HARD_PACE if hard else 1.0
        self.time = max(10, round(level.time * 0.75 / 10) * 10) if hard and level.time > 10 else level.time
        from_checkpoint = from_checkpoint and bool(level.checkpoint)     # (a tower has none)
        self.checkpoint = from_checkpoint
        self.fireworks = 0      # bursts still to go off over the hut
        self.warping = False    # going down a troll tunnel
        self.sky = bool(level.room and level.room.sky)
        self.bumps = {}
        self.multi = {}
        self.cracks = {}        # thin ice that has been stood on: (column, row) -> frames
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
        self.gems_got = 0       # picked up in this attempt
        self.goal_frame = 0     # when he got to the flag, or beat the giant
        self.resumed = from_checkpoint      # this attempt began at the checkpoint
        self.level_score = 0    # points scored in this attempt, for the level's best
        self.rand = random.Random(level.id)
        sx = level.checkpoint if from_checkpoint else level.start
        if from_checkpoint and self.run['size'] == 0:
            self.run['size'] = 1    # starting again at the checkpoint, Dag has his strength back
        self.P = self.new_player(sx, self.run['size'])
        if from_checkpoint:
            self.P.y = self.checkpoint_ground() - self.P.h      # it may stand on a hill
        self.dag = self.P
        self.guest = None           # Dagny, while she is playing along (together.py)
        self.tougher = False
        self.late, self.late_t = None, 0        # who is still on the way to the flag, and frames left
        self.players = [self.P]     # whoever is up and about, Dag first (see each, below)
        self.globes = []            # whoever is not
        self.main = self.P          # who self.P goes back to: Dag, or whoever is ending the level or going through a door
        self.gate = False
        self.way = -1 if level.backwards else 1     # which way the flag is
        self.cam = max(0.0, self.P.x - ((W - self.P.w) / 2 - self.LOOK * self.way))
        self.cam = min(self.cam, max(0.0, level.len * T - W))
        self.boss = None
        self.start_time = self.time            # what the clock started at (less in round 2)
        self.hurry = self.start_time <= HURRY  # short levels never warn
        self.chase = Chase(level.chase, level.chase_speed, self.P.x, (level.flag - 13) * T) if level.chase else None
        # a level with a bonus room has two maps; the one Dag is in is always self.L and
        # self.rows, and the other waits in self.other until he goes through a hatch or door
        self.area = 'main'
        self.other = None
        self.trans = None       # going through a hatch or door: down, dark, light or up
        self.trans_t = 0
        self.hatch_y = 0
        self.stepped_out = False    # he came by a door, not a hatch
        self.door_to = None     # the column of the door he is on his way out of
        self.switch_t = 0       # frames left of a troll switch's spell
        self.bolt_x = 0.0       # where lightning is about to strike (while bolt_t is above 0)
        self.bolt_t = 0
        self.pipe_to = None     # the other pipe's mouth, while going through a pipe
        mi = self.populate(level, level.checkpoint + 10 if from_checkpoint else -1, mittens_taken, 0)
        if level.room:
            main = self.save_area()
            self.L = level.room
            self.rows = [list(r) for r in level.room.rows]
            if hard:
                self.rows = self.harden(self.rows)
            self.items, self.hazards, self.multi, self.bumps, self.cracks = [], [], {}, {}, {}
            mi = self.populate(level.room, -1, mittens_taken, mi)
            self.other = self.save_area()
            self.load_area(main)
        self.bring_goat()
        self.storey = 0         # in a tower, the floor Dag is on (0 the bottom)
        self.storeys = []       # a tower's floors, each kept as it was left
        if level.storeys:
            mi = self.build_tower(level, mittens_taken, hard)
        self.mitten_count = mi      # in the whole level, main map and room together
        if self.boss and hard:
            self.boss.hp_max += 2
            self.boss.hp = self.boss.hp_max
        if self.boss and easy:      # one stomp less
            self.boss.hp_max -= 2
            self.boss.hp = self.boss.hp_max
        self.surprise = self.place_surprise(level)
        self.look = self.LOOK * self.way    # how far ahead the camera looks: + right, - left
        self.cp_raise = 1.0 if from_checkpoint else 0.0     # how far up the checkpoint pennant is

    def populate(self, level, skip_to, mittens_taken, mi):
        """Make the things placed on a map (self.L and self.rows must already be that map's).
        Enemies at or before column skip_to are left out (starting from the checkpoint).
        Mittens are numbered from mi; returns the next number."""
        self.slopes = any('/' in r or '\\' in r for r in self.rows)
        self.enemies = []
        self.goats = []
        self.platforms = []
        self.mittens = []
        self.place_walls(level)
        self.teachers = [Body(x * T + 1, self.ground_at(x), 14, 0, name=name) for x, name in level.lessons]
        self.springs = []
        self.vines = []
        self.tune = 0           # how far into the tune the music blocks are
        self.switches = []
        self.ring, self.berries, self.ring_t = None, [], 0      # the rowan ring, and frames left to find its berries
        self.cannons = [Body(tx * T, ty * T, T, T, t=60 + (tx * 37) % 120, shots=[])
                        for ty in range(ROWS) for tx in range(level.len) if self.rows[ty][tx] == 'O']
        walker = dict(state='walk', active=False, t=0, grace=0, chain=0, wings=False)
        for (ax, y), (bx, _) in level.pairs():
            a = Body(ax * T, y * T, 48, 8, axis='pair', ox=ax * T, oy=y * T, dx=0.0, dy=0.0, state='rope', lead=True, v=0.0, t=0)
            b = Body(bx * T, y * T, 48, 8, axis='pair', ox=bx * T, oy=y * T, dx=0.0, dy=0.0, state='rope', lead=False, v=0.0, t=0)
            a.mate, b.mate = b, a
            self.platforms += [a, b]
        for kind, x, y in level.ents:
            if kind == 'mitten':
                m = Body(x * T + 3, y * T + 2, 10, 12, idx=mi, t=x * 7)
                if mi in mittens_taken:     # found before a death earlier in this visit
                    m.dead = True
                    self.mittens_found.add(mi)
                self.mittens.append(m)
                mi += 1
            elif kind == 'goat':
                self.goats.append(Body(x * T + 2, (y + 1) * T - 14, 12, 14, state='wait', t=0, rest=0, left=False, on=True))
            elif kind in ('lemming', 'snail', 'hedgehog', 'winglemming', 'keg'):
                if x <= skip_to:
                    continue
                e = Body(x * T + 1, (y + 1) * T - 14, 14, 14, type=kind, vx=-0.5 * self.pace * self.way, **walker)
                e.fuse = 0                      # (only a keg has one, once it is lit)
                if kind == 'winglemming':
                    e.type, e.wings = 'lemming', True
                elif kind == 'lemming' and self.hard:
                    e.type = 'snail'            # the second round: shells everywhere
                self.enemies.append(e)
            elif kind == 'ring':
                self.place_ring(x, y)
            elif kind == 'rowan':
                self.berries.append(Body(x * T + 1, y * T + 1, 14, 14))
            elif kind in ('shade', 'garm', 'thrower'):
                if x > skip_to:
                    self.enemies.append(getattr(self, 'place_' + kind)(x, y))
            elif kind in CREATURES:
                if x > skip_to:
                    self.enemies.append(self.place_creature(kind, x, y))
            elif kind == 'fox':
                if x <= skip_to:
                    continue
                den = (y + 1) * T
                self.enemies.append(Body(x * T + 1, den, 14, 16, type='fox', den=den, vx=0.0, state='hide',
                                         active=False, t=30 + (x * 13) % 60, grace=0, chain=0))
            elif kind == 'gull':
                if x <= skip_to:
                    continue
                self.enemies.append(Body(x * T, y * T, 16, 12, type='gull', state='fly', active=False,
                                         t=GULL_EVERY // 2, grace=0, chain=0))
            elif kind in ('wisps', 'wisps_ccw'):
                self.hazards.append(Wisps(x * T + T / 2, y * T + T / 2, 1 if kind == 'wisps' else -1, (x * 0.9) % TAU))
            elif kind == 'platform_fall':
                self.platforms.append(Body(x * T, y * T, 48, 8, axis='fall', ox=x * T, oy=y * T, dx=0.0, dy=0.0,
                                           state='still', t=0))
            elif kind == 'salmon':
                if x <= skip_to:
                    continue
                lo, hi = self.pool(x)
                self.enemies.append(Body(x * T + 1, H + 24, 14, 12, type='salmon', state='wait', active=False,
                                         ox=x * T + 1, lo=lo * T, hi=(hi + 1) * T - 14, t=30 + (x * 37) % 60,
                                         grace=0, chain=0))
            elif kind == 'spring':
                self.springs.append(Body(x * T + 1, (y + 1) * T - 14, 14, 14, t=0))
            elif kind == 'switch':
                self.switches.append(Body(x * T + 1, (y + 1) * T - 10, 14, 10))
            elif kind == 'jelly':
                if x <= skip_to:
                    continue
                self.enemies.append(Body(x * T + 2, y * T + 2, 12, 12, type='jelly', state='swim', active=False,
                                         oy=y * T + 2, t=x * 23, grace=0, chain=0))
            elif kind in ('platform_h', 'platform_v'):
                self.platforms.append(Body(x * T, y * T, 48, 8, axis='x' if kind == 'platform_h' else 'y',
                                           ox=x * T, oy=y * T, phase=x * 0.7, dx=0.0, dy=0.0, state='move'))
            elif kind == 'icicle':
                self.hazards.append(Body(x * T + 4, y * T, 8, 14, kind='icicle', state='hang', t=0))
            elif kind == 'press':
                self.hazards.append(Press(x * T + 1, y * T, (x * 47) % PRESS_EVERY))
            elif kind == 'boss':
                from . import bosses
                self.boss = bosses.make(level.boss, x * T, (y + 1) * T)
        return mi

    @staticmethod
    def harden(rows):
        """The second round: every second power-up box (left to right) holds only a gem."""
        n = 0
        for tx in range(len(rows[0])):
            for ty in range(ROWS):
                if rows[ty][tx] == 'P':
                    if n % 2:
                        rows[ty][tx] = '?'
                    n += 1
        return rows

    def hittable(self, e):
        """Can a snowball, a kicked shell or a bumped block knock this enemy out?"""
        return e.active and not e.dead and e.type not in ('shade', 'garm') and e.state not in ('flip', 'wait', 'hide', 'carried')

    # ---------- the bonus room ----------
    AREA = ('L', 'rows', 'enemies', 'platforms', 'mittens', 'springs', 'hazards', 'items', 'multi', 'bumps', 'cracks',
            'vines', 'cannons', 'switches', 'teachers', 'slopes', 'ring', 'berries', 'ring_t', 'goats', 'walls')
    HATCH_T = 30            # frames to sink into a hatch or rise out of one
    FADE_T = 20             # frames to fade to black, and back

    def build_tower(self, level, mittens_taken, hard):
        """Make every floor of a tower, then stand Dag on the bottom one."""
        mi = 0
        for F in level.storeys:
            self.L = F
            self.rows = self.harden([list(r) for r in F.rows]) if hard else [list(r) for r in F.rows]
            self.items, self.hazards, self.multi, self.bumps, self.cracks = [], [], {}, {}, {}
            mi = self.populate(F, -1, mittens_taken, mi)
            self.storeys.append(self.save_area())
        self.load_area(self.storeys[0])
        return mi

    def where(self):
        """Which map Dag is on, as a number: a tower's floor, or 1 in a bonus room or sky garden."""
        return self.storey if self.storeys else int(self.area != 'main')

    def ground_above(self, p):
        """Would he come out inside the ground of the next floor of a tower?"""
        rows = self.storeys[self.storey + 1]['rows']
        left, right = max(0, int(p.x // T)), min(self.L.len - 1, int((p.x + p.w - 0.01) // T))
        return any(rows[ROWS - 1][c] in SOLID for c in range(left, right + 1))

    def change_storey(self, d):
        """Up (d = 1) off the top of a tower's floor, or down (-1) off the bottom of one."""
        P = self.P
        self.storeys[self.storey] = self.save_area()
        for p in self.players:
            if p is not P and p.carry:
                p.carry.state, p.carry.t, p.carry = 'shell', SHELL_TIME, None
        shell = self.P.carry
        if shell:
            self.enemies.remove(shell)
        self.storey += d
        self.load_area(self.storeys[self.storey])
        self.area = 'main' if self.storey == 0 else 'storey'
        P.y += H * d
        if shell:
            shell.y += H * d
            self.enemies.append(shell)
        self.snowballs, self.parts, self.P.riding = [], [], None
        self.end_switch()
        self.gather()
        self.sfx('swoop')

    def save_area(self):
        return {k: getattr(self, k) for k in self.AREA}

    def load_area(self, area):
        for k, v in area.items():
            setattr(self, k, v)

    def swap_area(self):
        """Move Dag between the main map and the bonus room. Each keeps its own state."""
        self.end_switch()
        self.bolt_t = 0
        here = self.save_area()
        self.load_area(self.other)
        self.other = here
        self.area = 'room' if self.area == 'main' else 'main'
        self.snowballs = []
        self.parts = []
        self.P.riding = None
        self.left_ground()
        P = self.P
        P.vx = P.vy = 0
        P.climb = False
        if P.crouch:
            P.crouch = False
            self.set_height(21)

    def ground_at(self, col):
        """The top of the floor in a column: the lowest solid tile with open space above it."""
        for y in range(ROWS - 1, 0, -1):
            if self.rows[y][col] in SOLID and self.rows[y - 1][col] not in SOLID:
                return y * T
        return ROWS * T

    def under_foot(self, p):
        """The tile under the middle of Dag's feet, as (column, row), or None off the map."""
        tx, ty = int((p.x + p.w / 2) // T), int(round(p.y + p.h) // T)
        return (tx, ty) if 0 <= ty < ROWS and 0 <= tx < self.L.len else None

    def hatch_here(self, p):
        """The hatch or troll tunnel he could go down from where he stands, or None."""
        at = self.under_foot(p) if p.on and self.area == 'main' else None
        c = self.rows[at[1]][at[0]] if at else ''
        return at if c == 'Z' and self.L.warp or c == 'K' and self.other and at[0] != self.L.exit else None

    def pipe_here(self, p):
        """(the pipe he stands on, the one it leads to), or None if it leads nowhere just now."""
        at = self.under_foot(p) if p.on and not p.climb else None
        if not at or self.rows[at[1]][at[0]] != 'E':
            return None
        tx, ty = at
        here = (tx if tx == 0 or self.rows[ty][tx - 1] != 'E' else tx - 1, ty)
        others = [m for m in self.pipe_mouths() if m != here]
        return (here, others[0]) if len(others) == 1 and not self.pipe_blocked(*others[0]) else None

    def offer(self):
        """The button that would take Dag somewhere from where he stands, or None."""
        P = self.P
        if self.state != 'play' or self.trans or self.P.mount or self.P.held:
            return None
        if self.door_here(P):
            return 'UP'
        return 'DOWN' if self.hatch_here(P) or self.pipe_here(P) else None

    def try_hatch(self, p, inp):
        """Down on a hatch (not the exit one) takes Dag into the bonus room."""
        at = self.hatch_here(p) if inp.down else None
        if not at:
            return False
        tx, ty = at
        if self.rows[ty][tx] == 'Z':
            self.warping = True
            world = self.L.warp.split('-')[0]
            self.events.append(('banner', f'TROLL TUNNEL TO WORLD {world}!'))
        p.x = tx * T + (T - p.w) / 2
        p.vx = 0
        self.hatch_y = ty * T
        self.trans, self.trans_t = 'down', 0
        self.sfx('hatch')
        return True

    # ---------- hollow-log pipes: Down on one, out of the other ----------
    PIPE_WAIT = 10          # frames hidden inside, between sinking and rising

    def pipe_mouths(self):
        """The pipes in the area Dag is in, as (left column, mouth row): each mouth is two
        E tiles side by side, and a level has none or two of them."""
        out = []
        for ty, row in enumerate(self.rows):
            for tx in range(len(row)):
                if row[tx] == 'E' and (tx == 0 or row[tx - 1] != 'E'):
                    out.append((tx, ty))
        return out

    def pipe_blocked(self, tx, ty):
        """Something (the boss) is standing on that pipe's mouth, so Dag can't come out there."""
        P, b = self.P, self.boss
        if not b or b.state == 'defeated':
            return False
        x0, x1, y1 = tx * T, (tx + 2) * T, ty * T
        return b.x < x1 and b.x + b.w > x0 and b.y < y1 and b.y + b.h > y1 - P.h - 4

    def try_pipe(self, p, inp):
        """Down on top of a pipe sends Dag down it and up out of the other one."""
        pipe = self.pipe_here(p) if inp.down else None
        if not pipe:
            return False
        (here, ty), there = pipe
        p.x = here * T + T - p.w / 2
        p.vx = 0
        p.crouch = False
        self.hatch_y = ty * T
        self.pipe_to = there
        self.trans, self.trans_t = 'pipe', 0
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
        elif self.trans == 'pipe':
            # sink in, wait a moment out of sight, then rise out of the other pipe
            if t <= self.HATCH_T:
                P.y += P.h / self.HATCH_T
            if t == self.HATCH_T:
                tx, ty = self.pipe_to
                P.x = tx * T + T - P.w / 2
                self.hatch_y = ty * T
                P.y = self.hatch_y
                if not (self.cam <= P.x and P.x + P.w <= self.cam + W):
                    self.snap_camera()
            elif t > self.HATCH_T + self.PIPE_WAIT:
                if t == self.HATCH_T + self.PIPE_WAIT + 1:
                    self.sfx('hatch')
                P.y -= P.h / self.HATCH_T
                if t >= 2 * self.HATCH_T + self.PIPE_WAIT:
                    P.y = self.hatch_y - P.h
                    P.on = True
                    P.vy = 0
                    P.inv = max(P.inv, 30)      # a moment to get his bearings
                    self.trans = None
        elif self.trans == 'climb':
            P.y -= CLIMB                        # climbing on up, out of sight
            if t >= 24:
                self.trans, self.trans_t = 'dark', 0
        elif self.trans == 'dark':
            if t >= self.FADE_T and self.warping:
                self.state, self.result = 'warp', 'warp'
                return
            if t >= self.FADE_T and self.door_to is not None:
                self.out_of_door(P)
                self.snap_camera()
                self.trans, self.trans_t = 'light', 0
                self.stepped_out = True
            elif t >= self.FADE_T:
                self.swap_area()
                if self.area == 'room':
                    col = self.L.start
                    P.x = col * T + (T - P.w) / 2
                    P.y = self.ground_at(col) - P.h
                    P.on = True
                elif self.sky:
                    col = self.L.sky_exit       # dropping back down out of the sky
                    P.x = col * T + (T - P.w) / 2
                    P.y = -P.h - 4
                    P.on = False
                    P.inv = max(P.inv, 60)      # nothing hurts him the moment he lands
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
                up = self.area == 'main' and not self.sky and not self.stepped_out
                self.stepped_out = False
                self.trans, self.trans_t = ('up' if up else None), 0
                if up:
                    self.sfx('hatch')
        elif self.trans == 'up':
            P.y -= P.h / self.HATCH_T
            if t >= self.HATCH_T:
                P.y = self.hatch_y - P.h
                P.on = True
                self.trans = None

    # ---------- helpers ----------
    # ---------- who is meant ----------
    # self.P is the player a rule is about just now. In turn it is each player, while they move;
    # the one nearest to a creature, a giant or a hazard, while that decides what to do; and each
    # one touching it. In between it is self.main. Rules only need to ask for self.P.
    def each(self):
        """Every player in turn, as self.P."""
        was = self.P
        try:
            for p in self.players:
                self.P = p
                yield p
        finally:
            self.P = was if self.state == 'play' and not was.globe else self.main

    def nearest(self, o):
        return self.nearest_to(o.x + o.w / 2) if len(self.players) > 1 else self.players[0]

    def nearest_to(self, x):
        return min(self.players, key=lambda p: abs(p.x + p.w / 2 - x))

    def toucher(self, o):
        """The first player touching this, who is self.P from here on; or None."""
        for p in self.players:
            if p.overlaps(o):
                self.P = p
                return p
        return None

    def buttons(self, inp):
        """What self.P is pressing: inp is Dag's."""
        return inp if self.P is self.dag else self.P.inp

    def keep(self, what, value):
        """Remember something about Dag for the next level. (A guest's things are not saved.)"""
        if self.P is self.dag:
            self.run[what] = value

    def gather(self):
        """Where one goes, all go: the others are set down where self.P is."""
        P = self.P
        for p in self.players + self.globes:
            if p is not P:
                p.x, p.y = P.x, P.y + P.h - p.h
                p.vx, p.vy, p.on, p.face, p.hidden = 0.0, P.vy, P.on, P.face, P.hidden
                p.climb, p.pound, p.riding, p.coyote, p.jump_buffer = False, 0, None, 0, 0
                p.inv = max(p.inv, P.inv)

    def coast(self, p, hop=False):
        """Nobody is steering: he slows down, and comes to rest on whatever is under him."""
        p.vx *= 0.8
        p.vy = min(p.vy + 0.6, 5.5)
        if hop and p.on:
            p.vy = -5
        p.x += p.vx
        self.collide_x(p)
        bottom = p.y + p.h
        p.y += p.vy
        self.collide_y(p)
        self.land_on_platforms(p, bottom)

    def new_player(self, tx, size, form=None):
        if form is None:
            form = self.run.setdefault('form', '')
            if (size, form) not in ((2, 'cloak'), (2, 'horns'), (0, 'mouse')):
                form = self.run['form'] = ''
        h = 21 if size else MOUSE_H if form == 'mouse' else 14
        return Body(tx * T + 2, 13 * T - h, 12, h, face=1, size=size, inv=0, anim=0.0, skid=False, freeze=0,
                    hidden=False, star=0, crouch=False, climb=False, unclimb=0, pound=0, squash=0.0, tilt=0.0,
                    form=form, glide=False, charge=0, charge_rest=0, air_charge=False, wall=0, last_wall=0, wall_lock=0,
                    tuck=False, spin=0, spun=0, goat=False, bite=0, hopped=False,
                    carry=None,         # the shell he is carrying
                    riding=None,        # what he is standing on, if it moves
                    combo=0, star_chain=0,      # enemies stomped without landing, and knocked out by this Selbu star
                    coyote=0, jump_buffer=0,    # frames a late jump, and an early one, still count for
                    mount=None, held=None,      # the surprise that has him on its back, or in its hand
                    load=None, lifted=None, flung=0,   # who he holds overhead, who holds him, and frames of flight
                    pole=0,             # second at the flag: sliding down, then on the way home
                    globe=0, away=0,    # frames in a snow globe, and off the screen
                    inp=Input(),        # what he is pressing (Dag's own is handed to step)
                    down_was=False, up_was=False)       # held last frame (a pound and a door need a fresh press)

    def sfx(self, name):
        self.events.append(('sfx', name))

    def feel(self, what):
        """Something worth feeling: the scene may hold the picture for a moment, or shake the pad."""
        self.events.append(('feel', what) if self.P is self.dag else ('feel', what, 'guest'))

    def solid_at(self, tx, ty):
        if ty < 0 or ty >= ROWS:
            return False
        if tx < 0 or tx >= self.L.len:
            return True
        return self.rows[ty][tx] in SOLID

    def mouse_solid(self, tx, ty):
        """What stops a mouse: everything but a mouse hole."""
        return self.solid_at(tx, ty) and not (0 <= tx < self.L.len and self.rows[ty][tx] == 'Q')

    def stops(self, e):
        return self.mouse_solid if getattr(e, 'form', '') == 'mouse' else self.solid_at

    def collide_x(self, e):
        # on a slope the ground beside his feet is higher, and no wall
        t0, t1 = int(e.y // T), int((e.y + e.h - (9 if e.slope else 1)) // T)
        solid = self.stops(e)
        if e.vx > 0:
            c = int((e.x + e.w - 0.01) // T)
            for r in range(t0, t1 + 1):
                if solid(c, r):
                    e.x = c * T - e.w
                    return 1
        elif e.vx < 0:
            c = int(e.x // T)
            for r in range(t0, t1 + 1):
                if solid(c, r):
                    e.x = (c + 1) * T
                    return -1
        return self.wall_beside(e) if self.walls else 0

    def collide_y(self, e):
        """Stops e against tiles above or below; returns the tile (tx, ty) its head hit, if any."""
        left, right = int(e.x // T), int((e.x + e.w - 0.01) // T)
        was_on, e.on = e.on, False
        if self.slopes and self.settle(e, was_on):
            return None
        solid = self.stops(e)
        if e.vy > 0:
            rr = int((e.y + e.h - 0.01) // T)
            for c in range(left, right + 1):
                if solid(c, rr):
                    e.y = rr * T - e.h
                    e.vy = 0
                    e.on = True
                    return None
        elif e.vy < 0:
            rr = int(e.y // T)
            hits = [c for c in range(left, right + 1) if solid(c, rr)]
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
        self.gems_got += 1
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
        """Make Dag's box h tall (and the goat under him as well), keeping his feet where they are."""
        p = self.P
        h += GOAT_UP if p.goat else 0
        p.y += p.h - h
        p.h = h

    def set_size(self, n):
        p = self.P
        if p.goat and n and not self.headroom(p, 21 + GOAT_UP):
            self.get_off()          # no room to grow up there
        if n == 0:
            p.crouch = False
        elif p.size == 0 and not self.headroom(p, 21):
            p.crouch = True         # no room to stand up big here, so he grows crouching
        self.set_height(14 if n == 0 or p.crouch else 21)
        p.size = n
        p.form = ''
        self.keep('form', '')
        self.keep('size', n)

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
            if inp.down and p.on and p.size > 0 and not p.goat:
                p.crouch = True
                self.set_height(14)
        elif not (inp.down and p.size > 0) and self.headroom(p, 21):
            p.crouch = False
            self.set_height(21)

    # ---------- blocks ----------
    def bump_tile(self, tx, ty, strong=False):
        """Something hit this tile hard: Dag's head, a pound or a shell. Bricks break if Dag is
        big, or if the blow is `strong` (a shell)."""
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
            self.box_items(tx, ty, ['crystal' if p.size else 'berry' for p in self.players])
        elif c in FORM_BOX:
            rows[ty][tx] = 'U'
            self.box_items(tx, ty, [FORM_BOX[c]] * len(self.players))
        elif c in 'LH':
            rows[ty][tx] = 'U'
            self.items.append(Body(tx * T + 1, ty * T + 1, 14, 14, type='life', rise=16))
            self.sfx('appear')
        elif c == 'N':
            rows[ty][tx] = 'U'
            self.items.append(Body(tx * T + 1, ty * T + 1, 14, 14, type='star', rise=16))
            self.sfx('appear')
        elif c == 'V':
            rows[ty][tx] = 'U'
            self.vines.append(Body(tx * T + 4, ty * T, 8, 0, top=ty * T, bottom=ty * T, grow=True))
            self.sfx('vine')
        elif c == '!':
            rows[ty][tx] = 'U'
            self.beat_drum(tx, ty)
        elif c == '%':
            self.dig(tx, ty)
            return
        elif c == 'B':
            if self.P.size > 0 or strong:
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
            if self.hittable(e) and e.x + e.w > tx * T and e.x < tx * T + T and abs(e.y + e.h - ty * T) < 4:
                self.flip_kill(e)
        for it in self.items:
            if it.rise <= 0 and it.x + it.w > tx * T and it.x < tx * T + T and abs(it.y + it.h - ty * T) < 4:
                it.vy = -4
                it.vx = -1 if it.x + it.w / 2 < tx * T + 8 else 1
        if ty > 0 and rows[ty - 1][tx] == 'C':
            rows[ty - 1][tx] = ' '
            self.coin_pop(tx, ty - 1)

    def dig(self, tx, ty):
        """Burst a snowdrift: anyone can, whatever his size."""
        self.rows[ty][tx] = ' '
        self.sfx('crunch')
        for dx, vx in ((3, -1.4), (8, 0.0), (13, 1.4)):
            self.parts.append(Body(tx * T + dx, ty * T + 8, 0, 0, k='puff', vx=vx, vy=-1.5, t=10))
        if ty > 0 and self.rows[ty - 1][tx] == 'C':
            self.rows[ty - 1][tx] = ' '
            self.coin_pop(tx, ty - 1)

    @staticmethod
    def item(x, y, kind):
        return Body(x, y, 14, 14, type=kind, rise=16)

    def open_stash(self, tx, ty):
        """A stamp on a stash: the crack splits and a power-up climbs out of the ground."""
        self.rows[ty][tx] = 'G'
        self.box_items(tx, ty, ['crystal' if p.size else 'berry' for p in self.players])
        self.burst(tx * T + 8, ty * T)

    ICE_HOLDS = 45          # frames thin ice bears weight before it gives way

    def update_thin_ice(self):
        """Thin ice under Dag cracks while he stands on it, and then breaks."""
        P = self.P
        if not P.on or self.P.riding:
            return
        ty = int((P.y + P.h + 1) // T)
        if not 0 <= ty < ROWS:
            return
        for tx in {int(P.x // T), int((P.x + P.w - 0.01) // T)}:
            if 0 <= tx < self.L.len and self.rows[ty][tx] == '~':
                t = self.cracks[(tx, ty)] = self.cracks.get((tx, ty), 0) + 1
                if t in (1, self.ICE_HOLDS // 2):
                    self.sfx('crack')
                if t >= self.ICE_HOLDS:
                    self.rows[ty][tx] = ' '
                    del self.cracks[(tx, ty)]
                    self.sfx('break')
                    for dx, dy, vx, vy in ((0, 0, -1, -2), (8, 0, 1, -2), (4, 6, 0, -1)):
                        self.parts.append(Body(tx * T + dx, ty * T + dy, 0, 0, k='debris', vx=vx, vy=vy, t=60))

    def coin_pop(self, tx, ty):
        self.parts.append(Body(tx * T + 4, ty * T - 8, 0, 0, k='gem', vy=-5, t=28))
        self.add_gem()

    # ---------- harm ----------
    def flip_kill(self, e, pts=200):
        e.state = 'flip'
        e.vy = -3.5
        e.vx = -1 if e.x < self.P.x else 1
        self.sfx('kick')
        self.burst(e.x + e.w / 2, e.y + e.h / 2)
        self.feel('knock')
        if pts:
            self.add_score(pts, e.x, e.y)

    def burst(self, x, y):
        """A flash of spikes where something was hit."""
        self.parts.append(Body(x, y, 0, 0, k='hit', t=12, a=self.frame * 0.7))

    def hurt(self):
        p = self.P
        if p.inv > 0 or p.star > 0 or self.state != 'play' or self.P.mount or self.P.held:
            return
        self.drop_shell()
        if p.goat:
            self.frighten()
            return
        if p.form == 'mouse':
            if self.can_grow():
                self.set_size(0)        # back to his own size
            p.inv = 120
            self.sfx('hurt')
            self.feel('hurt')
        elif p.size > 0:
            # one step down: snowball Dag becomes big Dag, big Dag becomes small Dag
            self.set_size(p.size - 1)
            p.inv = 120
            self.sfx('hurt')
            self.feel('hurt')
        else:
            self.kill(False)

    def kill(self, pit, everyone=False):
        p = self.P
        if self.state == 'flag':
            self.fell_in_race(p)
            return
        if len(self.players) > 1 and not everyone:
            self.set_size(0)            # the other one is still up: into a globe
            self.feel('hurt')
            self.globe(p)
            return
        self.main = p
        self.state = 'dying'
        self.drop_shell()
        p.pound = 0
        if self.goat_welcome():     # (from a giant's door, he is still waiting outside)
            p.goat = self.run['goat'] = False
        self.run['size'] = 0
        p.form = self.run['form'] = ''
        p.glide, p.charge, p.wall, p.spin = False, 0, 0, 0
        p.crouch = False
        p.climb = False
        self.set_height(14)
        p.size = 0
        p.star = 0
        self.warping = False
        p.mount = p.held = None
        self.trans, self.trans_t = None, 0      # out of time mid-hatch: no fade left behind
        p.vx = 0
        p.vy = 0 if pit else -6.5
        p.freeze = 999 if pit else 30
        self.die_t = 110 if pit else 170
        self.sfx('die')
        self.feel('die')

    def left_ground(self):
        """Dag was thrown into the air (a bounce, a spring): no late jump from the ground he
        was on before, and no remembered press."""
        self.P.coyote = self.P.jump_buffer = 0

    def bounce(self, inp, x=None, y=None):
        """Dag bounces off something he stomped; each stomp before he lands is worth more."""
        self.P.vy = -6.4 if inp.jump else -4
        self.P.squash = -0.12
        self.feel('stomp')
        self.burst(self.P.x + self.P.w / 2, self.P.y + self.P.h)
        self.left_ground()
        self.award(STOMP_POINTS, self.P.combo, x, y)
        self.P.combo += 1

    # ---------- the outer realms' tricks ----------
    def surface(self):
        """Where the top of the water is, in game units from the top (None on dry land). The tide
        starts low."""
        L = self.L
        if L.water is None:
            return None
        return (L.water + self.drain - self.risen - L.tide * (1 - math.cos(self.frame * TAU / TIDE_TIME)) / 2) * T

    @property
    def slow(self):
        """Played the relaxed way, giants and what they throw skip every fourth frame."""
        return self.easy and self.frame % 4 == 0

    def belt(self, e):
        """How far a conveyor belt carries this body this frame, if it stands on one."""
        if not e.on:
            return 0.0
        ty = int((e.y + e.h + 0.5) // T)
        tx = int((e.x + e.w / 2) // T)
        if not (0 <= ty < ROWS and 0 <= tx < self.L.len):
            return 0.0
        d = {'>': 1, '<': -1}.get(self.rows[ty][tx], 0)
        return d * BELT * (-1 if self.switch_t else 1)

    def carry_along(self, e):
        """Move a body with the belt under it, up to any wall."""
        push = self.belt(e)
        if push:
            vx, e.vx = e.vx, push
            e.x += push
            self.collide_x(e)
            e.vx = vx

    def bolt_foot(self, x):
        """Where lightning coming down at x stops: the first solid tile, or the water."""
        tx = int(x // T)
        water = self.surface()
        for ty in range(ROWS):
            if self.solid_at(tx, ty):
                return ty * T
            if water is not None and (ty + 1) * T > water and not (self.L.shore and tx >= self.L.shore):
                return water
        return H

    def update_storm(self):
        """Lightning: the air crackles over the spot where Dag is, and a moment later the bolt
        comes down there. Anything solid overhead is shelter."""
        if not self.bolt_t:
            if self.L.storm and self.frame % BOLT_EVERY == 0:
                P = self.players[self.frame // BOLT_EVERY % len(self.players)]      # each in turn
                self.bolt_x, self.bolt_t = P.x + P.w / 2, BOLT_WARN + BOLT_LAST
                self.sfx('crackle')
            return
        self.bolt_t -= 1
        if self.bolt_t == BOLT_LAST:
            self.sfx('thunder')
            self.feel('thunder')
            self.shake = max(self.shake, 12)
        if 0 < self.bolt_t <= BOLT_LAST:
            strike = Body(self.bolt_x - 7, -64, 14, self.bolt_foot(self.bolt_x) + 64)
            for P in self.each():
                if P.overlaps(strike):
                    self.hurt()
            for e in self.enemies:
                if e.type == 'sheep' and e.overlaps(strike):
                    e.t = SHEEP_CYCLE - SHEEP_SPARKS        # struck, it crackles all the more
                elif self.hittable(e) and e.type != 'jelly' and e.overlaps(strike):
                    self.flip_kill(e)

    # ---------- Dag ----------
    def on_ice(self, e):
        ty = int((e.y + e.h) // T)
        if ty < 0 or ty >= ROWS:
            return False
        left, right = int(e.x // T), int((e.x + e.w - 0.01) // T)
        row = self.rows[ty]
        return (0 <= left < self.L.len and row[left] == 'I') or (0 <= right < self.L.len and row[right] == 'I')

    def plough(self, p, vx):
        """Running into a snowdrift digs through it. True if what stopped him was only drift."""
        c = int((p.x + p.w + 1) // T) if vx > 0 else int((p.x - 1) // T)
        rows = range(int(p.y // T), int((p.y + p.h - 1) // T) + 1)
        walls = [r for r in rows if self.solid_at(c, r)]
        if not walls or any(not 0 <= c < self.L.len or self.rows[r][c] != '%' for r in walls):
            return False
        for r in walls:
            self.dig(c, r)
        return True

    def gust(self):
        """The wind's push this frame: it blows in gusts, calm, then stronger, then calm."""
        if not self.L.wind:
            return 0.0
        return self.L.wind * max(0.0, math.sin(self.frame * TAU / 300))

    def pulled(self, p):
        """How the Kraken drags this player towards its mouth."""
        if self.pull and len(self.players) > 1:
            b = self.boss
            return abs(self.pull) * sign(b.x + b.w / 2 - p.x - p.w / 2)
        return self.pull

    def update_player(self, inp):
        p = self.P
        run = inp.run
        mx = 2.7 if run else 1.6
        slip = p.on and self.on_ice(p)
        acc = (0.04 if slip else 0.11 if run else 0.08) if p.on else 0.07
        down_pressed = inp.down and not p.down_was
        p.down_was = inp.down
        if self.state == 'play' and (self.try_hatch(p, inp) or self.try_pipe(p, inp) or self.try_door(p, inp)):
            return
        if self.update_climb(p, inp):
            self.player_tail(p)
            return
        wet = self.in_water(p)
        if not (self.L.skis or self.L.cart) and self.update_pound(p, inp, down_pressed, wet):
            p.glide, p.charge, p.wall = False, 0, 0
            return
        if wet:
            mx, acc, slip = SWIM_MAX, 0.05, False
            if p.crouch and self.headroom(p, 21):
                p.crouch = False
                self.set_height(21)
        else:
            self.update_crouch(p, inp)
        d = (1 if inp.right else 0) - (1 if inp.left else 0)
        if p.wall_lock > 0:             # just off a wall: the jump carries him
            p.wall_lock -= 1
            d = 0 if not p.on else d
        if p.crouch and p.on:
            mx = CRAWL                  # crouched, he slides on, or crawls slowly
        p.skid = False
        charging = not wet and self.update_charge(p, inp)
        if charging or p.wall_lock:
            pass
        elif self.L.cart:
            self.update_cart(p, d)
        elif self.L.skis and not wet:
            self.update_skis(p, inp, d)
        elif d:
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
        if p.goat:
            self.ride_goat(p, inp, wet)
        # forgiving jumps: a press just before landing is remembered, and a jump just after
        # running off a ledge still counts
        if wet:
            # swimming: every press is a stroke, and Dag sinks slowly between them
            self.left_ground()
            if inp.jump_pressed:
                at_surface = p.y + p.h / 2 - self.surface() < 10
                p.vy = SURFACE_HOP if at_surface else STROKE
                p.on = False
                p.riding = None
                self.sfx('jump' if at_surface else 'stroke')
            elif p.vy < STROKE:
                p.vy += 0.3                     # the water slows a fast rise (a spring, a hop)
            p.vy = min(p.vy + 0.08, 1.3)
            if self.frame % 50 == 0:
                self.parts.append(Body(p.x + p.w / 2 + p.face * 3, p.y + 4, 0, 0, k='bubble', vy=-0.5,
                                       vx=0.0, t=70 + self.rand.randrange(30)))
        else:
            if p.on:
                p.coyote = COYOTE
            elif p.coyote > 0:
                p.coyote -= 1
            if inp.jump_pressed:
                p.jump_buffer = JUMP_BUFFER
            elif p.jump_buffer > 0:
                p.jump_buffer -= 1
            if p.jump_buffer and (p.on or p.coyote):
                p.vy = -(5.4 + min(abs(p.vx), 3.2) * 0.25)
                p.slope = 0
                p.on = False
                p.coyote = p.jump_buffer = 0
                p.riding = None
                p.squash = 0.2
                self.sfx('jump')
            g = self.L.gravity * (0.8 if p.form == 'mouse' else 1)
            if not (charging and not p.on):
                p.vy += (0.22 if (inp.jump and p.vy < 0) else 0.6) * g
            p.vy = min(p.vy, 5.5 * math.sqrt(g))
            self.update_wall(p, inp, d)
            self.update_glide(p, inp)
        if self.state == 'play':
            self.throw_snowball(p, inp)
        # ride a moving platform
        if p.riding:
            p.x += p.riding.dx
            p.y += p.riding.dy
        old_vx = p.vx
        p.vx += self.gust() + self.belt(p) + self.pulled(p) + (self.L.current if wet else 0)
        p.x += p.vx
        if self.collide_x(p):
            if abs(old_vx) > 2.2 and self.plough(p, old_vx):
                old_vx *= 0.75          # through the snow, a little slower
            elif p.charge:
                old_vx = old_vx if self.ram_wall(p) else p.vx
            elif self.L.cart:
                self.cart_crash(p)
                old_vx = p.vx
            else:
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
        was_on, fall, was_slope = p.on, p.vy, p.slope
        p.y += p.vy
        if p.vy < 0:
            self.find_hidden_box(p, bottom_before - p.h)
        hit = self.collide_y(p)
        if hit:
            self.bump_tile(*hit)
        self.land_on_platforms(p, bottom_before)
        self.land_on_springs(p, bottom_before, inp)
        self.land_on_switches(p, bottom_before)
        if not wet:
            self.land_on_music(p, inp)
        self.run_on_water(p)
        if self.L.skis:
            if was_slope > 0 and not p.on and fall >= 0 and p.vx > 1.5:
                p.vy = -p.vx * 0.85         # off the lip of a jump
                self.sfx('swoop')
            self.update_spin(p, inp, p.on and not was_on)
        if p.on:
            p.combo = 0
            if not was_on and fall > 2:
                p.squash = -min(0.24, fall * 0.045)
            if not wet:
                # dust: kicked up by a hard landing, or a skid (only drawn at higher detail)
                if not was_on and fall > 3.5:
                    for d in (-1, 1):
                        self.parts.append(Body(p.x + p.w / 2 + d * 4, p.y + p.h - 2, 0, 0, k='dust', vx=d * 0.7, vy=-0.25, t=20))
                elif p.skid and self.frame % 5 == 0:
                    self.parts.append(Body(p.x + p.w / 2 - p.face * 4, p.y + p.h - 2, 0, 0, k='dust', vx=-p.face * 0.5, vy=-0.3, t=16))
        if self.state == 'play' and self.at_door(p):
            self.trans, self.trans_t = 'dark', 0
            self.sfx('door')
            return
        self.player_tail(p)

    def throw_snowball(self, p, inp):
        if p.size == 2 and not p.form and not self.L.skis and not p.goat and inp.run_pressed and sum(f.by is p for f in self.snowballs) < 2 and not p.crouch:
            ball = Body(p.x + p.w if p.face > 0 else p.x - 6, p.y + 5, 6, 6, t=0, bounces=0, by=p)
            ball.vx, ball.vy = p.face * 3.4, 1.0
            self.snowballs.append(ball)
            self.sfx('snowball')

    def player_tail(self, p):
        """What happens to Dag whatever he is doing: picking things up, timers, the pit, the
        checkpoint and the flag."""
        if self.walls:
            self.meet_walls(p)
            if self.state != 'play':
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
                self.P.star_chain = 0
        if (p.charge or abs(p.vx) > 4.3) and self.frame % 2 == 0:
            self.parts.append(Body(p.x - p.face * 6, p.y + 2 + self.rand.random() * p.h, 0, 0, k='streak', vx=p.vx * 0.5, t=10))
        p.anim += abs(p.vx) * 0.12
        p.squash = 0.0 if abs(p.squash) < 0.02 else p.squash * 0.84
        # swimming, he leans the way he goes: less on the way up, and upright when he only sinks
        lean = 0.0
        if not p.on and self.in_water(p):
            lean = SWIM_LEAN * max(-1.0, min(1.0, p.vx / SWIM_MAX)) * (1 - 0.5 * max(0.0, min(1.0, p.vy / STROKE)))
        p.tilt += (lean - p.tilt) * 0.1
        if not lean and abs(p.tilt) < 1:
            p.tilt = 0.0
        if self.storeys and not p.lifted:
            if p.y > H + 2 and self.storey:
                self.change_storey(-1)
            elif p.y + p.h < -2 and self.storey < len(self.storeys) - 1:
                if self.ground_above(p):
                    p.y, p.vy = -p.h - 2, max(p.vy, 0)      # no way up here: the floor above has ground
                else:
                    self.change_storey(1)
        if p.y > H + 8:
            self.kill(True)
            return
        if not self.checkpoint and self.L.checkpoint and (p.x < self.L.checkpoint * T if self.L.backwards else p.x > self.L.checkpoint * T):
            self.checkpoint = True
            self.sfx('checkpoint')
            if p.size == 0 and p.form != 'mouse':
                # passing the checkpoint gives small Dag his strength back
                self.set_size(1)
                self.sfx('power')
                self.parts.append(Body(p.x + p.w / 2, p.y + 4, 0, 0, k='sparkle', t=24))
            self.events.append(('checkpoint',))
        if self.L.flag and self.state == 'play' and (p.x <= self.L.flag * T + 9 if self.L.backwards else p.x + p.w >= self.L.flag * T + 7):
            self.start_flag()

    # ---------- the ground pound ----------
    def update_pound(self, p, inp, pressed, wet):
        """Down in mid-air: Dag hangs for a moment, then drops like a stone. Big Dag smashes
        straight through bricks; boxes are opened from above; the thump flips hedgehogs. True
        while he is pounding. p.pound counts the hang down to 1, and stays 1 while he drops."""
        if p.goat:
            p.pound = 0
            return False
        if p.pound and (wet or p.vy < 0):
            p.pound = 0                 # splashed in, or bounced off something
        if not p.pound:
            near = any(self.solid_at(int(x // T), int((p.y + p.h + 10) // T)) for x in (p.x, p.x + p.w - 0.01))
            if not pressed or p.on or wet or p.unclimb or near:
                return False            # (too close to the ground is just an early crouch)
            p.pound = POUND_HANG
            self.left_ground()
            self.P.riding = None
            self.sfx('swoop')
        p.vx, p.skid = 0.0, False
        if p.pound > 1:
            p.pound -= 1
            p.vy = 0.0
            self.player_tail(p)
            return True
        p.x = max(self.cam if self.gate else 0, min(p.x, self.L.len * T - p.w))     # never off the map
        p.vy = POUND_SPEED
        bottom = p.y + p.h
        p.y += p.vy
        ty = int((p.y + p.h - 0.01) // T)
        hits = [c for c in range(int(p.x // T), int((p.x + p.w - 0.01) // T) + 1) if self.solid_at(c, ty)]
        if hits and all(self.rows[ty][c] == '%' or self.rows[ty][c] == 'B' and p.size > 0 for c in hits):
            for c in hits:
                self.bump_tile(c, ty)   # through the bricks and drifts, and on down
            hits = []
        if hits:
            self.collide_y(p)
        self.land_on_platforms(p, bottom)
        self.land_on_springs(p, bottom, inp)
        self.land_on_switches(p, bottom)
        if p.on:
            p.pound = 0
            self.P.combo = 0
            self.pound_landed(p, hits, ty)
        self.player_tail(p)
        return True

    def pound_landed(self, p, hits, ty):
        self.sfx('thud')
        self.feel('pound')
        p.squash = -0.3
        self.shake = max(self.shake, 8)
        self.parts.append(Body(p.x + p.w / 2, p.y + p.h, 0, 0, k='ring', t=16))
        for d in (-1, 1):
            self.parts.append(Body(p.x + p.w / 2 + d * 5, p.y + p.h - 2, 0, 0, k='dust', vx=d * 1.2, vy=-0.3, t=20))
        if hits:
            mid = int((p.x + p.w / 2) // T)
            c = mid if mid in hits else hits[0]
            if self.rows[ty][c] in '?MPLNVB123!':
                self.bump_tile(c, ty)
            for c in hits:
                if self.rows[ty][c] == 'W':
                    self.open_stash(c, ty)
        self.pound_posts(p)
        feet = p.y + p.h
        for e in self.enemies:
            if e.type in ('hedgehog', 'urchin') and self.hittable(e) and e.on and abs(e.y + e.h - feet) < 6 \
                    and abs(e.x + e.w / 2 - p.x - p.w / 2) < POUND_REACH:
                self.flip_kill(e)

    # ---------- carrying a shell ----------
    def pick_up(self, e):
        e.state, e.t, e.lobbed = 'carried', SHELL_TIME, False
        e.vx = e.vy = 0.0
        self.P.carry = e
        self.hold_shell(e)
        self.sfx('pat')

    def hold_shell(self, e, gap=-3):
        """Put the shell in Dag's hands, or (gap=1) down beside him, never inside a wall."""
        P = self.P
        e.y = P.y + P.h - e.h - (4 if P.h > 14 and gap < 0 else 0)
        e.x = P.x + P.w + gap if P.face > 0 else P.x - e.w - gap
        edge = e.x + e.w - 0.01 if P.face > 0 else e.x
        c = int(edge // T)
        if any(self.solid_at(c, r) for r in range(int(e.y // T), int((e.y + e.h - 1) // T) + 1)):
            e.x = c * T - e.w if P.face > 0 else (c + 1) * T

    def drop_shell(self, grace=20):
        """Let go of the shell (or the other player) where it is, without throwing it."""
        self.part(self.P)
        e, self.P.carry = self.P.carry, None
        if e and e.state == 'carried':
            e.state, e.t, e.grace = 'shell', SHELL_TIME, grace

    def update_carry(self, inp):
        """The shell in Dag's hands goes where he goes. Letting go of B throws it (with Up held,
        straight up; with Down held, it is set down)."""
        e, P = self.P.carry, self.P
        if not e:
            return
        if e.dead or e.state != 'carried':
            self.P.carry = None
            return
        if self.trans or P.climb or self.in_water(P) or self.state != 'play':
            self.drop_shell()
            return
        e.t -= 1
        if e.t <= 0:
            # it woke up in his hands: it nips him and walks off
            self.P.carry = None
            e.state, e.grace, e.vx = 'walk', 0, 0.5 * P.face * self.pace
            self.hurt()
            return
        self.hold_shell(e)
        for o in self.enemies:
            if o is not e and self.hittable(o) and e.overlaps(o):
                if e.type == 'keg':
                    self.blow(e)
                    return
                self.flip_kill(o)
                self.flip_kill(e, 0)
                self.P.carry = None
                return
        if inp.run:
            return
        if inp.down and P.on:
            self.hold_shell(e, gap=1)
            self.drop_shell()
            return
        self.P.carry = None
        e.state, e.chain, e.grace = 'kicked', 0, 14
        if inp.up:
            self.hold_shell(e, gap=1)       # clear of him, so it can land at his feet
            e.vx, e.vy, e.lobbed = P.vx * 0.3, -7.5, True
        else:
            e.vx, e.vy = 3.6 * P.face, 0.0
        self.sfx('kick')

    def shell_hit(self, e, side):
        """A sliding shell ran into a wall: it breaks bricks and opens boxes."""
        if e.type == 'keg':
            self.blow(e)
            return
        c = int((e.x + e.w + 1) // T) if side > 0 else int((e.x - 1) // T)
        self.bump_tile(c, int((e.y + e.h / 2) // T), strong=True)

    # ---------- the lunchbox ----------
    def store(self, n, x, y):
        """Keep a power-up Dag doesn't need in his lunchbox; a better one already there stays."""
        if RANK[n] > RANK[self.run.get('reserve', 0)]:
            self.run['reserve'] = n
            self.parts.append(Body(x, y, 0, 0, k='txt', vy=-0.6, t=60, text='PACKED'))

    def reserve_useful(self):
        """Would what is in the lunchbox do Dag any good right now?"""
        n = self.run.get('reserve', 0)
        if self.state != 'play' or self.trans:
            return False
        return n == 3 or n in (4, 5) and self.worn() != n or 0 < n < 3 and self.P.size < n and self.can_grow()

    def use_reserve(self):
        """Eat what is in the lunchbox. Returns whether it was any use."""
        if not self.reserve_useful():
            return False
        n, self.run['reserve'] = self.run['reserve'], 0
        P = self.P
        if n == 3:
            P.star, self.P.star_chain = STAR_TIME, 0
        elif n > 3:
            self.set_form(RESERVE[n])
        else:
            self.set_size(n)
        self.sfx('power')
        self.parts.append(Body(P.x + P.w / 2, P.y + 4, 0, 0, k='sparkle', t=24))
        return True

    # ---------- troll switches ----------
    def land_on_switches(self, p, bottom_before):
        if p.vy < 0 or self.switch_t:
            return
        for s in self.switches:
            if p.x + p.w > s.x and p.x < s.x + s.w and bottom_before <= s.y + 4 and p.y + p.h >= s.y:
                p.y = s.y - p.h
                p.vy = -3.0
                p.on = False
                p.pound = 0
                self.P.riding = None
                self.left_ground()
                self.switch_t = SWITCH_TIME
                self.swap_bricks()
                self.shake = max(self.shake, 10)
                self.sfx('switch')
                return

    def swap_bricks(self):
        """The trolls' trick: every plain brick becomes a gem and every gem a brick."""
        for ty, row in enumerate(self.rows):
            for tx, c in enumerate(row):
                if c == 'B':
                    row[tx] = 'C'
                elif c == 'C':
                    cell = Body(tx * T, ty * T, T, T)
                    if any(p.overlaps(cell) for p in self.players):
                        row[tx] = ' '           # never wall Dag in
                        continue
                    row[tx] = 'B'
                    for e in self.enemies:
                        if self.hittable(e) and e.type != 'fish' and e.overlaps(cell):
                            self.flip_kill(e)

    def end_switch(self):
        if self.switch_t:
            self.switch_t = 0
            self.swap_bricks()

    def update_switch(self):
        if self.switch_t:
            if self.switch_t <= 180 and self.switch_t % 30 == 0:
                self.sfx('tick')
            if self.switch_t == 1:
                self.end_switch()       # and the switch pops up again
                self.sfx('appear')
            else:
                self.switch_t -= 1

    # ---------- vines ----------
    def vine_at(self, p):
        for v in self.vines:
            if v.x - 4 < p.x + p.w / 2 < v.x + v.w + 4 and p.y < v.bottom and p.y + p.h > v.top:
                return v
        return None

    def update_climb(self, p, inp):
        """Climbing a vine: Up or Down grabs it; a jump lets go. True while he is on it."""
        if p.unclimb > 0:
            p.unclimb -= 1          # just let go: don't grab the vine again straight away
        v = self.vine_at(p)
        if not v or self.in_water(p):
            p.climb = False
            return False
        if not p.climb:
            if p.unclimb or not (inp.up or (inp.down and not p.on)):
                return False
            p.climb = True
            self.get_off()          # goats climb most things, but not vines
            if p.crouch and self.headroom(p, 21):
                p.crouch = False
                self.set_height(21)
        self.left_ground()
        self.P.riding = None
        if inp.left:
            p.face = -1
        elif inp.right:
            p.face = 1
        if inp.jump_pressed and not inp.up or inp.a_pressed:
            # let go with a jump, pushed a little the way he faces if he leans that way
            p.climb = False
            p.unclimb = 20
            p.vy = -4.6
            p.vx = 1.4 * p.face if (inp.left or inp.right) else 0.0
            p.on = False
            self.sfx('jump')
            return False
        p.vx = 0.0
        p.x += (v.x + v.w / 2 - p.w / 2 - p.x) * 0.5          # hug the vine
        p.vy = ((1 if inp.down else 0) - (1 if inp.up else 0)) * CLIMB
        p.y += p.vy
        p.anim += abs(p.vy) * 0.12
        p.on = False
        if p.y + p.h >= v.bottom:
            # at the foot of the vine: standing on the box it grew from
            p.y = v.bottom - p.h
            if inp.down:
                p.climb = False
                p.on = True
                p.vy = 0.0
                return False
        top = v.top - p.h / 2
        if p.y < top:
            p.y = top
            if v.top <= 0 and self.sky and self.area == 'main' and not v.grow:
                self.trans, self.trans_t = 'climb', 0
                self.sfx('hatch')
        return True

    def update_vines(self):
        for v in self.vines:
            if v.grow:
                v.top = max(0, v.top - 2)
                v.grow = v.top > 0
            v.y, v.h = v.top, v.bottom - v.top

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
                self.P.riding = None
                self.left_ground()
                s.t = 14
                self.sfx('spring')
                return

    def land_on_platforms(self, p, bottom_before):
        p.riding = None
        if p.vy < 0:
            return
        for pl in self.platforms:
            if getattr(pl, 'state', None) == 'gone':
                continue
            if p.x + p.w > pl.x and p.x < pl.x + pl.w and bottom_before <= pl.y + 1 and p.y + p.h >= pl.y:
                p.y = pl.y - p.h
                p.vy = 0
                p.on = True
                p.riding = pl
                return

    PLANK_BACK = 240    # frames before a fallen plank comes back
    ROPE_TOP = 3 * T    # a balance lift's rope snaps when a plank is hauled up to here (under the HUD)

    def update_platforms(self):
        for pl in self.platforms:
            if pl.axis in ('lift', 'wall'):
                continue                # a surprise moves it, or walls.py
            if pl.axis == 'fall':
                self.update_falling(pl)
                continue
            if pl.axis == 'pair':
                if pl.lead:
                    self.update_pair(pl)
                continue
            k = math.sin(self.frame * TAU / 240 + pl.phase) * 40
            nx, ny = (pl.ox + k, pl.oy) if pl.axis == 'x' else (pl.ox, pl.oy + k)
            pl.dx, pl.dy = nx - pl.x, ny - pl.y
            pl.x, pl.y = nx, ny

    def plank_fall(self, pl):
        pl.vy = min(pl.vy + 0.15, 4.0)
        pl.dy = pl.vy
        pl.y += pl.vy

    def home_clear(self, *planks):
        """Is Dag out of the way of these planks' home spots, so they can come back?"""
        return not any(p.overlaps(Body(pl.ox, pl.oy - 4, pl.w, pl.h + 4)) for pl in planks for p in self.players)

    def update_falling(self, pl):
        """A plank that drops soon after Dag lands on it, and later comes back."""
        pl.dx = pl.dy = 0.0
        if pl.state == 'still':
            if any(p.riding is pl for p in self.players):
                pl.state, pl.t = 'shake', 18
                self.sfx('creak')
        elif pl.state == 'shake':
            pl.t -= 1
            if pl.t <= 0:
                pl.state, pl.vy = 'fall', 0.0
        elif pl.state == 'fall':
            self.plank_fall(pl)
            if pl.y > H + 16:
                pl.state, pl.t = 'gone', self.PLANK_BACK
        elif pl.state == 'gone':
            pl.t -= 1
            if pl.t <= 0:
                if self.home_clear(pl):
                    pl.x, pl.y, pl.vy, pl.state = pl.ox, pl.oy, 0.0, 'still'
                else:
                    pl.t = 10

    def update_pair(self, a):
        """A balance lift: Dag's weight on one plank lowers it and hauls the other up. If a plank
        reaches the pulleys the rope snaps, and both fall (and come back later)."""
        b = a.mate
        a.dx = b.dx = 0.0
        if a.state == 'rope':
            load = sum((p.riding is a) - (p.riding is b) for p in self.players)
            if load:
                a.v = max(-1.5, min(1.5, a.v + 0.06 * load))
            else:
                a.v *= 0.9
                if abs(a.v) < 0.02:
                    a.v = 0.0
            a.dy, b.dy = a.v, -a.v
            a.y += a.v
            b.y -= a.v
            if min(a.y, b.y) <= self.ROPE_TOP:
                a.state = 'fall'
                a.vy = b.vy = 0.0
                self.sfx('snap')
        elif a.state == 'fall':
            self.plank_fall(a)
            self.plank_fall(b)
            if a.y > H + 16 and b.y > H + 16:
                a.state, a.t = 'gone', self.PLANK_BACK
        elif a.state == 'gone':
            a.t -= 1
            if a.t <= 0:
                if self.home_clear(a, b):
                    for pl in (a, b):
                        pl.x, pl.y, pl.vy = pl.ox, pl.oy, 0.0
                    a.v = 0.0
                    a.state = 'rope'
                else:
                    a.t = 10
        b.state = a.state

    # ---------- everything else ----------
    def meet(self, e, inp):
        """Whoever is touching this enemy finds out what that does, one after the other, until it
        has changed (stomped into a shell by one, it is not kicked by the next)."""
        for p in self.players:
            if self.state != 'play' or e.dead:
                return
            if p.overlaps(e):
                self.P = p
                was = e.state
                self.touch_enemy(e, self.buttons(inp))
                if e.state != was:
                    return

    def update_enemies(self, inp):
        for e in self.enemies:
            P = self.P = self.nearest(e)
            if not e.active:
                if self.cam - 24 < e.x + e.w and e.x < self.cam + W + 24:
                    e.active = True
                else:
                    continue
            if e.type == 'fish' and e.state == 'fly' and not self.cam - 64 < e.x < self.cam + W + 64:
                e.dead = True           # a fish that has flown off the screen is gone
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
            if e.state == 'carried':
                continue                # update_carry looks after it
            if e.state == 'flat':
                e.t -= 1
                if e.t <= 0:
                    e.dead = True
                continue
            if e.type == 'salmon':
                self.update_salmon(e)
                self.meet(e, inp)
                continue
            if e.type in ('fox', 'fish', 'gull', 'shade', 'garm') or e.type in FREE:
                getattr(self, 'update_' + e.type)(e)
                if e.state != 'hide':
                    self.meet(e, inp)
                continue
            if e.type == 'jelly':
                # bobs from where it was placed up to three tiles higher, and back
                e.t += 1
                e.y = e.oy - 24 * (1 - math.cos(e.t * TAU / 240))
                self.meet(e, inp)
                continue
            if e.type in WALKERS:
                self.prepare(e)
            elif e.type == 'thrower':
                self.prepare_thrower(e)
            e.vy = min(e.vy + 0.4 * self.L.gravity, 5)
            self.carry_along(e)
            e.x += e.vx
            side = self.collide_x(e)
            if side:
                e.vx = -e.vx
                if e.state == 'kicked' and self.cam - 16 < e.x < self.cam + W:
                    self.shell_hit(e, side)
            e.y += e.vy
            head = self.collide_y(e)
            if e.state == 'kicked':
                if head:
                    self.bump_tile(*head, strong=True)      # thrown up into something
                if e.on and getattr(e, 'lobbed', False):
                    e.lobbed = False
                    e.state, e.t, e.vx = 'shell', SHELL_TIME, 0.0      # it fell back down and lay still
            if getattr(e, 'wings', False) and e.on and e.state == 'walk':
                e.vy = -4.8             # a winged lemming hops along
            if e.y > H + 32:
                e.dead = True
            if e.grace > 0:
                e.grace -= 1
            if e.state == 'shell':
                e.t -= 1
                if e.t <= 0:
                    e.state = 'walk'
                    e.vx = (-0.5 if e.x > P.x else 0.5) * self.pace
            if e.state == 'kicked':
                for o in self.enemies:
                    if o is not e and self.hittable(o) and e.overlaps(o):
                        if e.type == 'keg':
                            self.blow(e)
                            break
                        self.flip_kill(o, 0)
                        self.award(SHELL_POINTS, e.chain, o.x, o.y)
                        e.chain += 1
                if self.boss and not e.dead and self.boss.vulnerable() and e.overlaps(self.boss):
                    self.boss.hit(self, 1)
                    e.dead = True
            self.meet(e, inp)
        self.P = self.main
        self.update_kegs()
        en = self.enemies
        for i, a in enumerate(en):
            if not a.active or a.state not in ('walk', 'shell'):
                continue
            for b in en[i + 1:]:
                if not b.active or b.state not in ('walk', 'shell') or not a.overlaps(b):
                    continue
                left, right = (a, b) if a.x < b.x else (b, a)
                if left.state == 'walk':            # a shell lies where it is
                    left.vx = -abs(left.vx)
                if right.state == 'walk':
                    right.vx = abs(right.vx)
        self.enemies = [e for e in en if not e.dead]

    def update_fox(self, e):
        """An arctic fox pops out of its den, looks round, and goes back down. It never comes
        out while Dag is right by the den, so he can always wait for his moment."""
        e.t -= self.pace
        top = e.den - e.h
        if e.state == 'hide':
            e.y = e.den
            if e.t <= 0:
                P = self.P
                if abs(P.x + P.w / 2 - (e.x + e.w / 2)) < 24:
                    e.t = 10
                else:
                    e.state, e.t = 'rise', FOX_RISE
        elif e.state == 'rise':
            e.y = e.den - e.h * min(1.0, 1 - e.t / FOX_RISE)
            if e.t <= 0:
                e.state, e.t, e.y = 'up', FOX_UP, top
        elif e.state == 'up':
            e.y = top
            if e.t <= 0:
                e.state, e.t = 'sink', FOX_RISE
        elif e.state == 'sink':
            e.y = top + e.h * min(1.0, 1 - e.t / FOX_RISE)
            if e.t <= 0:
                e.state, e.t, e.y = 'hide', FOX_DOWN, e.den

    def update_fish(self, e):
        """A dried cod from a cannon flies straight on, through anything."""
        e.x += e.vx

    def update_gull(self, e):
        """A herring gull follows Dag along the top of the screen, throwing sea urchins, until
        he nears the flag."""
        P = self.P
        if e.state == 'leave':
            e.y -= 1.2
            e.x += 0.6
            if e.y < -40:
                e.dead = True
            return
        if self.L.flag and (P.x - (self.L.flag - 12 * self.way) * T) * self.way > 0:
            e.state = 'leave'
            return
        target = P.x + P.w / 2 - e.w / 2 + math.sin(self.frame * TAU / 200) * 56
        sp = 2.4 * self.pace
        e.vx = max(-sp, min(sp, (target - e.x) * 0.05))
        e.x += e.vx
        e.y += (2 * T + math.sin(self.frame * 0.05) * 4 - e.y) * 0.1
        e.t -= self.pace
        if e.t <= 0:
            e.t = GULL_EVERY
            near = [o for o in self.enemies if o.type == 'urchin' and self.cam - 96 < o.x < self.cam + W + 96]
            if len(near) < 3:                   # urchins left far behind don't count
                d = 1 if P.x > e.x else -1
                self.enemies.append(Body(e.x + 1, e.y + e.h, 14, 14, type='urchin', vx=0.6 * d * self.pace, vy=-3.0,
                                         state='walk', active=True, t=0, grace=0, chain=0, wings=False))
                self.sfx('squawk')

    def update_cannons(self):
        """Cannons on screen fire a dried cod toward Dag every few seconds, but never at point
        blank (so he can always get past), and never more than two at a time."""
        for c in self.cannons:
            P = self.nearest(c)
            c.shots = [f for f in c.shots if not f.dead]
            if not self.cam - T < c.x < self.cam + W:
                continue
            c.t -= self.pace
            if c.t > 0:
                continue
            c.t = FISH_EVERY
            dx = P.x + P.w / 2 - (c.x + T / 2)
            if abs(dx) < 2.5 * T or len(c.shots) >= 2:
                continue
            d = 1 if dx > 0 else -1
            f = Body(c.x + (T if d > 0 else -14), c.y + 3, 14, 10, type='fish', state='fly', vx=1.3 * d * self.pace,
                     active=True, t=0, grace=0, chain=0)
            self.enemies.append(f)
            c.shots.append(f)
            self.sfx('boom')
            self.parts.append(Body(c.x + T / 2 + d * 10, c.y + 8, 0, 0, k='puff', t=10))

    def in_water(self, e):
        """Is the middle of this body under the water?"""
        L = self.L
        if L.water is None or (L.shore and e.x + e.w / 2 >= L.shore * T):
            return False
        return e.y + e.h / 2 > self.surface()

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
        if self.P.mount or self.P.held or e.type == 'garm' and e.state == 'free':
            return
        if P.star > 0:
            # nothing stands up to a Selbu star
            self.flip_kill(e, 0)
            self.award(STOMP_POINTS, self.P.star_chain, e.x, e.y)
            self.P.star_chain += 1
            return
        if (P.charge or P.flung or (self.L.skis and abs(P.vx) >= SKI_BASH) or (self.L.cart and e.type not in ('hedgehog', 'urchin'))) \
                and e.type != 'jelly' and self.hittable(e):
            self.flip_kill(e, 0)
            self.award(STOMP_POINTS, self.P.combo, e.x, e.y)
            self.P.combo += 1
            self.feel('stomp')
            return
        if e.type == 'jelly' or self.in_water(P):
            # nothing can be stomped under water, and a jellyfish stings from any side
            if e.state != 'kicked' or e.grace <= 0:
                self.hurt()
            return
        if stomp and P.pound and e.type not in ('fox', 'sheep', 'calf', 'eel', 'shade', 'garm'):
            # a ground pound goes straight through, spikes and all
            self.flip_kill(e, 0)
            self.award(STOMP_POINTS, self.P.combo, e.x, e.y)
            self.P.combo += 1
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
        if P.goat and stomp and e.type in ('hedgehog', 'urchin'):
            self.bounce(inp, e.x, e.y)      # spikes are nothing to his hooves
            self.flip_kill(e, 0)
            return
        if e.type in ('hedgehog', 'fox', 'urchin', 'eel', 'shade', 'garm'):
            self.hurt()                 # spiky, snapping or not of this world: never stomp these
            return
        if P.form == 'mouse' and stomp:
            P.vy = -4.4 if inp.jump else -3     # far too light to hurt anybody
            self.left_ground()
            self.sfx('pat')
            return
        if e.type in CREATURES:
            self.touch_creature(e, inp, stomp)
            return
        if e.type in ('fish', 'gull', 'thrower'):
            if stomp:
                self.bounce(inp, e.x, e.y)
                self.sfx('stomp')
                e.state, e.vx, e.vy = 'flip', 0, 0     # it tumbles out of the air
            else:
                self.hurt()
            return
        if e.state == 'walk':
            if stomp:
                self.bounce(inp, e.x, e.y)
                self.sfx('stomp')
                if getattr(e, 'wings', False):
                    e.wings = False             # the first stomp knocks its wings off
                    e.vy = 0
                elif e.type == 'lemming':
                    e.state = 'flat'
                    e.t = 30
                else:
                    e.state = 'shell'
                    e.vx = 0
                    e.t = SHELL_TIME
                    e.fuse = FUSE if e.type == 'keg' else 0
            else:
                self.hurt()
        elif e.state == 'shell':
            if e.grace > 0:
                return                  # just set down
            if inp.run and not stomp and not P.carry and not P.load and not P.lifted and not P.climb and not P.goat:
                self.pick_up(e)
                return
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
                e.t = SHELL_TIME
                self.bounce(inp)
                self.sfx('stomp')
            elif getattr(e, 'lobbed', False):
                if inp.run and not P.carry and not P.load and not P.lifted and e.vy > 0:
                    self.pick_up(e)         # thrown straight up, and caught again
            elif e.grace <= 0:
                self.hurt()

    def update_items(self):
        for it in self.items:
            if it.rise > 0:
                it.y -= 0.5
                it.rise -= 0.5
                if it.rise <= 0 and it.type in ('berry', 'life'):
                    it.vx = 1.1 * getattr(it, 'roll', 1)
                elif it.rise <= 0 and it.type == 'star':
                    it.vx = 1.3
                continue
            wet = self.in_water(it)
            if getattr(it, 'life', 0):          # thrown or dropped: crystals and cloaks fall too
                it.life -= it.type == 'gem'
                if it.life <= 0:
                    it.dead = True
                    continue
                if it.type not in ('berry', 'life', 'star'):
                    it.vy = min(it.vy + (0.2 if not wet else 0.05), 3.5 if not wet else 1.2)
                    it.x += it.vx
                    self.collide_x(it)
                    it.y += it.vy
                    self.collide_y(it)
                    if it.on:
                        it.vx = 0.0
                    if it.y > H + 16:
                        it.dead = True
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
                it.vy = min(it.vy + 0.4 * self.L.gravity, 5) if not wet else min(it.vy + 0.08, 1.2)
                self.carry_along(it)
                it.x += it.vx
                if self.collide_x(it):
                    it.vx = -it.vx
                it.y += it.vy
                self.collide_y(it)
                if it.y > H + 16:
                    it.dead = True
            if it.type == 'gem':
                if self.toucher(it):
                    it.dead = True
                    self.add_gem()
                continue
            for P in self.players:
                self.P = P
                if P.overlaps(it) and self.can_grow() and not (getattr(it, 'taken', None) is P and len(self.players) > 1):
                    break
            else:
                P = None
            if P:
                it.dead = True
                for o in getattr(it, 'others', ()):
                    o.taken = P         # the other one is for the other player
                if it.type == 'life':
                    self.one_up(it.x, it.y)
                    continue
                self.sfx('power')
                self.add_score(1000, it.x, it.y)
                if it.type == 'star':
                    P.star = STAR_TIME
                    self.P.star_chain = 0
                elif it.type in ('cloak', 'horns'):
                    if P.size:
                        self.store(self.worn(), it.x, it.y)
                    self.set_form(it.type)
                elif it.type == 'brew':
                    if P.size:
                        self.store(self.worn(), it.x, it.y)
                    self.set_form('mouse')
                elif it.type == 'berry':
                    if P.size == 0:
                        self.set_size(1)
                    else:
                        self.store(1, it.x, it.y)
                else:
                    if P.size:
                        self.store(self.worn(), it.x, it.y)     # what he had goes in the lunchbox
                    self.set_size(2)
        self.P = self.main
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
                    if getattr(pl, 'state', None) == 'gone':
                        continue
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
                if not f.dead and self.hittable(e) and f.overlaps(e):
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
        for h in self.hazards:
            self.P = self.nearest(h)
            if h.kind == 'icicle':
                if h.state == 'hang':
                    if any(abs(P.x + P.w / 2 - (h.x + h.w / 2)) < 30 and P.y > h.y for P in self.players):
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
                if h.state == 'hang':
                    continue
            else:
                h.update(self)
            for P in self.players:
                if P.overlaps(h) and self.state == 'play' and (h.kind == 'icicle' or not h.dead):
                    self.P = P
                    self.hurt() if h.kind == 'icicle' else h.touch(self)
        self.P = self.main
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
            elif p.k == 'splash':
                p.x += p.vx
                p.y += p.vy
                p.vy += 0.12
            elif p.k == 'dust':
                p.x += p.vx
                p.y += p.vy
                p.vx *= 0.92
            elif p.k == 'bubble':
                p.y += p.vy
                p.x += math.sin(p.t * 0.2) * 0.2
                if self.L.water is None or p.y < self.surface():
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

    FLOOD_RATE = 0.012      # rows a frame a flood rises

    def update_flood(self):
        """Once Dag is past a flooding level's column, the water comes up from below."""
        f = self.L.flood
        if not f or self.area != 'main':
            return
        if not self.risen:
            if all((p.x - f[0] * T) * self.way < 0 for p in self.players):
                return
            self.sfx('rumble')
            self.events.append(('banner', 'THE WATER IS RISING!'))
        self.risen = min(self.L.water - f[1], self.risen + self.FLOOD_RATE)

    def squeeze(self):
        """A level that scrolls by itself: the screen's edges hold Dag in, and a wall that
        pushes him off the left one squashes him."""
        P = self.P
        if P.x + P.w > self.cam + W:
            P.x = self.cam + W - P.w
        if P.x < self.cam:
            P.x = self.cam
            P.vx = max(P.vx, 0.0)
            t0, t1 = int(P.y // T), int((P.y + P.h - 1) // T)
            c = int((P.x + P.w - 0.01) // T)
            if any(self.solid_at(c, r) for r in range(t0, t1 + 1)):
                self.kill(False)

    def update_camera(self):
        """Show a little more of the level ahead of Dag. When he turns, the look-ahead swings
        round slowly, and only while he keeps running the new way, so a quick turn barely
        moves the view."""
        P = self.late or self.P if self.state != 'play' or self.trans else self.lead()
        if self.L.scroll and self.area == 'main':
            if self.state == 'play':
                self.cam = min(self.cam + self.L.scroll * self.pace, self.max_cam())
                for _ in self.each():
                    if self.state == 'play':
                        self.squeeze()
            return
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
        lo, hi = x - (W - self.CAM_EDGE - P.w), x - self.CAM_EDGE
        if self.guest and not lo <= self.cam <= hi:
            limit = max(limit, 6.0)     # the other one is in front now: swing over there, but don't jump
        self.cam += max(-limit, min(limit, target - self.cam))
        if not self.guest:
            self.cam = max(lo, min(hi, self.cam))
        self.cam = max(self.min_cam(), min(self.cam, self.max_cam()))
        if self.L.boss and not self.gate and self.arena_locked():
            # a stone wall rises just off the left of the screen, shutting Dag in with the boss
            self.gate = True
            for p in self.players[:]:
                if p.x < self.L.arena * T and len(self.players) > 1:
                    self.globe(p)       # nobody is shut out
            for y in range(13):
                self.rows[y][self.L.arena - 1] = 'S'
            self.shake = 12
            self.sfx('thud')

    # ---------- the goal ----------
    def start_flag(self):
        for _ in self.each():
            self.drop_shell()
        P = self.main = self.P
        late = [p for p in self.players if p is not P]      # (not whoever was in a globe)
        self.free_all()
        self.state = 'flag'
        self.goal_frame = self.frame
        self.flag_phase = 0
        self.to_pole(P)
        if self.easy:
            self.time = 0       # no clock, so nothing left on it to count
        d = self.time % 10
        self.fireworks = d if d in (1, 3, 6) else 0     # the clock's last digit: a secret reward
        self.pole_points(P)
        if late:
            self.start_race(late[0])

    def to_pole(self, P):
        """Hands on the flag pole."""
        if P.goat:
            self.get_off('home')
            self.run['goat'] = True     # he comes along to the next level
        P.pound = 0
        P.climb = False
        if P.crouch:
            P.crouch = False
            self.set_height(21)
        P.vx = P.vy = 0
        P.y = min(P.y, 12 * T - P.h)        # never below the top of the stone it stands on: he could not walk home
        P.x = self.L.flag * T + (8 if self.L.backwards else 8 - P.w)
        P.face = -1 if self.L.backwards else 1

    def pole_points(self, P, times=1):
        h = 12 * T - (P.y + P.h)
        pts = 5000 if h > 150 else 2000 if h > 110 else 800 if h > 70 else 400 if h > 35 else 100
        self.add_score(pts * times, P.x + 14, P.y)
        self.sfx('flag')
        if h > 150:                 # the very top of the pole
            self.one_up(P.x + 14, P.y - 12)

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
            if self.late or any(p.pole == 1 for p in self.players):
                pass                    # he waits for the other one
            else:
                self.flag_t -= 1
            if self.flag_t <= 0:
                self.flag_phase = 2
                P.face = -1 if self.L.backwards else 1
        elif self.flag_phase == 2:
            if self.walk_home(P):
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
                self.flag_phase = 5 if self.fireworks else 4
                self.flag_t = 20 if self.fireworks else 90
        elif self.flag_phase == 5:
            # fireworks over the hut, one at a time
            self.flag_t -= 1
            if self.flag_t <= 0:
                if self.fireworks:
                    self.fireworks -= 1
                    x = self.L.hut * T + 48 + self.rand.uniform(-50, 50)
                    y = self.rand.uniform(30, 90)
                    self.parts.append(Body(x, y, 0, 0, k='firework', t=50, col=self.rand.randrange(4)))
                    self.add_score(FIREWORK_POINTS, x - 8, y + 12)
                    self.sfx('boom')
                    self.flag_t = 32
                else:
                    self.flag_phase = 4
                    self.flag_t = 60
        elif self.flag_phase == 4:
            self.flag_t -= 1
            if self.flag_t <= 0:
                # a flag in a cellar or a sky garden is the level's secret exit
                self.result = 'secret' if self.area == 'room' else 'cleared'
        self.update_parts()
        self.update_camera()

    def walk_home(self, P):
        """A step towards the hut. True once he is at its door."""
        P.vx = 1.2 * P.face
        P.vy = min(P.vy + 0.6, 5)
        P.x += P.vx
        self.collide_x(P)
        P.y += P.vy
        self.collide_y(P)
        P.anim += 0.15
        return (P.x + P.w / 2 - self.L.hut * T - 32) * P.face > 0

    def boss_beaten(self):
        self.celebrate(200)
        self.add_score(5000, self.boss.x, self.boss.y)

    def celebrate(self, frames):
        """The fight is won: a few hops for joy, and then the level is over."""
        self.state = 'won'
        self.goal_frame = self.frame
        self.pull = 0.0
        self.bolt_t = 0
        self.free_all()
        for p in self.players:
            p.climb = False
        self.won_t = frames
        self.hazards = [h for h in self.hazards if h.kind == 'press' or h.kind == 'icicle' and h.state == 'hang']

    # ---------- one frame ----------
    def step(self, inp, *others):
        """One frame. inp is what Dag is pressing, and after it what Dagny is."""
        if self.guest:
            self.guest.inp = others[0] if others else Input()
        self.frame += 1
        if self.shake > 0:
            self.shake -= 1
        if self.state == 'play':
            if self.frame % 24 == 0 and not self.easy:
                self.time -= 1
                if self.time <= HURRY and not self.hurry:
                    self.hurry = True
                    self.sfx('hurry')
                    self.events.append(('banner', 'HURRY!'))
                if self.time <= 0:
                    self.time = 0
                    self.kill(False, everyone=True)
            if self.trans and self.state == 'play':
                # going through a hatch or door: only the clock keeps going
                early = self.leaving
                self.update_transition()
                if not early and self.state == 'play':
                    self.gather()
                if not self.trans and self.state == 'play':
                    self.main = self.P = self.players[0]
                self.update_parts()
                return
            self.update_platforms()
            self.update_walls()
            self.update_vines()
            self.update_switch()
            self.update_surprise(inp)
            for i, p in enumerate(self.players):
                if i and (self.state != 'play' or self.trans):
                    break               # somebody fell, reached the flag or went through a door
                self.P = p
                if len(self.players) > 1 and not p.lifted:
                    self.try_lift(p, self.buttons(inp))
                if p.lifted:
                    continue            # update_lifts looks after them
                if p.mount or p.held:
                    self.player_tail(p)
                else:
                    self.update_player(self.buttons(inp))
                    if not p.globe:
                        self.update_thin_ice()
                        if i or len(self.players) > 1:
                            self.hop_off_head(p, self.buttons(inp))
            if self.guest:
                self.update_lifts(inp)
            if self.trans and not self.P.globe:
                self.main = self.P      # the one the others follow
            self.P = self.main
            if self.guest and self.state == 'play' and not self.trans:
                self.update_globes(inp)
                self.fetch_behind()
            self.update_flood()
            self.update_goats()
            if self.state == 'play':
                self.update_ring()
            for p in self.each():
                self.update_carry(self.buttons(inp))
            if self.boss:
                for p in self.each():
                    if self.state == 'play':
                        self.ram_boss(p)
            if self.state == 'play' and self.chase:
                self.chase.update(self)
                self.P = self.main
            if self.state in ('play', 'dying'):
                self.update_cannons()
                self.update_enemies(inp)
                self.update_items()
                self.update_snowballs()
                self.update_hazards()
                self.update_storm()
                if self.boss:
                    self.P = self.nearest(self.boss)
                    self.boss.update(self)
                    self.P = self.main
                if self.state == 'play' and self.fight_over():
                    self.celebrate(190)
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
            self.update_goats()
            self.update_flag()
            if self.late:
                self.update_race(inp)
            for p in self.players:
                if p.pole:
                    self.follow_home(p)
                elif p is not self.P and p is not self.late:
                    self.coast(p)
        elif self.state == 'won':
            # the boss is beaten: Dag celebrates with a few hops, then the stage is cleared
            self.update_platforms()
            if self.boss:
                self.boss.update(self)
            for p in self.players:
                self.coast(p, hop=self.won_t % 40 == 0 and self.won_t < 160)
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
