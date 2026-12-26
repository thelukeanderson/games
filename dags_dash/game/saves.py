"""Three save slots. Each records the campaign so far: levels cleared, mittens found, best
scores, and the lives, gems, score and power-up Dag carries into the next level."""
import os

from . import campaign, lessons, outfits, paths, puzzles, storage, trials, trolls
from .world import RANK

SLOTS = 3
LIVES, EASY_LIVES = 3, 5         # what a journey starts with, and starts again with after a game over
HELP_AFTER = 5                   # deaths in one level before the game offers a hand
VERSION = 6          # 4: the map became a web; 5: many levels grew; 6: many levels got new ground
# levels that got a new stretch in version 5: a best time from before was for a shorter race
LONGER = ('1-3', '1-4', '2-2', '2-4', '3-2', '3-4', '4-1', '4-2', '5-1', '5-2', '5-4', '6-1', '6-3', '8-1', '8-2', '9-1',
          '9-3', '10-1', '10-2', '10-3', '1-S')
# levels that were replaced by new ones: mittens, best scores and checkpoints saved before that
# version belong to the old level, so they are dropped (a level cleared stays cleared)
REPLACED = {'3-3': 2}     # Windy Ridge became Under the Fjord
# levels whose mittens were renumbered (one moved up into a sky garden): old number -> new
RENUMBERED = {'1-3': (3, {0: 0, 1: 2, 2: 1}), '4-1': (3, {0: 2, 1: 0, 2: 1}),
              '6-2': (6, {0: 2, 1: 1, 2: 0})}       # the bridge was turned round: it runs right to left
# levels that got new ground in version 6 (hills, ice, drifts, huts, power-ups moved): a best time
# from before was for another race, and a checkpoint may be gone or stand somewhere else
RESHAPED = ('1-1', '1-2', '1-3', '1-4', '1-S', '2-1', '2-2', '2-3', '2-4', '2-S', '3-1', '3-2', '3-3', '3-4', '3-S',
            '4-1', '4-2', '4-3', '4-4', '4-S', '5-1', '5-2', '5-3', '5-4', '6-1', '6-2', '6-3', '7-1', '8-1', '8-2',
            '9-1', '9-2', '9-3', '10-1', '10-2', '10-3')
MOVED_CHECKPOINT = ('1-4', '5-4', '6-2')     # a tower has none; the others' checkpoints moved


def new_slot(easy=False):
    return {'version': VERSION, 'cleared': [], 'mittens': {}, 'best': {}, 'lives': EASY_LIVES if easy else LIVES, 'gems': 0,
            'score': 0, 'size': 0, 'at': campaign.ORDER[0], 'frames': 0,
            'checkpoints': {},      # level id -> mittens found before reaching its checkpoint
            'opened': [],           # levels a secret shortcut opened early
            'tunnels': [],          # levels whose troll tunnel Dag has been down: it shows on the map
            'round': 1,             # 2 once the game is beaten once: the harder second round
            'won': 0,               # the rounds finished
            'form': '',             # the power-up Dag has on (see moves.FORMS)
            'reserve': 0,           # the lunchbox: a place in world.RESERVE
            'goat': False,          # Bukken the goat is with him (goat.py)
            'trolls': [],           # trolls gone from the map's roads this round (trolls.py)
            'houses': [],           # storehouses already visited this round
            'times': {},            # level -> best time trial, in frames
            'easy': easy,           # the relaxed way: more lives, no clock, gentler giants, levels can be skipped
            'falls': {},            # level -> deaths in it since it was last cleared
            'skipped': [],          # levels gone past without clearing them (they are in 'cleared' too)
            'journey': [],          # this round's levels, in the order Dag cleared them
            'told': [],             # giants whose story has been told
            'outfit': '',           # what Dag has on (outfits.py)
            'wardrobe': 1,          # how many outfits he had when he last looked
            'lessons': [],          # what Bestefar has taught him so far
            'medals': {},           # village -> best medal won there: 1 bronze, 2 silver, 3 gold
            'puzzles': {},          # Steinar's curling puzzles: number (as text) -> best stars, 1 to 3
            'hill': 0.0,            # the longest ski jump, in metres
            'daily': {'day': '', 'best': 0, 'days': 0, 'row': 0},   # Today's Three (daily.py)
            'blessed': False}       # Soria Moria reached: Dag starts every level big


