"""A friend joins in: telling two sets of buttons apart, the ways in and out, and the screens."""
import unittest

import pygame

from tests.helpers import game
from tests.test_controls import PAD, key
from tests.test_scenes import draws, highlight, press, wait
from game import daily, joining, level as level_mod, saves, scenes, trialrun
from game.controls import DAG, FRIEND, Controls


def pad(b, which, down=True):
    return pygame.event.Event(pygame.JOYBUTTONDOWN if down else pygame.JOYBUTTONUP, button=b, joy=which, instance_id=which)


def feed(c, *events):
    c.end_frame()
    for e in events:
        c.handle(e)
    c.begin_frame()


class Buttons(unittest.TestCase):
    def test_two_controllers(self):
        c = Controls(dict(PAD))
        feed(c, pad(1, 0))
        self.assertEqual((c.dags_pad, c.knock()), (0, None))
        feed(c, pad(1, 7))
        self.assertEqual(c.knock(), 7)
        c.join(7)
        feed(c, pad(1, 7), pad(2, 0))
        dag, hers = c.for_world(DAG), c.for_world(FRIEND)
        self.assertEqual((dag.jump, dag.run, hers.jump, hers.run), (False, True, True, False))
        self.assertTrue(hers.jump_pressed and dag.run_pressed)
        self.assertTrue(c.was_pressed('A') and c.was_pressed('B'), 'menus hear them both')
        self.assertIsNone(c.knock())
        feed(c, pad(1, 0))
        self.assertTrue(c.for_world(DAG).jump_pressed, 'though the other is holding the same button')
        feed(c, pad(1, 7, False))
        self.assertTrue(c.held('A') and c.for_world(DAG).jump)
        self.assertFalse(c.for_world(FRIEND).jump)

    def test_one_keyboard_for_two(self):
        c = Controls(dict(PAD))
        c.join('keys')
        feed(c, key(pygame.K_d), key(pygame.K_LEFT), key(pygame.K_LSHIFT))
        dag, hers = c.for_world(DAG), c.for_world(FRIEND)
        self.assertEqual((dag.left, dag.right, dag.run, hers.left, hers.right, hers.run), (True, False, False, False, True, True))
        feed(c, key(pygame.K_UP), key(pygame.K_w))
        feed(c, key(pygame.K_w, False))
        self.assertEqual((c.for_world(DAG).jump, c.for_world(FRIEND).jump), (True, False))

    def test_alone_every_key_and_pad_is_dags(self):
        c = Controls(dict(PAD))
        feed(c, key(pygame.K_d), pad(1, 0), pad(2, 7))
        i = c.for_world()
        self.assertTrue(i.right and i.jump and i.run)

    def test_changing_from_keyboard_to_the_only_controller_brings_nobody(self):
        c = Controls(dict(PAD))
        feed(c, key(pygame.K_z))
        feed(c, pad(1, 3))
        self.assertIsNone(c.knock())

    def test_the_pad_that_chose_the_level_is_dags(self):
        c = Controls(dict(PAD))
        feed(c, pad(1, 0))
        feed(c, pad(1, 5))
        c.claim()
        feed(c, pad(1, 5))
        self.assertIsNone(c.knock())
        feed(c, pad(1, 0))
        self.assertEqual(c.knock(), 0)

    def test_a_friends_pad_pulled_out(self):
        c = Controls(dict(PAD))
        c.join(7)
        feed(c, pad(1, 7))
        feed(c, pygame.event.Event(pygame.JOYDEVICEREMOVED, instance_id=7))
        self.assertIsNone(c.friend)
        self.assertFalse(c.held('A'))

    def test_only_the_one_who_is_hit_feels_it(self):
        class Pad:
            def __init__(self):
                self.n = 0

            def rumble(self, *a):
                self.n += 1
        c = Controls(dict(PAD))
        a, b = Pad(), Pad()
        c.joysticks = {0: a, 7: b}
        c.last_device = 'pad'
        c.join(7)
        c.rumble(1, 10, FRIEND)
        self.assertEqual((a.n, b.n), (0, 1))
        c.rumble(1, 10)
        self.assertEqual((a.n, b.n), (1, 1))

    def test_two_people_do_not_pause_a_plain_pad_between_them(self):
        c = Controls({'A': 1, 'B': 2})
        c.join(7)
        c.last_device = 'pad'
        feed(c, pad(1, 7), pad(2, 0), key(pygame.K_DOWN))
        for _ in range(120):
            c.begin_frame()
        self.assertFalse(c.was_pressed('START'))


