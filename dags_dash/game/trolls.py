"""Troll stone-throwers: an enemy in the levels, and the ones who wander the roads of the map.

In a level, a thrower walks to and fro by its post, hops now and then, and lobs stones at Dag. It lifts
the stone over its head before each throw. A stomp, a snowball or a shell knocks it out.

On the map, each troll in TROLLS stands in the way on one of its roads and moves to the next of them each
time Dag clears a new level. Walking into it means a short fight on one screen (levels/fight-*.txt, with
`fight = yes`: over when no thrower is left). Win, and it drops something for the lunchbox and is gone
for the round. After PATIENCE lost fights it gets bored and leaves, so no road stays blocked for good.
"""
from collections import namedtuple

from . import campaign
from .body import Body
from .consts import T

THROW_EVERY = 104       # frames between stones
THROW_WARN = 24         # of them with the stone held up
POST = 20               # how far it strolls from its post
LOB = -4.3              # how hard a stone goes up
STONE_FALL = 0.17
FLIGHT = 2 * -LOB / STONE_FALL      # frames a stone is in the air
PATIENCE = 3

Troll = namedtuple('Troll', 'roads fight prize')
TROLLS = {
    'moss': Troll((('1-2', '1-4'), ('1-3', '1-4'), ('1-4', '1-B')), 'fight-1', 'berry'),
    'grus': Troll((('2-1', '2-3'), ('2-2', '2-4'), ('2-3', '2-4')), 'fight-2', 'crystal'),
    'kvist': Troll((('4-2', '4-3'), ('4-3', '4-4'), ('4-4', '4-B')), 'fight-3', 'star'),
    'ur': Troll((('5-1', '5-2'), ('5-3', '5-4'), ('5-2', '5-4')), 'fight-2', 'life'),
}


# ---------- on the map ----------
def road_of(slot, name):
    """The road a troll stands on, or None once it is gone."""
    if name in slot['trolls']:
        return None
    roads = TROLLS[name].roads
    return roads[len(slot['journey']) % len(roads)]


def in_the_way(slot, a, b):
    """The troll on the road between two stops, or None."""
    return next((name for name in TROLLS if road_of(slot, name) in ((a, b), (b, a))), None)


def shown(slot):
    """(name, road) of every troll standing where Dag can walk."""
    out = []
    for name in TROLLS:
        road = road_of(slot, name)
        if road and campaign.known(slot, *road) and any(campaign.is_open(slot, s) for s in road):
            out.append((name, road))
    return out


def beaten(slot, name):
    """Dag won. Returns what he really got (see saves.give)."""
    from . import saves
    leave(slot, name)
    return saves.give(slot, TROLLS[name].prize)


def leave(slot, name):
    slot['trolls'] = [n for n in TROLLS if n in slot['trolls'] or n == name]
    slot['falls'].pop(name, None)


def lost(slot, name):
    """Dag lost a life to it. True if that was once too often, and the troll has gone off."""
    slot['lives'] -= 1
    slot['falls'][name] = slot['falls'].get(name, 0) + 1
    if slot['falls'][name] < PATIENCE:
        return False
    leave(slot, name)
    return True


# ---------- in a level ----------
class Throwers:
    def place_thrower(self, x, y):
        return Body(x * T + 1, (y + 1) * T - 22, 14, 22, type='thrower', state='walk', active=False, t=x * 29 % 60, grace=0, chain=0,
                    wings=False, home=x * T + 1, vx=0.5 * self.pace, left=True, thrown=0)

    @staticmethod
    def lifting(e):
        return e.state == 'walk' and e.t >= THROW_EVERY - THROW_WARN

    def prepare_thrower(self, e):
        """What a thrower does this frame, before it is moved."""
        P = self.P
        dx = P.x + P.w / 2 - e.x - e.w / 2
        e.left = dx < 0
        e.t += self.pace
        if abs(e.x - e.home) > POST:
            e.vx = 0.5 * self.pace * (1 if e.home > e.x else -1)
        elif not e.vx:
            e.vx = 0.5 * self.pace
        if e.on:
            ahead = int((e.x + (e.w + 1 if e.vx > 0 else -1)) // T)
            if not self.solid_at(ahead, int((e.y + e.h + 2) // T)):
                e.vx = -e.vx                # it minds the edge
        if e.t >= THROW_EVERY:
            e.t = 0
            e.thrown += 1
            self.throw_stone(e, dx)
            if e.thrown % 3 == 0 and e.on:
                e.vy, e.on = -5.4, False

    def throw_stone(self, e, dx):
        from .bosses import Projectile
        vx = max(-2.4, min(2.4, dx / FLIGHT))
        self.hazards.append(Projectile('stone', e.x + 3, e.y - 8, 8, 8, vx=vx, vy=LOB, grav=STONE_FALL))
        self.sfx('throw' if self.on_screen(e) else 'pat')

    def on_screen(self, e):
        from .consts import W
        return self.cam < e.x + e.w and e.x < self.cam + W

    def fight_over(self):
        """The road is clear once the last thrower is knocked out."""
        return self.L.fight and not any(e.type == 'thrower' and e.state != 'flip' and not e.dead for e in self.enemies)
