"""New roads on the map: laid stone by stone, and only then do the levels light up."""
import unittest

from tests.helpers import game
from game import campaign, saves, scenes, worldmap


class NewRoads(unittest.TestCase):
    def setUp(self):
        self.g = g = game()
        g.slot_i, g.slot = None, saves.new_slot()
        self.sounds = []
        self.play, g.audio.play = g.audio.play, lambda name, *a, **k: self.sounds.append(name)

    def tearDown(self):
        self.g.audio.play = self.play

    def map(self, level, found=None, **slot):
        self.g.slot.update(slot, at=level)
        m = scenes.MapScene(self.g, level, True, found)
        self.g.scenes = [m]
        return m

    def lay(self, m):
        n = 0
        while m.paving:
            before = m.paved
            m.update()
            m.draw(self.g.screen)
            self.assertGreaterEqual(m.paved, before)
            n += 1
            self.assertLess(n, 200)
        return n

    def test_every_road_the_level_opens_is_laid_from_where_he_stands(self):
        m = self.map('1-1', cleared=['1-1'])
        self.assertEqual(set(m.paving), {('1-1', '1-2'), ('1-1', '1-3')})
        self.assertEqual(m.unlit, {'1-2', '1-3'})
        self.assertNotIn('unlock', self.sounds)
        self.assertLess(self.lay(m), 90)            # about a second
        self.assertIn('unlock', self.sounds)
        self.assertEqual((m.unlit, m.paved), (set(), 1.0))
        self.assertIn('1-2', m.news)

    def test_a_road_written_the_other_way_round_still_starts_at_him(self):
        m = self.map('1-2', cleared=['1-2'])        # as if he had come in from the other end
        self.assertIs(m.paving[('1-1', '1-2')] if ('1-1', '1-2') in m.paving else False, False)
        for (a, b), forward in m.paving.items():
            self.assertIn((a, b), worldmap.ROAD)
            self.assertEqual(a if forward else b, '1-2')

    def test_storehouses_and_villages_get_their_road_too_but_not_the_news(self):
        m = self.map('1-2', cleared=['1-1', '1-2'], journey=['1-1', '1-2'])
        self.assertIn('1-H', m.unlit)
        self.assertNotIn('1-H', m.popped)
        self.lay(m)

    def test_a_hidden_level_gets_its_road(self):
        m = self.map('1-3', '1-S', cleared=['1-1', '1-3'], opened=['1-S'])
        self.assertEqual((m.popped, '1-S' in m.unlit), (['1-S'], True))
        self.lay(m)

    def test_a_level_cleared_again_or_with_nothing_new_lays_nothing(self):
        self.g.slot.update(cleared=['1-1'], at='1-1')
        self.assertFalse(scenes.MapScene(self.g, '1-1', False).paving)
        m = self.map('1-1', cleared=['1-1', '1-2', '1-3', '1-4'], mittens={'1-1': [0, 1, 2]})
        self.assertFalse(m.paving)
        self.assertIsNone(m.news)

    def test_a_press_skips_it_and_does_nothing_else(self):
        for button in ('A', 'B', 'START', 'LEFT'):
            m = self.map('1-1', cleared=['1-1'])
            m.update()
            self.g.controls.pressed.add(button)
            m.update()
            self.g.controls.pressed.clear()
            self.assertFalse(m.paving, button)
            self.assertEqual((self.g.scenes, m.target, m.at), ([m], None, '1-1'), button)

    def test_a_button_still_held_from_the_level_does_not_skip_it(self):
        m = self.map('1-1', cleared=['1-1'])
        held, self.g.controls.held = self.g.controls.held, lambda b: b == 'RIGHT'
        try:
            for _ in range(10):
                m.update()
            self.assertTrue(m.paving)
            self.assertIsNone(m.target)
        finally:
            self.g.controls.held = held

    def test_every_level_in_the_game_can_lay_its_roads(self):
        for lid in campaign.LEVELS:
            m = self.map(lid, cleared=[lid], opened=[], mittens={})
            for t in (0, 30, 60):
                m.pave_t = t
                m.draw(self.g.screen)


if __name__ == '__main__':
    unittest.main()
