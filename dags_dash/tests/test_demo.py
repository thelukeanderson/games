"""The title left alone: the game plays itself, and any press takes it back."""
import unittest

from tests.helpers import game
from tests.test_scenes import draws, press, wait
from game import campaign, daily, demo, saves, scenes


class Demo(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.g.push(scenes.TitleScene(self.g))
        self.title = self.g.scene

    def left_alone(self):
        self.title.idle = demo.IDLE - 2
        wait(self.g, 1)
        self.assertIs(self.g.scene, self.title)
        wait(self.g, 1)
        self.assertIsInstance(self.g.scene, demo.DemoScene)

    def test_every_demo_reaches_the_flag_and_nothing_hurts_him(self):
        demos = demo.load()
        self.assertGreaterEqual(len(demos), 4)
        for d in demos:
            with self.subTest(level=d['level']):
                self.g.push(demo.DemoScene(self.g, d))
                s = self.g.scene
                size = s.world.P.size
                while self.g.scene is s:
                    s.update()
                    self.assertGreaterEqual(s.world.P.size, size)
                    size = s.world.P.size
                self.assertEqual((s.world.result, self.g.scene), ('cleared', self.title), 'if a level or a rule was changed: tools/record_runs.py --demos')
                self.assertLess(s.t, demo.LONGEST)

    def test_it_starts_when_nothing_is_pressed_and_they_take_turns(self):
        seen = []
        for _ in range(len(self.title.demos) + 1):
            self.left_alone()
            seen.append(self.g.scene.world.L.id)
            wait(self.g, 60)
            draws(self.g)
            press(self.g, 'B')
            self.assertIs(self.g.scene, self.title)
        self.assertEqual(seen[0], seen[-1])
        self.assertEqual(len(set(seen)), len(self.title.demos))

    def test_a_press_puts_it_off(self):
        self.title.idle = demo.IDLE - 5
        press(self.g, 'DOWN')
        wait(self.g, 10)
        self.assertIs(self.g.scene, self.title)

    def test_the_press_that_ends_it_does_nothing_else(self):
        for button in ('A', 'START', 'DOWN', 'LEFT'):
            self.left_alone()
            wait(self.g, 5)
            press(self.g, button)
            wait(self.g, 3)
            self.assertIs(self.g.scene, self.title, button)
            self.assertEqual((self.title.menu.sel, self.g.running), (0, True), button)
            self.assertLess(self.title.idle, 10)

    def test_without_the_file_the_title_just_waits(self):
        real, demo.FILE = demo.FILE, '/nowhere/demos.json'
        self.addCleanup(setattr, demo, 'FILE', real)
        self.g.replace(scenes.TitleScene(self.g))
        t = self.g.scene
        t.idle = demo.IDLE
        wait(self.g, 5)
        self.assertIs(self.g.scene, t)

    def test_the_map_names_todays_twist_at_the_cabin_until_the_three_are_done(self):
        g = self.g
        g.slot = dict(saves.new_slot(), cleared=['1-1'], at=campaign.CABIN)
        g.replace(scenes.MapScene(g))
        words = []
        real, g.renderer.text = g.renderer.text, lambda surf, s, *a, **k: words.append(s)
        self.addCleanup(setattr, g.renderer, 'text', real)
        draws(g)
        self.assertIn(f"TODAY'S THREE: {daily.twist_of(daily.today()).name}", words)
        words.clear()
        daily.finish(g.slot, daily.today(), 100)
        draws(g)
        self.assertIn('YOUR MITTENS, AND WHAT THEY HAVE EARNED', words)


if __name__ == '__main__':
    unittest.main()
