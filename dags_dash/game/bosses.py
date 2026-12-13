"""The five bosses, one at the end of each world, and the things they throw.

Every boss waits until the camera has stopped at its arena, shows its name, then runs a
simple pattern of states. Each pattern has a moment where the boss is open to attack
(usually dazed with stars over its head): stomping it then does 2 damage, and a snowball or
a kicked shell does 1. A hit makes it flash and briefly shrug off further hits.
"""
import math

from .consts import H, T
from .world import Body


def sign(v):
    return (v > 0) - (v < 0)


class Projectile(Body):
    """Something a boss throws or sets off: it falls, may bounce or roll, and hurts Dag."""

    def __init__(self, kind, x, y, w, h, vx=0.0, vy=0.0, grav=0.3, bounces=0, bounce_v=3.0, rolls=False, life=600):
        super().__init__(x, y, w, h, kind=kind, grav=grav, bounces=bounces, bounce_v=bounce_v, rolls=rolls, life=life, t=0)
        self.vx, self.vy = vx, vy

    def update(self, world):
        self.t += 1
        self.vy = min(self.vy + self.grav, 6)
        self.x += self.vx
        if world.collide_x(self) or self.t > self.life:
            self.pop(world)
            return
        self.y += self.vy
        world.collide_y(self)
        if self.on:
            if self.bounces > 0:
                self.bounces -= 1
                self.vy = -self.bounce_v
            elif not self.rolls:
                self.pop(world)
        if self.y > H + 20:
            self.dead = True

    def pop(self, world):
        self.dead = True
        world.parts.append(Body(self.x + self.w / 2, self.y + self.h / 2, 0, 0, k='puff', t=10))
        if self.kind in ('egg', 'shard'):
            world.sfx('crack')

    def touch(self, world):
        world.hurt()


class Boss(Body):
    name = ''
    hp_max = 6
    w = h = 32
    STOMP = ()        # states where a stomp hurts it
    SOFT = ()         # states where snowballs and shells hurt it
    SAFE = ()         # states where bumping into it does not hurt Dag

    def __init__(self, cx, feet):
        super().__init__(cx - self.w / 2, feet - self.h, self.w, self.h)
        self.hp = self.hp_max
        self.state = 'wait'
        self.t = 0
        self.face = -1
        self.inv = 0
        self.stomped = 0     # frames since a stomp in which bumping into it is harmless
        self.anim = 0.0
        self.shown = False   # visible on screen (the mole hides underground)
        self.count = 0

    # --- what the world asks ---
    def vulnerable(self):
        return self.inv == 0 and self.state in self.SOFT

    def stompable(self):
        return self.inv == 0 and self.state in self.STOMP

    def hit(self, world, dmg):
        if self.state == 'defeated':
            return
        self.hp -= dmg
        self.inv = 50
        world.shake = max(world.shake, 10)
        world.sfx('boss_hit')
        world.feel('boss' if self.hp > 0 else 'beaten')
        if self.hp <= 0:
            self.hp = 0
            self.state = 'defeated'
            self.vx = 1.2 * -self.face
            self.vy = -5
            world.sfx('boss_die')
            world.boss_beaten()
        else:
            self.after_hit(world)

    def after_hit(self, world):
        pass

    # --- every frame ---
    def update(self, world):
        self.anim += 1
        if self.inv > 0:
            self.inv -= 1
        if self.stomped > 0:
            self.stomped -= 1
        if self.state == 'defeated':
            self.vy += 0.3
            self.x += self.vx
            self.y += self.vy
            return
        if self.state == 'wait':
            self.shown = True
            if world.arena_locked():
                self.state = 'intro'
                self.t = 100
                world.events.append(('banner', self.name))
                world.sfx('roar')
            return
        self.t -= 1
        self.think(world)
        if world.state == 'play' and self.shown and world.P.overlaps(self):
            self.touch(world)

    def touch(self, world):
        P = world.P
        from_above = P.vy > 0 and P.y + P.h - self.y < 12
        if from_above and self.stompable():
            self.hit(world, 2)
            self.stomped = 50
            P.vy = -6.4
            world.left_ground()
            world.sfx('stomp')
        elif from_above and (self.state in self.SAFE or self.inv > 0):
            P.vy = -4
            world.left_ground()
        elif self.stomped > 0:
            # a boss that was just stomped is harmless for a moment: otherwise Dag, still coming
            # down from his bounce, lands on it the moment it gets up and is hurt for his stomp.
            # (A snowball or a shell does not buy this: the boss stays dangerous.)
            P.x = self.x - P.w if P.x + P.w / 2 < self.x + self.w / 2 else self.x + self.w
        elif self.state not in self.SAFE:
            world.hurt()
            # push Dag away so he is not hit again the moment he blinks back in
            P.vx = 2.5 if P.x + P.w / 2 > self.x + self.w / 2 else -2.5
        else:
            P.x = self.x - P.w if P.x + P.w / 2 < self.x + self.w / 2 else self.x + self.w

    # --- helpers ---
    def face_dag(self, world):
        self.face = 1 if world.P.x + world.P.w / 2 > self.x + self.w / 2 else -1

    def fall(self, world):
        self.vy = min(self.vy + 0.4, 6)
        self.x += self.vx
        hit_wall = world.collide_x(self)
        self.y += self.vy
        world.collide_y(self)
        return hit_wall

    def arena(self, world):
        a = world.L.arena * T
        return a, a + 20 * T

    def drop_icicles(self, world, n):
        a, b = self.arena(world)
        for i in range(n):
            x = world.rand.uniform(a + 24, b - 32)
            world.hazards.append(Body(x, 2 * T, 8, 14, kind='icicle', state='shake', t=30 + i * 12))

    def sprite(self, world):
        """(sprite name, frame, face, upside down, y offset) for drawing."""
        raise NotImplementedError


