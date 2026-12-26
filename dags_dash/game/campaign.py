"""The campaign: ten realms joined in a web, and the rules for what opens what.

Every level, boss, storehouse and village is a stop on the map, and LINKS joins them. Clearing
a level opens every level linked to it, so there are many ways from 1-1 to the Mountain King:
through the giants' five worlds, or round by the four outer realms. A few links are special:
- hidden levels (SECRETS) are found through a second flag in some level's cellar or sky garden,
  and lead on to a level further along;
- troll tunnels (TUNNELS) show on the map once Dag has gone down one;
- a storehouse (a stabbur, HOUSES) in each world has a little game for a power-up;
- a village (VILLAGES) beyond a boss has a winter sport, and a road on out of it;
- the gates of Soria Moria (GATES) open for mittens as well;
- the Mountain King (BOSSES_NEEDED) only fights someone who has beaten other giants.
"""
import math
from collections import namedtuple
from functools import lru_cache
from itertools import permutations

from .consts import H, W

World = namedtuple('World', 'num name norsk theme levels boss boss_name')
Secret = namedtuple('Secret', 'parent opens')      # the level it is found from, the level it opens

# each world's English name, its Norwegian name, and the art theme its levels use
WORLDS = [
    World(1, 'Fjord Meadows', 'Fjordengene', 'meadow', ['1-1', '1-2', '1-3', '1-4'], '1-B', 'the Great Moose'),
    World(2, 'Troll Caves', 'Trollgrottene', 'cave', ['2-1', '2-2', '2-3', '2-4'], '2-B', 'the Glimmer Mole'),
    World(3, 'Midnight Sun Cliffs', 'Midnattssola', 'dusk', ['3-1', '3-2', '3-3', '3-4'], '3-B', 'the Sea Eagle'),
    World(4, 'Northern Lights Forest', 'Nordlysskogen', 'night', ['4-1', '4-2', '4-3', '4-4'], '4-B', 'the Forest Troll'),
    World(5, 'Jotunheimen', 'Home of the Giants', 'snow', ['5-1', '5-2', '5-3', '5-4'], '5-B', 'the Mountain King'),
]
# the secret world: the golden castle of the fairy tale, east of the sun and west of the moon
SORIA = World(6, 'Soria Moria', 'The Golden Castle', 'gold', ['6-1', '6-2', '6-3'], None, None)
# the outer realms: a force of nature (or of trolls) in each, and a giant who lives by it
REALMS = [
    World(7, 'The Deep Fjord', 'Fjorddypet', 'deep', ['7-1', '7-2', '7-3'], '7-B', 'the Kraken'),
    World(8, 'The Storm Isles', 'Stormøyene', 'storm', ['8-1', '8-2', '8-3'], '8-B', 'the Draug'),
    World(9, 'Moon Mountain', 'Månefjellet', 'moon', ['9-1', '9-2', '9-3'], '9-B', 'Hati the Moon Wolf'),
    World(10, 'The Troll Workshop', 'Trollverkstedet', 'work', ['10-1', '10-2', '10-3'], '10-B', 'the Iron Troll'),
]
ALL_WORLDS = WORLDS + [SORIA] + REALMS
ORDER = [lid for w in WORLDS for lid in w.levels + [w.boss]]        # the five giants' worlds
SECRETS = {
    '1-S': Secret('1-3', '1-B'),
    '2-S': Secret('2-2', '2-B'),
    '3-S': Secret('3-1', '3-4'),
    '4-S': Secret('4-1', '4-4'),
}
# levels played another way (on skis, in a mine cart, with something behind you, lost among doors, or in the thick of it). They hide no mittens
RUNS = {'2-5': 'THE CAVE-IN', '5-5': 'THE LONG SKI RUN', '5-6': 'THE AVALANCHE', '10-4': 'THE RUNAWAY MINE CART',
        '8-4': 'THE HAUNTED CHURCH', '8-5': 'THE RESTLESS CRYPT', '10-5': "THE TROLLS' ARMOURY"}
