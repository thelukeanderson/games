"""The story: its pictures, when each is shown, and an ending that remembers the way."""
import unittest

from tests.helpers import game, past_results
from tests.test_scenes import draws, press, wait
from game import campaign, level as level_mod, saves, scenes, story


class Pictures(unittest.TestCase):
    def test_every_picture_fits_and_draws(self):
        g = game()
        g.slot = dict(saves.new_slot(), cleared=list(campaign.LEVELS), medals={'1-V': 1, '3-V': 2, '4-V': 3})
        every = [story.OPENING, story.KING, story.party(g.slot)] + [story.after_giant(b) for b in story.GIANTS]
        for panels in every:
            g.replace(story.StoryScene(g, panels, lambda: scenes.MapScene(g)))
            for i, p in enumerate(panels):
                g.scene.i, g.scene.t = i, 9999
                draws(g)
                self.assertLessEqual(len(story.wrap(g.renderer, p.text, 8.5, 284)), 4, p.text)

    def test_every_giant_but_the_king_has_something_to_say_and_comes_to_the_party(self):
        others = set(campaign.GIANTS) - {campaign.KING}
        self.assertEqual(set(story.GIANTS), others)
        self.assertEqual(set(story.GUESTS), others)

    def test_the_party_is_only_for_giants_he_has_beaten(self):
        def sprites(s):
            return [c[0] for c in story.party(s)[0].cast]
        s = dict(saves.new_slot(easy=True), cleared=['1-B', '7-B'], skipped=['7-B'])
        self.assertIn('moose_walk', sprites(s))
        self.assertNotIn('kraken_swim', sprites(s), 'he went past that one')
        self.assertIn('a giant besides', story.party(s)[0].text)
        self.assertNotIn('besides', story.party(saves.new_slot())[0].text)


class Showing(unittest.TestCase):
    def setUp(self):
        self.g = g = game()
        g.slot = saves.new_slot()

    def test_a_first_finishes_the_words_and_then_goes_on(self):
        g, gone = self.g, []
        g.replace(story.StoryScene(g, story.OPENING[:2], lambda: gone.append(1) or scenes.MapScene(g)))
        wait(g, 20)
        s = g.scene
        self.assertLess(s.told, len(story.OPENING[0].text))
        press(g, 'A')
        self.assertEqual(s.i, 0)
        press(g, 'A')
        self.assertEqual((s.i, s.told), (1, 0))
        press(g, 'A')
        press(g, 'A')
        self.assertEqual(gone, [1])

    def test_b_or_start_skips_it_all(self):
        for button in ('B', 'START'):
            self.g.replace(story.StoryScene(self.g, story.OPENING, lambda: scenes.MapScene(self.g)))
            wait(self.g, 3)
            press(self.g, button)
            self.assertIsInstance(self.g.scene, scenes.MapScene)

    def beat(self, lid):
        g = self.g
        g.replace(scenes.PlayScene(g, level_mod.load(lid)))
        g.scene.world.result = 'cleared'
        wait(g, 1)
        if lid != campaign.KING:        # (after him, straight to the ending)
            past_results(g)

    def test_a_giant_speaks_once(self):
        g = self.g
        self.beat('1-B')
        self.assertIsInstance(g.scene, story.StoryScene)
        self.assertEqual(g.slot['told'], ['1-B'])
        wait(g, 3)
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.MapScene)
        self.assertTrue(g.scene.popped, 'the roads it opens still pop up afterwards')
        self.beat('1-B')
        self.assertIsInstance(g.scene, scenes.MapScene)

    def test_the_king_leads_to_the_journey_the_party_and_the_last_page(self):
        g = self.g
        g.slot['journey'] = ['1-1', '1-3', '1-4']
        self.beat(campaign.KING)
        seen = []
        for _ in range(30):
            name = type(g.scene).__name__
            if not seen or seen[-1] != name:
                seen.append(name)
            if name == 'EndingScene':
                break
            press(g, 'A')
            wait(g, 1)
        self.assertEqual(seen, ['StoryScene', 'JourneyScene', 'StoryScene', 'EndingScene'])
        self.assertEqual(g.slot['won'], 1)


class TheWay(unittest.TestCase):
    def test_levels_are_remembered_in_the_order_they_were_beaten(self):
        s = saves.new_slot()
        for lid in ('1-1', '1-3', '1-4', '1-3'):
            saves.record_clear(s, lid, 0, [])
        self.assertEqual(s['journey'], ['1-1', '1-3', '1-4'])
        self.assertEqual(saves.tidy(s)['journey'], ['1-1', '1-3', '1-4'])

    def test_it_draws_from_start_to_end_whatever_the_save_knows(self):
        g = game()
        for s in (saves.new_slot(), dict(saves.new_slot(), cleared=['1-1', '1-2', '2-1']),
                  dict(saves.new_slot(), cleared=list(campaign.LEVELS), journey=list(reversed(campaign.LEVELS)))):
            g.slot = s
            g.replace(story.JourneyScene(g, lambda: scenes.MapScene(g)))
            self.assertEqual(g.scene.stops, s['journey'] or s['cleared'])
            for g.scene.t in (0, 25, 60, 9999):
                draws(g)
            press(g, 'A')
            self.assertIsInstance(g.scene, scenes.MapScene)
