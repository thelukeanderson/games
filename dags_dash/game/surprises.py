"""One surprise in every level: a moment that happens in that level and nowhere else. Mixed into World.

A level names its own with `surprise = <column> <name>`. Each is one of eight kinds, with its own cast:

    ride    an animal (or a ship) stands there; touch it and it carries Dag along. A jumps off.
    lift    something rises under him with gems above it, waits a little, and sinks again
    rain    something crosses the sky and drops gems, and one better thing last
    parade  eight of something trot by; every one Dag greets gives a gem, all eight an extra life
    gift    somebody has something for him
    catch   something runs away with a prize
    sky     a picture made of gems appears in the air, for ten seconds
    launch  somebody picks him up and throws him a long, long way

Nothing in a surprise ever hurts, and each happens once in a try.
"""
import math
from collections import namedtuple

from .body import Body
from .consts import H, ROWS, SOLID, T, W

# sprite, what the banner says, then what the kind needs: a prize, a picture, or the saddle's height
Spec = namedtuple('Spec', 'kind sprite text extra')

HEART = ('.CC.CC.', 'CCCCCCC', 'CCCCCCC', '.CCCCC.', '..CCC..', '...C...')
STAR = ('...C...', '..CCC..', 'CCCCCCC', '.CCCCC.', '.CC.CC.')
NAME = ('CC...C...CC', 'C.C.C.C.C..', 'C.C.CCC.C.C', 'CC..C.C..CC')
FISH = ('..CCC...C', '.CCCCC.CC', 'CCCCCCCC.', '.CCCCC.CC', '..CCC...C')
TOWER = ('..CC..', '.CCCC.', '..CC..', '.C..C.', '..CC..', '.C..C.')

SURPRISES = {
    '1-1': Spec('ride', 'moose_walk', 'HOLD ON! THE MOOSE IS LATE!', 34),
    '1-2': Spec('sky', 'butterfly', 'THE MEADOW LIKES YOU!', HEART),
    '1-3': Spec('lift', 'balloon', 'UP, UP AND AWAY!', None),
    '1-4': Spec('parade', 'lemming_walk', "THE LEMMINGS' WEDDING!", None),
    '1-S': Spec('catch', 'butterfly', 'CATCH THE BUTTERFLY!', 'life'),
    '2-1': Spec('gift', 'mole_idle', 'A PRESENT FROM BELOW!', 'star'),
    '2-2': Spec('launch', 'trollhand', 'THE MOUNTAIN THROWS YOU!', None),
    '2-3': Spec('rain', 'wisp', 'THE CAVE IS RAINING GEMS!', 'life'),
    '2-4': Spec('ride', 'bigsnail', "THE WORLD'S FASTEST SNAIL!", 25),
    '2-S': Spec('ride', 'barrow', 'A TROLL LEFT HIS WAGON!', 14),
    '3-1': Spec('lift', 'whale', 'A WHALE! STAND ON ITS BACK!', None),
    '3-2': Spec('ride', 'ship', 'ALL ABOARD FOR VINLAND!', 12),
    '3-3': Spec('ride', 'serpent', 'THE SEA SERPENT GOES YOUR WAY!', 16),
    '3-4': Spec('parade', 'puffin', 'PUFFINS ON PARADE!', None),
    '3-S': Spec('rain', 'ship', 'A GOOD CATCH!', 'berry'),
    '4-1': Spec('ride', 'owl', 'FLY WITH THE GREAT OWL!', 23),
    '4-2': Spec('sky', 'glow_firefly', 'THE NORTHERN LIGHTS KNOW YOU!', NAME),
    '4-3': Spec('gift', 'nisse', 'A LIGHT IN THE DARK!', 'star'),
    '4-4': Spec('catch', 'nisse', 'THE NISSE TOOK YOUR HAT!', 'life'),
    '4-S': Spec('parade', 'nisse', 'THE NISSER ARE MOVING HOUSE!', None),
    '5-1': Spec('ride', 'reindeer', 'DASHING THROUGH THE SNOW!', 25),
    '5-2': Spec('launch', 'polarbear', 'THE POLAR BEAR PLAYS BALL!', None),
    '5-3': Spec('rain', 'eagle_fly', 'THE SEA EAGLE SAYS SORRY!', 'crystal'),
    '5-4': Spec('gift', 'bestemor', 'YOU FORGOT YOUR LUNCH!', 'crystal'),
    '6-1': Spec('ride', 'goldhorse', 'THE GOLDEN HORSE OF THE TALE!', 27),
    '6-2': Spec('sky', 'star', 'EAST OF THE SUN!', STAR),
    '6-3': Spec('catch', 'hen', 'THE HEN THAT LAYS GOLD!', 'star'),
    '7-1': Spec('parade', 'jelly', "THE JELLYFISH BALL!", None),
    '7-2': Spec('rain', 'anchor', 'A SUNKEN TREASURE!', 'crystal'),
    '7-3': Spec('sky', 'glow_crystal', 'THE GHOST SHOAL!', FISH),
    '8-1': Spec('gift', 'draug_fly', 'POST! ONLY A HUNDRED YEARS LATE!', 'cloak'),
    '8-2': Spec('launch', 'cloudface', 'THE NORTH WIND SNEEZES!', None),
    '8-3': Spec('sky', 'lantern', 'THE OLD LIGHTHOUSE WAKES!', TOWER),
    '9-1': Spec('ride', 'comet', 'CATCH A FALLING STAR!', 13),
    '9-2': Spec('rain', 'comet', 'A SHOWER OF STARS!', 'star'),
    '9-3': Spec('lift', 'mooncow', 'MOTHER MOON CALF!', None),
    '10-1': Spec('parade', 'clock_walk', 'THE TOYS ARE ESCAPING!', None),
    '10-2': Spec('lift', 'crane', 'MIND THE CRANE!', None),
    '10-3': Spec('gift', 'iron_walk', 'THE IRON TROLL HAS A SPARE PAIR!', 'horns'),
}

