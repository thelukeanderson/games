"""Today's Three: the same levels and twist for everyone on a day, one clock, and what is kept."""
import copy
import datetime
import os
import unittest

from tests.helpers import game, run
from tests.test_scenes import draws, press, wait
from game import cabin, campaign, daily, level as level_mod, levelcheck, paths, saves, scenes

DAY = '2026-12-26'


def days(n, start=DAY):
    d = datetime.date.fromisoformat(start)
    return [(d + datetime.timedelta(i)).isoformat() for i in range(n)]


def day_with(twist):
    return next(d for d in days(len(daily.TWISTS)) if daily.twist_of(d).id == twist)


class TheDay(unittest.TestCase):
    def test_a_day_is_the_same_on_every_computer_and_in_every_version(self):
        # written out: if these change, two friends no longer get the same three
        self.assertEqual((daily.twist_of(DAY).id, daily.levels_of(DAY)), ('dark', ['1-4', '4-1', '5-1']))
        self.assertEqual((daily.twist_of('2026-12-30').id, daily.levels_of('2026-12-30')), ('moon', ['1-4', '3-2', '5-2']))

    def test_the_twists_take_turns_and_every_level_gets_its_day(self):
        self.assertEqual({daily.twist_of(d).id for d in days(5)}, {t.id for t in daily.TWISTS})
        seen = {lid for d in days(365) for lid in daily.levels_of(d)}
        self.assertEqual(seen, {lid for pool in daily.POOLS for lid in pool})

    def test_no_thunder_indoors(self):
        for d in days(365):
            if daily.twist_of(d).id == 'storm':
                for lid in daily.levels_of(d):
                    self.assertNotIn(campaign.world_of(lid).theme, daily.INDOORS)

    def test_every_level_can_be_finished_under_every_twist(self):
        for pool in daily.POOLS:
            for lid in pool:
                for t in daily.TWISTS:
                    L = daily.load(lid, t)
                    self.assertFalse(L.boss or L.scroll or L.chase or L.skis or L.cart or L.water is not None, lid)
                    self.assertEqual(levelcheck.problems(L), [], (lid, t.id))

    def test_what_each_twist_does(self):
        by = {t.id: t for t in daily.TWISTS}
        plain = level_mod.load('1-2')
        moon, dark = daily.load('1-2', by['moon']), daily.load('1-2', by['dark'])
        self.assertLess(moon.gravity, plain.gravity)
        self.assertEqual(moon.room.gravity, moon.gravity, 'in the cellar too')
        self.assertTrue(dark.dark and dark.room.dark)
        self.assertEqual(daily.load('1-2', by['hurry']).time, plain.time // 2)
        self.assertTrue(daily.load('1-2', by['storm']).storm)
        again = level_mod.load('1-2')
        self.assertEqual((again.gravity, again.dark, again.time, again.storm), (plain.gravity, False, plain.time, False), 'the level itself is as it was')


class Kept(unittest.TestCase):
    def test_the_first_finish_of_a_day_gives_a_life_and_only_the_first(self):
        s = saves.new_slot()
        lives = s['lives']
        self.assertEqual([daily.finish(s, DAY, f) for f in (9000, 9500, 8000, 8000)], ['first', '', 'best', ''])
        self.assertEqual((s['lives'], daily.best(s, DAY), s['daily']['days']), (lives + 1, 8000, 1))

    def test_days_in_a_row(self):
        s = saves.new_slot()
        a, b, c, d, e = days(5, '2026-12-30')           # over the new year
        for day in (a, b, c):
            daily.finish(s, day, 100)
        self.assertEqual((daily.row(s, c), daily.row(s, d), daily.row(s, e)), (3, 3, 0))
        self.assertIsNone(daily.best(s, d))
        daily.finish(s, e, 100)
        self.assertEqual((s['daily']['row'], s['daily']['days']), (1, 4))

    def test_it_is_saved_and_anything_odd_starts_afresh(self):
        s = saves.new_slot()
        daily.finish(s, DAY, 9000)
        self.assertEqual(saves.tidy(copy.deepcopy(s))['daily'], s['daily'])
        good = s['daily']
        for bad in (None, 5, [], {}, dict(good, day='soon'), dict(good, day=3), dict(good, best=0), dict(good, best='1'),
                    dict(good, days=True), dict(good, row=9)):
            self.assertEqual(saves.tidy(dict(s, daily=bad))['daily'], daily.fresh(), bad)
        old = saves.new_slot()
        del old['daily']
        self.assertEqual(saves.tidy(old)['daily'], daily.fresh(), 'a save from before')


class Playing(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.g.slot = dict(saves.new_slot(), cleared=['1-1'])
        self.real, daily.today = daily.today, lambda: DAY
        self.addCleanup(setattr, daily, 'today', self.real)

    def begin(self, day=DAY):
        self.g.replace(daily.DayScene(self.g, daily.Attempt(day)))
        self.go()

    def go(self):
        wait(self.g, 25)
        press(self.g, 'A')
        self.assertIsInstance(self.g.scene, daily.DailyScene)

    def end(self, result, frames=600):
        w = self.g.scene.world
        w.frame, w.result = frames, result
        wait(self.g)

    def test_from_the_cabin_and_back(self):
        g = self.g
        g.replace(cabin.CabinScene(g))
        draws(g)
        press(g, 'DOWN')
        self.assertIsInstance(g.scene, daily.DayScene)
        draws(g)
        wait(g, 25)
        press(g, 'B')
        self.assertIsInstance(g.scene, cabin.CabinScene)
        daily.finish(g.slot, DAY, 100)
        draws(g)            # the calendar ticked off

    def test_three_levels_one_clock_and_nothing_else_in_the_save_changes(self):
        g = self.g
        before = copy.deepcopy(g.slot)
        self.begin()
        for i, how in enumerate(('cleared', 'secret', 'warp')):
            self.assertEqual(g.scene.L.id, daily.levels_of(DAY)[i])
            g.scene.world.run.update(gems=50, size=2)
            draws(g)
            self.end(how)
            self.assertIsInstance(g.scene, daily.DayScene)
            draws(g)
            if i < 2:
                self.go()
        a = g.scene.a
        self.assertEqual(a.splits, sorted(a.splits))
        self.assertAlmostEqual(a.frames, 1800, delta=5)
        self.assertEqual(g.scene.news, 'first')
        self.assertEqual(g.slot['daily']['best'], a.frames)
        same = {k: v for k, v in g.slot.items() if k not in ('daily', 'lives', 'frames')}
        self.assertEqual(same, {k: before[k] for k in same})
        self.assertEqual(g.slot['lives'], before['lives'] + 1)

    def test_dag_brings_his_power_ups_from_one_to_the_next(self):
        self.begin()
        self.g.scene.world.set_size(1)
        self.end('cleared')
        self.go()
        self.assertEqual(self.g.scene.world.P.size, 1)

    def test_a_fall_costs_a_life_and_the_clock_runs_on_from_the_checkpoint(self):
        self.begin()
        w = self.g.scene.world
        w.checkpoint = True
        self.end('died')
        s = self.g.scene
        self.assertEqual((s.a.run['lives'], s.world.checkpoint), (daily.LIVES - 1, True))
        self.assertGreaterEqual(s.clock, 600)
        s.restart()
        self.assertFalse(self.g.scene.world.checkpoint)
        self.assertGreaterEqual(self.g.scene.clock, 600)

    def test_out_of_lives_ends_it_with_nothing_kept(self):
        g = self.g
        lives = g.slot['lives']
        self.begin()
        for _ in range(daily.LIVES):
            self.end('died')
        self.assertIsInstance(g.scene, daily.DayScene)
        self.assertTrue(g.scene.a.over)
        draws(g)
        self.assertEqual((g.slot['daily'], g.slot['lives']), (daily.fresh(), lives))
        wait(g, 25)
        press(g, 'A')                               # once more: the card, then the first level
        self.assertFalse(g.scene.a.over)
        self.go()
        self.assertEqual((g.scene.L.id, g.scene.a.run['lives'], g.scene.a.frames), (daily.levels_of(DAY)[0], daily.LIVES, 0))

    def test_the_relaxed_way_has_no_end_of_lives(self):
        self.g.slot['easy'] = True
        self.begin()
        for _ in range(daily.LIVES + 2):
            self.end('died')
            self.assertIsInstance(self.g.scene, daily.DailyScene)

    def test_closing_the_game_at_the_flag_does_not_clear_the_level_on_the_map(self):
        g = self.g
        before = copy.deepcopy(g.slot)
        self.begin()
        g.scene.world.state = 'flag'
        g.scene.quitting()
        g.scene.abandon()
        g.scene.reached_checkpoint()
        self.assertEqual({**g.slot, 'frames': 0}, {**before, 'frames': 0})

    def test_a_day_that_ends_while_he_plays_still_counts_as_that_day(self):
        self.begin()
        daily.today = lambda: '2026-12-27'
        for i in range(3):
            self.end('cleared')
            if i < 2:
                self.go()
        self.assertEqual(self.g.slot['daily']['day'], DAY)

    def test_every_twist_plays_and_draws(self):
        for t in daily.TWISTS:
            self.begin(day_with(t.id))
            w = self.g.scene.world
            self.assertEqual(w.hard, t.id == 'trolls')
            run(w, 130, right=True)
            draws(self.g)

    def test_the_sounds_it_makes_exist(self):
        for name in ('unlock', 'menu_back', 'menu_ok'):
            self.assertTrue(os.path.exists(os.path.join(paths.ASSETS, 'sfx', name + '.wav')), name)

    def test_the_pause_menu_leads_back_to_the_map(self):
        g = self.g
        self.begin()
        wait(g, 2)
        press(g, 'START')
        self.assertIsInstance(g.scene, scenes.PauseScene)
        draws(g)
        g.scene.menu.sel = 3
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene)


if __name__ == '__main__':
    unittest.main()