class Moose(Boss):
    """World 1: the Great Moose. Walks, paws the ground, lowers its antlers and charges at
    Dag, and is dazed when it rams the wall. Once hurt, the crash shakes snails down from
    the birches."""
    name = 'THE GREAT MOOSE'
    hp_max = 6
    w, h = 40, 34
    STOMP = ('walk', 'windup', 'dazed')
    SOFT = ('walk', 'windup', 'dazed')
    SAFE = ('dazed',)

    def think(self, world):
        anger = self.hp_max - self.hp
        if self.state == 'intro':
            self.face_dag(world)
            if self.t <= 0:
                self.state, self.t = 'walk', 100
        elif self.state == 'walk':
            self.face_dag(world)
            self.vx = self.face * (0.6 + anger * 0.12)
            self.fall(world)
            if self.t <= 0:
                self.state, self.t, self.vx = 'windup', 40, 0
                world.sfx('roar')
        elif self.state == 'windup':
            self.fall(world)
            if self.t <= 0:
                self.state = 'charge'
                self.vx = self.face * (3.0 + anger * 0.25)
                world.sfx('swoop')
        elif self.state == 'charge':
            if self.fall(world):
                self.state, self.t, self.vx = 'dazed', 110, 0
                world.shake = 24
                world.sfx('thud')
                if self.hp <= 4:
                    a, b = self.arena(world)
                    x = world.rand.uniform(a + 40, b - 56)
                    world.enemies.append(Body(x, 2 * T, 14, 14, type='snail', vx=-0.5, state='walk', active=True,
                                              t=0, grace=0, chain=0))
        elif self.state == 'dazed':
            self.fall(world)
            if self.t <= 0:
                self.state, self.t = 'walk', 90

    def after_hit(self, world):
        if self.state == 'dazed':
            self.state, self.t = 'walk', 70

    def sprite(self, world):
        jig = math.sin(self.anim * 1.3) * 1.5 if self.state == 'windup' else 0
        if self.state == 'dazed':
            return 'moose_dazed', int(self.anim / 4), self.face, False, 0
        if self.state in ('charge', 'windup'):
            return 'moose_charge', int(self.anim / (2 if self.state == 'charge' else 5)), self.face, False, jig
        return 'moose_walk', int(self.anim / 4), self.face, self.state == 'defeated', 0