RIDE_TIME = 300         # frames a ride lasts at most
RIDE_SPEED = 2.5
RIDE_GEM = 16           # frames between the gems a ride gives
LIFT_STAY = 260
RAIN_DROPS = 14
PARADE = 8
PARADE_GAP = 26
SKY_TIME = 600
GEM_STAYS = 420         # frames a dropped gem lies there
HOLD = 34               # frames before the throw
THROW = (3.3, -8.6)


class Surprise:
    def __init__(self, name, x):
        self.name, self.x = name, x
        self.spec = SURPRISES[name]
        self.state = 'wait'     # wait, on, done
        self.t = 0
        self.who = None         # the player who set it off
        self.actors = []        # Body: x, y is the middle of its feet
        self.greeted = 0
        self.placed = []        # the gem tiles a picture put up

    @property
    def kind(self):
        return self.spec.kind


class Surprises:
    def floor_y(self, x):
        """The top of the ground at x for something walking over it: the highest tile with nothing
        but sky above or, under a roof, the top of what stands on the ground. None over a gap."""
        c = max(0, min(self.L.len - 1, int(x // T)))
        col = [self.rows[r][c] in SOLID for r in range(ROWS)]
        if not any(col[10:]):
            return None
        if col[0] or col[1]:
            r = ROWS - 1
            while r > 0 and not col[r]:
                r -= 1
            while r > 0 and col[r - 1]:
                r -= 1
            return r * T if r > 2 else 13 * T
        return next((r for r in range(6, ROWS) if col[r]), ROWS - 1) * T     # (bricks higher up than that are passed by)

    def place_surprise(self, level):
        if not level.surprise:
            return None
        x, name = level.surprise
        s = Surprise(name, x * T + T / 2)
        ground = self.floor_y(s.x)
        s.ground = H + 10 if ground is None else ground
        if s.kind in ('ride', 'gift', 'launch', 'catch'):
            s.actors = [Body(s.x, s.ground, 0, 0, left=True)]
        elif s.kind == 'lift' and ground is not None:
            s.actors = [Body(s.x, s.ground, 0, 0, left=False)]
        return s

    def update_surprise(self, inp):
        s = self.surprise
        if s is None or s.state == 'done' or self.area != 'main':
            return
        P = self.P = s.who if s.who and not s.who.globe else self.nearest_to(s.x)
        self.surprise_step(s, P, self.buttons(inp))
        self.P = self.main

    def surprise_step(self, s, P, inp):
        s.t += 1
        px = P.x + P.w / 2
        if s.state == 'wait':
            near = {'ride': 20, 'launch': 16, 'gift': 52, 'catch': 80, 'lift': 14}.get(s.kind, 10)
            low = s.kind in ('ride', 'launch', 'lift') and P.y + P.h < s.ground - 64 and s.ground < H
            if abs(px - s.x) > near or low or P.climb or self.trans:
                return
            s.state, s.t, s.who = 'on', 0, P
            self.events.append(('banner', s.spec.text))
            self.sfx('surprise')
            getattr(self, 'start_' + s.kind)(s)
        getattr(self, 'do_' + s.kind)(s, inp)

    def surprise_over(self, s):
        s.state = 'done'
        s.actors = []

    def drop_item(self, kind, x, y, vx=0.0, vy=0.0):
        self.items.append(Body(x - 7, y, 14, 14, type=kind, rise=0, vx=vx, vy=vy, life=GEM_STAYS))

    # ---------- rides ----------
    def start_ride(self, s):
        self.drop_shell()
        self.get_off()
        self.P.mount = s
        self.P.pound = self.P.charge = self.P.spin = 0
        self.P.glide = False
        self.P.riding = None
        s.actors[0].left = False

    def do_ride(self, s, inp):
        a, P = s.actors[0], self.P
        if self.P.mount is not s:         # he is off: away it goes
            a.x += 3.5
            if a.x > self.cam + W + 60 or s.t > RIDE_TIME + 240:
                self.surprise_over(s)
            return
        pace = RIDE_SPEED * min(1.0, 0.2 + s.t / 40)
        a.x += pace
        tops = [y for y in (self.floor_y(a.x + d) for d in (-10, 0, 12, 24)) if y is not None]
        want = min(tops) if tops else a.y
        a.y += max(-4.5, min(2.6, want - a.y))
        P.face, P.vx, P.vy, P.on, P.crouch = 1, pace, 0.0, True, False
        P.x, P.y = a.x - P.w / 2, a.y - s.spec.extra - P.h + math.sin(s.t * 0.35) * 1.2
        P.anim = 0.0
        for e in self.enemies:
            if self.hittable(e) and abs(e.x + e.w / 2 - a.x) < 24 and a.y - 50 < e.y + e.h <= a.y + 12:
                self.flip_kill(e)
        if s.t % RIDE_GEM == 0:
            self.add_gem()
            self.parts.append(Body(P.x + 4, P.y - 10, 0, 0, k='gem', vy=-3.0, t=20))
        clear = not any(self.solid_at(int(x // T), int(y // T)) for x in (P.x, P.x + P.w - 0.01) for y in (P.y, P.y + P.h / 2, P.y + P.h - 0.01))
        ground = all(self.floor_y(a.x + d) is not None for d in range(-8, 73, 16))     # nowhere near a gap
        over = s.t > RIDE_TIME or a.x > (self.L.flag - 9) * T
        if clear and (inp.jump_pressed and s.t > 15 or over and ground):
            self.P.mount = None
            P.vy, P.on = -5.6, False
            P.vx = 1.2 if over else P.vx
            P.inv = max(P.inv, 50)
            self.left_ground()
            self.sfx('jump')

    # ---------- something to stand on ----------
    def start_lift(self, s):
        if not s.actors:
            s.actors = [Body(s.x, H + 30, 0, 0, left=False)]
        a = s.actors[0]
        s.top = 8 * T if s.ground > H else max(6 * T, s.ground - 5 * T)
        s.deck = Body(a.x - 24, a.y, 48, 8, axis='lift', ox=a.x - 24, oy=a.y, dx=0.0, dy=0.0, state='move')
        self.platforms.append(s.deck)
        col = int(s.x // T)
        self.put_gems(s, ('.CCCCC.', 'CCCCCCC'), col - 3, int(s.top // T) - 5)

    def do_lift(self, s, inp):
        a = s.actors[0]
        y = a.y
        if s.t < 20 and s.ground < H:
            pass                        # time to climb aboard
        elif s.t < LIFT_STAY:
            a.y += max(-1.3 if s.ground < H else -2.4, min(0.0, s.top - a.y))
        else:
            a.y += 0.9
        s.deck.dy = a.y - y
        s.deck.y = a.y
        if a.y > H + 60 or s.t > LIFT_STAY and s.ground < H and a.y >= s.ground:
            s.deck.state = 'gone'
            self.platforms = [p for p in self.platforms if p is not s.deck]
            self.surprise_over(s)

    # ---------- gems from above ----------
    def start_rain(self, s):
        s.actors = [Body(self.cam - 40, 3.4 * T, 0, 0, left=False)]

    def do_rain(self, s, inp):
        a = s.actors[0]
        a.x += 1.9
        a.y = 3.4 * T + math.sin(s.t * 0.08) * 5
        n = s.t // 13
        if s.t % 13 == 0 and 2 <= n <= RAIN_DROPS + 2 and 0 < a.x < self.L.len * T:
            last = n == RAIN_DROPS + 2
            self.drop_item(s.spec.extra if last else 'gem', self.P.x + 6 + self.rand.randrange(-50, 70) if not last else self.P.x + 24, a.y)
        if s.t > 13 * (RAIN_DROPS + 8):
            self.surprise_over(s)

    # ---------- a parade ----------
    def start_parade(self, s):
        x = self.cam + W + 20
        s.actors = [Body(x + i * PARADE_GAP, s.ground, 0, 0, left=True, met=False, hop=0.0) for i in range(PARADE)]

    def do_parade(self, s, inp):
        for a in s.actors:
            P = self.nearest(a)
            a.x -= 1.5
            floor = self.floor_y(a.x)
            if floor is not None:
                a.y += max(-5.0, min(3.0, floor - a.y))
            a.hop = max(0.0, a.hop - 0.08)
            if not a.met and P.x - 8 < a.x < P.x + P.w + 8 and a.y - 22 < P.y + P.h and P.y < a.y:
                a.met, a.hop = True, 1.0
                s.greeted += 1
                self.add_gem()
                self.parts.append(Body(a.x - 4, a.y - 24, 0, 0, k='gem', vy=-4, t=22))
                if s.greeted == PARADE:
                    self.one_up(P.x, P.y - 10)
        if all(a.x < self.cam - 40 for a in s.actors) or s.t > 900:
            self.surprise_over(s)

    # ---------- a present ----------
    def start_gift(self, s):
        s.actors[0].left = self.P.x < s.x

    def do_gift(self, s, inp):
        a = s.actors[0]
        a.left = self.P.x < a.x
        if s.t == 30:
            self.drop_item(s.spec.extra, a.x, a.y - 34, -1.0 if a.left else 1.0, -4.0)
            self.sfx('throw')
        if s.t > 600 and not self.cam - 60 < a.x < self.cam + W + 60:
            self.surprise_over(s)

    # ---------- catch it ----------
    def start_catch(self, s):
        s.actors[0].left = False

    def do_catch(self, s, inp):
        a, P = s.actors[0], self.P
        ahead = a.x - P.x
        # quick off the mark, but it stops to look back, and it tires
        speed = 0.0 if ahead > 130 else 2.9 if s.t % 170 < 110 else 1.1
        a.x += speed * (1.0 if s.t < 700 else 0.6)
        tops = [y for y in (self.floor_y(a.x), self.floor_y(a.x + 14)) if y is not None]
        if tops:
            a.y += max(-5.0, min(3.0, min(tops) - a.y))
        a.left = speed == 0.0
        if s.t > 25 and abs(ahead - 6) < 14 and a.y - 26 < P.y + P.h and P.y < a.y + 4:
            self.drop_item(s.spec.extra, a.x, a.y - 30, 0.4, -3.5)
            for i in range(5):
                self.drop_item('gem', a.x + i * 9 - 18, a.y - 30, 0.0, -3.0 - i % 2)
            self.sfx('mitten')
            self.surprise_over(s)
        elif a.x > (self.L.flag - 10) * T:
            self.surprise_over(s)       # it got away

    # ---------- a picture in the sky ----------
    def put_gems(self, s, picture, col, row):
        for dy, line in enumerate(picture):
            for dx, c in enumerate(line):
                x, y = col + dx, row + dy
                if c == 'C' and 0 < x < self.L.len and 1 < y < ROWS and self.rows[y][x] == ' ':
                    self.rows[y][x] = 'C'
                    s.placed.append((x, y))
                    self.parts.append(Body(x * T + 8, y * T + 8, 0, 0, k='sparkle', t=24))

    def start_sky(self, s):
        pic = s.spec.extra
        floor = s.ground if s.ground < H else 13 * T
        col = int(s.x // T) + 2
        self.put_gems(s, pic, col, max(2, int(floor // T) - len(pic) - 1))
        s.actors = [Body(s.x + (i - 1) * 40, 4 * T, 0, 0, left=False, n=i) for i in range(3)]

    def do_sky(self, s, inp):
        for a in s.actors:
            a.x += math.sin(s.t / 30 + a.n * 2) * 0.8
            a.y = 4 * T + math.cos(s.t / 25 + a.n * 2) * 12
        left = [(x, y) for x, y in s.placed if self.rows[y][x] == 'C']
        if not left or s.t > SKY_TIME:
            for x, y in left:
                self.rows[y][x] = ' '
                self.parts.append(Body(x * T + 8, y * T + 8, 0, 0, k='puff', t=10))
            if not left and s.placed:
                self.one_up(self.P.x, self.P.y - 10)
            self.surprise_over(s)

    # ---------- a long throw ----------
    def start_launch(self, s):
        self.drop_shell()
        self.P.held = s
        self.P.pound = self.P.charge = 0
        self.P.riding = None

    def do_launch(self, s, inp):
        a, P = s.actors[0], self.P
        if self.P.held is s:
            P.vx = P.vy = 0.0
            P.x, P.y = a.x - P.w / 2, a.y - 30 - P.h + (6 if s.t > HOLD - 10 else 0)
            P.on = False
            if s.t >= HOLD:
                self.P.held = None
                P.vx, P.face = THROW[0], 1
                P.vy = THROW[1] * math.sqrt(self.L.gravity)
                P.inv = max(P.inv, 100)
                self.left_ground()
                self.sfx('spring')
                self.feel('pound')
                self.shake = max(self.shake, 10)
        elif s.t > HOLD + 240 and not self.cam - 60 < a.x < self.cam + W + 60:
            self.surprise_over(s)
