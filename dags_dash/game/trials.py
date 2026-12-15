"""Time trials: the best time on each level, and a ghost of that run to race.

Times live in the save (slot['times'], in frames). A ghost is a file of its own beside the saves,
written only when a time is beaten; one whose level has changed since, or that can't be read, is
simply not there. Without a save slot (main.py --level) ghosts are kept in memory.
"""
import os
import zlib
from collections import namedtuple

from . import paths, storage

EVERY = 2               # frames between the moments a ghost remembers
JUMP = 48               # further than this between two of them is a tunnel or a hatch, not a stride
LONGEST = 60 * 60 * 10
Moment = namedtuple('Moment', 'x y pose i flip size room')
POSES = ('stand', 'blink', 'walk', 'skid', 'jump', 'crouch', 'swim')


def clock(frames):
    return f'{frames // 3600}:{frames // 60 % 60:02d}.{frames % 60 * 100 // 60:02d}'


class Ghost:
    def __init__(self, moments, time, split=0):
        self.moments, self.time, self.split = moments, time, split

    def at(self, frame):
        """Where the ghost is at this frame of the race, or None once it is home."""
        k = frame / EVERY
        i = int(k)
        if not 0 <= i < len(self.moments):
            return None
        a = self.moments[i]
        b = self.moments[min(i + 1, len(self.moments) - 1)]
        if a.room != b.room or abs(a.x - b.x) > JUMP or abs(a.y - b.y) > JUMP:
            return a
        k -= i
        return a._replace(x=a.x + (b.x - a.x) * k, y=a.y + (b.y - a.y) * k)


class Recorder:
    def __init__(self):
        self.moments = []
        self.split = 0

    def add(self, frame, world, look):
        """Call after every step. look is (pose, frame of it, facing left)."""
        if frame % EVERY or len(self.moments) >= LONGEST // EVERY:
            return
        P = world.P
        pose, i, flip = look
        self.moments.append(Moment(round(P.x + P.w / 2), round(P.y + P.h), pose, i, flip, P.size, world.where()))

    def ghost(self, time):
        return Ghost(list(self.moments), time, self.split)


def pack(moments):
    # room: 0 the main map, 1 the cellar or sky garden, or a tower's floor (from 1 up); a floor
    # above the first is written as twelve times its number, so older ghosts still read the same
    return ' '.join(f'{m.x},{m.y},{POSES.index(m.pose)},{m.i},{m.size * 4 + m.flip + (m.room * 2 if m.room < 2 else m.room * 12)}'
                    for m in moments)


def unpack(text):
    out = []
    for part in text.split():
        x, y, pose, i, bits = map(int, part.split(','))
        if not (0 <= pose < len(POSES) and 0 <= bits < 12 * 9):
            raise ValueError('not a ghost')
        floor, bits = divmod(bits, 12)
        out.append(Moment(x, y, POSES[pose], i, bool(bits & 1), bits >> 2, floor or (bits >> 1) & 1))
    return out


def folder():
    return os.path.join(paths.data_dir(), 'ghosts')


def path(slot_i, level_id):
    return os.path.join(folder(), f'slot{slot_i + 1}-{level_id}.json')


def mark(level_id):
    """A number that changes when the level does: a ghost of the old one would run through walls."""
    try:
        with open(os.path.join(paths.LEVELS, level_id + '.txt'), 'rb') as f:
            return zlib.crc32(f.read().replace(b'\r\n', b'\n'))
    except OSError:
        return 0


_kept = {}              # ghosts of games without a save slot


def load(slot_i, level_id):
    if slot_i is None:
        return _kept.get(level_id)
    raw = storage.read_json(path(slot_i, level_id))
    try:
        if raw['level'] != mark(level_id):
            return None
        ghost = Ghost(unpack(raw['path']), int(raw['time']), int(raw['split']))
        return ghost if ghost.moments else None
    except (TypeError, KeyError, ValueError, AttributeError):
        return None


def save(slot_i, level_id, ghost):
    if slot_i is None:
        _kept[level_id] = ghost
        return
    os.makedirs(folder(), exist_ok=True)
    storage.write_json(path(slot_i, level_id), {'level': mark(level_id), 'time': ghost.time, 'split': ghost.split,
                                                'path': pack(ghost.moments)})


def forget(slot_i):
    """The save is deleted: its ghosts go too."""
    try:
        names = os.listdir(folder())
    except OSError:
        return
    for name in names:
        if name.startswith(f'slot{slot_i + 1}-') and name.endswith('.json'):
            try:
                os.remove(os.path.join(folder(), name))
            except OSError:
                pass


def finish(slot_i, slot, level_id, time, recorder):
    """A trial is run. Keeps the time and the ghost if it is the best yet; returns the time there
    was to beat (None the first time)."""
    before = slot['times'].get(level_id)
    if before is None or time < before:
        slot['times'][level_id] = time
        save(slot_i, level_id, recorder.ghost(time))
    return before
