"""The campaign: five worlds, each four levels and a boss, played in order.

A level opens once the one before it is cleared; a world's boss guards the next world."""
from collections import namedtuple

World = namedtuple('World', 'num name theme levels boss boss_name')

WORLDS = [
    World(1, 'Sunny Meadow', 'meadow', ['1-1', '1-2', '1-3', '1-4'], '1-B', 'Bramblebug'),
    World(2, 'Crystal Cavern', 'cave', ['2-1', '2-2', '2-3', '2-4'], '2-B', 'Glimmer Mole'),
    World(3, 'Sunset Heights', 'dusk', ['3-1', '3-2', '3-3', '3-4'], '3-B', 'Dusk Hawk'),
    World(4, 'Moonlit Woods', 'night', ['4-1', '4-2', '4-3', '4-4'], '4-B', 'Forest Troll'),
    World(5, 'Frostbite Peaks', 'snow', ['5-1', '5-2', '5-3', '5-4'], '5-B', 'the Troll King'),
]
ORDER = [lid for w in WORLDS for lid in w.levels + [w.boss]]
MITTENS_PER_LEVEL = 3


def world_of(level_id):
    return WORLDS[int(level_id.split('-')[0]) - 1]


def is_boss(level_id):
    return level_id.endswith('-B')


def unlocked(cleared, level_id):
    i = ORDER.index(level_id)
    return i == 0 or ORDER[i - 1] in cleared


def next_level(level_id):
    i = ORDER.index(level_id)
    return ORDER[i + 1] if i + 1 < len(ORDER) else None


def title(level_id):
    """'WORLD 1-2' for a level, or the boss's name for a boss stage."""
    if is_boss(level_id):
        return world_of(level_id).boss_name.upper()
    return 'WORLD ' + level_id
