"""Where things live: the game's own files, and the player's saves and settings."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, 'assets')
LEVELS = os.path.join(ROOT, 'levels')


def data_dir():
    """The per-user folder for saves and settings (DAGSDASH_DATA overrides it, e.g. for tests)."""
    if os.environ.get('DAGSDASH_DATA'):
        d = os.environ['DAGSDASH_DATA']
    elif sys.platform == 'darwin':
        d = os.path.expanduser('~/Library/Application Support/DagsDash')
    elif os.name == 'nt':
        d = os.path.join(os.environ.get('APPDATA', os.path.expanduser('~')), 'DagsDash')
    else:
        d = os.path.join(os.environ.get('XDG_DATA_HOME', os.path.expanduser('~/.local/share')), 'dagsdash')
    os.makedirs(d, exist_ok=True)
    return d
