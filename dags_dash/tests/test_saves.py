"""Save slots and settings on disk."""
import json
import os
import unittest

from tests import helpers  # noqa: F401  (sets up the scratch data folder)
from game import paths, saves, settings, storage


class Slots(unittest.TestCase):
    def setUp(self):
        for i in range(saves.SLOTS):
            saves.delete(i)

    def test_an_empty_slot_loads_as_none(self):
        self.assertIsNone(saves.load(0))

    def test_a_slot_saves_and_loads_back(self):
        s = saves.new_slot()
        saves.record_clear(s, '1-1', 1234, [0, 2])
        s['lives'], s['gems'], s['size'], s['at'] = 5, 42, 2, '1-2'
        saves.save(1, s)
        self.assertEqual(saves.load(1), s)

    def test_slots_are_separate(self):
        s = saves.new_slot()
        s['lives'] = 9
        saves.save(2, s)
        self.assertIsNone(saves.load(0))
        self.assertEqual(saves.load(2)['lives'], 9)

    def test_deleting_a_slot_empties_it(self):
        saves.save(0, saves.new_slot())
        saves.delete(0)
        self.assertIsNone(saves.load(0))

    def test_a_corrupt_or_odd_save_is_ignored(self):
        with open(saves.path(0), 'w') as f:
            f.write('{not json')
        self.assertIsNone(saves.load(0))
        with open(saves.path(0), 'w') as f:
            json.dump([1, 2, 3], f)
        self.assertIsNone(saves.load(0))

    def test_odd_values_in_a_save_are_tidied_up(self):
        raw = {'cleared': ['1-1', 'nope', 7], 'mittens': {'1-1': [0, 5, 'x', 1], 'zz': [0]}, 'best': {'1-1': -3, '1-2': 50},
               'lives': -4, 'gems': 400, 'score': 'lots', 'size': 9, 'at': '3-3'}
        s = saves.tidy(raw)
        self.assertEqual(s['cleared'], ['1-1'])
        self.assertEqual(s['mittens'], {'1-1': [0, 1]})
        self.assertEqual(s['best'], {'1-2': 50})
        self.assertEqual((s['lives'], s['gems'], s['score'], s['size']), (1, 99, 0, 0))
        self.assertEqual(s['at'], '1-1', 'a locked level is not a valid place to stand')

    def test_clearing_a_level_records_it_once_and_keeps_the_best_score(self):
        s = saves.new_slot()
        self.assertTrue(saves.record_clear(s, '1-1', 500, [1]))
        self.assertFalse(saves.record_clear(s, '1-1', 300, [0]))
        self.assertEqual(s['cleared'], ['1-1'])
        self.assertEqual(s['best']['1-1'], 500)
        self.assertEqual(s['mittens']['1-1'], [0, 1])
        self.assertEqual(saves.mitten_count(s), 2)

    def test_cleared_levels_stay_in_campaign_order(self):
        s = saves.new_slot()
        for lid in ('1-2', '1-1', '1-B'):
            saves.record_clear(s, lid, 0, [])
        self.assertEqual(s['cleared'], ['1-1', '1-2', '1-B'])

    def test_game_over_keeps_progress_but_resets_lives(self):
        s = saves.new_slot()
        saves.record_clear(s, '1-1', 900, [0])
        s.update(lives=0, gems=50, score=900, size=2)
        saves.game_over(s)
        self.assertEqual((s['lives'], s['gems'], s['score'], s['size']), (3, 0, 0, 0))
        self.assertEqual(s['cleared'], ['1-1'])
        self.assertEqual(s['mittens'], {'1-1': [0]})

    def test_saving_leaves_no_temporary_files_behind(self):
        saves.save(0, saves.new_slot())
        leftovers = [f for f in os.listdir(paths.data_dir()) if f.startswith('.tmp-')]
        self.assertEqual(leftovers, [])

    def test_a_failed_write_keeps_the_old_file(self):
        storage.write_json(saves.path(0), {'lives': 7})

        class Boom:
            pass
        with self.assertRaises(TypeError):
            storage.write_json(saves.path(0), {'bad': Boom()})
        self.assertEqual(storage.read_json(saves.path(0)), {'lives': 7})


class Settings(unittest.TestCase):
    def setUp(self):
        try:
            os.remove(settings.path())
        except OSError:
            pass

    def test_defaults_without_a_file(self):
        self.assertEqual(settings.load(), settings.DEFAULTS)

    def test_settings_round_trip(self):
        s = settings.load()
        s['music'], s['fullscreen'], s['pad']['A'] = 3, True, 4
        settings.save(s)
        self.assertEqual(settings.load(), s)

    def test_bad_values_fall_back_to_defaults(self):
        storage.write_json(settings.path(), {'music': 'loud', 'sfx': 40, 'scale': 9, 'pad': {'A': 'x', 'Z': 3, 'B': 5}})
        s = settings.load()
        self.assertEqual(s['music'], settings.DEFAULTS['music'])
        self.assertEqual(s['sfx'], 10)
        self.assertEqual(s['scale'], settings.DEFAULTS['scale'])
        self.assertEqual(s['pad']['A'], settings.DEFAULTS['pad']['A'])
        self.assertEqual(s['pad']['B'], 5)
        self.assertNotIn('Z', s['pad'])

    def test_loading_settings_never_changes_the_defaults(self):
        s = settings.load()
        s['pad']['A'] = 99
        self.assertNotEqual(settings.DEFAULTS['pad']['A'], 99)


if __name__ == '__main__':
    unittest.main()
