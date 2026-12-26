"""The card after a level: what it says, and how it goes away."""
import unittest

from tests.helpers import T, flat_level, game, inp, past_results, run, stand, world
from tests.test_scenes import draws, wait
from game import level as level_mod, saves, scenes
from game.results import FIRST, EVERY, STAY, ResultsScene
from game.world import World


class Counting(unittest.TestCase):
    def test_gems_are_counted_past_the_hundred_that_makes_a_life(self):
        w = world(run={'lives': 3, 'gems': 98, 'score': 0, 'size': 0})
        for _ in range(5):
            w.add_gem()
        self.assertEqual((w.gems_got, w.run['gems']), (5, 3))

    def test_the_time_stops_at_the_flag_and_not_when_he_is_home(self):
        w = world(flat_level(checkpoint=20))
        stand(w, w.L.flag - 1)
        w.P.y -= 3 * T              # above the stone the pole stands on
        w.P.on = False
        while w.state == 'play':
            w.step(inp(right=True))
        at = w.frame
        while not w.result:
            w.step(inp())
        self.assertEqual(w.goal_frame, at)
        self.assertGreater(w.frame, at + 60)

    def test_only_an_attempt_that_began_at_the_checkpoint_is_resumed(self):
        L = flat_level(checkpoint=20)
        self.assertTrue(world(L, from_checkpoint=True).resumed)
        w = world(L)
        stand(w, 20)
        run(w, 3)
        self.assertEqual((w.checkpoint, w.resumed), (True, False))


class Card(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.g.slot_i, self.g.slot = None, saves.new_slot()

    def clear(self, lid='1-1', score=4000, mittens=(), gems=0, frames=600, **kw):
        g = self.g
        play = scenes.PlayScene(g, level_mod.load(lid), **kw)
        g.replace(play)
        w = play.world
        w.level_score, w.mittens_found, w.gems_got, w.goal_frame = score, set(mittens), gems, frames
        play.cleared()
        self.assertIsInstance(g.scene, ResultsScene)
        return g.scene

    def text(self, card):
        return {name: (value, note) for name, value, note in card.lines}

    def test_the_first_time_there_is_no_best_to_beat(self):
        card = self.clear(gems=23, frames=60 * 83)
        self.assertEqual(self.text(card), {'TIME': ('1:23.00', ''), 'GEMS': ('23', ''), 'SCORE': ('4000', '')})
        self.assertFalse(card.record)

    def test_a_better_score_is_a_new_best_and_a_worse_or_equal_one_is_not(self):
        self.clear(score=4000)
        for score, note in ((3000, 'BEST 4000'), (4000, 'BEST 4000'), (4100, 'NEW BEST!'), (4050, 'BEST 4100')):
            self.assertEqual(self.text(self.clear(score=score))['SCORE'], (str(score), note))

    def test_mittens_say_what_is_new_and_when_it_is_all_three(self):
        card = self.clear(mittens=[0])
        self.assertEqual((card.new, card.whole), ({0}, False))
        card = self.clear(mittens=[0])
        self.assertEqual((card.new, card.whole), (set(), False))
        card = self.clear(mittens=[1, 2])
        self.assertEqual((card.new, card.whole), ({1, 2}, True))
        self.assertFalse(self.clear(mittens=[0, 1, 2]).whole)       # nothing new about it now

    def test_side_levels_and_giants_have_no_mitten_line(self):
        self.assertFalse(self.clear('8-4').mittens)
        self.g.slot['told'] = ['1-B']
        self.assertFalse(self.clear('1-B').mittens)

    def test_it_says_when_he_began_at_the_checkpoint(self):
        self.assertEqual(self.text(self.clear(from_checkpoint=True))['TIME'][1], 'FROM THE CHECKPOINT')

    def test_a_level_only_skipped_before_counts_as_the_first_time(self):
        self.g.slot.update(cleared=['1-1'], skipped=['1-1'])
        self.assertIsNone(self.clear().tally.best)

    def test_a_press_goes_on_at_once_but_not_one_left_over_from_the_level(self):
        card = self.clear()
        self.g.controls.pressed.add('A')
        card.update()
        self.g.controls.pressed.clear()
        self.assertIs(self.g.scene, card)
        past_results(self.g)
        m = self.g.scene
        self.assertIsInstance(m, scenes.MapScene)
        self.assertEqual((m.popped, bool(m.paving)), (['1-2', '1-3'], True))        # and the roads are still to come

    def test_it_goes_on_by_itself(self):
        card = self.clear()
        wait(self.g, STAY - 1)
        self.assertIs(self.g.scene, card)
        wait(self.g, 1)
        self.assertIsInstance(self.g.scene, scenes.MapScene)

    def test_a_giants_story_comes_after_the_card(self):
        self.clear('1-B')
        past_results(self.g)
        self.assertIsInstance(self.g.scene, scenes.story.StoryScene)

    def test_the_lines_come_one_by_one_and_all_of_it_draws(self):
        for kw in (dict(mittens=[0, 1, 2]), dict(mittens=[1], score=9000), dict(lid='8-4', from_checkpoint=True), dict(score=1)):
            card = self.clear(**kw)
            shown = []
            for _ in range(FIRST + 5 * EVERY):
                wait(self.g)
                draws(self.g)
                shown.append(card.shown)
            self.assertEqual(shown, sorted(shown))
            self.assertEqual((shown[0], shown[FIRST - 1], shown[FIRST - 1 + EVERY]), (0, 1, 2))


if __name__ == '__main__':
    unittest.main()