def path(i):
    return os.path.join(paths.data_dir(), f'slot{i + 1}.json')


def tidy(raw):
    """A slot built from whatever was on disk, dropping anything odd; None if it is unusable."""
    if not isinstance(raw, dict):
        return None
    s = new_slot()
    known = set(campaign.LEVELS)
    if isinstance(raw.get('cleared'), list):
        s['cleared'] = [c for c in campaign.LEVELS if c in raw['cleared']]
    if isinstance(raw.get('mittens'), dict):
        for lid, found in raw['mittens'].items():
            if lid in known and isinstance(found, list):
                ok = sorted({i for i in found if isinstance(i, int) and 0 <= i < campaign.MITTENS_PER_LEVEL})
                if ok:
                    s['mittens'][lid] = ok
    if isinstance(raw.get('best'), dict):
        s['best'] = {k: v for k, v in raw['best'].items() if k in known and isinstance(v, int) and v >= 0}
    if isinstance(raw.get('lives'), int):
        s['lives'] = max(1, min(99, raw['lives']))
    if isinstance(raw.get('gems'), int):
        s['gems'] = max(0, min(99, raw['gems']))
    if isinstance(raw.get('score'), int):
        s['score'] = max(0, raw['score'])
    if raw.get('size') in (0, 1, 2):
        s['size'] = raw['size']
    if isinstance(raw.get('frames'), int):
        s['frames'] = max(0, raw['frames'])
    if isinstance(raw.get('opened'), list):
        s['opened'] = [lid for lid in campaign.OPENABLE if lid in raw['opened']]
    if isinstance(raw.get('tunnels'), list):
        s['tunnels'] = [lid for lid in campaign.TUNNELS if lid in raw['tunnels']]
    if (s['size'], raw.get('form')) in ((2, 'cloak'), (2, 'horns'), (0, 'mouse')):
        s['form'] = raw['form']
    if raw.get('reserve') in (0, 1, 2, 3, 4, 5):
        s['reserve'] = int(raw['reserve'])
    s['goat'] = raw.get('goat') is True
    if isinstance(raw.get('houses'), list):
        s['houses'] = [h for h in campaign.HOUSES if h in raw['houses']]
    if isinstance(raw.get('trolls'), list):
        s['trolls'] = [n for n in trolls.TROLLS if n in raw['trolls']]
    if isinstance(raw.get('medals'), dict):
        s['medals'] = {v: int(m) for v, m in raw['medals'].items() if v in campaign.VILLAGES and m in (1, 2, 3)}
    if isinstance(raw.get('puzzles'), dict):
        s['puzzles'] = {k: v for k, v in raw['puzzles'].items() if k.isdigit() and int(k) < len(puzzles.PUZZLES) and type(v) is int and v in (1, 2, 3)}
    if isinstance(raw.get('hill'), (int, float)) and not isinstance(raw.get('hill'), bool) and 0 <= raw['hill'] < 400:
        s['hill'] = float(raw['hill'])
    from .daily import tidy as tidy_daily       # (here, as daily.py needs this module)
    s['daily'] = tidy_daily(raw.get('daily'))
    if isinstance(raw.get('times'), dict):
        s['times'] = {k: v for k, v in raw['times'].items()
                      if k in known and not campaign.is_boss(k) and type(v) is int and v > 0}
    if isinstance(raw.get('lessons'), list):
        s['lessons'] = [name for name in lessons.LESSONS if name in raw['lessons']]
    s['blessed'] = raw.get('blessed') is True
    s['easy'] = raw.get('easy') is True
    if isinstance(raw.get('falls'), dict):
        s['falls'] = {k: min(v, 9999) for k, v in raw['falls'].items() if (k in known or k in trolls.TROLLS) and type(v) is int and v > 0}
    for k, among in (('skipped', s['cleared']), ('told', campaign.GIANTS)):
        if isinstance(raw.get(k), list):
            s[k] = [lid for lid in among if lid in raw[k]]
    if isinstance(raw.get('journey'), list):
        s['journey'] = [lid for lid in dict.fromkeys(x for x in raw['journey'] if isinstance(x, str)) if lid in s['cleared']]
    if raw.get('outfit') in outfits.IDS:
        s['outfit'] = raw['outfit']
    if type(raw.get('wardrobe')) is int:
        s['wardrobe'] = max(1, min(len(outfits.IDS), raw['wardrobe']))
    if raw.get('round') in (1, 2):
        s['round'] = raw['round']
    if isinstance(raw.get('won'), int):
        s['won'] = max(0, min(2, raw['won']))
    if isinstance(raw.get('checkpoints'), dict):
        for lid, found in raw['checkpoints'].items():
            if lid in known and not campaign.is_boss(lid) and campaign.is_open(s, lid) and isinstance(found, list):
                s['checkpoints'][lid] = sorted({i for i in found if isinstance(i, int) and 0 <= i < campaign.MITTENS_PER_LEVEL})
    old = raw.get('version') if isinstance(raw.get('version'), int) else 1
    if old < 4:
        # saves from before tunnels showed on the map: an end opened early means one was taken
        s['tunnels'] = [a for a, b in campaign.TUNNELS.items() if a in s['cleared'] and b in s['opened']]
    if old < 5:
        s['times'] = {k: v for k, v in s['times'].items() if k not in LONGER}
    if old < 6:
        s['times'] = {k: v for k, v in s['times'].items() if k not in RESHAPED}
        for lid in MOVED_CHECKPOINT:
            s['checkpoints'].pop(lid, None)
    for lid, v in REPLACED.items():
        if old < v:
            for k in ('mittens', 'best', 'checkpoints'):
                s[k].pop(lid, None)
    for lid, (v, new) in RENUMBERED.items():
        if old < v:
            for k in ('mittens', 'checkpoints'):
                if lid in s[k]:
                    s[k][lid] = sorted(new[i] for i in s[k][lid])
    at = raw.get('at')
    s['at'] = at if isinstance(at, str) and at in campaign.SPOTS and campaign.is_open(s, at) else campaign.ORDER[0]
    return s


