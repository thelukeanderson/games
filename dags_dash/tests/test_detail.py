"""The detail setting: up to 6x, applied on leaving Options, and the extra drawing it brings."""
import unittest

import pygame

from tests.helpers import T, flat_level, game, inp, stand, world
from tests.test_scenes import highlight
from game import level as level_mod, scenes, settings, storage
from game.assets import Assets
from game.consts import H, MAX_SCALE, W
from game.render import Renderer
from game.world import World


def press(g, *actions):
    c = g.controls
    for a in actions:
        c.pressed.add(a)
        c.sources['keys'].add(a)
    g.step()
    for a in actions:
        c.sources['keys'].discard(a)


class DetailOption(unittest.TestCase):
    def setUp(self):
        self.g = g = game()
        g.push(scenes.TitleScene(g))
        highlight(g, 'OPTIONS')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.OptionsScene)
        for _ in range(4):
            press(g, 'DOWN')
        self.assertTrue(g.scene.menu.label(4).startswith('DETAIL'))
        g.draw()
        self.start = g.settings['scale']

    def tearDown(self):
        self.g.set_scale(2)          # the shared test game runs at 2x
        self.g.settings['scale'] = self.start

    def test_it_goes_up_to_the_highest_and_no_further(self):
        g = self.g
        for _ in range(MAX_SCALE + 2):
            press(g, 'RIGHT')
        self.assertEqual((MAX_SCALE, g.settings['scale']), (6, 6))

    def test_leaving_applies_a_new_detail_straight_away(self):
        g = self.g
        g.settings['scale'] = 2
        g.scene.scale_was = 2
        press(g, 'RIGHT')
        press(g, 'RIGHT')
        self.assertIn('1280×960', g.scene.menu.label(4))
        self.assertEqual(g.scale, 2, 'nothing changes until Options is left')
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.TitleScene)
        self.assertEqual((g.scale, g.assets.scale, g.renderer.R), (4, 4, 4))
        self.assertEqual(g.screen.get_size(), (W * 4, H * 4))
        self.assertEqual(settings.load()['scale'], 4, 'and it is saved')
        g.push(scenes.OptionsScene(g))
        g.draw()
        self.assertEqual(g._backdrop[1].get_size(), (W * 4, H * 4), 'the menu backdrop is redrawn at the new size')

    def test_leaving_without_changing_it_keeps_the_loaded_art(self):
        g = self.g
        g.settings['scale'] = g.scale
        g.scene.scale_was = g.scale
        art = g.assets
        press(g, 'B')
        self.assertIs(g.assets, art)

    def test_a_size_the_display_refuses_leaves_things_as_they_were(self):
        g = self.g
        real = g._open_window
        calls = []

        def refuse_big():
            calls.append(g.size)
            if g.size[0] > W * 2:
                raise pygame.error('too big')
            return real()
        g._open_window = refuse_big
        try:
            self.assertFalse(g.set_scale(5))
        finally:
            del g._open_window
        self.assertEqual((g.scale, g.settings['scale']), (2, 2))
        self.assertEqual(g.screen.get_size(), (W * 2, H * 2))

    def test_settings_keep_every_detail_up_to_the_highest(self):
        for scale in range(1, MAX_SCALE + 1):
            storage.write_json(settings.path(), {'scale': scale})
            self.assertEqual(settings.load()['scale'], scale)
        storage.write_json(settings.path(), {'scale': MAX_SCALE + 1})
        self.assertEqual(settings.load()['scale'], settings.DEFAULTS['scale'])


class ExtraDrawing(unittest.TestCase):
    def test_how_much_extra_is_drawn_rises_with_the_detail(self):
        tiers = [Renderer(Assets(s, 'norway')).tier for s in range(1, MAX_SCALE + 1)]
        self.assertEqual(tiers, [0, 0, 1, 1, 2, 2])

    def test_every_theme_draws_at_every_tier(self):
        game()          # pygame's display is up
        for scale in (2, 3, 6):
            r = Renderer(Assets(scale, 'norway'))
            surf = pygame.Surface((W * scale, H * scale))
            for theme in ('meadow', 'cave', 'dusk', 'night', 'snow'):
                w = World(flat_level(theme=theme))
                stand(w, 5)
                for k in (0, 17, 399):
                    w.frame = k
                    r.draw_world(surf, w)

    def test_the_art_is_exported_sharp_enough_for_the_highest_detail(self):
        from game.consts import ART_SCALE
        import json, os
        from game import paths
        with open(os.path.join(paths.ASSETS, 'gfx', 'manifest.json')) as f:
            self.assertEqual(json.load(f)['scale'], ART_SCALE)
        self.assertGreaterEqual(ART_SCALE, MAX_SCALE, 'art is never stretched up')


class Dust(unittest.TestCase):
    def dust(self, w):
        return [p for p in w.parts if p.k == 'dust']

    def test_a_hard_landing_kicks_up_dust(self):
        w = world(flat_level())
        P = stand(w, 5)
        P.y, P.on, P.vy = P.y - 5 * T, False, 0
        for _ in range(60):
            w.step(inp())
            if P.on:
                break
        self.assertEqual(len(self.dust(w)), 2)

    def test_a_little_hop_does_not(self):
        w = world(flat_level())
        P = stand(w, 5)
        P.y, P.on, P.vy = P.y - 4, False, 0
        for _ in range(20):
            w.step(inp())
        self.assertTrue(P.on)
        self.assertEqual(self.dust(w), [])

    def test_skidding_kicks_up_a_trail_that_fades(self):
        w = world(flat_level())
        P = stand(w, 5)
        for _ in range(40):
            w.step(inp(right=True))
        for _ in range(10):
            w.step(inp(left=True))
        self.assertTrue(self.dust(w))
        for _ in range(30):
            w.step(inp())
        self.assertEqual(self.dust(w), [])


if __name__ == '__main__':
    unittest.main()