class GlimmerMole(Boss):
    """World 2: burrows towards Dag as a moving mound, bursts up under him, hurls crystal
    shards, then stands catching its breath before digging back down."""
    name = 'THE GLIMMER MOLE'
    hp_max = 6
    w, h = 26, 28
    STOMP = ('up', 'throw', 'rest')
    SOFT = ('up', 'throw', 'rest')
    SAFE = ('rest',)

    def think(self, world):
        P = world.P
        fast = self.hp <= 3
        if self.state == 'intro':
            self.shown = True
            if self.t <= 0:
                self.state, self.t = 'sink', 20
        elif self.state == 'sink':
            if self.t <= 0:
                self.state, self.t, self.shown = 'under', 110 if not fast else 80, False
        elif self.state == 'under':
            d = P.x + P.w / 2 - (self.x + self.w / 2)
            self.x += max(-1.6, min(1.6, d * 0.05)) * (1.4 if fast else 1)
            a, b = self.arena(world)
            self.x = max(a + 16, min(b - 16 - self.w, self.x))
            if self.t <= 0:
                self.state, self.t = 'rumble', 35
                world.sfx('crack')
        elif self.state == 'rumble':
            if self.t <= 0:
                self.state, self.t, self.shown = 'up', 30, True
                self.face_dag(world)
                world.shake = 10
                world.sfx('break')
                if P.overlaps(self) and world.state == 'play':
                    world.hurt()
                    P.vy = -5
        elif self.state == 'up':
            if self.t <= 0:
                self.state, self.t, self.count = 'throw', 22, 4 if fast else 3
        elif self.state == 'throw':
            self.face_dag(world)
            if self.t <= 0:
                cx = self.x + self.w / 2
                dist = P.x + P.w / 2 - cx
                world.hazards.append(Projectile('shard', cx - 4, self.y + 2, 8, 8,
                                                vx=max(-3.2, min(3.2, dist / 45)) + world.rand.uniform(-0.4, 0.4),
                                                vy=-5.2, grav=0.22))
                world.sfx('throw')
                self.count -= 1
                self.t = 22
                if self.count <= 0:
                    self.state, self.t = 'rest', 100 if not fast else 75

        elif self.state == 'rest':
            if self.t <= 0:
                self.state, self.t = 'sink', 20

    def after_hit(self, world):
        self.state, self.t = 'sink', 20

    def sprite(self, world):
        if self.state == 'under':
            return 'mound', int(self.anim / 5), 1, False, 0
        if self.state == 'rumble':
            return 'mound', int(self.anim / 2), 1, False, math.sin(self.anim * 2) * 1.5
        sink = 0
        if self.state == 'sink':
            sink = (20 - self.t) / 20 * self.h
        elif self.state == 'up':
            sink = max(0, self.t - 22) / 8 * self.h
        if self.state == 'rest':
            return 'mole_dazed', int(self.anim / 4), self.face, False, 0
        if self.state == 'throw' and self.t > 12:
            return 'mole_throw', 0, self.face, False, sink
        return 'mole_idle', int(self.anim / 5), self.face, self.state == 'defeated', sink


