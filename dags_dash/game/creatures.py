"""The creatures that live only in the outer realms, two to each, and each with its realm's trick.
Mixed into World. Those in FREE move by themselves; the others walk like a lemming, and prepare()
decides how before the ordinary rules move them.

    the Deep Fjord      eel: darts out of its hole and back.  crab: scuttles at Dag, then rests
    the Storm Isles     petrel: rides the gusts, and swoops.  sheep: its wool bounces Dag sky high,
                        except while it crackles with the storm
    Moon Mountain       hare: leaps right over Dag.  calf: floats, and is as good as a balloon to jump on
    the Workshop        clock: a wind-up troll; stomp it and it whirs off, bowling over the others.
                        kettle: boils over, and its steam lifts whoever is in it
"""
import math

from .body import Body, sign
from .consts import T, W

FREE = ('eel', 'petrel', 'calf', 'kettle')
WALKERS = ('crab', 'sheep', 'hare', 'clock')
ALL = FREE + WALKERS

EEL_REACH = 52          # how far out it darts
EEL_WARN = 26           # frames its eyes glow first
SHEEP_CYCLE = 320       # frames from calm to crackling and round again
SHEEP_SPARKS = 110      # of which it crackles this long
SHEEP_WARN = 40         # and its wool stands on end this long before
CALF_HOP = -8.2         # how high a moon calf throws him
WOOL_HOP = -8.6
KETTLE_CYCLE = 210
KETTLE_STEAM = 70
KETTLE_WARN = 36        # the lid rattles
STEAM_H = 76            # how tall the steam stands
STEAM_LIFT = -4.2
WIND_UP = 40            # frames a clockwork troll ticks before it goes
WIND_RUN = 170          # and runs


