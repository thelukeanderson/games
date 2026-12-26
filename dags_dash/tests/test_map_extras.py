"""Secret exits, the branching map, the mitten gates and the storehouses."""
import random
import unittest

from tests.helpers import T, flat_level, game, inp, past_results
from tests.test_scenes import highlight, press, wait
from game import campaign, level as level_mod, saves, scenes
from game.world import World


def slot(**kw):
    return dict(saves.new_slot(), **kw)


def with_mittens(n):
    levels = [lid for lid in campaign.ORDER if not campaign.is_boss(lid)]
    return {lid: [0, 1, 2][:min(3, n - 3 * i)] for i, lid in enumerate(levels) if n > 3 * i}


class SecretExits(unittest.TestCase):
    def test_each_hidden_level_is_found_from_the_level_the_map_says(self):
        for lid, s in campaign.SECRETS.items():
            L = level_mod.load(s.parent)
            self.assertEqual(L.secret, lid)
            self.assertTrue(L.room.flag)

    def test_the_flag_in_the_room_ends_the_level_as_a_secret(self):
        for s in campaign.SECRETS.values():
            w = World(level_mod.load(s.parent))
            w.swap_area()
            w.enemies = []
            w.P.x, w.P.y = w.L.flag * T - 4, 9 * T
            w.snap_camera()
            for _ in range(3000):
                w.step(inp())
                if w.result:
                    break
            self.assertEqual(w.result, 'secret', s.parent)

    def test_bad_secret_settings_are_reported(self):
        for kw in (dict(secret='9-S'), dict(secret_flag=5), dict(secret='1-S')):      # the last has no room
            with self.assertRaises(level_mod.LevelError):
                flat_level(**kw)

    def test_finding_it_opens_the_hidden_level_and_clearing_that_opens_the_shortcut(self):
        s = slot()
        self.assertFalse(campaign.is_open(s, '1-S'))
        self.assertTrue(saves.record_secret(s, '1-3', 500, [1], '1-S'))
        self.assertFalse(saves.record_secret(s, '1-3', 500, [1], '1-S'), 'only new once')
        self.assertIn('1-3', s['cleared'])
        self.assertEqual(s['mittens'], {'1-3': [1]})
        self.assertTrue(campaign.is_open(s, '1-S'))
        self.assertFalse(campaign.is_open(s, '1-B'))
        saves.record_clear(s, '1-S', 100, [])
        self.assertTrue(campaign.is_open(s, '1-B'))

    def test_the_secrets_survive_saving(self):
        s = slot(cleared=['1-3'], opened=['1-S'], at='1-S', reserve=2, houses=['1-H'], blessed=True)
        t = saves.tidy(s)
        for k in ('cleared', 'opened', 'at', 'reserve', 'houses', 'blessed'):
            self.assertEqual(t[k], s[k], k)
        self.assertEqual(saves.tidy(slot(at='1-S'))['at'], '1-1', 'a hidden level not found yet')

    def test_old_and_odd_saves_still_load(self):
        old = saves.new_slot()
        for k in ('reserve', 'houses', 'blessed'):
            del old[k]
        self.assertEqual(saves.tidy(old)['reserve'], 0)
        odd = saves.tidy(slot(reserve=9, houses=['9-H', 4], blessed='yes', at=['1-1']))
        self.assertEqual((odd['reserve'], odd['houses'], odd['blessed'], odd['at']), (0, [], False, '1-1'))

    def test_after_the_secret_exit_dag_walks_to_the_new_level(self):
        g = game()
        g.slot_i, g.slot = None, slot()
        g.replace(scenes.PlayScene(g, level_mod.load('1-3')))
        g.scene.world.result = 'secret'
        wait(g, 2)
        past_results(g)
        self.assertIsInstance(g.scene, scenes.MapScene)
        wait(g, 120)
        self.assertEqual(g.scene.at, '1-S')


