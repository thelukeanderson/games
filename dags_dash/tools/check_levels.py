"""Check every level file for mistakes.

    python tools/check_levels.py          check all campaign levels and the trolls' fights
    python tools/check_levels.py 2-3      check some

Reports gaps Dag cannot cross, unreachable mittens, enemies over thin air, misplaced
checkpoints, flags and huts, and boss arenas that are not set up right.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game import campaign, level, levelcheck, trolls  # noqa: E402


def main(ids):
    bad = 0
    for lid in ids or campaign.LEVELS + sorted({t.fight for t in trolls.TROLLS.values()}):
        try:
            L = level.load(lid)
        except (OSError, level.LevelError) as e:
            print(f'{lid}: {e}')
            bad += 1
            continue
        probs = levelcheck.problems(L)
        print(f'{lid}: ' + ('ok' if not probs else '; '.join(probs)))
        bad += bool(probs)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
