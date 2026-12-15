"""Save slots and settings on disk."""
import json
import os
import unittest

from tests import helpers  # noqa: F401  (sets up the scratch data folder)
from game import campaign, paths, saves, settings, storage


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

    def test_checkpoints_in_a_save_are_tidied_up(self):
        raw = saves.new_slot()
        raw['cleared'] = ['1-1']
        raw['checkpoints'] = {'1-2': [0, 2, 7, 'x'], '1-4': [0], '1-B': [], 'zz': [1], '1-1': 'odd'}
        s = saves.tidy(raw)
        self.assertEqual(s['checkpoints'], {'1-2': [0, 2]}, 'only open, non-boss levels with real mittens')

    def test_an_old_save_follows_the_mittens_that_moved_into_sky_gardens(self):
        from game import level as level_mod
        old = dict(saves.new_slot(), version=2, cleared=list(campaign.ORDER[:12]),
                   mittens={'1-3': [1], '4-1': [0, 2], '1-1': [1]}, at='1-1')
        s = saves.tidy(old)
        self.assertEqual(s['mittens']['1-3'], [2], "1-3's middle mitten is now the sky's, number 2")
        self.assertEqual(s['mittens']['4-1'], [1, 2])
        self.assertEqual(s['mittens']['1-1'], [1], 'other levels are untouched')
        self.assertEqual(saves.tidy(dict(s))['mittens']['1-3'], [2], 'a save made now is not moved again')
        L = level_mod.load('1-3')
        self.assertEqual(len(L.mittens()) + len(L.room.mittens()), 3)

    def test_an_old_save_forgets_what_it_knew_of_the_replaced_3_3(self):
        old = dict(saves.new_slot(), version=1, cleared=list(campaign.ORDER[:9]),
                   mittens={'3-3': [1, 2], '3-2': [0]}, best={'3-3': 900, '3-2': 50}, at='3-3')
        old.pop('checkpoints')
        s = saves.tidy(old)
        self.assertNotIn('3-3', s['mittens'])
        self.assertNotIn('3-3', s['best'])
        self.assertEqual(s['mittens']['3-2'], [0])
        self.assertEqual(s['best']['3-2'], 50)
        self.assertEqual(s['cleared'], list(campaign.ORDER[:9]), 'cleared levels stay cleared')
        again = saves.tidy(dict(s, mittens={'3-3': [0]}))     # saved by this version: kept
        self.assertEqual(again['mittens']['3-3'], [0])

    def test_an_old_save_forgets_its_times_for_levels_that_grew_longer(self):
        old = saves.new_slot()
        old.update(version=4, cleared=['1-1', '1-4'], times={'5-5': 1500, '1-4': 1600})
        self.assertEqual(saves.tidy(old)['times'], {'5-5': 1500})
        self.assertEqual(saves.tidy(old)['cleared'], ['1-1', '1-4'])
        old['version'] = saves.VERSION
        self.assertEqual(len(saves.tidy(old)['times']), 2)

    def test_a_save_from_before_the_new_ground_forgets_times_and_moved_checkpoints(self):
        old = saves.new_slot()
        old.update(version=5, cleared=list(campaign.ORDER[:40]), times={'5-5': 1500, '2-3': 1600},
                   checkpoints={'5-4': [0], '1-1': [1], '6-2': [2]}, mittens={'6-2': [0, 1], '5-4': [2]})
        s = saves.tidy(old)
        self.assertEqual(s['times'], {'5-5': 1500})
        self.assertEqual(s['checkpoints'], {'1-1': [1]})
        self.assertEqual(s['mittens']['6-2'], [1, 2], 'the bridge runs the other way: its mittens are counted from the other end')
        self.assertEqual(s['mittens']['5-4'], [2], 'mittens found stay found')
        old['version'] = saves.VERSION
        self.assertEqual(saves.tidy(old)['times'], {'5-5': 1500, '2-3': 1600})

    def test_the_bridge_mittens_are_renumbered_to_where_they_now_stand(self):
        from game import level as level_mod
        new = [x for k, x, y in level_mod.load('6-2').ents if k == 'mitten']
        n = level_mod.load('6-2').len
        old_order = sorted(new, key=lambda x: n - 1 - x)       # where each stood before the bridge turned round
        _, table = saves.RENUMBERED['6-2']
        self.assertEqual([new.index(x) for x in old_order], [table[i] for i in range(3)])

    def test_a_worn_power_up_is_kept_and_an_impossible_one_is_not(self):
        for size, form, want in ((2, 'cloak', 'cloak'), (2, 'horns', 'horns'), (0, 'mouse', 'mouse'), (1, 'cloak', ''), (2, 'mouse', ''), (2, 'hat', '')):
            s = saves.new_slot()
            s.update(size=size, form=form)
            self.assertEqual(saves.tidy(s)['form'], want)

    def test_game_over_forgets_checkpoints(self):
        s = saves.new_slot()
        s['checkpoints'] = {'1-1': [0]}
        saves.game_over(s)
        self.assertEqual(s['checkpoints'], {})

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


    def test_saving_keeps_the_previous_save_as_a_backup(self):
        s = saves.new_slot()
        s['lives'] = 4
        saves.save(0, s)
        s['lives'] = 6
        saves.save(0, s)
        self.assertEqual(storage.read_json(storage.backup_path(saves.path(0)))['lives'], 4)
        self.assertEqual(saves.load(0)['lives'], 6)

    def test_a_damaged_save_falls_back_to_the_one_before(self):
        s = saves.new_slot()
        saves.record_clear(s, '1-1', 100, [0])
        saves.save(0, s)
        saves.record_clear(s, '1-2', 100, [])
        saves.save(0, s)
        with open(saves.path(0), 'w') as f:
            f.write('{"cleared": ["1-1", "1-')      # cut off half way
        loaded = saves.load(0)
        self.assertIsNotNone(loaded, 'the slot must not look empty, or a new game would overwrite it')
        self.assertEqual(loaded['cleared'], ['1-1'])

    def test_a_damaged_save_does_not_replace_a_good_backup(self):
        s = saves.new_slot()
        s['lives'] = 5
        saves.save(0, s)
        s['lives'] = 6
        saves.save(0, s)                   # the backup now holds lives 5
        with open(saves.path(0), 'w') as f:
            f.write('nonsense')
        s['lives'] = 7
        saves.save(0, s)
        self.assertEqual(storage.read_json(storage.backup_path(saves.path(0)))['lives'], 5)
        self.assertEqual(saves.load(0)['lives'], 7)

    def test_deleting_a_slot_removes_its_backup_too(self):
        saves.save(0, saves.new_slot())
        saves.save(0, saves.new_slot())
        saves.delete(0)
        self.assertIsNone(saves.load(0))
        self.assertFalse(os.path.exists(storage.backup_path(saves.path(0))))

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

    def test_the_theme_is_kept_and_an_unknown_one_means_norway(self):
        s = settings.load()
        self.assertEqual(s['theme'], 'norway')
        s['theme'] = 'dark'
        settings.save(s)
        self.assertEqual(settings.load()['theme'], 'dark')
        storage.write_json(settings.path(), {'theme': 'neon'})
        self.assertEqual(settings.load()['theme'], 'norway')

    def test_loading_settings_never_changes_the_defaults(self):
        s = settings.load()
        s['pad']['A'] = 99
        self.assertNotEqual(settings.DEFAULTS['pad']['A'], 99)


if __name__ == '__main__':
    unittest.main()
