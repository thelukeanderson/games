"""Level files and the campaign layout."""
import os
import unittest

from tests.helpers import T, flat_level, inp, stand, world
from game import campaign, level as level_mod, levelcheck, paths, trolls


class Campaign(unittest.TestCase):
    def test_five_worlds_of_four_levels_and_a_boss(self):
        self.assertEqual(len(campaign.WORLDS), 5)
        for w in campaign.WORLDS:
            self.assertEqual(w.levels, [f'{w.num}-{i}' for i in range(1, 5)])
            self.assertEqual(w.boss, f'{w.num}-B')
        self.assertEqual(len(campaign.ORDER), 25)

    def test_every_campaign_level_has_a_file_and_no_stray_files_exist(self):
        files = {f[:-4] for f in os.listdir(paths.LEVELS) if f.endswith('.txt')}
        self.assertEqual(files, set(campaign.LEVELS) | {t.fight for t in trolls.TROLLS.values()})

    def test_levels_use_their_worlds_theme_and_are_named_after_their_file(self):
        for lid in campaign.LEVELS:
            L = level_mod.load(lid)
            self.assertEqual(L.theme, 'church' if lid in ('8-4', '8-5') else campaign.world_of(lid).theme, lid)
            self.assertEqual(L.name, lid)
            self.assertEqual(bool(L.boss), campaign.is_boss(lid), lid)

    def test_every_level_passes_the_level_checks(self):
        for lid in campaign.LEVELS:
            self.assertEqual(levelcheck.problems(level_mod.load(lid)), [], lid)

    def test_the_first_mitten_of_4_2_does_not_cost_a_life(self):
        for size, steer in ((0, 26), (1, 18)):
            w = world(level_mod.load('4-2'))
            P = stand(w, 24, size)
            w.enemies = []
            P.x, P.y, P.vx = 24 * T, 10 * T - P.h, 1.5
            for f in range(100):                    # from the first ledge, in under the middle stone
                w.step(inp(run=True, right=f < steer, jump=f < 14, jump_pressed=f == 0))
                if f > 5 and P.on:
                    break
            self.assertEqual((w.mittens_found, w.state, P.y + P.h), ({0}, 'play', 12 * T), size)
            jumped = 0
            for f in range(150):                    # and on, out of the pit
                now = not jumped and P.x > 33 * T     # clear of the stone overhead
                jumped += now or jumped > 0
                w.step(inp(right=True, run=True, jump=0 < jumped < 30, jump_pressed=now))
                if jumped > 5 and P.on:
                    break
            self.assertEqual((w.state, bool(P.on)), ('play', True), size)
            self.assertGreater(P.x, 35 * T, size)

    def test_levels_open_in_order(self):
        self.assertTrue(campaign.unlocked([], '1-1'))
        self.assertFalse(campaign.unlocked([], '1-2'))
        self.assertTrue(campaign.unlocked(['1-1'], '1-2'))
        self.assertFalse(campaign.unlocked(['1-1', '1-2', '1-3', '1-4'], '2-1'), 'the boss guards the way to the caves')
        self.assertTrue(campaign.unlocked(['1-B'], '2-1'))
        self.assertFalse(campaign.unlocked(['1-1'], '1-4'))
        self.assertTrue(campaign.unlocked(['1-1', '1-3'], '1-4'), 'either of two ways will do')

    def test_every_world_has_a_norwegian_name(self):
        for w in campaign.WORLDS:
            self.assertTrue(w.norsk)
            self.assertNotEqual(w.norsk, w.name)


class LevelFiles(unittest.TestCase):
    def test_entities_are_read_from_the_map_and_leave_empty_tiles(self):
        L = flat_level(rows={12: '...l.s.h.*'})
        self.assertEqual([(t, x) for t, x, _ in L.ents], [('lemming', 3), ('snail', 5), ('hedgehog', 7), ('mitten', 9)])
        self.assertEqual(L.rows[12][3], ' ')

    def test_unknown_characters_and_settings_are_reported(self):
        with self.assertRaises(level_mod.LevelError):
            flat_level(rows={5: '...@'})
        with self.assertRaises(level_mod.LevelError):
            flat_level(colour='red')

    def test_a_setting_that_should_be_a_number_is_reported_clearly(self):
        with self.assertRaises(level_mod.LevelError) as e:
            flat_level(time='3o0')
        self.assertIn('time', str(e.exception))
        with self.assertRaises(level_mod.LevelError):
            flat_level(wind='strong')

    def test_an_unknown_boss_is_reported(self):
        text = open(os.path.join(paths.LEVELS, '1-B.txt')).read().replace('boss = moose', 'boss = mooose')
        with self.assertRaises(level_mod.LevelError) as e:
            level_mod.parse(text, '1-B')
        self.assertIn('mooose', str(e.exception))

    def test_a_map_must_have_fifteen_even_rows(self):
        with self.assertRaises(level_mod.LevelError):
            level_mod.parse('name = x\ntheme = meadow\nflag = 5\n[map]\n' + 'G' * 10 + '\n', 'x')
        bad = '\n'.join(['.' * 10] * 14 + ['.' * 9])
        with self.assertRaises(level_mod.LevelError):
            level_mod.parse('name = x\ntheme = meadow\nflag = 5\n[map]\n' + bad, 'x')

    def test_the_reachability_check_catches_an_impossible_gap(self):
        L = level_mod.load('1-1')
        self.assertTrue(levelcheck.reaches_goal(L))
        for x in range(30, 40):
            for y in range(15):
                L.rows[y][x] = ' '
        self.assertFalse(levelcheck.reaches_goal(L))

    def test_moving_platforms_count_as_somewhere_to_stand(self):
        gap = 'G' * 20 + '.' * 14 + 'G' * 26
        L = flat_level(rows={13: gap, 14: gap})
        self.assertFalse(levelcheck.reaches_goal(L))
        L = flat_level(rows={13: gap, 14: gap, 11: '.' * 25 + '='})
        self.assertTrue(levelcheck.reaches_goal(L))

    def test_the_checker_reports_a_mitten_out_of_reach(self):
        L = flat_level(rows={2: '.' * 10 + '*', 12: '.' * 11 + '*' + '.' * 5 + '*'})
        self.assertEqual(levelcheck.problems(L), ['mitten 1 at column 10, row 2 looks out of reach'])


if __name__ == '__main__':
    unittest.main()
