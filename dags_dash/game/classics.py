"""Old favourites of the platform game, in Norwegian dress. Mixed into World.

    the thunder drum    bump it, pound it or send a shell into it, and every enemy standing on the
                        ground on the screen is knocked out. It works once.
    the rowan ring      jump through it and eight rowan berries appear for a while. All eight earn
                        a power-up, or an extra life if Dag has the best already. Miss some, and the
                        ring comes back for another try.
    the gjenganger      a shy ghost: it floats after Dag through walls and all, but only behind his
                        back. Look at it and it hides its face and stays where it is. Nothing but a
                        Selbu star knocks it out.
    Garm                the hound of the underworld, on a chain. He growls, then throws himself at Dag as
                        far as the chain goes. Nothing knocks him out but a star; a ground pound on his
                        post sets him free, and he is glad of it.
    the powder keg      walks about like a lemming. A stomp lights it: kick it, or carry it and throw it,
                        before it goes off. It opens bricks and cracked rock.
    the music block     bounces Dag, higher with jump held, and plays the next note of a tune each time.
"""
import math

from .body import Body
from .consts import T, W

RING_TIME = 720         # frames the berries stay
BERRIES = 8             # to each ring
SHADE_PACE = 0.75       # its top speed: slower than Dag walks
SHADE_GAIN = 0.02       # how gently it sets off, so there is time to turn round
SHADE_LEASH = 13 * T    # how far from its haunt it follows him
GARM_LEASH = 72         # how long his chain is
GARM_REST = 110         # frames between lunges
GARM_WARN = 34          # of growling first
GARM_SPEED = 4.6
FUSE = 210              # frames from a stomp to the bang
TUNE = 8                # notes in the music blocks' tune (note1.wav and on)
MUSIC_HOP = (-5.4, -7.8)    # the bounce, and with jump held
BLAST = 36              # how far the bang reaches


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

    # ---------- music blocks ----------
    def land_on_music(self, p, inp):
        """The first notes of In the Hall of the Mountain King, one for each bounce."""
        if not p.on or self.P.riding:
            return
        tx, ty = int((p.x + p.w / 2) // T), int((p.y + p.h + 1) // T)
        if not (0 <= ty < len(self.rows) and 0 <= tx < self.L.len) or self.rows[ty][tx] != '$':
            return
        p.vy = MUSIC_HOP[bool(inp.jump)]
        p.on = False
        p.pound = 0
        p.squash = 0.2
        self.left_ground()
        self.bumps[(tx, ty)] = 8
        self.sfx(f'note{self.tune % TUNE + 1}')
        self.tune += 1

    # ---------- the rowan ring ----------
    def place_ring(self, x, y):
        self.ring = Body(x * T - 2, y * T - 6, 20, 28)

    def update_ring(self):
        ring = self.ring
        if not ring or ring.dead:
            return
        if not self.ring_t:
            if any(P.overlaps(ring) for P in self.players):
                self.ring_t = RING_TIME
                for b in self.berries:
                    b.dead = False
                self.sfx('surprise')
                self.events.append(('banner', 'EIGHT ROWAN BERRIES!'))
            return
        for b in self.berries:
            if not b.dead and self.toucher(b):
                b.dead = True
                got = self.berries_got()
                self.sfx('ding')
                self.run['score'] += 100
                self.level_score += 100
                self.parts.append(Body(b.x, b.y, 0, 0, k='txt', vy=-0.6, t=45, text=str(got)))
                if got == len(self.berries):
                    self.ring_done(b)
                    self.P = self.main
                    return
        self.P = self.main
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

    # ---------- Garm, the hound on the chain ----------
    def place_garm(self, x, y):
        foot = (y + 1) * T
        return Body(x * T - 2, foot - 16, 20, 16, type='garm', state='walk', active=False, t=x * 11 % 60, grace=0, chain=0, wings=False,
                    px=x * T + T / 2, foot=foot, left=True)

    def update_garm(self, e):
        P = self.P
        e.t += 1
        cx, cy = e.x + e.w / 2, e.y + e.h / 2
        if e.state == 'walk':           # up and down by his post, in short hops
            home = e.px + math.sin(e.t * 0.02) * 22 - e.w / 2
            e.vx = max(-0.8, min(0.8, home - e.x))
            e.x += e.vx
            e.vy = -2.2 if e.y >= e.foot - e.h else e.vy + 0.25
            e.y = min(e.y + e.vy, e.foot - e.h)
            e.left = P.x < e.x
            if e.t >= GARM_REST / self.pace and abs(P.x + P.w / 2 - e.px) < GARM_LEASH + 46 and abs(P.y + P.h - e.foot) < 90:
                e.state, e.t = 'warn', 0
                self.sfx('squawk')
        elif e.state == 'warn':
            e.y = min(e.y + 2, e.foot - e.h)
            if e.t >= GARM_WARN:
                dx, dy = P.x + P.w / 2 - cx, P.y + P.h / 2 - cy
                far = math.hypot(dx, dy) or 1
                e.vx, e.vy = dx / far * GARM_SPEED, dy / far * GARM_SPEED
                e.state, e.t, e.left = 'lunge', 0, dx < 0
                self.sfx('swoop')
        elif e.state == 'lunge':
            e.x += e.vx
            e.y = min(e.y + e.vy, e.foot - e.h)
            dx, dy = e.x + e.w / 2 - e.px, e.y + e.h / 2 - e.foot + 8
            far = math.hypot(dx, dy)
            if far >= GARM_LEASH:       # the end of the chain
                e.x += dx / far * (GARM_LEASH - far)
                e.y += dy / far * (GARM_LEASH - far)
                e.state, e.t = 'taut', 0
                self.sfx('clack')
            elif e.t > 50:
                e.state, e.t = 'taut', 0
        elif e.state == 'taut':
            if e.t > 26:
                e.y = min(e.y + 1.5, e.foot - e.h)
                e.x += max(-1.2, min(1.2, e.px - e.w / 2 - e.x))
                if abs(e.px - e.w / 2 - e.x) < 3 and e.y >= e.foot - e.h:
                    e.state, e.t, e.vy = 'walk', 0, 0.0
        else:                           # free, and off home
            e.x += e.vx
            e.vy = -4.0 if e.y >= e.foot - e.h else e.vy + 0.25
            e.y = min(e.y + e.vy, e.foot - e.h)
            if not self.cam - 40 < e.x < self.cam + W + 40:
                e.dead = True

    def pound_posts(self, p):
        """A ground pound on Garm's post breaks the chain, and he is nobody's enemy any more."""
        for e in self.enemies:
            if e.type == 'garm' and e.state not in ('free', 'flip') and abs(p.x + p.w / 2 - e.px) < 14 and abs(p.y + p.h - e.foot) < 4:
                e.state, e.vy = 'free', 0.0
                e.vx = 2.6 if e.x + e.w / 2 >= e.px else -2.6
                e.left = e.vx < 0
                self.sfx('break')
                self.sfx('surprise')
                self.add_score(1000, e.px, e.foot - 30)
                for i in range(5):
                    self.coin_pop(int(e.px // T) - 2 + i, int(e.foot // T) - 2)

    # ---------- powder kegs ----------
    def update_kegs(self):
        """A lit fuse burns whatever the keg is doing: lying, sliding, flying or in Dag's arms."""
        for e in self.enemies:
            if e.type == 'keg' and e.fuse and not e.dead and e.state in ('shell', 'kicked', 'carried'):
                e.t = 999                   # (it never wakes up again, as a snail would)
                e.fuse -= 1
                if e.fuse % 30 == 0:
                    self.sfx('tick')
                if not e.fuse:
                    self.blow(e)

    def blow(self, e):
        """Up it goes, with every brick, cracked rock and drift near it, and anyone standing there."""
        if e.dead:
            return
        e.dead = True
        for p in self.players:
            if p.carry is e:
                p.carry = None
        x, y = e.x + e.w / 2, e.y + e.h / 2
        self.sfx('boom')
        self.feel('smash')
        self.shake = max(self.shake, 16)
        self.parts.append(Body(x, y, 0, 0, k='blast', t=22))
        for ty in range(max(0, int((y - BLAST) // T)), min(len(self.rows), int((y + BLAST) // T) + 1)):
            for tx in range(max(0, int((x - BLAST) // T)), min(self.L.len, int((x + BLAST) // T) + 1)):
                if math.hypot(tx * T + 8 - x, ty * T + 8 - y) < BLAST + 6:
                    c = self.rows[ty][tx]
                    if c in 'BT':
                        self.smash(tx, ty)
                    elif c in '%!':
                        self.bump_tile(tx, ty)
        n = 0
        from .world import SHELL_POINTS
        for o in self.enemies:
            if o is not e and self.hittable(o) and math.hypot(o.x + o.w / 2 - x, o.y + o.h / 2 - y) < BLAST + 8:
                if o.type == 'keg':         # one sets off the next
                    o.state, o.vx, o.t = 'shell', 0.0, 999
                    o.fuse = min(o.fuse or 10, 10)
                    continue
                self.flip_kill(o, 0)
                self.award(SHELL_POINTS, n, o.x, o.y)
                n += 1
        b = self.boss
        if b and b.vulnerable() and math.hypot(b.x + b.w / 2 - x, b.y + b.h / 2 - y) < BLAST + b.w / 2:
            b.hit(self, 1)
        for P in self.each():
            if self.state == 'play' and math.hypot(P.x + P.w / 2 - x, P.y + P.h / 2 - y) < BLAST:
                self.hurt()
