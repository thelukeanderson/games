"""Player settings: volumes, fullscreen, look and controller buttons, kept between runs."""
import os

from . import looks, paths, storage
from .consts import MAX_SCALE

DEFAULTS = {
    'music': 7,          # 0..10
    'sfx': 8,            # 0..10
    'fullscreen': False,
    'tips': True,        # Bestefar's lessons
    'theme': looks.DEFAULT,   # the look: norway, colorful or dark
    'scale': 3,          # pixels per game unit the game is drawn at (2 is lighter for a Raspberry Pi)
    'pad': {'A': 1, 'B': 2, 'START': 9, 'SELECT': 8},   # joystick button numbers (a common USB SNES-style pad)
}


def path():
    return os.path.join(paths.data_dir(), 'settings.json')


def load():
    s = {k: (dict(v) if isinstance(v, dict) else v) for k, v in DEFAULTS.items()}
    raw = storage.read_json(path())
    if isinstance(raw, dict):
        for k in ('music', 'sfx'):
            if isinstance(raw.get(k), int):
                s[k] = max(0, min(10, raw[k]))
        for k in ('fullscreen', 'tips'):
            if isinstance(raw.get(k), bool):
                s[k] = raw[k]
        if raw.get('theme') in looks.LOOKS:
            s['theme'] = raw['theme']
        if raw.get('scale') in range(1, MAX_SCALE + 1):
            s['scale'] = raw['scale']
        if isinstance(raw.get('pad'), dict):
            for k, v in raw['pad'].items():
                if k in s['pad'] and (v is None or isinstance(v, int)):
                    s['pad'][k] = v
    return s


def save(s):
    storage.write_json(path(), s)
