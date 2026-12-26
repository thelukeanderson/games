"""Dag's newer moves, mixed into World: walls to slide down and jump from, the three power-ups that
change how he moves (the eagle cloak, the ram's horns and the trolls' brew), slopes, skis and the
mine cart. Like the rest of World this knows nothing about drawing or buttons.

P.form says what Dag wears: '' (his own clothes, or the frost crystal's at size 2), 'cloak', 'horns'
or 'mouse'. The cloak and the horns come with size 2; a mouse is size 0, and smaller still.
"""
from .body import Body, sign
from .consts import T

FORMS = ('', 'cloak', 'horns', 'mouse')
MOUSE_H = 7             # how tall the trolls' brew leaves him
GLIDE = 0.85            # how fast he sinks under the cloak
UPDRAFT = -2.3          # how fast a warm wind lifts him
CHARGE_TIME = 24        # frames one charge with the horns lasts
CHARGE_SPEED = 4.3
CHARGE_REST = 18        # frames before the next
WALL_SINK = 1.1         # how fast he slides down a wall
WALL_JUMP = (2.3, -5.6)
WALL_LOCK = 9           # frames the jump carries him before he can steer
WATER_RUN = 0.9         # how fast a mouse must run to stay on top of the water
SNAP = 6                # how far down a slope may fall away under someone's feet in one frame
SKI_MAX, TUCK_MAX = 4.4, 5.6
SKI_BASH = 3.0          # fast enough on skis to knock an enemy over
SPIN = 26               # frames a spin on skis takes
CART = {-1: 2.0, 0: 2.6, 1: 3.2}    # the mine cart's speed: braking, rolling, leaning forward


