"""The Winter Games on the title screen: choosing, playing for the cup, and leaving saves alone."""
import copy
import unittest

from tests.helpers import game
from tests.test_scenes import draws, highlight, press, wait
from game import campaign, saves, scenes, village, wintergames as wg


class TheCup(unittest.TestCase):
    def test_it_counts_wins_event_by_event(self):
        cup = wg.Cup(['1-V', '3-V', '4-V'], True)
        self.assertEqual((cup.event, cup.score), ('1-V', (0, 0)))
        cup.wins = [0, 1]
        self.assertEqual((cup.event, cup.score, cup.winner), ('4-V', (1, 1), None))
        cup.wins.append(1)
        self.assertEqual((cup.event, cup.score, cup.winner), (None, (1, 2), 1))

    def test_a_dead_heat_counts_for_nobody(self):
        cup = wg.Cup(['1-V', '3-V', '4-V'], True)
        cup.wins = [0, None, 1]
        self.assertEqual((cup.event, cup.score, cup.winner), (None, (1, 1), None))


class Screens(unittest.TestCase):
    def setUp(self):
        for i in range(saves.SLOTS):
            saves.delete(i)
        self.g = g = game()
        g.slot_i, g.slot = None, None
        g.replace(scenes.TitleScene(g))
        highlight(g, 'WINTER GAMES')
        press(g, 'A')

    def finish(self, winner):
        """End the event being played with this winner."""
        s = self.g.scene
        self.assertIsInstance(s, village.EventScene)
        s.award(0 if winner else 1, draw=winner is None)
        s.leave()

    def test_every_event_has_a_name(self):
        self.assertEqual(set(wg.NAMES), set(campaign.VILLAGES))

    def test_all_three_with_a_friend_without_any_save(self):
        g = self.g
        self.assertIsInstance(g.scene, wg.GamesScene)
        draws(g)
        press(g, 'A')
        for i, winner in enumerate((0, 1, 1)):
            card = g.scene
            self.assertIsInstance(card, wg.CupScene)
            self.assertEqual(card.cup.event, wg.EVENTS[i])
            for _ in card.pages:
                draws(g)
                press(g, 'RIGHT')
            press(g, 'A')
            self.assertTrue(g.scene.friend)
            wait(g, 3)
            draws(g)
            self.finish(winner)
        self.assertEqual(g.scene.cup.winner, 1)
        wait(g, 45)
        draws(g)
        press(g, 'A')
        self.assertIsInstance(g.scene, wg.GamesScene)
        self.assertIsNone(g.slot)
        self.assertTrue(all(saves.load(i) is None for i in range(saves.SLOTS)), 'no save was made')

    def test_against_the_champions(self):
        g = self.g
        highlight(g, 'ALL THREE, AGAINST')
        press(g, 'A')
        for winner in (0, 0, None):
            press(g, 'A')
            self.assertFalse(g.scene.friend)
            self.finish(winner)
        self.assertEqual((g.scene.cup.winner, g.scene.who(0)), (0, 'DAG'))
        wait(g, 3)
        draws(g)

    def test_a_single_event(self):
        g = self.g
        for v in wg.EVENTS:
            highlight(g, 'ONLY ' + wg.NAMES[v])
            press(g, 'A')
            press(g, 'A')
            self.assertEqual(g.scene.village, v)
            self.finish(1)
            self.assertIsNone(g.scene.cup.event)
            wait(g, 45)
            press(g, 'A')

    def test_a_save_in_memory_is_not_touched(self):
        g = self.g
        g.slot_i, g.slot = None, saves.new_slot()
        before = copy.deepcopy(g.slot)
        highlight(g, 'ALL THREE, AGAINST')
        press(g, 'A')
        for _ in range(3):
            press(g, 'A')
            self.finish(0)
        self.assertEqual(g.slot, before)

    def test_giving_up_and_backing_out(self):
        g = self.g
        press(g, 'A')
        press(g, 'A')
        g.scene.stop()
        draws(g)
        highlight_ask = g.scene.ask
        highlight_ask.sel = 1
        press(g, 'A')
        self.assertIsInstance(g.scene, wg.GamesScene)
        press(g, 'A')
        press(g, 'B')
        self.assertIsInstance(g.scene, wg.GamesScene)
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.TitleScene)
