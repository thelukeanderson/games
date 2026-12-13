"""Time trials: the ghosts' files, the race, what it keeps and what it leaves alone."""
import copy
import os
import unittest
from unittest import mock

from tests.helpers import T, game, world
from tests.test_scenes import draws, highlight, press, wait
from game import campaign, level as level_mod, saves, scenes, trialrun, trials
from game.trials import Ghost, Moment, Recorder


def moment(x=0, y=0, room=False, **kw):
    return Moment(x, y, kw.get('pose', 'walk'), kw.get('i', 0), kw.get('flip', False), kw.get('size', 0), room)


class Ghosts(unittest.TestCase):
    def setUp(self):
        saves.delete(0)

    def test_the_clock(self):
        self.assertEqual([trials.clock(f) for f in (0, 59, 60, 1871, 3600)], ['0:00.00', '0:00.98', '0:01.00', '0:31.18', '1:00.00'])

    def test_a_ghost_glides_between_its_moments_and_stops_at_the_end(self):
        g = Ghost([moment(0), moment(10)], 4)
        self.assertEqual([g.at(f).x for f in (0, 1, 2)], [0, 5, 10])
        self.assertIsNone(g.at(2 * trials.EVERY))
        self.assertIsNone(Ghost([], 1).at(0))

    def test_it_does_not_glide_through_a_tunnel(self):
        self.assertEqual(Ghost([moment(0), moment(500)], 4).at(1).x, 0)
        self.assertEqual(Ghost([moment(0), moment(10, room=True)], 4).at(1).x, 0)

    def test_a_ghost_comes_back_from_disk_as_it_was(self):
        g = Ghost([moment(3, 4, pose=p, i=n, flip=bool(n % 2), size=n % 3, room=n > 3) for n, p in enumerate(trials.POSES)], 99, 40)
        trials.save(0, '1-1', g)
        back = trials.load(0, '1-1')
        self.assertEqual((back.moments, back.time, back.split), (g.moments, 99, 40))

    def test_an_odd_file_or_a_changed_level_is_no_ghost(self):
        self.assertIsNone(trials.load(0, '1-1'))
        trials.save(0, '1-1', Ghost([moment()], 9))
        with mock.patch.object(trials, 'mark', lambda lid: 12345):
            self.assertIsNone(trials.load(0, '1-1'), 'the level is not the one it ran')
        good = {'level': trials.mark('1-1'), 'time': 9, 'split': 0, 'path': '1,2,0,0,0'}
        for bad in ([], 7, dict(good, path='1,2'), dict(good, path='1,2,99,0,0'), dict(good, path=''), dict(good, path=5), {'time': 9}):
            trials.storage.write_json(trials.path(0, '1-1'), bad)
            self.assertIsNone(trials.load(0, '1-1'), bad)

    def test_deleting_a_save_deletes_its_ghosts_only(self):
        for i in (0, 1):
            trials.save(i, '1-1', Ghost([moment()], 9))
        saves.delete(0)
        self.assertFalse(os.path.exists(trials.path(0, '1-1')))
        self.assertIsNotNone(trials.load(1, '1-1'))
        saves.delete(1)

    def test_only_a_better_time_is_kept(self):
        slot, r = saves.new_slot(), Recorder()
        r.moments = [moment()]
        self.assertIsNone(trials.finish(0, slot, '1-1', 500, r))
        self.assertEqual(trials.finish(0, slot, '1-1', 600, r), 500)
        self.assertEqual((slot['times'], trials.load(0, '1-1').time), ({'1-1': 500}, 500))
        self.assertEqual(trials.finish(0, slot, '1-1', 400, r), 500)
        self.assertEqual((slot['times'], trials.load(0, '1-1').time), ({'1-1': 400}, 400))

    def test_the_recorder_keeps_every_other_frame(self):
        w, r = world(), Recorder()
        for f in range(10):
            r.add(f, w, ('walk', f, False))
        self.assertEqual([m.i for m in r.moments], [0, 2, 4, 6, 8])
        self.assertEqual((r.moments[0].x, r.moments[0].y), (round(w.P.x + 6), 13 * T))

    def test_times_are_tidied(self):
        s = saves.tidy(dict(saves.new_slot(), times={'1-1': 900, '1-B': 5, 'x': 5, '1-2': -1, '1-3': 'fast', '1-4': True}))
        self.assertEqual(s['times'], {'1-1': 900})


