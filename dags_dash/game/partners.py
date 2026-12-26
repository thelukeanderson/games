"""What two players do for each other: one lifts the other and throws them, and when one is at the flag
the other has five seconds to get there too.

Down and Run together, beside the other one, lifts them overhead (Run alone would pick them up all the
time: everybody runs). They stay up while Run is held. Letting go throws them: forwards, straight up
with Up held, or with Down held they are set down. Whoever is up there can jump off, look about and
throw snowballs. In flight they knock out what they hit, as a kicked shell does.
"""
from .consts import T

REACH = 5               # how close beside the other, in units
GRIP = 3                # how deep they sit in the other's hands
THROW, LOFT = (4.0, -4.5), -7.5
FLIGHT = 60             # frames a throw can knock things out for, at the most
RACE = 300              # frames the other one has to get to the flag


class Partners:
    # ---------- lifting ----------
    def try_lift(self, p, inp):
        if not (inp.down and inp.run_pressed and p.on) or p.form == 'mouse' or self.L.skis or self.L.cart or self.in_water(p) \
                or self.busy(p):
            return
        for q in self.players:
            if q is not p and not self.busy(q) and abs(q.x - p.x) < p.w + REACH and q.y < p.y + p.h and q.y + q.h > p.y:
                p.load, q.lifted = q, p
                was, self.P = self.P, q
                if q.crouch:
                    q.crouch = False
                    self.set_height(21)
                self.P = was
                q.pound = q.charge = q.wall = q.spin = q.combo = q.flung = 0
                q.glide, q.riding = False, None
                self.sfx('pat')
                self.hold_up(p, q)
                return

    @staticmethod
    def busy(p):
        return bool(p.goat or p.climb or p.carry or p.mount or p.held or p.load or p.lifted or p.pound)

    def fits(self, x, y, w, h):
        return not any(self.solid_at(tx, ty) for tx in range(int(x // T), int((x + w - 0.01) // T) + 1)
                       for ty in range(int(y // T), int((y + h - 0.01) // T) + 1))

    def hold_up(self, p, q):
        """Overhead, or as high as there is room for. False if there was none at all, and they are down."""
        q.x, q.vx, q.vy, q.on = p.x, p.vx, 0.0, False
        y, low = p.y - q.h + GRIP, p.y + p.h - q.h
        while y < low and not self.fits(q.x, y, q.w, q.h):
            y = min(y + 2, low)
        q.y = y
        if self.fits(q.x, y, q.w, q.h):
            return True
        self.let_go(p)
        return False

    def let_go(self, p):
        """The one p is holding is on their own again, wherever that is."""
        q, p.load = p.load, None
        q.lifted = None
        q.coyote = q.jump_buffer = 0
        if not self.fits(q.x, q.y, q.w, q.h):
            q.x, q.y = p.x, p.y + p.h - q.h
            if q.size and not self.fits(q.x, q.y, q.w, q.h):
                was, self.P = self.P, q
                q.crouch = True
                self.set_height(14)
                self.P = was

    def part(self, p):
        """Whether p is holding or held: no longer."""
        if p.load:
            self.let_go(p)
        elif p.lifted:
            self.let_go(p.lifted)

    def update_lifts(self, inp):
        for p in self.players:
            if p.flung:
                p.flung = 0 if p.on or self.in_water(p) else p.flung - 1
        for p in self.players:
            q = p.load
            if not q:
                continue
            if self.trans or self.state != 'play' or p.climb or p.goat or p.mount or p.held or q.mount or q.held or self.in_water(p):
                self.let_go(p)
                return
            i, j = (inp if o is self.dag else o.inp for o in (p, q))
            q.down_was, q.up_was = j.down, j.up
            q.face = 1 if j.right and not j.left else -1 if j.left and not j.right else p.face
            if not self.hold_up(p, q):
                return
            if j.jump_pressed:
                self.let_go(p)
                q.vy, q.squash = -5.4, 0.2
                self.sfx('jump')
            elif i.run:
                self.P = q
                self.throw_snowball(q, j)
                self.player_tail(q)
            else:
                self.throw_partner(p, q, i)
            if self.state == 'play':
                self.P = self.main
            return

    def throw_partner(self, p, q, inp):
        self.let_go(p)
        if inp.down and p.on:           # set down gently
            y = p.y + p.h - q.h
            if self.fits(q.x, y, q.w, q.h):
                q.y = y
            self.sfx('pat')
            return
        q.flung, q.squash = FLIGHT, 0.2
        if inp.up:
            q.vx, q.vy = p.vx * 0.3, LOFT
        else:
            q.vx, q.vy, q.face = p.face * THROW[0] + p.vx * 0.3, THROW[1], p.face
        self.sfx('kick')

    # ---------- the race to the flag ----------
    def start_race(self, p):
        """The other one is at the flag: p has five seconds to get there as well."""
        self.late, self.late_t = p, RACE
        p.mount = p.held = None
        self.events.append(('banner', ('DAG' if p is self.dag else 'DAGNY') + ', RUN!'))

    def update_race(self, inp):
        """Everything stands still but the one who is running. Nothing can hurt them, but a fall ends it."""
        p = self.late
        self.late_t -= 1
        if self.late_t <= 0:
            self.late = None
            p.pound, p.climb, p.glide, p.charge = 0, False, False, 0
            self.sfx('menu_back')
            return
        if self.late_t % 60 == 0:
            self.sfx('tick')
        self.update_platforms()
        self.P = p
        self.update_player(self.buttons(inp))
        if self.late:
            self.update_items()
            at = self.L.flag * T
            if p.x <= at + 9 if self.L.backwards else p.x + p.w >= at + 7:
                self.late = None
                self.P = p
                self.to_pole(p)
                p.pole = 1
                self.pole_points(p, 2)          # twice what the first one got for that height
                self.events.append(('banner', 'BOTH HOME!'))
        self.P = self.main

    def fell_in_race(self, p):
        """Down a pit with the level already won: no harm done, but no bonus either."""
        self.late, q = None, self.main
        p.pound, p.climb, p.glide, p.charge, p.riding = 0, False, False, 0, None
        p.x, p.y, p.vx, p.vy = q.x, q.y + q.h - p.h, 0.0, 0.0
        self.sfx('swoop')

    def follow_home(self, p):
        """The second one on the pole: down it, and to the hut behind the first."""
        if p.pole == 1:
            p.y = min(p.y + 2, 12 * T - p.h) if p.y + p.h < 12 * T else p.y
            if p.y + p.h >= 12 * T:
                p.pole = 2
        elif self.flag_phase >= 2 and not p.hidden:
            p.pole += 1
            if p.pole > 16:             # a step behind
                p.face = -1 if self.L.backwards else 1
                p.hidden = self.walk_home(p)
