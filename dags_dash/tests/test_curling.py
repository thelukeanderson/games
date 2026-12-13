"""The curling village: the rules on the ice, the troll, the medals and the screens."""
import random
import unittest

import pygame

from tests.helpers import game
from tests.test_scenes import highlight, press, wait
from game import campaign, curling, saves, scenes, village
from game.consts import H, W
from game.curling import Curling, Stone, TEE, TEE_POWER


def slide(m, sweep=False):
    while m.state == 'moving':
        if sweep and not m.sweep_t:
            m.sweep()
        m.step()


def lay(m, *stones):
    m.stones = [Stone(side, TEE + dx, y) for side, dx, y in stones]


def one(power=TEE_POWER, spin=0, angle=0.0, sweep=False):
    m = Curling(random.Random(1))
    m.push(angle, power, spin)
    s = m.live
    slide(m, sweep)
    return m, s


class Ice(unittest.TestCase):
    def test_the_marked_push_stops_on_the_middle(self):
        self.assertLess(one()[1].far, 5)

    def test_sweeping_carries_a_stone_further_and_straighter(self):
        self.assertGreater(one(0.1, sweep=True)[1].x, one(0.1)[1].x + 20)
        self.assertLess(one(0.1, 1, sweep=True)[1].y, one(0.1, 1)[1].y)

    def test_the_stone_curls_the_way_it_is_spun(self):
        self.assertGreater(one(spin=1)[1].y, 8)
        self.assertAlmostEqual(one(spin=1)[1].y, -one(spin=-1)[1].y)

    def test_short_long_and_wide_stones_are_taken_off(self):
        for kw in (dict(power=0), dict(power=1), dict(angle=curling.MAX_ANGLE)):
            m, s = one(**kw)
            self.assertEqual((m.stones, m.thrown, m.state), ([], 1, 'ready'), kw)

    def test_a_head_on_knock_passes_the_speed_on(self):
        m = Curling()
        lay(m, (0, 0, 0))
        hit = m.stones[0]
        m.push(0, 0.6)
        mine = m.live
        slide(m)
        self.assertNotIn(hit, m.stones)
        self.assertIn(mine, m.stones)

    def test_stones_on_the_same_spot_do_not_crash(self):
        m = Curling()
        a, b = Stone(0, TEE), Stone(1, TEE)
        m.knock(a, b)
        self.assertAlmostEqual(abs(a.x - b.x), 2 * curling.R)

    def test_nothing_can_be_pushed_while_a_stone_slides(self):
        m = Curling()
        m.push(0, 0.3)
        m.push(0, 0.3)
        self.assertEqual(len(m.stones), 1)


class Score(unittest.TestCase):
    def test_only_stones_nearer_than_the_others_best_count(self):
        m = Curling()
        for stones, want in (([], (None, 0)),
                             ([(0, 5, 0), (0, 0, 12), (1, 20, 0), (0, 30, 0)], (0, 2)),
                             ([(1, 5, 0), (0, 10, 0)], (1, 1)),
                             ([(0, -100, 0)], (None, 0)),
                             ([(0, -curling.HOUSE - curling.R + 1, 0)], (0, 1))):
            lay(m, *stones)
            self.assertEqual(m.count(), want)

    def finish_end(self, m, *stones):
        m.thrown = 2 * curling.PER_END - 1
        lay(m, *stones)
        m.settle()

    def test_the_scorer_goes_first_next_and_a_level_match_goes_on(self):
        m = Curling()
        self.finish_end(m, (0, 0, 0))
        self.assertEqual((m.state, m.score, m.first), ('scored', [1, 0], 0))
        m.next_end()
        self.assertEqual((m.turn, m.stones, m.end), (0, [], 2))
        self.finish_end(m, (1, 0, 0))
        self.assertEqual(m.state, 'scored', 'one each: an extra end')
        m.next_end()
        self.finish_end(m, (1, 0, 0))
        self.assertEqual((m.state, m.score), ('done', [1, 2]))

    def test_sides_take_turns_and_stones_left_are_counted(self):
        m = Curling()
        turns = []
        for _ in range(2 * curling.PER_END):
            turns.append(m.turn)
            before = m.left(m.turn)
            side = m.turn
            m.push(0, 0)
            self.assertEqual(m.left(side), before - 1, 'a sliding stone is no longer waiting')
            slide(m)
        self.assertEqual(turns, [1, 0, 1, 0, 1, 0])
        self.assertEqual((m.left(0), m.left(1)), (0, 0))

    def test_medals(self):
        self.assertEqual([curling.medal(s) for s in ([0, 2], [2, 1], [3, 1], [3, 0], [6, 0])], [0, 1, 2, 3, 3])


class Troll(unittest.TestCase):
    def test_he_can_win_and_be_beaten(self):
        wins = 0
        for seed in range(60):
            m = Curling(random.Random(seed))
            while m.state != 'done':
                m.next_end()
                m.push(*m.troll_push())
                slide(m)
            wins += m.score[0] > m.score[1]
        self.assertTrue(15 <= wins <= 50, wins)

    def test_his_pushes_are_always_allowed_ones(self):
        m = Curling(random.Random(3))
        m.AIM_OFF, m.PUSH_OFF = 1, 2000
        for _ in range(200):
            a, p = m.troll_push()
            self.assertTrue(abs(a) <= curling.MAX_ANGLE and 0 <= p <= 1)


