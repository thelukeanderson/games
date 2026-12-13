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


def one(power=TEE_POWER, spin=0, angle=0.0, sweep=False, frost=()):
    """One push, over clean ice unless told otherwise."""
    m = Curling(random.Random(1))
    m.frost = set(frost)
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
        m.frost = set()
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


class Broom(unittest.TestCase):
    BAND = {(i, j) for i in range(25, 40) for j in range(-2, 2)}       # frost right across the middle

    def test_frost_slows_a_stone_and_sweeping_it_away_helps(self):
        clean, frosted = one()[1], one(frost=self.BAND)[1]
        self.assertLess(frosted.x, clean.x - 40)
        m, swept = one(frost=self.BAND, sweep=True)
        self.assertGreater(swept.x, frosted.x + 40)
        self.assertLess(len(m.frost), len(self.BAND))

    def test_swept_ice_stays_clean_for_the_next_stone_until_the_end_is_over(self):
        m, _ = one(frost=self.BAND, sweep=True)
        left = set(m.frost)
        m.push(0, TEE_POWER)
        slide(m)
        self.assertEqual(m.frost, left, 'an unswept stone clears nothing')
        m.state = 'scored'
        m.next_end()
        self.assertNotEqual(m.frost, left)

    def test_every_end_has_frost_down_the_middle_but_never_in_the_house(self):
        for seed in range(50):
            m = Curling(random.Random(seed))
            self.assertTrue(any(m.frosty(x, 0) for x in range(curling.START, curling.HOG)))
            self.assertLess(max(i for i, _ in m.frost) * curling.CELL, TEE - curling.HOUSE)

    def test_puff_runs_out_comes_back_and_is_full_for_each_stone(self):
        m = Curling(random.Random(1))
        m.push(0, TEE_POWER)
        strokes = 0
        while m.puff >= curling.STROKE:
            m.sweep_t = 0
            m.sweep()
            strokes += 1
        m.sweep_t = 0
        m.sweep()
        self.assertEqual(m.sweep_t, 0, 'no puff, no stroke')
        self.assertTrue(8 <= strokes <= 14, strokes)
        puff = m.puff
        m.step()
        self.assertGreater(m.puff, puff)
        slide(m)
        m.push(0, TEE_POWER)
        self.assertEqual(m.puff, 1)

    def test_hammering_the_button_costs_no_more_than_keeping_time(self):
        m = Curling(random.Random(1))
        m.push(0, TEE_POWER)
        m.sweep()
        puff = m.puff
        m.sweep()
        self.assertEqual((m.puff, m.events.count('sweep')), (puff, 1))

    def test_sweeping_to_one_side_leans_the_stone_that_way(self):
        ys = []
        for lean in (-1, 0, 1):
            m = Curling(random.Random(1))
            m.frost = set()
            m.push(0, 0.2)
            s = m.live
            for _ in range(60):
                m.sweep(lean)
                m.step()
            slide(m)
            ys.append(s.y)
        self.assertLess(ys[0], -8)
        self.assertEqual(ys[1], 0)
        self.assertGreater(ys[2], 8)

    def test_the_marker_shows_where_it_really_stops(self):
        m = Curling(random.Random(4))
        m.push(0.02, TEE_POWER, 1)
        s = m.live
        for _ in range(40):
            m.step()
        want = m.stop_of(s)
        slide(m)
        self.assertAlmostEqual(s.x, want[0])
        self.assertAlmostEqual(s.y, want[1])

    def test_the_aiming_line_ends_where_a_push_over_clean_ice_stops(self):
        m, s = one(0.25, -1, 0.03)
        self.assertEqual(Curling(random.Random(9)).path(0.03, 0.25, -1)[-1], (s.x, s.y))

    def test_the_broom_decides_the_match(self):
        # straight pushes at the green mark: seldom enough alone, more often than not with good sweeping
        def wins(good):
            n = 0
            for seed in range(40):
                m, k = Curling(random.Random(seed)), 0
                while m.state != 'done':
                    m.next_end()
                    if m.state == 'ready':
                        m.push(*(m.troll_push() if m.turn else (0, TEE_POWER)))
                    if m.turn:
                        m.troll_sweep()
                    elif good and m.sweepable:
                        k += 1
                        if k % 8 == 0:
                            x, y = m.stop_of(m.live)
                            if x < TEE - 8:         # short: sweep, leaning it back to the middle
                                m.sweep(-1 if y > 6 else 1 if y < -6 else 0)
                    m.step()
                n += m.score[0] > m.score[1]
            return n
        without, with_broom = wins(False), wins(True)
        self.assertLess(without, 18)
        self.assertGreater(with_broom, without + 8)
        self.assertLess(with_broom, 36)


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
            a, p, spin = m.troll_push()
            self.assertTrue(abs(a) <= curling.MAX_ANGLE and 0 <= p <= 1 and spin in (-1, 0, 1))

    def test_he_curls_round_a_guard(self):
        m = Curling(random.Random(1))
        m.AIM_OFF = m.PUSH_OFF = 0
        for y, spin in ((4, 1), (-4, -1)):
            m.stones, m.state, m.thrown, m.frost = [], 'ready', 0, set()
            lay(m, (0, -100, y))
            guard = m.stones[0]
            m.rand.uniform = lambda a, b: 0
            a, p, sp = m.troll_push()
            self.assertEqual(sp, spin)
            m.push(a, p, sp)
            s = m.live
            slide(m)
            self.assertEqual((guard.x, guard.y), (TEE - 100, y), 'the guard was not touched')
            self.assertLess(s.far, curling.HOUSE)

    def test_he_sweeps_a_short_stone_but_not_a_long_one(self):
        for power, sweeps in ((TEE_POWER - 0.1, True), (TEE_POWER + 0.1, False)):
            m = Curling(random.Random(1))
            m.frost = set()
            m.want = TEE
            m.push(0, power)
            while m.state == 'moving':
                m.troll_sweep()
                m.step()
            self.assertEqual('sweep' in m.events, sweeps, power)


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
        self.assertEqual(campaign.neighbours(s, '1-V'), {'UP': '1-B', 'DOWN': '2-1'})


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
        s.match.troll_sweep = lambda: None      # he sweeps his own; keep him still here
        s.match.sweep_t = 0
        press(self.g, 'B')
        self.assertEqual(s.match.sweep_t, 0)

    def test_up_and_down_lean_the_stone_while_sweeping(self):
        s = self.match(friend=True)
        s.match.push(0, TEE_POWER)
        self.g.controls.sources['keys'].add('DOWN')
        press(self.g, 'B')
        self.g.controls.sources['keys'].discard('DOWN')
        self.assertEqual(s.match.lean, 1)
        self.assertIsNotNone(s.ghost)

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