LEVELS = ORDER + SORIA.levels + [lid for w in REALMS for lid in w.levels + [w.boss]] + list(SECRETS) + list(RUNS)     # every level there is
GIANTS = [w.boss for w in ALL_WORLDS if w.boss]         # every giant, the King among them
HOUSES = {f'{w.num}-H': w.levels[1] for w in WORLDS}    # each storehouse, and the level it stands by
VILLAGES = {'1-V': '1-B', '3-V': '3-B', '4-V': '4-B'}   # each village, and the boss it lies beyond
VILLAGE_NAMES = {'1-V': 'CURLING VILLAGE', '3-V': 'SKI JUMP VILLAGE', '4-V': 'BIATHLON VILLAGE'}
CABIN = '1-D'                                           # Bestefar's cabin: the mittens, and Dag's wardrobe
TUNNELS = {'1-2': '3-1', '2-1': '4-1', '8-4': '5-1'}                  # where each level's troll tunnel comes out
GATES = {'6-1': 20, '6-2': 35, '6-3': 50}               # mittens needed to open each gate
KING = ORDER[-1]
DANGER = {1: 1, 2: 2, 7: 2, 3: 3, 8: 3, 9: 3, 4: 4, 6: 4, 10: 4, 5: 5}    # how hard each realm is, of 5
BOSSES_NEEDED = 2                                       # other giants to beat before the King will fight
MITTENS_PER_LEVEL = 3

# the web. Each line is a walk along linked stops; secrets, tunnels and houses are added below
ROADS = """
1-1 1-2 1-4 1-B 3-1
1-1 1-3 1-4
1-1 6-1 6-2 6-3 8-2
1-4 7-1 7-2 7-3 2-3
7-1 7-3
1-B 1-V 2-1
2-1 2-2 2-4 2-B 10-1
2-1 2-3 2-4
2-B 3-3
3-1 3-2 3-3 3-4 3-B 4-1
3-2 3-4
3-B 3-V 10-1
3-3 8-1 8-2 8-3 9-1
8-1 8-3
8-2 8-4 8-5
4-1 4-2 4-3 4-4 4-B 5-1
4-2 4-4
4-B 4-V
4-3 9-1 9-2 9-3 5-2
9-1 9-3
4-3 10-2
10-1 10-2 10-3 5-3
10-1 10-3
7-3 7-B
8-3 8-B
9-3 9-B
10-3 10-B
5-1 5-2 5-4 5-B
5-1 5-3 5-4
2-4 2-5
5-3 5-5 5-6 5-4
10-2 10-4 10-5
"""

# where each realm lies on the map, in screens across and down, and each stop within it
CELLS = {6: (0, 0), 8: (1, 0), 9: (2, 0), 1: (0, 1), 3: (1, 1), 4: (2, 1), 5: (3, 1), 7: (0, 2), 2: (1, 2), 10: (2, 2)}
MAP_COLS, MAP_ROWS = 4, 3
SPOTS = {
    '1-1': (44, 150), '1-2': (116, 172), '1-3': (116, 112), '1-4': (196, 150), '1-B': (272, 130), '1-S': (200, 84),
    '1-H': (96, 212), '1-V': (272, 196), '1-D': (146, 74),
    '2-1': (44, 140), '2-2': (120, 120), '2-3': (112, 190), '2-4': (200, 150), '2-B': (270, 130), '2-S': (196, 206),
    '2-H': (120, 82), '2-5': (222, 84),
    '3-1': (44, 140), '3-2': (112, 160), '3-3': (176, 190), '3-4': (206, 130), '3-B': (276, 140), '3-S': (112, 84),
    '3-H': (84, 210), '3-V': (276, 202),
    '4-1': (44, 140), '4-2': (108, 160), '4-3': (168, 192), '4-4': (204, 126), '4-B': (280, 140), '4-S': (112, 84),
    '4-H': (70, 208), '4-V': (280, 202),
    '5-1': (44, 140), '5-2': (120, 96), '5-3': (120, 186), '5-4': (200, 140), '5-B': (276, 136), '5-H': (126, 140), '5-5': (176, 210), '5-6': (244, 198),
    '6-1': (56, 176), '6-2': (140, 124), '6-3': (250, 110),
    '7-1': (190, 106), '7-2': (80, 150), '7-3': (240, 190), '7-B': (150, 208),
    '8-1': (150, 190), '8-2': (70, 122), '8-3': (230, 126), '8-B': (196, 70), '8-4': (134, 78), '8-5': (164, 46),
    '9-1': (80, 170), '9-2': (170, 104), '9-3': (260, 166), '9-B': (180, 200),
    '10-1': (50, 130), '10-2': (168, 96), '10-3': (240, 180), '10-B': (150, 204), '10-4': (244, 72), '10-5': (286, 122),
}


