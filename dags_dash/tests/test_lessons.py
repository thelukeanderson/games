"""Bestefar's lessons: where he stands, when he talks, what is remembered, and the pictures."""
import unittest

from tests.helpers import T, flat_level, game, stand
from tests.test_scenes import draws, wait
from game import campaign, lessons, level as level_mod, levelcheck, saves, scenes, teaching


class Data(unittest.TestCase):
    def test_every_lesson_has_words_buttons_and_a_demo_that_stays_on_its_stage(self):
        g = game()
        for name, lesson in lessons.LESSONS.items():
            for is_key, word in lessons.words(lesson.text):
                if is_key:
                    self.assertIn(word, ('A', 'B', 'UP', 'DOWN', 'LEFT', 'RIGHT'), name)
            pressed = set()
            for t in range(400):
                shot = lesson.demo(t)
                pressed |= shot.keys
                if shot.hero:
                    sprite, i, x, h, _ = shot.hero
                    g.assets.sprite(sprite).get(i)
                    self.assertTrue(0 <= x <= lessons.STAGE and h <= 34, (name, t))
                for prop, _, x, _ in shot.props:
                    self.assertTrue(0 <= x <= lessons.STAGE, (name, t, prop))
            self.assertTrue(pressed, name)

    def test_the_levels_teach_every_move_bestefar_knows(self):
        taught = {name for lid in campaign.LEVELS for _, name in level_mod.load(lid).lessons}
        self.assertEqual(taught | set(lessons.MOMENTS), set(lessons.LESSONS))
        self.assertIn('run', dict((n, x) for x, n in level_mod.load('1-1').lessons), 'the first level teaches the first move')

    def test_buttons_are_told_from_words(self):
        self.assertEqual(lessons.words('Hold [B], now'), [(False, 'Hold'), (True, 'B'), (False, ','), (False, 'now')])


class LevelFiles(unittest.TestCase):
    def test_a_lesson_is_read_and_checked(self):
        self.assertEqual(flat_level(extra='lesson = 10 pound\nlesson = 30 run\n').lessons, [(10, 'pound'), (30, 'run')])
        for bad in ('10 dancing', 'pound', 'x pound', '99 pound'):
            with self.assertRaises(level_mod.LevelError, msg=bad):
                flat_level(extra=f'lesson = {bad}\n')

    def problems(self, **rows):
        return [p for p in levelcheck.problems(flat_level(extra='lesson = 30 run\n', rows=rows.get('rows'))) if 'Bestefar' in p]

    def test_nothing_dangerous_may_be_near_him(self):
        self.assertEqual(self.problems(), [])
        self.assertTrue(self.problems(rows={12: '.' * 33 + 'l'}))
        self.assertEqual(self.problems(rows={12: '.' * 36 + 'l'}), [])
        pit = 'G' * 33 + '..' + 'G' * 25
        self.assertTrue(self.problems(rows={13: pit, 14: pit}))


class Showing(unittest.TestCase):
    def play(self, tips=True, seen=(), **kw):
        self.g = g = game()
        g.settings['tips'] = tips
        self.addCleanup(g.settings.update, tips=True)
        g.slot = dict(saves.new_slot(), lessons=list(seen))
        g.replace(scenes.PlayScene(g, flat_level(extra='lesson = 30 pound\n', **kw)))
        return g.scene

    def test_he_talks_when_dag_comes_near_and_stops_when_he_leaves(self):
        p = self.play()
        wait(self.g, 5)
        self.assertIsNone(p.teaching.name)
        stand(p.world, 28)
        wait(self.g, 5)
        self.assertEqual(p.teaching.name, 'pound')
        self.assertEqual(self.g.slot['lessons'], [], 'running past is not learning')
        wait(self.g, 70)
        self.assertEqual(self.g.slot['lessons'], ['pound'])
        draws(self.g)
        stand(p.world, 40)
        wait(self.g, 3)
        self.assertIsNone(p.teaching.name)

    def test_the_game_goes_on_while_he_talks(self):
        p = self.play()
        stand(p.world, 28)
        wait(self.g, 2)
        at = p.world.frame
        wait(self.g, 10)
        self.assertEqual(p.world.frame, at + 10)

    def test_once_seen_dag_has_to_stop_by_him(self):
        p = self.play(seen=['pound'])
        stand(p.world, 28)
        wait(self.g, 20)
        self.assertIsNone(p.teaching.name)
        wait(self.g, lessons.STILL + 5)
        self.assertEqual(p.teaching.name, 'pound')

    def test_turned_off_he_is_not_there(self):
        p = self.play(tips=False)
        self.assertEqual(p.world.teachers, [])
        stand(p.world, 28)
        p.world.run['reserve'] = 1
        wait(self.g, 60)
        self.assertIsNone(p.teaching.name)

    def test_the_first_spare_food_frost_crystal_and_so_on_explain_themselves_once(self):
        p = self.play()
        w = p.world
        before = lessons.state(w)
        self.assertIsNone(lessons.moment(before, w))
        w.run['reserve'] = 1
        self.assertEqual(lessons.moment(before, w), 'lunchbox')
        w.run['reserve'] = 0
        w.set_size(2)
        self.assertEqual(lessons.moment(before, w), 'snowball')
        p.teaching.update(before)
        self.assertEqual(p.teaching.name, 'snowball')
        wait(self.g, lessons.SHOW + 5)
        self.assertIsNone(p.teaching.name)
        self.assertIn('snowball', self.g.slot['lessons'])
        p.teaching.update(before)
        self.assertIsNone(p.teaching.name, 'only the first time')

    def test_every_panel_draws_with_a_pad_and_with_keys(self):
        p = self.play()
        self.assertEqual(p.teaching.label('A'), teaching.KEYS['A'])
        pads = self.g.controls.joysticks
        for pad in (False, True):
            if pad:
                pads[99] = type('Pad', (), {'get_name': lambda self: 'Test Pad'})()
                self.addCleanup(pads.pop, 99, None)
                self.assertEqual(p.teaching.label('A'), 'A')
            for name in lessons.LESSONS:
                p.teaching.show(name, 99)
                for p.teaching.t, p.teaching.fade in ((0, 0.0), (45, 0.5), (90, 1.0), (140, 1.0)):
                    draws(self.g)

    def test_he_is_not_in_the_cellar(self):
        g = game()
        g.slot = saves.new_slot()
        g.replace(scenes.PlayScene(g, level_mod.load('1-2')))
        w = g.scene.world
        self.assertEqual([b.name for b in w.teachers], ['hatch'])
        w.swap_area()
        self.assertEqual(w.teachers, [])


class Saves(unittest.TestCase):
    def test_what_he_has_learned_is_kept_and_tidied(self):
        s = saves.tidy(dict(saves.new_slot(), lessons=['pound', 'flying', 3, 'run']))
        self.assertEqual(s['lessons'], ['run', 'pound'])
        old = saves.new_slot()
        del old['lessons'], old['times']
        s = saves.tidy(old)
        self.assertEqual((s['lessons'], s['times']), ([], {}))


class FirstLevel(unittest.TestCase):
    def test_big_dag_can_slide_under_the_practice_gap_in_1_1(self):
        from tests.helpers import inp, world
        w = world(level_mod.load('1-1'))
        w.enemies = []
        P = stand(w, 94, 1)
        P.x = 93 * T
        for _ in range(16):
            w.step(inp(right=True, run=True))
        for _ in range(200):
            w.step(inp(down=True, right=True))
            if P.x > 99 * T:
                break
        self.assertGreater(P.x, 99 * T)
