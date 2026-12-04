"""Three save slots. Each records the campaign so far: levels cleared, mittens found, best
scores, and the lives, gems, score and power-up Dag carries into the next level."""
import os

from . import campaign, paths, storage

SLOTS = 3
VERSION = 1


def new_slot():
    return {'version': VERSION, 'cleared': [], 'mittens': {}, 'best': {}, 'lives': 3, 'gems': 0,
            'score': 0, 'size': 0, 'at': campaign.ORDER[0], 'frames': 0}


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
    at = raw.get('at')
    s['at'] = at if at in known and campaign.unlocked(s['cleared'], at) else campaign.ORDER[0]
    return s


def load(i):
    return tidy(storage.read_json(path(i)))


def save(i, slot):
    storage.write_json(path(i), slot)


def delete(i):
    try:
        os.remove(path(i))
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
    if mittens_found:
        slot['mittens'][level_id] = sorted(set(slot['mittens'].get(level_id, [])) | set(mittens_found))
    return first


def game_over(slot):
    """Out of lives: progress stays, but Dag starts again with fresh lives and no power-up."""
    slot['lives'] = 3
    slot['gems'] = 0
    slot['score'] = 0
    slot['size'] = 0