def world_of(level_id):
    return ALL_WORLDS[int(level_id.split('-')[0]) - 1]


def is_boss(level_id):
    return level_id.endswith('-B')


def node_pos(stop):
    """Where a stop is on the whole map, in game units."""
    cx, cy = CELLS[world_of(stop).num]
    x, y = SPOTS[stop]
    return cx * W + x, cy * H + y


def _links():
    out = []

    def join(a, b):
        if (a, b) not in out and (b, a) not in out:
            out.append((a, b))
    for line in ROADS.split('\n'):
        walk = line.split()
        for a, b in zip(walk, walk[1:]):
            join(a, b)
    for lid, s in SECRETS.items():
        join(s.parent, lid)
        join(lid, s.opens)
    for h, lid in HOUSES.items():
        join(lid, h)
    for a, b in TUNNELS.items():
        join(a, b)
    join('1-3', CABIN)
    return out


LINKS = _links()


def linked(stop):
    """Every stop joined to this one, found yet or not."""
    return [b if a == stop else a for a, b in LINKS if stop in (a, b)]


def has_mittens(level_id):
    return not is_boss(level_id) and level_id not in RUNS


TOTAL_MITTENS = MITTENS_PER_LEVEL * sum(has_mittens(lid) for lid in LEVELS)


def unlocked(cleared, level_id, opened=(), mittens=0):
    """Is a level open? It is if a level linked to it is cleared, if it lies beyond a village whose
    boss is beaten, or if a secret opened it. Hidden levels only open by being found, Soria Moria's
    gates want mittens too, and the King wants two other giants beaten."""
    if level_id == ORDER[0] or level_id in cleared:
        return True
    if level_id == KING and sum(b in cleared for b in GIANTS if b != KING) < BOSSES_NEEDED:
        return False
    if mittens < GATES.get(level_id, 0):
        return False
    if level_id in opened:
        return True
    if level_id in SECRETS:
        return False
    for n in linked(level_id):
        if TUNNELS.get(n) == level_id or TUNNELS.get(level_id) == n:
            continue                    # a tunnel opens its own way when Dag goes down it
        if n in cleared or VILLAGES.get(n) in cleared:
            return True
    return False


FIRSTS = [w.levels[0] for w in WORLDS]      # where a troll tunnel may lead
OPENABLE = list(LEVELS)                     # everything a secret can open, in a fixed order


def mitten_count(slot):
    return sum(len(v) for v in slot['mittens'].values())


def is_open(slot, stop):
    """Can Dag play (or visit) this stop on the map? Every kind of stop, storehouses too."""
    if stop in HOUSES:
        return HOUSES[stop] in slot['cleared']
    if stop in VILLAGES:
        return VILLAGES[stop] in slot['cleared']
    if stop == CABIN:
        stop = '1-3'            # it stands right by it
    return unlocked(slot['cleared'], stop, slot['opened'], mitten_count(slot))