class Joining(unittest.TestCase):
    def setUp(self):
        self.g = g = game()
        g.slot_i, g.slot = None, dict(saves.new_slot(), lessons=list(scenes.lessons.LESSONS))
        g.replace(scenes.PlayScene(g, level_mod.load('1-1')))
        self.play = g.scene
        self.addCleanup(g.controls.part)

    def event(self, *events):
        for e in events:
            self.g.controls.handle(e)
        self.g.step()

    def a(self):
        return self.g.controls.pad_map['A']

    def test_a_on_a_second_controller_in_the_middle_of_a_level(self):
        self.g.controls.dags_pad = 0
        wait(self.g, 5)
        self.event(pad(self.a(), 7))
        w = self.play.world
        self.assertTrue(w.guest)
        wait(self.g, 20)
        draws(self.g)
        self.event(pygame.event.Event(pygame.JOYDEVICEREMOVED, instance_id=7))
        self.assertIsNone(w.guest)
        self.assertEqual(self.play.banner, 'DAGNY HAS GONE HOME')

    def test_by_the_pause_menu_and_out_again(self):
        g = self.g
        press(g, 'START')
        highlight(g, 'PLAY TOGETHER')
        press(g, 'A')
        self.assertIsInstance(g.scene, joining.JoinScene)
        draws(g)
        wait(g, 12)
        self.event(key(pygame.K_SPACE))
        self.assertIs(g.scene, self.play)
        self.assertTrue(self.play.world.guest)
        self.assertEqual(g.controls.friend, 'keys')
        self.event(key(pygame.K_SPACE, False), key(pygame.K_d))
        B, A = self.play.world.guest, self.play.world.dag
        wait(g, 30)
        self.assertGreater(B.x, A.x + 10)
        press(g, 'START')
        highlight(g, 'PLAY ALONE AGAIN')
        press(g, 'A')
        self.assertIsNone(self.play.world.guest)
        self.assertIsNone(g.controls.friend)

    def test_backing_out_of_the_join_screen(self):
        g = self.g
        press(g, 'START')
        highlight(g, 'PLAY TOGETHER')
        press(g, 'A')
        wait(g, 12)
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.PauseScene)
        self.assertIsNone(g.controls.friend)

    def test_she_comes_along_to_the_next_level_with_what_she_had(self):
        g, play = self.g, self.play
        g.controls.join(7)
        play.friend_joins()
        w = play.world
        w.P = w.guest
        w.set_size(2)
        w.P = w.dag
        play.done()
        g.replace(scenes.PlayScene(g, level_mod.load('1-2')))
        self.assertEqual((g.scene.world.guest.size, g.scene.world.dag.size), (2, 0))

    def test_races_and_the_days_three_are_for_one(self):
        g = self.g
        g.controls.join(7)
        for s in (trialrun.TrialScene(g, level_mod.load('1-1')), daily.DailyScene(g, daily.Attempt('2026-12-26'))):
            self.assertIsNone(s.world.guest)
            self.assertNotIn('friend', scenes.PauseScene(g, s).what)

    def test_dagny_has_a_picture_for_everything_dag_does(self):
        sprites = self.g.assets.manifest['sprites']
        style = self.g.assets.manifest['styles']['norway']['sprites']
        poses = [n for n in style if n.startswith(('hero_small_', 'hero_big_', 'hero_frost_', 'hero_card_'))]
        self.assertGreater(len(poses), 20)
        for n in poses:
            self.assertIn('dagny_' + n, sprites)
            self.assertEqual(sprites['dagny_' + n]['frames'], style[n]['frames'], n)

    def test_she_wears_her_own_clothes_whatever_dag_has_on(self):
        r = self.g.renderer
        self.g.controls.join(7)
        self.play.friend_joins()
        w, drawn = self.play.world, []
        real = r.dressed
        r.dressed = lambda name: drawn.append(real(name)) or drawn[-1]
        self.addCleanup(r.__dict__.pop, 'dressed', None)
        self.addCleanup(setattr, r, 'outfit', '')
        r.outfit = 'golden'
        w.guest.size, w.guest.inv = 2, 0
        r.player(self.g.screen, w, w.cam, 1, w.guest)
        self.assertTrue(any(n.startswith('dagny_hero_frost_') for n in drawn), drawn)
        self.assertFalse(any(n.startswith('golden') for n in drawn), drawn)
        self.assertEqual(r.outfit, 'golden')

    def test_both_draw_in_every_state(self):
        g, play = self.g, self.play
        g.controls.join(7)
        play.friend_joins()
        w = play.world
        for size, form in ((0, ''), (1, ''), (2, ''), (2, 'cloak'), (2, 'horns'), (0, 'mouse')):
            w.P = w.guest
            w.set_size(size)
            if form:
                w.set_form(form)
            w.guest.inv, w.P = 0, w.dag
            draws(g)
        w.guest.x = w.cam - 60          # off the screen
        draws(g)
        w.globe(w.guest)
        wait(g, 5)
        draws(g)
        w.globe(w.dag) if len(w.players) > 1 else None
        w.kill(False)
        draws(g)
        self.assertEqual(g.renderer.outfit, '')


if __name__ == '__main__':
    unittest.main()