def load(i):
    """Slot i, or None if it is empty. If the save file is damaged, the one before it is used."""
    s = tidy(storage.read_json(path(i)))
    if s is None:
        s = tidy(storage.read_json(storage.backup_path(path(i))))
    return s


def save(i, slot):
    storage.write_json(path(i), slot, backup=True)


def delete(i):
    trials.forget(i)
    for p in (path(i), storage.backup_path(path(i))):
        try:
            os.remove(p)
        except OSError:
            pass


def mitten_count(slot):
    return campaign.mitten_count(slot)


def record_clear(slot, level_id, score, mittens_found):
    """Mark a level cleared, keep its best score and any newly found mittens.
    Returns True if this was the first clear (so something new just opened)."""
    first = level_id not in slot['cleared'] or level_id in slot['skipped']
    slot['skipped'] = [s for s in slot['skipped'] if s != level_id]
    slot['falls'].pop(level_id, None)
    if level_id not in slot['journey']:
        slot['journey'].append(level_id)
    if first:
        slot['cleared'] = [c for c in campaign.LEVELS if c in slot['cleared'] or c == level_id]
    slot['best'][level_id] = max(slot['best'].get(level_id, 0), score)
    slot['checkpoints'].pop(level_id, None)
    if mittens_found:
        slot['mittens'][level_id] = sorted(set(slot['mittens'].get(level_id, [])) | set(mittens_found))
    if level_id in campaign.SECRETS:
        open_up(slot, campaign.SECRETS[level_id].opens)     # a hidden level is a shortcut too
    if level_id == campaign.SORIA.levels[-1]:
        slot['blessed'] = True
    return first


def fell(slot, level_id):
    """Dag died in a level: one life gone, and one more fall to remember. True once he has fallen
    there so often that the game should offer a hand."""
    slot['lives'] -= 1
    n = slot['falls'][level_id] = slot['falls'].get(level_id, 0) + 1
    return n % HELP_AFTER == 0 and (not slot['easy'] or can_skip(slot, level_id))


def set_easy(slot, easy):
    slot['easy'] = easy
    if easy:
        slot['lives'] = max(slot['lives'], EASY_LIVES)


def can_skip(slot, level_id):
    """Played the relaxed way, any level can be gone past but the last: the King has to be met."""
    return slot['easy'] and level_id in campaign.LEVELS and level_id != campaign.KING and level_id not in slot['cleared']