class Race(unittest.TestCase):
    def setUp(self):
        saves.delete(0)
        self.g = g = game()
        g.slot_i = 0
        g.slot = dict(saves.new_slot(), cleared=['1-1'], lives=5, score=700, gems=9, size=2, reserve=1)

    def race(self, ready=True):
        self.g.replace(trialrun.TrialScene(self.g, level_mod.load('1-1')))
        if ready:
            wait(self.g, trialrun.TrialScene.READY)
        return self.g.scene

    def home(self, s, frames=30):
        """Run for a while, and then be at the flag."""
        s.world.enemies = []
        self.g.controls.sources['keys'].add('RIGHT')
        wait(self.g, frames)
        self.addCleanup(self.g.controls.release_all)
        s.world.P.x, s.world.P.y = s.L.flag * T - 4, 12 * T - s.world.P.h - 1
        for _ in range(90):
            if s.time:
                self.g.controls.release_all()
                return
            self.g.step()
        self.fail('never reached the flag')

    def test_only_cleared_levels_without_a_giant(self):
        slot = dict(saves.new_slot(), cleared=['1-1', '1-B'])
        self.assertEqual([trialrun.can_race(slot, s) for s in ('1-1', '1-B', '1-2', '1-V', '1-H')], [True, False, False, False, False])

    def test_the_map_offers_it_on_a_cleared_level(self):
        g = self.g
        g.replace(scenes.MapScene(g))
        press(g, 'A')
        self.assertIsInstance(g.scene, trialrun.LevelScene)
        draws(g)
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.MapScene)
        press(g, 'A')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.CardScene, 'A twice still just plays')
        g.replace(scenes.MapScene(g))
        press(g, 'A')
        highlight(g, 'TIME TRIAL')
        press(g, 'A')
        self.assertIsInstance(g.scene, trialrun.TrialScene)

    def test_an_uncleared_level_starts_straight_away(self):
        g = self.g
        g.slot['at'] = '1-2'
        g.replace(scenes.MapScene(g))
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.CardScene)

    def test_everybody_starts_small_after_the_countdown(self):
        s = self.race(ready=False)
        self.assertEqual((s.world.P.size, s.world.run['reserve'], s.world.hard), (0, 0, False))
        wait(self.g, 20)
        draws(self.g)
        self.assertEqual(s.world.frame, 0, 'the clock waits for the start')
        wait(self.g, s.READY)
        self.assertGreater(s.world.frame, 0)

    def test_a_first_time_is_kept_and_its_ghost_runs_next_time(self):
        g = self.g
        s = self.race()
        before = copy.deepcopy(g.slot)
        self.home(s)
        self.assertEqual(g.slot['times'], {'1-1': s.time})
        self.assertEqual(saves.load(0)['times'], {'1-1': s.time}, 'saved at the flag')
        self.assertTrue(s.record)
        wait(g, s.LINGER + 2)
        draws(g)
        press(g, 'A')
        again = g.scene
        self.assertIsNot(again, s)
        self.assertEqual(again.ghost.time, s.time)
        wait(g, again.READY + 10)
        self.assertGreater(again.ghost.at(again.world.frame).x, again.ghost.moments[0].x)
        draws(g)
        for k in ('lives', 'score', 'gems', 'size', 'reserve', 'cleared', 'mittens', 'best'):
            self.assertEqual(g.slot[k], before[k], k)

    def test_a_slower_run_changes_nothing(self):
        self.home(self.race(), 20)
        best = dict(self.g.slot['times'])
        s = self.race()
        self.home(s, 60)
        self.assertFalse(s.record)
        self.assertEqual(self.g.slot['times'], best)
        wait(self.g, s.LINGER + 2)
        draws(self.g)
        highlight(self.g, 'BACK TO MAP')
        press(self.g, 'A')
        self.assertIsInstance(self.g.scene, scenes.MapScene)

    def test_dying_costs_nothing_and_starts_again_soon(self):
        s = self.race()
        s.world.kill(False)
        for n in range(150):
            self.g.step()
            if self.g.scene is not s:
                break
        self.assertIsInstance(self.g.scene, trialrun.TrialScene)
        self.assertLess(n, 120)
        self.assertEqual((self.g.slot['lives'], self.g.slot['times']), (5, {}))

    def test_the_flag_in_the_cellar_does_not_count(self):
        s = self.race()
        s.world.area, s.world.state = 'room', 'flag'
        s.arrived()
        self.assertIsNot(self.g.scene, s)
        self.assertEqual(self.g.slot['times'], {})

    def test_the_split_at_the_checkpoint(self):
        s = self.race()
        s.ghost = Ghost([moment()], 900, 400)
        s.world.frame = 340
        s.reached_checkpoint()
        self.assertEqual((s.diff, s.recorder.split), (-60, 340))
        draws(self.g)
        self.assertEqual(self.g.slot['checkpoints'], {}, 'a trial leaves no checkpoint behind')

    def test_pausing_restarting_and_leaving(self):
        g = self.g
        s = self.race()
        press(g, 'START')
        at = s.world.frame
        wait(g, 20)
        draws(g)
        self.assertEqual(s.world.frame, at)
        highlight(g, 'RESTART')
        press(g, 'A')
        self.assertIsInstance(g.scene, trialrun.TrialScene)
        wait(g, 80)
        press(g, 'START')
        highlight(g, 'BACK TO MAP')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene)
        self.assertEqual((g.slot['lives'], g.slot['score'], g.slot['size']), (5, 700, 2))

    def test_a_full_disk_does_not_stop_it(self):
        s = self.race()
        with mock.patch.object(trials, 'save', side_effect=OSError):
            self.home(s)
        self.assertGreater(self.g.save_failed, 0)
        wait(self.g, s.LINGER + 2)
        draws(self.g)
        self.g.save_failed = 0