class Map(unittest.TestCase):
    def test_branches_appear_only_once_they_are_open(self):
        s = slot(cleared=['1-1', '1-2', '1-3'])
        self.assertNotIn('1-S', campaign.neighbours(s, '1-3').values())
        self.assertEqual(campaign.neighbours(s, '1-2')['DOWN'], '1-H')
        s['opened'] = ['1-S']
        self.assertEqual(campaign.neighbours(s, '1-3')['RIGHT'], '1-S')
        self.assertNotIn('RIGHT', campaign.neighbours(s, '1-S'))
        saves.record_clear(s, '1-S', 0, [])
        self.assertEqual(campaign.neighbours(s, '1-S')['RIGHT'], '1-B')
        self.assertIn('1-S', campaign.neighbours(s, '1-B').values())

    def test_every_way_can_be_walked_back(self):
        s = slot(cleared=list(campaign.LEVELS), opened=list(campaign.OPENABLE), mittens=with_mittens(60))
        for stop in campaign.LEVELS + list(campaign.HOUSES) + list(campaign.VILLAGES):
            for d, to in campaign.neighbours(s, stop).items():
                self.assertIn(stop, campaign.neighbours(s, to).values(), (stop, d, to))

    def test_the_mitten_gates(self):
        self.assertFalse(campaign.is_open(slot(mittens=with_mittens(19)), '6-1'))
        s = slot(mittens=with_mittens(20), cleared=['1-1'])
        self.assertTrue(campaign.is_open(s, '6-1'))
        s['mittens'] = with_mittens(60)
        self.assertFalse(campaign.is_open(s, '6-2'), 'the gates open in order')
        s['cleared'] = ['6-1']
        self.assertTrue(campaign.is_open(s, '6-2'))
        self.assertFalse(campaign.is_open(dict(s, mittens=with_mittens(34)), '6-2'))

    def test_there_are_enough_mittens_before_each_gate(self):
        outside = 3 * sum(not campaign.is_boss(lid) for lid in campaign.ORDER)
        self.assertLessEqual(max(campaign.GATES.values()), outside, 'no hidden level is ever needed')

    def test_the_golden_castle_makes_dag_start_big_from_then_on(self):
        g = game()
        g.slot_i, g.slot = None, slot(mittens=with_mittens(60), cleared=['6-1', '6-2'])
        g.replace(scenes.PlayScene(g, level_mod.load('6-3')))
        self.assertEqual(g.scene.world.P.size, 0)
        g.scene.world.result = 'cleared'
        wait(g, 1)
        past_results(g)
        self.assertIsInstance(g.scene, scenes.SoriaScene)
        g.slot['size'] = 0
        g.replace(scenes.PlayScene(g, level_mod.load('1-1')))
        self.assertEqual(g.scene.world.P.size, 1)

    def test_round_two_hides_the_secrets_again_but_keeps_the_castles_gift(self):
        s = slot(opened=['1-S'], cleared=['1-S', '6-1'], houses=['1-H'], blessed=True, reserve=1)
        saves.start_round_two(s)
        self.assertEqual((s['opened'], s['cleared'], s['houses'], s['blessed'], s['reserve']), ([], [], [], True, 1))


class Lunchbox(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.g.slot_i, self.g.slot = None, slot(reserve=1)
        self.play = scenes.PlayScene(self.g, level_mod.load('1-1'))
        self.g.replace(self.play)

    def test_it_is_opened_from_the_pause_menu(self):
        g = self.g
        press(g, 'START')
        highlight(g, 'OPEN LUNCHBOX')
        press(g, 'A')
        self.assertIs(g.scene, self.play)
        self.assertEqual((self.play.world.P.size, g.slot['reserve']), (1, 0))
        press(g, 'START')
        highlight(g, 'OPEN LUNCHBOX')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.PauseScene, 'empty: nothing happens')

    def test_giving_the_level_up_puts_it_back(self):
        self.play.world.use_reserve()
        self.play.abandon()
        self.assertEqual((self.g.slot['reserve'], self.g.slot['size']), (1, 0))

    def test_running_out_of_lives_empties_it(self):
        saves.game_over(self.g.slot)
        self.assertEqual(self.g.slot['reserve'], 0)


class Storehouse(unittest.TestCase):
    def enter(self, seed=1):
        g = game()
        g.slot_i, g.slot = None, slot(cleared=['1-1', '1-2'])
        g.replace(scenes.StabburScene(g, '1-H', random.Random(seed)))
        return g, g.scene

    def test_following_the_barrel_wins_what_was_in_it(self):
        for seed in range(6):
            g, s = self.enter(seed)
            want = s.prizes[0]
            wait(g, 400)
            self.assertEqual(s.mode, 'pick')
            self.assertEqual(sorted(s.spots), [0, 1, 2])
            while s.sel != s.spots[0]:
                press(g, 'LEFT' if s.sel > s.spots[0] else 'RIGHT')
            press(g, 'A')
            self.assertEqual(s.got, want)
            self.assertEqual(g.slot['houses'], ['1-H'])

    def test_leaving_early_takes_nothing_and_he_can_come_back(self):
        g, s = self.enter()
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.MapScene)
        self.assertEqual((g.scene.at, g.slot['houses']), ('1-H', []))
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.StabburScene)

    def test_a_visited_storehouse_stays_shut(self):
        g, s = self.enter()
        g.slot.update(houses=['1-H'], at='1-H')
        g.replace(scenes.MapScene(g))
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene)

    def test_the_prizes(self):
        s = slot(gems=90)
        self.assertEqual(saves.take_prize(s, '1-H', 'crystal'), 'crystal')
        self.assertEqual(s['reserve'], 2)
        self.assertEqual(saves.take_prize(s, '2-H', 'berry'), 'life', 'the lunchbox already holds something better')
        self.assertEqual((s['reserve'], s['lives']), (2, 4))
        saves.take_prize(s, '3-H', 'gems')
        self.assertEqual((s['gems'], s['lives']), (10, 5))
        self.assertEqual(s['houses'], ['1-H', '2-H', '3-H'])


if __name__ == '__main__':
    unittest.main()