class Creatures:
    def place_creature(self, kind, x, y):
        base = dict(type=kind, active=False, t=(x * 37) % 120, grace=0, chain=0, state='walk', wings=False)
        left, foot = x * T + 1, (y + 1) * T
        if kind == 'eel':
            return Body(left, foot - 11, 16, 10, **dict(base, state='hide', ox=left, way=-1))
        if kind == 'petrel':
            return Body(left, y * T, 16, 12, **dict(base, state='fly', oy=y * T, vx=-1.1 * self.pace, swoop=0.0))
        if kind == 'calf':
            return Body(x * T - 2, y * T, 20, 16, **dict(base, state='float', oy=y * T, dip=0.0))
        if kind == 'kettle':
            return Body(left, foot - 15, 14, 15, **dict(base, state='boil'))
        speed = {'crab': 0.0, 'sheep': -0.25, 'hare': 0.0, 'clock': -0.5}[kind] * self.pace
        return Body(left, foot - 14, 14, 14, **dict(base, vx=speed))

    # ---------- those that move by themselves ----------
    def update_eel(self, e):
        P = self.P
        e.t -= 1
        if e.state == 'hide':
            dx = P.x + P.w / 2 - (e.ox + 8)
            if e.t <= 0 and 12 < abs(dx) < 92 and abs(P.y + P.h / 2 - e.y - 5) < 26:
                e.state, e.t, e.way = 'peek', EEL_WARN, sign(dx)
                self.sfx('crack')
        elif e.state == 'peek' and e.t <= 0:
            e.state, e.t = 'dart', 44
            self.sfx('swoop')
        elif e.state == 'dart' and e.t <= 0:
            e.state, e.t = 'hide', 80
        out = math.sin(min(1.0, (44 - e.t) / 44) * math.pi) if e.state == 'dart' else 0.0
        e.x = e.ox + e.way * EEL_REACH * out

    def update_petrel(self, e):
        P = self.P
        e.t += 1
        if e.x < self.cam - 60:
            e.vx = abs(e.vx)
        elif e.x > self.cam + W + 60:
            e.vx = -abs(e.vx)
        e.x += e.vx + self.gust() * 1.5 + (0.6 * math.sin(e.t / 40) if self.L.storm else 0)
        dx = P.x - e.x
        if not e.swoop and sign(dx) == sign(e.vx) and 20 < abs(dx) < 70 and P.y > e.y + 20:
            e.swoop = 1.0
            self.sfx('swoop')
        if e.swoop:
            e.swoop = min(e.swoop + 1, 110) % 110
        e.y = e.oy + math.sin(e.t / 22) * 8 + math.sin(e.swoop / 110 * math.pi) * 74

    def update_calf(self, e):
        e.t += 1
        e.dip *= 0.93
        e.y = e.oy + math.sin(e.t / 50) * 14 + e.dip
        e.vx = math.cos(e.t / 130) * 0.25
        e.x += e.vx

    def update_kettle(self, e):
        e.t = (e.t + 1) % KETTLE_CYCLE
        if e.t == KETTLE_CYCLE - KETTLE_STEAM:
            self.sfx('hiss')
        if self.steaming(e) and e.state != 'flip':
            for P in self.each():
                if self.state == 'play' and not P.climb and P.x + P.w > e.x + 1 and P.x < e.x + e.w - 1 and e.y - STEAM_H < P.y + P.h <= e.y + 2:
                    P.vy, P.on, P.pound = max(P.vy - 1.4, STEAM_LIFT), False, 0
                    P.riding = None
                    self.left_ground()

    @staticmethod
    def steaming(e):
        return e.t >= KETTLE_CYCLE - KETTLE_STEAM

    # ---------- those that walk ----------
    @staticmethod
    def crackling(e):
        return e.t % SHEEP_CYCLE >= SHEEP_CYCLE - SHEEP_SPARKS

    def prepare(self, e):
        """Decide what a walking creature does this frame, before it is moved."""
        P = self.P
        dx = P.x - e.x
        if e.type == 'sheep':
            e.t += 1
            if e.t % SHEEP_CYCLE == SHEEP_CYCLE - SHEEP_SPARKS:
                self.sfx('crackle')
        elif e.type == 'crab':
            e.t -= 1
            if e.t <= 0:
                if e.vx:
                    e.vx, e.t = 0.0, 55
                elif abs(dx) < 110 and abs(P.y + P.h - e.y - e.h) < 56:
                    e.vx, e.t = sign(dx) * 1.7 * self.pace, 46
        elif e.type == 'hare':
            if e.on:
                e.vx = 0.0
                e.t -= 1
                if e.t <= 0 and abs(dx) < 150:
                    g = self.L.gravity
                    e.vy, e.on = -5.2 * math.sqrt(g), False
                    e.vx = sign(dx) * min(2.4, 0.9 + abs(dx) / 45) * self.pace
                    e.t = 70
                    self.sfx('pat')
        elif e.type == 'clock':
            if e.state == 'wound':
                e.t -= 1
                e.vx = 0.0
                if e.t <= 0:
                    e.state, e.t, e.chain = 'kicked', WIND_RUN, 0
                    e.vx = e.way * 3.0
                    e.grace = 10
                    self.sfx('kick')
            elif e.state == 'kicked':
                e.t -= 1
                if e.t <= 0:
                    e.state, e.vx = 'walk', -0.5 * self.pace * sign(dx or 1) * -1

    # ---------- meeting Dag ----------
    def touch_creature(self, e, inp, stomp):
        """Dag, on dry land and with no star, ran into one of them."""
        P = self.P
        kind = e.type
        if kind == 'sheep':
            if self.crackling(e):
                self.hurt()
            elif stomp:
                self.throw_up(WOOL_HOP if inp.jump else WOOL_HOP * 0.75)
            return                      # otherwise it only looks at him
        if kind == 'calf':
            if P.vy > 0 and P.y + P.h - e.y < 12:
                self.throw_up((CALF_HOP if inp.jump else CALF_HOP * 0.75) * math.sqrt(self.L.gravity))
                e.dip = 12.0
            return
        if kind == 'clock':
            if stomp and e.state in ('walk', 'kicked'):
                self.bounce(inp, e.x, e.y)
                self.sfx('stomp')
                e.state, e.t, e.vx = 'wound', WIND_UP, 0.0
                e.way = 1 if P.x + P.w / 2 < e.x + e.w / 2 else -1
            elif e.state == 'walk' or e.state == 'kicked' and e.grace <= 0:
                self.hurt()
            return
        if stomp and kind in ('petrel', 'hare', 'crab') or stomp and kind == 'kettle' and not self.steaming(e):
            self.bounce(inp, e.x, e.y)
            self.sfx('stomp')
            e.state, e.vx, e.vy = 'flip', 0, 0
            return
        if kind == 'kettle' and stomp:
            return                      # the steam has him
        self.hurt()

    def throw_up(self, vy):
        self.P.vy = vy
        self.P.on = False
        self.P.pound = 0
        self.P.squash = 0.2
        self.P.riding = None
        self.left_ground()
        self.sfx('spring')
