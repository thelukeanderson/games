"""The campaign: five worlds, each four levels and a boss, played in order, and what hides
beside them.

A level opens once the one before it is cleared; a world's boss guards the next world. Beside
that main road (ORDER) there are:
- hidden levels (SECRETS), found through a second flag in some level's cellar or sky garden.
  Clearing one opens a level further along the road, so it is a shortcut too;
- a storehouse (a stabbur, HOUSES) in each world, with a little game for a power-up;
- a village (VILLAGES) between worlds, whose stolen winter light is won back at a winter sport;
- a sixth world, Soria Moria, whose gates open for mittens rather than for a boss.
"""
from collections import namedtuple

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
ALL_WORLDS = WORLDS + [SORIA]
ORDER = [lid for w in WORLDS for lid in w.levels + [w.boss]]
TRAIL = ORDER + SORIA.levels            # everything along the map's main road
SECRETS = {
    '1-S': Secret('1-3', '1-B'),
    '2-S': Secret('2-2', '2-B'),
    '3-S': Secret('3-1', '3-4'),
    '4-S': Secret('4-1', '4-4'),
}
LEVELS = TRAIL + list(SECRETS)          # every level there is
HOUSES = {f'{w.num}-H': w.levels[1] for w in WORLDS}    # each storehouse, and the level it stands by
VILLAGES = {'1-V': '1-B', '3-V': '3-B'}         # each village, and the boss it lies beyond
VILLAGE_NAMES = {'1-V': 'CURLING VILLAGE', '3-V': 'SKI JUMP VILLAGE'}
GATES = {'6-1': 20, '6-2': 35, '6-3': 50}               # mittens needed to open each gate
MITTENS_PER_LEVEL = 3


def world_of(level_id):
    return ALL_WORLDS[int(level_id.split('-')[0]) - 1]


def is_boss(level_id):
    return level_id.endswith('-B')


TOTAL_MITTENS = MITTENS_PER_LEVEL * sum(not is_boss(lid) for lid in LEVELS)


def unlocked(cleared, level_id, opened=(), mittens=0):
    """Is a level open: the one before it cleared, or opened by a secret (a shortcut or a
    secret exit), or, in Soria Moria, enough mittens found?"""
    if level_id in SECRETS:
        return level_id in opened
    if level_id in GATES:
        before = SORIA.levels.index(level_id) - 1
        return mittens >= GATES[level_id] and (before < 0 or SORIA.levels[before] in cleared)
    i = ORDER.index(level_id)
    return i == 0 or ORDER[i - 1] in cleared or level_id in opened


def furthest_open(cleared, opened=(), mittens=0):
    """The index in TRAIL of the furthest level along the main road that is open."""
    return max(i for i, lid in enumerate(TRAIL) if unlocked(cleared, lid, opened, mittens))


FIRSTS = [w.levels[0] for w in WORLDS]      # where a shortcut may lead
# everything a secret can open, in a fixed order
OPENABLE = [lid for lid in LEVELS if lid in FIRSTS or lid in SECRETS or lid in {s.opens for s in SECRETS.values()}]


def next_level(level_id):
    """The level that clearing this one leads to, or None at the end of a road."""
    if level_id in SECRETS:
        return SECRETS[level_id].opens
    road = SORIA.levels if level_id in GATES else ORDER
    i = road.index(level_id)
    return road[i + 1] if i + 1 < len(road) else None


def mitten_count(slot):
    return sum(len(v) for v in slot['mittens'].values())


def is_open(slot, stop):
    """Can Dag play (or visit) this stop on the map? Every kind of stop, storehouses too."""
    if stop in HOUSES:
        return HOUSES[stop] in slot['cleared']
    if stop in VILLAGES:
        return VILLAGES[stop] in slot['cleared']
    return unlocked(slot['cleared'], stop, slot['opened'], mitten_count(slot))


def neighbours(slot, stop):
    """Where each direction leads from a stop on the map: {'LEFT': stop, ...}."""
    out = {}
    if stop in HOUSES:
        return {'UP': HOUSES[stop]}
    if stop in VILLAGES:
        return {'UP': VILLAGES[stop]}
    if stop in SECRETS:
        s = SECRETS[stop]
        out = {'LEFT': s.parent, 'DOWN': s.parent}
        if stop in slot['cleared']:
            out['RIGHT'] = s.opens
        return out
    i = TRAIL.index(stop)
    if i > 0:
        out['LEFT'] = TRAIL[i - 1]
    # Dag can walk as far as the furthest open level, past any locked ones a shortcut skipped
    if i < furthest_open(slot['cleared'], slot['opened'], mitten_count(slot)):
        out['RIGHT'] = TRAIL[i + 1]
    for lid, s in SECRETS.items():
        if s.parent == stop and is_open(slot, lid) or s.opens == stop and lid in slot['cleared']:
            out['UP'] = lid
    for h, parent in {**HOUSES, **VILLAGES}.items():
        if parent == stop and is_open(slot, h):
            out['DOWN'] = h
    return out


def title(level_id):
    """'WORLD 1-2' for a level, or the boss's name for a boss stage."""
    if level_id in HOUSES:
        return 'STABBUR'
    if level_id in VILLAGES:
        return VILLAGE_NAMES[level_id]
    if level_id in SECRETS:
        return 'SECRET ' + level_id
    if is_boss(level_id):
        return world_of(level_id).boss_name.upper()
    return 'WORLD ' + level_id
