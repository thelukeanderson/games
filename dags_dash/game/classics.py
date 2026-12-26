"""Three old favourites of the platform game, in Norwegian dress. Mixed into World.

    the thunder drum    bump it, pound it or send a shell into it, and every enemy standing on the
                        ground on the screen is knocked out. It works once.
    the rowan ring      jump through it and eight rowan berries appear for a while. All eight earn
                        a power-up, or an extra life if Dag has the best already. Miss some, and the
                        ring comes back for another try.
    the gjenganger      a shy ghost: it floats after Dag through walls and all, but only behind his
                        back. Look at it and it hides its face and stays where it is. Nothing but a
                        Selbu star knocks it out.
"""
import math

from .body import Body
from .consts import T, W

RING_TIME = 720         # frames the berries stay
BERRIES = 8             # to each ring
SHADE_PACE = 0.75       # its top speed: slower than Dag walks
SHADE_GAIN = 0.02       # how gently it sets off, so there is time to turn round
SHADE_LEASH = 13 * T    # how far from its haunt it follows him


class Classics:
    # ---------- the thunder drum ----------
    def beat_drum(self, tx, ty):
        """Thunder rolls through the ground: whatever stands on it, on the screen, is thrown over."""
        self.sfx('thunder')
        self.feel('pound')
        self.shake = max(self.shake, 24)
        self.parts.append(Body(tx * T + T / 2, ty * T + T, 0, 0, k='ring', t=16))
        from .world import STOMP_POINTS
        n = 0
        for e in self.enemies:
            grounded = e.on or e.type in ('fox', 'kettle')      # these two never leave the ground
            if grounded and self.hittable(e) and e.x + e.w > self.cam and e.x < self.cam + W:
                self.flip_kill(e, 0)
                self.award(STOMP_POINTS, n, e.x, e.y)
                n += 1

    # ---------- the rowan ring ----------
    def place_ring(self, x, y):
        self.ring = Body(x * T - 2, y * T - 6, 20, 28)

    def update_ring(self):
        P = self.P
        ring = self.ring
        if not ring or ring.dead:
            return
        if not self.ring_t:
            if P.overlaps(ring):
                self.ring_t = RING_TIME
                for b in self.berries:
                    b.dead = False
                self.sfx('surprise')
                self.events.append(('banner', 'EIGHT ROWAN BERRIES!'))
            return
        for b in self.berries:
            if not b.dead and P.overlaps(b):
                b.dead = True
                got = self.berries_got()
                self.sfx('ding')
                self.run['score'] += 100
                self.level_score += 100
                self.parts.append(Body(b.x, b.y, 0, 0, k='txt', vy=-0.6, t=45, text=str(got)))
                if got == len(self.berries):
                    self.ring_done(b)
                    return
        self.ring_t -= 1
        if not self.ring_t:
            self.sfx('swoop')           # too late: but the ring is back

    def berries_got(self):
        return sum(b.dead for b in self.berries)

    def ring_done(self, b):
        P = self.P
        self.ring.dead = True
        self.ring_t = 0
        if P.size == 2:
            self.one_up(b.x, b.y - 10)
        else:
            # life: it falls to the ground like something dropped, and so can always be fetched
            self.items.append(Body(b.x, b.y, 14, 14, type='crystal' if P.size else 'berry', rise=0, life=1))
            self.sfx('appear')

    # ---------- the gjenganger ----------
    def place_shade(self, x, y):
        return Body(x * T + 1, y * T + 1, 14, 14, type='shade', state='walk', active=False, t=x * 7, grace=0, chain=0,
                    wings=False, ox=x * T + 1, oy=y * T + 1, pace=0.0, shy=True)

    def update_shade(self, e):
        P = self.P
        e.t += 1
        dx, dy = P.x + P.w / 2 - e.x - e.w / 2, P.y + P.h / 2 - e.y - e.h / 2
        e.shy = dx * P.face < 0         # he is looking its way
        if e.shy or self.state != 'play':
            e.pace = 0.0
            return
        if math.hypot(P.x - e.ox, P.y - e.oy) > SHADE_LEASH:
            dx, dy = e.ox - e.x, e.oy - e.y     # too far from its haunt: back it goes
        far = math.hypot(dx, dy)
        e.pace = min(e.pace + SHADE_GAIN, SHADE_PACE * self.pace, far)
        if far:
            e.vx, e.vy = dx / far * e.pace, dy / far * e.pace
            e.x += e.vx
            e.y += e.vy
