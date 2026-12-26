"""Bukken, the billy goat. Dag jumps on his back and rides him, from level to level if they both get
there. Mixed into World.

On his back: Run bites whatever is in front (a gem for each), a second press of jump in the air is
another small hop, spikes are nothing to his hooves, and the first thing that hurts Dag only frightens
the goat, who bolts: jump on again to catch him. Down and jump together hops off, with a good push up.
He waits outside where a giant lives.
"""
from .body import Body
from .consts import H, SOLID, T, W

UP = 8                  # how much taller Dag is on his back
BITE = 16               # frames a bite takes
REACH = 24              # how far in front of Dag it goes
HOP = -4.6              # the second hop
HOP_OFF = -6.4
SHY = 12                # frames after hopping off before Dag can land on him again
FRIGHT = 40             # and after a fright, before he lets himself be caught
BOLT = 2.0              # how fast he runs when he is frightened
BOLT_TIME = 420         # and for how long before he is gone for good
FOOD = ('lemming', 'snail', 'hedgehog', 'urchin', 'crab', 'hare', 'fish', 'salmon', 'gull', 'petrel')


class Goats:
    def goat_welcome(self):
        """Is this a level he can be ridden into?"""
        L = self.L
        return not (L.boss or L.fight or L.skis or L.cart)

    def bring_goat(self):
        """The start of a level: he comes along if Dag rode him to the end of the last."""
        P = self.P
        if self.run.get('goat') and self.goat_welcome() and P.form != 'mouse' and self.headroom(P, P.h + UP):
            self.goats = []             # (there is only one of him)
            P.goat = True
            P.y -= UP
            P.h += UP

    def goat_physics(self, g):
        g.vy = min(g.vy + 0.4 * self.L.gravity, 5) if not self.in_water(g) else min(g.vy + 0.06, 1.0)
        g.x += g.vx
        if self.collide_x(g):
            g.vx = -g.vx
        g.y += g.vy
        self.collide_y(g)

    def update_goats(self):
        for g in self.goats:
            if g.rest:
                g.rest -= 1
            if g.state == 'bolt':
                g.t -= 1
                if g.t <= 0 and not self.cam - 24 < g.x < self.cam + W + 24:
                    g.dead = True
                    continue
            elif g.state == 'home':     # after Dag, to the hut
                P = self.main
                far = P.x - g.x
                g.vx = 0.0 if P.hidden or abs(far) < 20 else 1.2 if far > 0 else -1.2
            else:
                g.vx = 0.0
            if g.vx:
                g.left = g.vx < 0
            self.goat_physics(g)
            if g.y > H + 16:
                g.dead = True
            else:
                for _ in self.each():
                    if self.state == 'play' and not g.dead and self.can_mount(g):
                        self.get_on(g)
        self.goats = [g for g in self.goats if not g.dead]

    def can_mount(self, g):
        P = self.P
        return not (P.goat or g.rest or P.on or P.carry or P.load or P.lifted or self.P.mount or self.P.held or P.climb) and P.form != 'mouse' \
            and P.vy > 0 and P.overlaps(g) and P.y + P.h - g.y < 11

    def get_on(self, g):
        P = self.P
        x, y, h = P.x, P.y, P.h
        tall = (21 if P.size else 14) + UP
        P.x, P.y = g.x, g.y + g.h - h
        if not self.headroom(P, tall):
            P.x, P.y = x, y             # no room up there
            return
        g.dead = True
        P.crouch, P.goat, P.pound = False, True, 0
        P.vy, P.vx = 0.0, P.vx * 0.5
        P.hopped, P.bite = False, 0
        P.squash = -0.15
        self.set_height(tall - UP)      # (which adds him on again)
        self.left_ground()
        self.run['goat'] = True
        self.sfx('bleat')
        self.feel('stomp')

    def get_off(self, state='wait'):
        """Off his back, leaving him where they were."""
        P = self.P
        if not P.goat:
            return None
        P.goat, P.bite = False, 0
        self.run['goat'] = False
        foot = P.y + P.h
        g = Body(P.x, foot - 14, 12, 14, state=state, t=BOLT_TIME, rest=SHY, left=P.face < 0)
        self.goats.append(g)
        self.set_height(21 if P.size else 14)
        return g

    def frighten(self):
        """Something hurt: the goat takes it, and is off."""
        P = self.P
        g = self.get_off('bolt')
        g.vx, g.rest = BOLT * P.face, FRIGHT
        P.inv = 100
        P.vy, P.on = -3.4, False
        self.left_ground()
        self.sfx('bleat')
        self.feel('hurt')

    def ride_goat(self, p, inp, wet):
        """What the buttons do on his back. True if Dag has just hopped off."""
        if p.on:
            p.hopped = False
        if inp.jump_pressed and inp.down:
            self.get_off()
            p.vy, p.on, self.P.riding = HOP_OFF, False, None
            self.left_ground()
            self.sfx('jump')
            return True
        if inp.jump_pressed and not (wet or p.on or self.P.coyote or p.hopped):
            foot = int((p.y + p.h + 10) // T)
            if p.vy < 0 or not any(self.solid_at(int(x // T), foot) for x in (p.x, p.x + p.w - 0.01)):
                p.hopped = True
                p.vy = min(p.vy, HOP)
                p.squash = 0.15
                self.sfx('stroke')
                for d in (-1, 1):
                    self.parts.append(Body(p.x + p.w / 2 + d * 5, p.y + p.h, 0, 0, k='dust', vx=d * 0.8, vy=0.2, t=18))
        if p.bite:
            p.bite -= 1
        elif inp.run_pressed:
            p.bite = BITE
            self.sfx('snap')
        if p.bite > BITE // 2:
            self.eat(p)
        return False

    def eat(self, p):
        mouth = Body(p.x + p.w - 4 if p.face > 0 else p.x + 4 - REACH, p.y + p.h - 22, REACH, 22)
        for e in self.enemies:
            if e.type in FOOD and self.hittable(e) and mouth.overlaps(e):
                e.dead = True
                p.bite = BITE // 2
                self.sfx('crunch')
                self.parts.append(Body(e.x + 7, e.y + 6, 0, 0, k='puff', t=10))
                self.coin_pop(int((e.x + e.w / 2) // T), max(1, int(e.y // T)))
                return
