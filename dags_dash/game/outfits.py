"""What mittens are for: outfits for Dag. They change how he looks and nothing else. The colours
are in tools/art_giants.js; he puts them on in Bestefar's cabin (cabin.py)."""
from collections import namedtuple

from . import campaign

Outfit = namedtuple('Outfit', 'id name mittens')        # id: what its sprites are called by

OUTFITS = [
    Outfit('', "DAG'S OWN", 0),
    Outfit('forest', 'FOREST GREEN', 10),
    Outfit('fisher', "FISHERMAN'S OILSKINS", 25),
    Outfit('selbu', 'SELBU BLACK AND WHITE', 45),
    Outfit('aurora', 'NORTHERN LIGHTS', 70),
    Outfit('royal', 'SUNDAY BEST', 95),
    Outfit('golden', 'SORIA MORIA GOLD', campaign.TOTAL_MITTENS),
]
IDS = [o.id for o in OUTFITS]


def unlocked(slot):
    """How many of the outfits are his: they come one after another."""
    n = campaign.mitten_count(slot)
    return sum(o.mittens <= n for o in OUTFITS)


def wearing(slot):
    """The outfit he has on ('' for his own clothes, or with no save)."""
    if slot and slot['outfit'] in IDS[:unlocked(slot)]:
        return slot['outfit']
    return ''


def wear(slot, i):
    """Put on outfit number i. False if it isn't his yet."""
    if i >= unlocked(slot):
        return False
    slot['outfit'] = OUTFITS[i].id
    return True


def news(slot):
    """Is there something new in the wardrobe since he last looked?"""
    return unlocked(slot) > slot['wardrobe']