class SeaEagle(Boss):
    """World 3: a white-headed sea eagle. Circles high above dropping eggs, then dives at
    Dag. If it misses it tumbles into the ground and sits dazed for a moment."""
    name = 'THE SEA EAGLE'
    hp_max = 6
    w, h = 34, 24
    STOMP = ('landed',)
    SOFT = ('hover', 'aim', 'landed', 'rise')
    SAFE = ('landed',)
    SKY = 36

    def think(self, world):
        P = world.P
        fast = self.hp <= 3
        if self.state == 'intro':
            self.y += (self.SKY - self.y) * 0.05
            self.face_dag(world)
            if self.t <= 0:
                self.state, self.t = 'hover', 200
        elif self.state == 'hover':
            target = P.x + P.w / 2 - self.w / 2 + math.sin(self.anim * 0.02) * 70
            a, b = self.arena(world)
            target = max(a + 4, min(b - 4 - self.w, target))
            self.vx = max(-1.6, min(1.6, (target - self.x) * 0.04))
            self.x += self.vx
            self.face = 1 if self.vx > 0 else -1
            self.y = self.SKY + math.sin(self.anim * 0.06) * 6
            if self.t % (40 if fast else 60) == 0:
                world.hazards.append(Projectile('egg', self.x + self.w / 2 - 4, self.y + self.h, 8, 10, grav=0.2))
                world.sfx('throw')
            if self.t <= 0:
                self.state, self.t = 'aim', 30
                world.sfx('roar')
        elif self.state == 'aim':
            self.face_dag(world)
            self.y -= 0.5
            if self.t <= 0:
                tx = P.x + P.w / 2 - self.w / 2
                ty = 13 * T - self.h
                d = math.hypot(tx - self.x, ty - self.y) or 1
                sp = 5.5 if fast else 4.5
                self.vx, self.vy = (tx - self.x) / d * sp, (ty - self.y) / d * sp
                self.state = 'swoop'
                world.sfx('swoop')
        elif self.state == 'swoop':
            self.x += self.vx
            self.y += self.vy
            if world.collide_x(self):
                self.vx = 0
            if self.y + self.h >= 13 * T:
                self.y = 13 * T - self.h
                self.state, self.t, self.vx, self.vy = 'landed', 100 if not fast else 80, 0, 0
                world.shake = 14
                world.sfx('thud')
        elif self.state == 'landed':
            if self.t <= 0:
                self.state = 'rise'
        elif self.state == 'rise':
            self.y -= 2
            if self.y <= self.SKY:
                self.state, self.t = 'hover', 180

    def after_hit(self, world):
        if self.state == 'landed':
            self.state = 'rise'

    def sprite(self, world):
        if self.state == 'landed':
            return 'eagle_landed', int(self.anim / 4), self.face, False, 0
        if self.state == 'swoop':
            return 'eagle_swoop', 0, self.face, False, 0
        return 'eagle_fly', int(self.anim / 6), self.face, self.state == 'defeated', 0


class ForestTroll(Boss):
    """World 4: lumbers after Dag throwing rolling logs, then leaps and slams the ground,
    sending shockwaves both ways. The slam leaves it dazed."""
    name = 'THE FOREST TROLL'
    hp_max = 8
    w, h = 36, 60
    STOMP = ('dazed',)
    SOFT = ('walk', 'raise', 'dazed')
    SAFE = ('dazed',)
    wave = 'wave_night'
    art = 'troll'
    # tuned a little gentler than at first: a longer daze, slower logs and shockwaves, and
    # less of a speed-up as it is hurt
    DAZE = 180          # frames it stays dazed after a slam (was 140)
    LOG_SPEED = 1.7     # how fast its logs roll (was 2.0)
    WAVE_SPEED = 2.2    # how fast the shockwaves run (was 2.6)
    SPEED_UP = 0.035    # extra walking speed for each hit taken (was 0.05)

    def think(self, world):
        if self.state == 'intro':
            self.face_dag(world)
            self.fall(world)
            if self.t <= 0:
                self.state, self.t, self.count = 'walk', 60, 0
        elif self.state == 'walk':
            self.face_dag(world)
            self.vx = self.face * (0.45 + (self.hp_max - self.hp) * self.SPEED_UP)
            self.fall(world)
            if self.t <= 0:
                self.vx = 0
                if self.count < 3:
                    self.state, self.t = 'raise', 36
                else:
                    self.leap(world)
        elif self.state == 'raise':
            self.fall(world)
            if self.t <= 0:
                self.throw(world)
                self.count += 1
                self.state, self.t = 'walk', 50
        elif self.state == 'air':
            self.fall(world)
            if self.on:
                self.slam(world)
        elif self.state == 'pound':
            self.fall(world)
            if self.t <= 0:
                self.state, self.t = 'dazed', self.DAZE
        elif self.state == 'dazed':
            self.fall(world)
            if self.t <= 0:
                self.state, self.t, self.count = 'walk', 60, 0

    def throw(self, world):
        cx = self.x + self.w / 2
        world.hazards.append(Projectile('log', cx - 11, self.y + 10, 22, 12, vx=self.face * self.LOG_SPEED, vy=-2, rolls=True))
        world.sfx('throw')

    def leap(self, world):
        self.state = 'air'
        self.vy = -7.5
        self.vx = max(-2.2, min(2.2, (world.P.x - self.x) / 50))
        world.sfx('roar')

    def slam(self, world):
        self.vx = 0
        self.state, self.t = 'pound', 30
        world.shake = 28
        world.sfx('thud')
        feet = self.y + self.h
        for d in (-1, 1):
            x = self.x + self.w / 2 + d * 20 - 7
            world.hazards.append(Projectile(self.wave, x, feet - 10, 14, 10, vx=d * self.WAVE_SPEED, grav=0.3, rolls=True))

    def after_hit(self, world):
        if self.state == 'dazed':
            self.state, self.t, self.count = 'walk', 50, 0

    def sprite(self, world):
        base = self.art
        if self.state == 'dazed':
            return base + '_dazed', int(self.anim / 4), self.face, False, 0
        if self.state in ('raise',):
            return base + '_raise', 0, self.face, False, 0
        if self.state in ('pound', 'air'):
            return base + '_pound', 0, self.face, False, 0
        frame = int(self.anim / 6) if abs(self.vx) > 0.01 else 0
        return base + '_walk', frame, self.face, self.state == 'defeated', 0