def skip(slot, level_id):
    """Go past a level: its roads open, as if it were cleared, but nothing in it is won."""
    if not can_skip(slot, level_id):
        return False
    slot['cleared'] = [c for c in campaign.LEVELS if c in slot['cleared'] or c == level_id]
    slot['skipped'].append(level_id)
    slot['falls'].pop(level_id, None)
    slot['checkpoints'].pop(level_id, None)
    if level_id in campaign.SECRETS:
        open_up(slot, campaign.SECRETS[level_id].opens)
    slot['at'] = level_id
    return True


def open_up(slot, level_id):
    """A secret opens this level early."""
    slot['opened'] = [lid for lid in campaign.OPENABLE if lid in slot['opened'] or lid == level_id]


def record_secret(slot, level_id, score, mittens_found, target):
    """Dag found the secret exit: the level counts as cleared, and the hidden level opens.
    Returns True if it was not open before."""
    new = target not in slot['opened']
    record_clear(slot, level_id, score, mittens_found)
    open_up(slot, target)
    slot['at'] = level_id
    return new


# ---------- the storehouses ----------
PRIZES = ('berry', 'crystal', 'star', 'life', 'gems')
PRIZE_GEMS = 20


def record_medal(slot, village, medal):
    """A win at a village's sport: keep the best medal. Returns the prize it brings: an extra
    life for the first win (the winter light is home again), or a Selbu star for the first gold."""
    before = slot['medals'].get(village, 0)
    if medal <= before:
        return None
    slot['medals'][village] = medal
    if medal == 3:
        return give(slot, 'star')
    return give(slot, 'life') if not before else None


def take_prize(slot, house, prize):
    """Put a storehouse prize in the save, and mark the house visited."""
    if house not in slot['houses']:
        slot['houses'] = [h for h in campaign.HOUSES if h in slot['houses'] or h == house]
    return give(slot, prize)


def give(slot, prize):
    """Power-ups go in the lunchbox; if it already holds something as good, Dag gets an extra
    life instead. Returns what he really got."""
    n = {'berry': 1, 'crystal': 2, 'star': 3}.get(prize, 0)
    if n and RANK[n] <= RANK[slot['reserve']]:
        prize = 'life'
    if prize == 'life':
        slot['lives'] = min(99, slot['lives'] + 1)
    elif prize == 'gems':
        slot['gems'] += PRIZE_GEMS
        if slot['gems'] >= 100:
            slot['gems'] -= 100
            slot['lives'] = min(99, slot['lives'] + 1)
    else:
        slot['reserve'] = n
    return prize


def record_warp(slot, level_id, score, mittens_found, target):
    """Dag took a secret shortcut out of level_id: the level counts as cleared, and the
    shortcut's target opens."""
    record_clear(slot, level_id, score, mittens_found)
    open_up(slot, target)
    slot['tunnels'] = [lid for lid in campaign.TUNNELS if lid in slot['tunnels'] or lid == level_id]
    slot['at'] = target


def record_win(slot):
    """The Mountain King is beaten: this round is finished."""
    slot['won'] = max(slot['won'], slot['round'])


def start_round_two(slot):
    """The harder second journey: every level locked again from 1-1. Mittens, best scores,
    score, lives and the time played are kept."""
    slot['round'] = 2
    slot['cleared'] = []
    slot['checkpoints'] = {}
    slot['opened'] = []
    slot['tunnels'] = []
    slot['houses'] = []
    slot['trolls'] = []
    slot['skipped'] = []
    slot['falls'] = {}
    slot['journey'] = []
    slot['at'] = campaign.ORDER[0]


LEVEL_KEEPS = ('lives', 'gems', 'score', 'size', 'form', 'reserve', 'goat')


def carried(slot):
    """What Dag brings into a level, to put back if the level is abandoned."""
    return {k: slot[k] for k in LEVEL_KEEPS}


def game_over(slot):
    """Out of lives: cleared levels stay, but Dag starts again with fresh lives, no power-up and
    no checkpoints."""
    slot['lives'] = EASY_LIVES if slot['easy'] else LIVES
    slot['gems'] = 0
    slot['score'] = 0
    slot['size'] = 0
    slot['form'] = ''
    slot['reserve'] = 0
    slot['goat'] = False
    slot['checkpoints'] = {}