def known(slot, a, b):
    """Does this link show on the map yet? Tunnels and the way to hidden levels do not, until found."""
    for x, y in ((a, b), (b, a)):
        if TUNNELS.get(x) == y and x not in slot['tunnels']:
            return False
        if x in SECRETS and (not is_open(slot, x) or SECRETS[x].opens == y and x not in slot['cleared']):
            return False
    return True


DIRS = {'RIGHT': (1, 0), 'LEFT': (-1, 0), 'UP': (0, -1), 'DOWN': (0, 1)}


@lru_cache(maxsize=None)
def compass(stop, near):
    """Which way each of these linked stops (a tuple) lies, as {direction: stop}: every link gets a
    direction of its own, as near as can be to where it really is."""
    x, y = node_pos(stop)

    def turn(d, to):
        tx, ty = node_pos(to)
        n = math.hypot(tx - x, ty - y)
        return math.acos(max(-1.0, min(1.0, (DIRS[d][0] * (tx - x) + DIRS[d][1] * (ty - y)) / n))) ** 2
    best = min(permutations(DIRS, len(near)), key=lambda ds: sum(turn(d, to) for d, to in zip(ds, near)))
    return dict(zip(best, near))


def neighbours(slot, stop):
    """Where each direction leads from a stop on the map: {'LEFT': stop, ...}."""
    # roads still hidden get no direction; ones that are only locked keep theirs, so the ways from
    # a stop don't change as its neighbours open
    near = tuple(to for to in linked(stop) if known(slot, stop, to))
    return {d: to for d, to in compass(stop, near).items() if is_open(slot, to)}


def danger(stop):
    """How hard a level is: its realm's danger, and one more for a giant."""
    return DANGER[world_of(stop).num] + is_boss(stop)


def suggest(slot, at):
    """Where to go next from a stop, for someone who can't decide: (level, the road to it as a list
    of stops), or None when nothing is left to clear. The nearest open level, unless an easier one
    is not much further: three roads more are worth it to find one a step easier."""
    ways, todo = {at: []}, [at]
    for stop in todo:
        for to in neighbours(slot, stop).values():
            if to not in ways:
                ways[to] = ways[stop] + [to]
                todo.append(to)
    left = [s for s in todo if s in LEVELS and s not in slot['cleared']]
    if not left:
        return None
    best = min(left, key=lambda s: len(ways[s]) + 3 * danger(s))     # the first found wins a draw
    return best, ways[best]


def without(slot, level_id):
    """The slot as it was before this level was cleared."""
    return dict(slot, cleared=[c for c in slot['cleared'] if c != level_id],
                opened=[o for o in slot['opened'] if level_id not in SECRETS or o != SECRETS[level_id].opens])


def newly_open(slot, level_id):
    """The levels that clearing this one, and nothing else, has opened."""
    before = without(slot, level_id)
    return [lid for lid in LEVELS if is_open(slot, lid) and not is_open(before, lid)]


def new_roads(slot, level_id, found=None):
    """The stops (storehouses and villages too) at the far end of each road that clearing this level has
    opened; found is a hidden level it led to."""
    before = without(slot, level_id)
    return [to for to in linked(level_id) if known(slot, level_id, to) and is_open(slot, to) and (to == found or not is_open(before, to))]


def title(level_id):
    """'WORLD 1-2' for a level, or the boss's name for a boss stage."""
    if level_id in HOUSES:
        return 'STABBUR'
    if level_id in VILLAGES:
        return VILLAGE_NAMES[level_id]
    if level_id == CABIN:
        return "BESTEFAR'S CABIN"
    if level_id in SECRETS:
        return 'SECRET ' + level_id
    if level_id in RUNS:
        return RUNS[level_id]
    if is_boss(level_id):
        return world_of(level_id).boss_name.upper()
    return 'WORLD ' + level_id
