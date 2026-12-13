"""A diary of one playtest: what was started, where Dag died, when somebody gave up.

Only kept when the game is started with --playtest NAME. It is one line of JSON per event in a
file on this computer; nothing is sent anywhere. tools/playtest_report.py reads it back.
"""
import json
import os
import re
import time


class Off:
    """No playtest: nothing is written down."""
    on = False

    def note(self, what, **more):
        pass

    def close(self):
        pass


class PlayLog:
    on = True

    def __init__(self, path, clock=time.monotonic):
        self.path, self.clock = path, clock
        self.start = clock()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.file = open(path, 'a', encoding='utf-8')

    def note(self, what, **more):
        """Write one event down at once, so a crash loses nothing. A full disk must not stop play."""
        if self.file is None:
            return
        try:
            self.file.write(json.dumps(dict({'t': round(self.clock() - self.start, 1), 'what': what}, **more)) + '\n')
            self.file.flush()
        except OSError:
            self.file = None

    def close(self):
        if self.file:
            self.file.close()
            self.file = None


def safe_name(name):
    """A name fit for a folder: letters, numbers and dashes."""
    return re.sub(r'[^\w-]+', '-', name).strip('-_').lower()[:40] or 'player'


def folder():
    """Where playtests are kept: beside the saves, each player with saves of their own."""
    from . import paths
    return os.path.join(paths.data_dir(), 'playtests')


def begin(name, stamp=None):
    """Start a playtest: from here on the game uses this player's own saves and settings (so a
    tester starts fresh, and nobody else's game is touched). Returns the log."""
    from . import settings, storage
    home = os.path.join(folder(), safe_name(name))
    mine = settings.load()
    os.makedirs(home, exist_ok=True)
    os.environ['DAGSDASH_DATA'] = home
    if not os.path.exists(settings.path()):
        storage.write_json(settings.path(), mine)      # the controller and detail set up here still count
    return PlayLog(os.path.join(home, 'log-' + (stamp or time.strftime('%Y%m%d-%H%M%S')) + '.jsonl'))
