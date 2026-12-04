"""Small JSON files written safely: a crash or a pulled power cable mid-write leaves the
old file in place rather than a half-written one."""
import json
import os
import tempfile


def backup_path(path):
    return path + '.bak'


def write_json(path, data, backup=False):
    """Write data to path. With backup, the file it replaces is kept as path.bak, so a file
    that goes bad later still leaves the save before it."""
    folder = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(prefix='.tmp-', dir=folder)
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        if backup and read_json(path) is not None:
            os.replace(path, backup_path(path))
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def read_json(path):
    """The file's contents, or None if it is missing or unreadable."""
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None
