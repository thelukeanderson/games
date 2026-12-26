"""The same buttons lead to the same end: a dozen recorded runs, played again (tools/record_runs.py).

If this fails after a change that was not meant to change how the game plays, the change has a bug.
If it was meant to, record the runs again.
"""
import json
import unittest

from tests.helpers import world
from tools import record_runs


class SamePlay(unittest.TestCase):
    def test_every_recorded_run_goes_as_it_did(self):
        with open(record_runs.FILE) as f:
            runs = json.load(f)
        self.assertEqual(set(runs), set(record_runs.STARTS))
        for lid, run in runs.items():
            with self.subTest(level=lid):
                seen, end = record_runs.replay(lid, run['buttons'])
                for i, (now, then) in enumerate(zip(seen, run['seen'])):
                    # (a unit either way for x and y: another processor may round a sine differently)
                    near = abs(now[0] - then[0]) <= 1 and abs(now[1] - then[1]) <= 1 and now[2:] == then[2:]
                    self.assertTrue(near, f'{lid} went another way by frame {(i + 1) * record_runs.EVERY}: {now}, not {then}')
                self.assertEqual(end, run['end'])

    def test_most_of_them_get_all_the_way(self):
        with open(record_runs.FILE) as f:
            ends = [run['end'][2] for run in json.load(f).values()]
        self.assertGreaterEqual(ends.count('cleared'), 8)


class PlayersOwn(unittest.TestCase):
    def test_what_belongs_to_a_player_is_kept_on_the_player(self):
        """So that there can be two of them one day (future_enhancements.md)."""
        w = world()
        for name in ('carry', 'riding', 'combo', 'star_chain', 'coyote', 'jump_buffer', 'down_was', 'up_was'):
            self.assertTrue(hasattr(w.P, name), name)
            self.assertFalse(hasattr(w, name), name)


if __name__ == '__main__':
    unittest.main()
