"""Three save slots. Each records the campaign so far: levels cleared, mittens found, best
scores, and the lives, gems, score and power-up Dag carries into the next level."""
import os

from . import campaign, paths, storage

SLOTS = 3
VERSION = 3
# levels that were replaced by new ones: mittens, best scores and checkpoints saved before that
# version belong to the old level, so they are dropped (a level cleared stays cleared)
REPLACED = {'3-3': 2}     # Windy Ridge became Under the Fjord
# levels whose mittens were renumbered (one moved up into a sky garden): old number -> new
RENUMBERED = {'1-3': (3, {0: 0, 1: 2, 2: 1}), '4-1': (3, {0: 2, 1: 0, 2: 1})}


def new_slot():
    return {'version': VERSION, 'cleared': [], 'mittens': {}, 'best': {}, 'lives': 3, 'gems': 0,
            'score': 0, 'size': 0, 'at': campaign.ORDER[0], 'frames': 0,
            'checkpoints': {},      # level id -> mittens found before reaching its checkpoint
            'opened': [],           # levels a secret shortcut opened early
            'round': 1,             # 2 once the game is beaten once: the harder second round
            'won': 0}               # the rounds finished


def path(i):
    return os.path.join(paths.data_dir(), f'slot{i + 1}.json')


def tidy(raw):
    """A slot built from whatever was on disk, dropping anything odd; None if it is unusable."""
    if not isinstance(raw, dict):
        return None
    s = new_slot()
    known = set(campaign.ORDER)
    if isinstance(raw.get('cleared'), list):
        s['cleared'] = [c for c in campaign.ORDER if c in raw['cleared']]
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
        s['opened'] = [lid for lid in campaign.FIRSTS if lid in raw['opened']]
    if raw.get('round') in (1, 2):
        s['round'] = raw['round']
    if isinstance(raw.get('won'), int):
        s['won'] = max(0, min(2, raw['won']))
    if isinstance(raw.get('checkpoints'), dict):
        for lid, found in raw['checkpoints'].items():
            if lid in known and not campaign.is_boss(lid) and campaign.unlocked(s['cleared'], lid, s['opened']) and isinstance(found, list):
                s['checkpoints'][lid] = sorted({i for i in found if isinstance(i, int) and 0 <= i < campaign.MITTENS_PER_LEVEL})
    old = raw.get('version') if isinstance(raw.get('version'), int) else 1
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
    # anywhere up to the furthest open level: after a shortcut the map walks past locked ones
    far = campaign.furthest_open(s['cleared'], s['opened'])
    s['at'] = at if at in known and campaign.ORDER.index(at) <= far else campaign.ORDER[0]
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
    for p in (path(i), storage.backup_path(path(i))):
        try:
            os.remove(p)
        except OSError:
            pass


def mitten_count(slot):
    return sum(len(v) for v in slot['mittens'].values())


def record_clear(slot, level_id, score, mittens_found):
    """Mark a level cleared, keep its best score and any newly found mittens.
    Returns True if this was the first clear (so something new just opened)."""
    first = level_id not in slot['cleared']
    if first:
        slot['cleared'] = [c for c in campaign.ORDER if c in slot['cleared'] or c == level_id]
    slot['best'][level_id] = max(slot['best'].get(level_id, 0), score)
    slot['checkpoints'].pop(level_id, None)
    if mittens_found:
        slot['mittens'][level_id] = sorted(set(slot['mittens'].get(level_id, [])) | set(mittens_found))
    return first


def record_warp(slot, level_id, score, mittens_found, target):
    """Dag took a secret shortcut out of level_id: the level counts as cleared, and the
    shortcut's target opens."""
    record_clear(slot, level_id, score, mittens_found)
    if target not in slot['opened']:
        slot['opened'] = [lid for lid in campaign.FIRSTS if lid in slot['opened'] or lid == target]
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
    slot['at'] = campaign.ORDER[0]


LEVEL_KEEPS = ('lives', 'gems', 'score', 'size')


def carried(slot):
    """What Dag brings into a level, to put back if the level is abandoned."""
    return {k: slot[k] for k in LEVEL_KEEPS}


def game_over(slot):
    """Out of lives: cleared levels stay, but Dag starts again with fresh lives, no power-up and
    no checkpoints."""
    slot['lives'] = 3
    slot['gems'] = 0
    slot['score'] = 0
    slot['size'] = 0
    slot['checkpoints'] = {}