class Moves:
    # ---------- slopes ----------
    def slope_ground(self, e, below=0.0):
        """The height of the slope under the middle of e, or None. `below` is how far beneath its
        feet to look."""
        cx, foot = e.x + e.w / 2, e.y + e.h
        tx = int(cx // T)
        if not 0 <= tx < self.L.len:
            return None
        for ty in range(max(0, int((foot - 0.01) // T) - 1), min(len(self.rows), int((foot + below) // T) + 1)):
            c = self.rows[ty][tx]
            if c in '/\\':
                into = cx - tx * T
                y = (ty + 1) * T - into if c == '/' else ty * T + into
                if y - below <= foot <= y + T * 0.75:
                    return y, 1 if c == '/' else -1
        return None

    def settle(self, e, was_on):
        """Stand e on the slope under it, if there is one. True if it did."""
        was, e.slope = e.slope or was_on, 0
        if e.vy < 0:
            return False
        got = self.slope_ground(e, SNAP if was else 0)
        if got is None:
            return False
        e.y, e.slope = got[0] - e.h, got[1]
        e.vy, e.on = 0, True
        return True

    # ---------- what Dag wears ----------
    def set_form(self, form):
        """Put on a power-up. The brew shrinks him; the others make him as big as the crystal does."""
        p = self.P
        if form == 'mouse':
            self.get_off()
            p.crouch = False
            self.set_size(0)
            self.set_height(MOUSE_H)
        elif form:
            self.set_size(2)
        p.form = form
        self.keep('form', form)
        p.charge = 0

    def can_grow(self):
        """A mouse deep in a mouse hole has to come out before it can be anything bigger."""
        return self.P.form != 'mouse' or self.headroom(self.P, 14)

    def worn(self):
        """What the lunchbox would call what Dag has on (see RESERVE in world.py)."""
        p = self.P
        return {'cloak': 4, 'horns': 5}.get(p.form, p.size)

    # ---------- walls ----------
    def wall_side(self, p):
        """Which side Dag touches a wall he can slide down: 1, -1 or 0. Ice gives no grip, and nor do
        the edges of the map, or the wall that shuts behind him at a giant's."""
        if p.on or p.climb or p.pound or p.goat or p.carry or p.load:
            return 0
        if any(self.solid_at(int(x // T), int((p.y + p.h + 10) // T)) for x in (p.x, p.x + p.w - 0.01)):
            return 0                    # nearly down: a press now is a jump off the ground
        for side in (p.face, -p.face):
            c = int((p.x + p.w + 1) // T) if side > 0 else int((p.x - 1.01) // T)
            if not 0 <= c < self.L.len or self.gate and c == self.L.arena - 1:
                continue
            if all(self.solid_at(c, int(y // T)) and self.rows[int(y // T)][c] != 'I' for y in (p.y + 2, p.y + p.h - 2)):
                return side
        return 0

    def update_wall(self, p, inp, d):
        """In the air beside a wall: hold towards it to slide, press jump to spring off it. The same
        side can't be used twice without touching down or the other side in between, so it takes two
        walls to climb."""
        p.wall = 0
        if p.on:
            p.last_wall = 0
            return
        if self.L.cart or self.L.skis or p.form == 'mouse' and p.vy < 0:
            return
        side = self.wall_side(p)
        if not side:
            return
        if d == side and p.vy > 0:
            p.wall = side
            p.vy = min(p.vy, WALL_SINK)
            if self.frame % 6 == 0:
                self.parts.append(Body(p.x + p.w / 2 + side * 6, p.y + p.h - 3, 0, 0, k='dust', vx=-side * 0.2, vy=-0.2, t=14))
        if inp.jump_pressed and side != p.last_wall and not self.P.coyote:
            p.vx, p.vy = -side * WALL_JUMP[0], WALL_JUMP[1]
            p.face, p.last_wall, p.wall, p.wall_lock = -side, side, 0, WALL_LOCK
            self.left_ground()
            p.squash = 0.16
            self.sfx('jump')
            self.feel('wall')
            for dy in (0, 5):
                self.parts.append(Body(p.x + p.w / 2 + side * 6, p.y + p.h - 3 - dy, 0, 0, k='dust', vx=-side * 0.8, vy=0.2 - dy * 0.1, t=18))

    # ---------- the eagle cloak ----------
    def in_updraft(self, p):
        tx, ty = int((p.x + p.w / 2) // T), int((p.y + p.h / 2) // T)
        return 0 <= tx < self.L.len and 0 <= ty < len(self.rows) and self.rows[ty][tx] == '^'

    def update_glide(self, p, inp):
        """Hold jump while falling and the cloak spreads. A warm wind under it lifts him."""
        was, p.glide = p.glide, False
        if p.form != 'cloak' or p.on or not inp.jump or p.crouch:
            return
        if self.in_updraft(p):
            p.vy = max(p.vy - 1.1, UPDRAFT)
            p.glide = True
        elif p.vy > GLIDE:
            p.vy = GLIDE
            p.glide = True
        if p.glide:
            p.last_wall = 0
            if not was:
                self.sfx('swoop')

    # ---------- the ram's horns ----------
    def update_charge(self, p, inp):
        """Press run to put his head down and go: through cracked rock and bricks, and anyone in the
        way. One charge in the air, until he lands. True while he charges."""
        if p.charge_rest > 0:
            p.charge_rest -= 1
        if p.on:
            p.air_charge = False
        if not p.charge:
            if p.form != 'horns' or p.goat or not inp.run_pressed or p.charge_rest or p.crouch or self.P.carry or p.air_charge:
                return False
            p.charge, p.air_charge = CHARGE_TIME, not p.on
            self.sfx('ram')
            self.feel('charge')
        p.charge -= 1
        p.vx = p.face * CHARGE_SPEED
        if not p.on:
            p.vy = min(p.vy, 0.0)       # he flies flat
        if self.frame % 3 == 0:
            self.parts.append(Body(p.x + p.w / 2 - p.face * 7, p.y + p.h - 3, 0, 0, k='dust', vx=-p.face * 0.4, vy=-0.2, t=18))
        if not p.charge:
            self.end_charge(p)
        return True

    def end_charge(self, p):
        p.charge, p.charge_rest = 0, CHARGE_REST
        p.vx = sign(p.vx) * min(abs(p.vx), 2.4)

    def ram_wall(self, p):
        """He ran into something mid-charge, with his horns against it. True if it gave way."""
        c = int((p.x + p.w + 1) // T) if p.face > 0 else int((p.x - 1.01) // T)
        rows = range(int(p.y // T), int((p.y + p.h - 1) // T) + 1)
        if not 0 <= c < self.L.len:
            return self.bonk(p)
        soft = [r for r in rows if 0 <= r < len(self.rows) and self.rows[r][c] in 'TB']
        if soft and all(not self.solid_at(c, r) or r in soft for r in rows):
            for r in soft:
                self.smash(c, r)
            return True
        for r in rows:
            if 0 <= r < len(self.rows) and self.rows[r][c] in '?MPLNV123':
                self.bump_tile(c, r, strong=True)
                break
        return self.bonk(p)

    def bonk(self, p):
        self.end_charge(p)
        p.vx, p.vy, p.on = -p.face * 1.4, -2.4, False
        self.left_ground()
        self.shake = max(self.shake, 8)
        self.sfx('thud')
        self.feel('pound')
        return False

    def smash(self, c, r):
        """Break a brick, or a whole heap of cracked rock: it all comes down together."""
        if self.rows[r][c] == 'B':
            self.bump_tile(c, r, strong=True)
            return
        todo, seen = [(c, r)], set()
        while todo:
            x, y = todo.pop()
            if (x, y) in seen or not (0 <= x < self.L.len and 0 <= y < len(self.rows)) or self.rows[y][x] != 'T':
                continue
            seen.add((x, y))
            self.rows[y][x] = ' '
            for vx in (-1.4, 1.2):
                self.parts.append(Body(x * T + 4, y * T + 4, 0, 0, k='debris', vx=vx + self.P.face, vy=-4.0 + (y % 3), t=90))
            todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        self.sfx('break')
        self.feel('smash')
        self.shake = max(self.shake, 10)
        self.add_score(50 * len(seen))

    def ram_boss(self, p):
        """Horns first into a giant that can be hurt: as good as a snowball, and he bounces off."""
        b = self.boss
        if p.charge and b and b.vulnerable() and p.overlaps(b):
            b.hit(self, 1)
            self.bonk(p)
            p.inv = max(p.inv, 40)

    # ---------- the trolls' brew ----------
    def run_on_water(self, p):
        """A mouse at full tilt never breaks the surface."""
        top = self.surface()
        if p.form != 'mouse' or top is None or p.on or p.vy < 0 or abs(p.vx) < WATER_RUN:
            return
        if self.L.shore and p.x >= self.L.shore * T:
            return
        if -1 <= p.y + p.h - top <= 7:
            p.y, p.vy, p.on = top - p.h, 0, True
            self.P.combo = 0
            if self.frame % 4 == 0:
                self.parts.append(Body(p.x + p.w / 2 - p.face * 4, top - 1, 0, 0, k='splash', vx=-p.face * 0.5, vy=-0.9, t=16))

    # ---------- skis ----------
    def update_skis(self, p, inp, d):
        """On skis the hill does the work: down is faster, up is slower, and letting them run beats
        pushing. Down tucks, towards the hill's foot or not, and away from the way he goes brakes."""
        p.tuck = inp.down
        top = TUCK_MAX if p.tuck else SKI_MAX
        if p.on:
            if p.slope:
                p.vx += -p.slope * (0.115 if p.tuck else 0.085)
            drag = 0.004 if p.tuck else 0.014
            p.vx -= sign(p.vx) * min(abs(p.vx), drag)
            if d and p.vx * d < 0:
                p.vx += d * 0.10
                p.skid = abs(p.vx) > 0.6
            elif d and abs(p.vx) < 2.0:
                p.vx += d * (0.24 if p.slope == d and abs(p.vx) < 1.3 else 0.08)     # herringbone up the steep bits
        elif d:
            p.vx += d * 0.03
        if abs(p.vx) > top:
            p.vx -= sign(p.vx) * 0.06
        if d and not p.skid or abs(p.vx) > 0.5:
            p.face = sign(p.vx) or p.face

    def update_spin(self, p, inp, landed):
        """Run, in the air on skis, spins him once round. Land it for points and speed; land in the
        middle of it and he stumbles."""
        if landed:
            if p.spin:
                p.vx *= 0.45
                p.squash = -0.3
                self.sfx('bump')
            elif p.spun:
                self.add_score(500 * p.spun, p.x, p.y - 8)
                p.vx = p.face * min(TUCK_MAX, abs(p.vx) + 0.5 * p.spun)
                self.sfx('power')
                self.parts.append(Body(p.x + p.w / 2, p.y + 4, 0, 0, k='sparkle', t=24))
            p.spin = p.spun = 0
        elif not p.on:
            if p.spin:
                p.spin -= 1
                if not p.spin:
                    p.spun += 1
            elif inp.run_pressed:
                p.spin = SPIN
                self.sfx('swoop')

    # ---------- the mine cart ----------
    def update_cart(self, p, d):
        want = CART[d] - 0.35 * p.slope
        p.vx += max(-0.06, min(0.06, want - p.vx))
        p.face = 1

    def cart_crash(self, p):
        """The cart ran into something: it hops, and whoever is in it gets hurt."""
        self.hurt()
        if self.state == 'play':
            p.vy, p.on = -6.0, False
            p.vx = 0.8
            self.left_ground()
            self.shake = max(self.shake, 10)


class Chase:
    """Something terrible coming from the left: an avalanche, or the roof of a cave falling in. It
    never stops until the flag is close, and never lets Dag get far ahead of it."""
    FAR = 178           # how far behind the edge of it may fall, in units
    KINDS = ('avalanche', 'cavein')

    def __init__(self, kind, speed, start, stop):
        self.kind, self.speed = kind, speed
        self.start, self.x, self.stop = start, start - 170.0, stop
        self.going = self.done = False
        self.t = 0

    def update(self, w):
        P = w.P = min(w.players, key=lambda p: p.x)        # the one furthest behind
        self.t += 1
        if not self.going:
            if any(abs(p.x - self.start) > 2 * T for p in w.players) or self.t > 180 and not w.easy:       # (the relaxed way, it waits for him)
                self.going = True
                w.events.append(('banner', 'RUN!'))
                w.sfx('thunder')
            return
        if self.done:
            self.x -= 1.5
            return
        self.x += self.speed * (0.82 if w.easy else 1.06 if w.hard else 1.0)
        self.x = max(self.x, P.x - self.FAR)
        near = P.x - self.x
        if self.t % 12 == 0 and near < 120:
            w.shake = max(w.shake, 5 if near > 70 else 9)
        if self.t % 70 == 0:
            w.sfx('rumble')
        if self.x >= self.stop:
            self.done = True
        elif near < 2:
            w.kill(False)

    def danger(self, w):
        """How close it is, 0 (far) to 1 (upon him)."""
        return 0.0 if self.done or not self.going else max(0.0, min(1.0, 1 - (min(p.x for p in w.players) - self.x) / self.FAR))