class MountainKing(ForestTroll):
    """World 5, the last boss: the Mountain King of Jotunheimen. Throws bouncing snowballs
    and makes icicles rain when he slams. Below half health he gets angry and leaps straight
    at Dag, twice in a row."""
    name = 'THE MOUNTAIN KING'
    hp_max = 10         # was 12: five stomps, not six
    wave = 'wave_snow'
    art = 'king'
    # tuned a little gentler than at first (he also has the Forest Troll's longer daze, slower
    # shockwaves and smaller speed-up): two snowballs a throw, not three, and fewer icicles
    SNOWBALLS = ((1.4, -4.5), (2.2, -3.5))      # (speed, lift) of each snowball in a throw
    ICICLES = (2, 3)                            # icicles a slam brings down: calm, furious

    def think(self, world):
        if self.hp <= self.hp_max // 2 and not getattr(self, 'angry', False) and self.state not in ('air', 'pound', 'dazed'):
            self.angry = True
            world.sfx('roar')
            world.shake = 30
            world.events.append(('banner', 'THE KING IS FURIOUS!'))
            self.count = 3
        if self.state == 'walk' and getattr(self, 'angry', False) and self.t <= 0:
            self.leap(world)
            self.leaps = getattr(self, 'leaps', 0) + 1
            return
        super().think(world)

    def throw(self, world):
        cx = self.x + self.w / 2
        for vx, vy in self.SNOWBALLS:
            world.hazards.append(Projectile('snowball', cx - 5, self.y + 6, 10, 10, vx=self.face * vx, vy=vy,
                                            grav=0.25, bounces=1, bounce_v=3))
        world.sfx('throw')

    def slam(self, world):
        super().slam(world)
        self.drop_icicles(world, self.ICICLES[1] if getattr(self, 'angry', False) else self.ICICLES[0])
        if getattr(self, 'angry', False):
            if getattr(self, 'leaps', 0) < 2:
                self.state, self.t = 'walk', 20   # straight into another leap
            else:
                self.leaps = 0

    def leap(self, world):
        super().leap(world)
        if getattr(self, 'angry', False):
            self.vy = -8.5
            self.vx = max(-3, min(3, (world.P.x - self.x) / 45))


BOSSES = {'moose': Moose, 'mole': GlimmerMole, 'eagle': SeaEagle, 'troll': ForestTroll, 'king': MountainKing}


def make(kind, x, feet):
    """The boss of this kind, standing centred on tile column x's left edge + 8, feet at `feet`."""
    return BOSSES[kind](x + T / 2, feet)