class Saves(unittest.TestCase):
    def test_prizes_come_once_each(self):
        s = saves.new_slot()
        self.assertEqual(saves.record_medal(s, '1-V', 1), 'life')
        self.assertIsNone(saves.record_medal(s, '1-V', 1))
        self.assertIsNone(saves.record_medal(s, '1-V', 2))
        self.assertEqual(saves.record_medal(s, '1-V', 3), 'star')
        self.assertIsNone(saves.record_medal(s, '1-V', 3))
        self.assertIsNone(saves.record_medal(s, '1-V', 1))
        self.assertEqual((s['medals'], s['lives'], s['reserve']), ({'1-V': 3}, 4, 3))

    def test_medals_survive_saving_and_round_two_and_nonsense_does_not(self):
        s = saves.new_slot()
        s.update(medals={'1-V': 2, '9-V': 3}, at='1-V', cleared=['1-B'])
        t = saves.tidy(s)
        self.assertEqual((t['medals'], t['at']), ({'1-V': 2}, '1-V'))
        saves.start_round_two(t)
        self.assertEqual(t['medals'], {'1-V': 2})
        self.assertTrue(campaign.is_open(t, t['at']))
        for bad in ({'1-V': 7}, {'1-V': [1]}, 'gold', None):
            self.assertEqual(saves.tidy(dict(saves.new_slot(), medals=bad))['medals'], {})
        old = saves.new_slot()
        del old['medals']
        self.assertEqual(saves.tidy(old)['medals'], {})

    def test_the_village_opens_when_the_moose_is_beaten(self):
        s = saves.new_slot()
        self.assertFalse(campaign.is_open(s, '1-V'))
        self.assertNotIn('DOWN', campaign.neighbours(s, '1-B'))
        s['cleared'] = list(campaign.ORDER[:5])
        self.assertEqual(campaign.neighbours(s, '1-B')['DOWN'], '1-V')
        self.assertEqual(campaign.neighbours(s, '1-V'), {'UP': '1-B'})


class Screens(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.g.slot_i, self.g.slot = None, dict(saves.new_slot(), cleared=list(campaign.ORDER[:5]), at='1-V')

    def match(self, **kw):
        s = village.CurlingScene(self.g, '1-V', rand=random.Random(2), **kw)
        self.g.replace(s)
        return s

    def test_from_the_map_to_the_ice_and_back(self):
        g = self.g
        g.replace(scenes.MapScene(g))
        press(g, 'A')
        self.assertIsInstance(g.scene, village.VillageScene)
        press(g, 'B')           # skip the talk
        highlight(g, 'PLAY STEINAR')
        press(g, 'A')
        self.assertIsInstance(g.scene, village.CurlingScene)
        wait(g, 2)
        while g.scene.match.state != 'ready' or g.scene.trolls_turn:
            wait(g, 1)
        press(g, 'B')
        self.assertTrue(g.scene.stopped)
        press(g, 'DOWN')        # GIVE UP
        press(g, 'A')
        self.assertIsInstance(g.scene, village.VillageScene)
        press(g, 'B')
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.MapScene)
        self.assertEqual((g.scene.at, g.slot['medals']), ('1-V', {}))

    def test_pushing_a_stone_with_the_buttons(self):
        s = self.match(friend=True)
        press(self.g, 'RIGHT')
        self.assertEqual(s.spin, 1)
        press(self.g, 'A')
        self.assertEqual(s.mode, 'push')
        press(self.g, 'B')
        self.assertEqual(s.mode, 'aim')
        press(self.g, 'A')
        s.meter = round(s.METER * TEE_POWER)
        press(self.g, 'A')
        self.assertEqual(s.match.state, 'moving')
        press(self.g, 'B')
        self.assertGreater(s.match.sweep_t, 0)

    def test_dag_cannot_push_or_sweep_steinars_stone(self):
        s = self.match()
        press(self.g, 'A')
        self.assertEqual((s.mode, s.match.state), ('aim', 'ready'))
        while s.match.state != 'moving':
            wait(self.g, 1)
        press(self.g, 'B')
        self.assertEqual(s.match.sweep_t, 0)

    def end_with(self, s, score):
        s.match.score = list(score)
        s.match.end, s.match.state = 2, 'done'
        s.match.points = (0, 1)
        s.finish()

    def test_winning_brings_the_light_home_and_losing_or_a_friend_does_not(self):
        for friend, score, medals in ((False, (0, 1), {}), (True, (3, 0), {}), (False, (2, 1), {'1-V': 1})):
            self.g.slot['medals'] = {}
            s = self.match(friend=friend)
            self.end_with(s, score)
            self.assertEqual(self.g.slot['medals'], medals)
            wait(self.g, 40)
            press(self.g, 'A')
            self.assertIsInstance(self.g.scene, village.VillageScene)
            self.assertEqual(self.g.scene.lit, bool(medals))

    def test_every_state_draws(self):
        self.match()
        surf = pygame.Surface((self.g.scene.r.px(W), self.g.scene.r.px(H)))
        for friend in (False, True):
            s = self.match(friend=friend)
            while s.match.state != 'done':
                if s.match.state == 'ready':
                    s.draw(surf)
                    s.match.push(*s.match.troll_push())
                elif s.match.state == 'scored':
                    s.draw(surf)
                    s.match.next_end()
                s.match.sweep()
                s.draw(surf)
                slide(s.match)
            s.finish()
            s.draw(surf)
            s.stopped = True
            s.draw(surf)
        for medals in ({}, {'1-V': 2}):
            self.g.slot['medals'] = medals
            for sc in (village.VillageScene(self.g, '1-V'), scenes.MapScene(self.g)):
                sc.draw(surf)

    def test_all_the_talk_fits_its_panel(self):
        for V in village.SPOTS.values():
            for page in V.ASK + V.DONE + V.WON + V.LOST + V.HELP:
                self.assertLessEqual(len(village.wrap(page, 54)), 3, page)


if __name__ == '__main__':
    unittest.main()
