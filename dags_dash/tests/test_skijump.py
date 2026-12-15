"""The ski jump village: the hill, the flight, the points, the puffin and the screens."""
import math
import random
import unittest

import pygame

from tests.helpers import game
from tests.test_scenes import highlight, press, wait
from game import campaign, jumping, saves, scenes, skijump as sj, village
from game.consts import H, W


class Steady(sj.Pilot):
    """A jumper who gets everything right."""
    LATE, SLOW, HASTE = 0, 1, 0


def fly(wind=0.0, seed=1, pilot=Steady, **kw):
    """One whole jump; keywords set what the pilot does."""
    rand = random.Random(seed)
    j, p = sj.Jump(wind, rand), pilot(rand)
    for k, v in kw.items():
        setattr(p, k, v)
    for _ in range(5000):
        p.step(j)
        if j.state == sj.DONE:
            return j
    raise AssertionError('the jump never ended')


class Hill(unittest.TestCase):
    def test_the_hill_only_goes_down_and_ends_flat(self):
        self.assertTrue(all(b >= a for a, b in zip(sj.GROUND, sj.GROUND[1:])))
        self.assertEqual(sj.slope(sj.END - 50), 0)

    def test_asking_past_either_end_is_safe(self):
        for x in (-500, 0, sj.LIP - 1, sj.LIP, sj.END, sj.END + 500):
            sj.ground(x), sj.slope(x)


class OneJump(unittest.TestCase):
    def test_a_good_jump_passes_the_red_line_and_stays_on_the_hill(self):
        for wind in (-1, 0, 1):
            j = fly(wind)
            self.assertTrue(sj.K_POINT < j.metres < 140, (wind, j.metres))
            self.assertFalse(j.fell)
            self.assertGreater(j.style, 18)
            self.assertEqual(j.points, j.metres + j.style)

    def test_a_headwind_carries_further_than_a_tailwind(self):
        self.assertGreater(fly(1).metres, fly(0).metres)
        self.assertGreater(fly(0).metres, fly(-1).metres)

    def test_a_late_spring_beats_an_early_one_and_that_beats_none(self):
        good, early, none = fly(), fly(at=sj.LIP - 50), fly(at=sj.LIP + 99)
        self.assertGreater(good.metres, early.metres)
        self.assertGreater(early.metres, none.metres)
        self.assertIsNone(none.spring)

    def test_he_springs_only_once_and_a_press_far_up_the_run_is_ignored(self):
        j = sj.Jump(0, random.Random(1))
        for _ in range(sj.READY):
            j.press()           # still settling on the bar
            self.assertEqual(j.state, sj.BAR)
            j.step()
        j.press()
        self.assertEqual(j.state, sj.RUN)
        j.press()
        self.assertIsNone(j.spring)
        while j.x < sj.LIP - 40:
            j.step()
        j.press()
        first = j.spring
        j.step()
        j.press()
        self.assertEqual(j.spring, first)

    def test_hands_off_the_balance_ends_in_the_snow(self):
        class Still(Steady):
            def step(self, jump):
                super().step(jump)
                self.lean = 0
                self.SLOW = 10 ** 9
        falls = sum(fly(seed=s, pilot=Still).fell for s in range(20))
        self.assertGreater(falls, 14)

    def test_leaning_moves_the_balance_that_way(self):
        for push in (-1, 1):
            j = sj.Jump(0, random.Random(1))
            j.x = sj.LIP - 1
            j.state, j.vx = sj.RUN, 3.5
            for _ in range(40):
                j.step(push)
            self.assertGreater(j.lean * push, 0)
            for _ in range(60):
                j.step(push)
                self.assertLessEqual(abs(j.lean), 1)

    def test_doing_what_the_screen_says_lands_well_however_low_the_jump(self):
        for at in (sj.LIP - 2, sj.LIP - 50, sj.LIP + 99):
            for wind in (-1, 0, 1):
                warned = []

                class Told(Steady):
                    def step(self, jump):       # press a quarter of a second after the warning
                        if jump.state == sj.AIR and jump.to_go <= sj.WARN:
                            warned.append(1)
                            if len(warned) == 15:
                                jump.press()
                        super().step(jump)
                j = fly(wind, pilot=Told, at=at, land_at=-99)
                self.assertGreater(j.telemark or 0, 0.8, (at, wind))
                self.assertLess(len(warned), 45, 'the warning is not up for ages')

    def test_landings(self):
        good, early, none = fly(), fly(land_at=200), fly(land_at=-99)
        self.assertEqual((good.telemark, early.telemark, none.telemark), (1, 0, None))
        self.assertLess(early.metres, good.metres, 'standing up too soon costs length')
        self.assertEqual(good.style - none.style, sj.FLAT)
        self.assertFalse(none.fell)


class Person:
    """Someone at the buttons. late: how far before the lip the spring may come. slow: frames before
    a wobble is answered (None: never balances). land: how badly the landing is timed (None: no
    telemark)."""

    def __init__(self, rand, late, slow, land):
        self.rand, self.slow, self.push, self.seen = rand, slow, 0, []
        self.at = math.inf if late is None else sj.LIP - 6 - abs(rand.gauss(0, late))
        self.land = None if land is None else max(2, sj.TELEMARK - 2 + rand.gauss(0, land))

    def step(self, j):
        if j.state == sj.BAR and j.t >= sj.READY or j.state == sj.RUN and j.x >= self.at:
            j.press()
        elif j.state == sj.AIR:
            self.seen.append(j.lean + 10 * j.lean_v)
            if self.slow and j.air_t % 6 == 0 and len(self.seen) >= self.slow:
                lean = self.seen[-self.slow]
                self.push = 0 if abs(lean) < 0.1 else -1 if lean > 0 else 1
            if self.land is not None and j.air_t > 60 and j.to_go <= self.land:
                j.press()
        j.step(self.push)


class Balance(unittest.TestCase):
    def wins(self, *kind, n=60):
        won = 0
        for seed in range(n):
            rand = random.Random(seed)
            con = sj.Contest(rand)
            while not con.over:
                who = sj.Pilot(rand) if con.turn else Person(rand, *kind)
                while con.jump.state != sj.DONE:
                    who.step(con.jump)
                con.record()
            won += sj.medal(con.totals) > 0
        return won / n

    def test_only_letting_go_of_the_bar_never_wins(self):
        self.assertEqual(self.wins(None, None, None), 0)

    def test_springing_alone_hardly_ever_wins(self):
        self.assertLess(self.wins(12, None, None), 0.2)

    def test_better_jumpers_win_more(self):
        beginner, average, good = self.wins(26, 24, 12), self.wins(14, 18, 7), self.wins(7, 13, 4)
        self.assertLess(beginner, average)
        self.assertLess(average, good)
        self.assertLess(beginner, 0.5)
        self.assertGreater(good, 0.85)

    def test_the_landing_matters(self):
        self.assertGreater(self.wins(14, 18, 7), self.wins(14, 18, None) + 0.1)


class Match(unittest.TestCase):
    def play(self, con, side0=Steady, side1=sj.Pilot):
        while not con.over:
            p = (side1 if con.turn else side0)(con.rand)
            while con.jump.state != sj.DONE:
                p.step(con.jump)
            con.record()
        return con

    def test_turn_about_with_the_same_wind_in_a_round(self):
        con = sj.Contest(random.Random(2))
        seen = []
        for _ in range(4):
            seen.append((con.turn, con.round, con.wind, con.jump.wind))
            con.jump.state = sj.DONE
            con.jump.metres = 50 + len(seen)
            con.record()
        self.assertEqual([s[:2] for s in seen], [(1, 1), (0, 1), (1, 2), (0, 2)])
        self.assertEqual(seen[0][2:], seen[1][2:])
        self.assertEqual(seen[2][2:], seen[3][2:])
        self.assertTrue(con.over)
        con.record()
        self.assertEqual(len(con.points[0]), 2, 'nothing more is written down')

    def test_a_jump_under_way_cannot_be_recorded(self):
        con = sj.Contest(random.Random(2))
        con.record()
        self.assertEqual(con.points, [[], []])

    def test_level_after_two_rounds_means_another(self):
        con = sj.Contest(random.Random(2))
        con.points = [[100, 90], [90, 100]]
        self.assertFalse(con.over)
        self.assertEqual((con.turn, con.round), (1, 3))
        con.points = [[100, 90, 80], [90, 100, 79.5]]
        self.assertTrue(con.over)

    def test_medals(self):
        for lead, want in ((-5, 0), (0, 0), (0.5, 1), (14.5, 1), (15, 2), (39.5, 2), (40, 3)):
            self.assertEqual(sj.medal([200 + lead, 200]), want, lead)

    def test_the_puffin_can_win_and_be_beaten(self):
        class Fair(sj.Pilot):
            LATE, SLOW, HASTE = 20, 24, 8
        wins = [sum((lambda t: t[0] > t[1])(self.play(sj.Contest(random.Random(s)), p).totals) for s in range(60))
                for p in (Fair, Steady)]
        self.assertTrue(25 <= wins[0] <= 52, wins)
        self.assertGreater(wins[1], 57, 'a flawless jumper hardly ever loses')


class Screens(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.g.slot_i, self.g.slot = None, dict(saves.new_slot(), cleared=list(campaign.ORDER[:15]), at='3-V')

    def scene(self, **kw):
        s = jumping.JumpScene(self.g, '3-V', rand=random.Random(3), **kw)
        self.g.replace(s)
        wait(self.g, 1)
        return s

    def finish_jump(self, s, metres):
        s.jump.state, s.jump.metres = sj.DONE, metres
        wait(self.g, 25)
        press(self.g, 'A')

    def test_the_village_opens_when_the_eagle_is_beaten(self):
        s = saves.new_slot()
        self.assertFalse(campaign.is_open(s, '3-V'))
        s['cleared'] = list(campaign.ORDER[:15])
        self.assertEqual(campaign.neighbours(s, '3-B')['DOWN'], '3-V')
        self.assertEqual(campaign.title('3-V'), 'SKI JUMP VILLAGE')
        self.assertEqual(set(campaign.VILLAGES), set(village.SPOTS))
        self.assertEqual(set(campaign.VILLAGES), set(campaign.VILLAGE_NAMES))

    def test_from_the_map_to_the_hill_and_back(self):
        g = self.g
        g.replace(scenes.MapScene(g))
        press(g, 'A')
        press(g, 'B')
        highlight(g, 'PLAY LUNDE')
        press(g, 'A')
        self.assertIsInstance(g.scene, jumping.JumpScene)
        press(g, 'B')
        self.assertTrue(g.scene.stopped)
        press(g, 'DOWN')
        press(g, 'A')
        self.assertIsInstance(g.scene, village.VillageScene)
        self.assertEqual(g.slot['medals'], {})

    def test_jumping_with_the_button(self):
        s = self.scene(friend=True)
        wait(self.g, sj.READY)
        press(self.g, 'A')
        self.assertEqual(s.jump.state, sj.RUN)
        while s.jump.x < sj.LIP - 20:
            wait(self.g, 1)
        press(self.g, 'A')
        self.assertGreater(s.jump.spring, 0.5)
        while s.jump.state != sj.AIR or s.jump.to_go > 8:
            wait(self.g, 1)
        press(self.g, 'A')
        self.assertIsNotNone(s.jump.telemark)
        while s.jump.state != sj.DONE:
            wait(self.g, 1)
        press(self.g, 'A')
        wait(self.g, 25)
        press(self.g, 'A')
        self.assertEqual((len(s.contest.points[1]), s.contest.turn), (1, 0))

    def test_the_puffin_jumps_by_itself_and_dag_cannot_spoil_it(self):
        s = self.scene()
        for _ in range(8):
            press(self.g, 'A')
        self.assertEqual(s.jump.state, sj.BAR, 'it goes when it is ready')
        for _ in range(3000):
            wait(self.g, 1)
            if s.contest.turn == 0:
                break
        self.assertEqual(len(s.contest.points[1]), 1)
        self.assertIsNone(s.pilot)

    def test_the_medal_is_kept_and_a_friend_wins_none(self):
        for friend, mine, medals in ((False, 120, {'3-V': 3}), (False, 60, {}), (True, 120, {})):
            self.g.slot['medals'] = {}
            s = self.scene(friend=friend)
            for _ in range(2):
                self.finish_jump(s, 80)
                self.finish_jump(s, mine)
            self.assertTrue(s.ended)
            self.assertEqual(self.g.slot['medals'], medals)
            wait(self.g, 40)
            press(self.g, 'A')
            self.assertIsInstance(self.g.scene, village.VillageScene)
            self.assertEqual(self.g.scene.lit, bool(medals))

    def test_every_state_draws(self):
        surf = pygame.Surface((self.scene().r.px(W), self.scene().r.px(H)))
        for friend in (False, True):
            s = self.scene(friend=friend)
            while not s.contest.over:
                p, n = sj.Pilot(s.contest.rand), 0
                while s.jump.state != sj.DONE:
                    p.step(s.jump)
                    s.update_camera()
                    n += 1
                    if n % 15 == 0:
                        s.draw(surf)
                s.draw(surf)
                s.contest.record()
                if not s.contest.over:
                    s.ready()
            s.ended = True
            s.award(sj.medal(s.contest.totals))
            s.draw(surf)
            s.stopped = True
            s.draw(surf)
        s = self.scene(friend=True)
        for fell in (False, True):
            for lean in (-1, 0, 1):
                s.jump.state, s.jump.lean, s.jump.vx, s.jump.vy = sj.AIR, lean, 1, 6
                s.draw(surf)
            s.jump.state, s.jump.fell = sj.SLIDE, fell
            s.draw(surf)
        for medals in ({}, {'3-V': 1}):
            self.g.slot['medals'] = medals
            for sc in (village.VillageScene(self.g, '3-V'), scenes.MapScene(self.g)):
                sc.draw(surf)


if __name__ == '__main__':
    unittest.main()


class Judges(unittest.TestCase):
    def test_the_middle_three_marks_are_the_style_whatever_the_judges_think(self):
        for seed in range(300):
            rand = random.Random(seed)
            style = rand.randrange(0, 41) / 2
            cards = sj.judge(style, rand)
            self.assertEqual(len(cards), len(sj.JUDGES))
            self.assertAlmostEqual(sum(sorted(cards)[1:4]) / 3, style, msg=(seed, cards))
            self.assertTrue(all(0 <= c <= 20 and c * 2 == int(c * 2) for c in cards), cards)

    def test_every_landing_has_its_cards(self):
        j = fly()
        self.assertEqual(len(j.cards), 5)
        self.assertAlmostEqual(sum(sorted(j.cards)[1:4]) / 3, j.style)


class Waving(unittest.TestCase):
    def test_a_wave_or_two_in_the_air_is_worth_style_and_rocks_him(self):
        class Waver(Steady):
            def step(self, jump):
                if jump.state == sj.AIR and jump.air_t in (40, 80, 120):
                    lean_v = jump.lean_v
                    jump.wave()
                    if jump.waves <= sj.WAVES and jump.air_t != 120:
                        self.kicked = abs(jump.lean_v - lean_v)
                super().step(jump)
        plain, waved = fly(seed=4), fly(seed=4, pilot=Waver)
        self.assertEqual(waved.waves, sj.WAVES, 'no more than two')
        self.assertFalse(waved.fell)
        self.assertGreater(waved.style, plain.style)

    def test_no_wave_before_he_is_well_away_or_once_landing(self):
        j = sj.Jump(0, random.Random(1))
        j.wave()
        self.assertEqual(j.waves, 0)
        j.state, j.air_t = sj.AIR, 10
        j.wave()
        self.assertEqual(j.waves, 0)
        j.air_t, j.telemark = 50, 0.5
        j.wave()
        self.assertEqual(j.waves, 0)

    def test_a_fall_gets_nothing_for_waving(self):
        j = sj.Jump(0, random.Random(1))
        j.waves, j.lean, j.air_t, j.x = 2, 0.9, 100, sj.LIP + 400
        j.land()
        self.assertTrue(j.fell)
        j2 = sj.Jump(0, random.Random(1))
        j2.waves, j2.lean, j2.air_t, j2.x = 0, 0.9, 100, sj.LIP + 400
        j2.land()
        self.assertEqual(j.style, j2.style)


class HillRecord(unittest.TestCase):
    setUp, scene = Screens.setUp, Screens.scene

    def land(self, s, metres, fell=False):
        s.jump.state, s.jump.metres, s.jump.fell = sj.SLIDE, metres, fell
        s.landed = False
        s.pilot = None
        self.g.controls.pressed.clear()
        self.g.step()

    def test_the_old_record_stands_until_dag_beats_it(self):
        s = self.scene()
        self.assertEqual(s.record, sj.RECORD)
        s.contest.points = [[], [100.0]]           # Dag's turn
        self.land(s, sj.RECORD[0])
        self.assertFalse(s.new_record, 'equal is not better')
        self.land(s, 101.5, fell=True)
        self.assertFalse(s.new_record, 'not if he falls')
        self.land(s, 101.5)
        self.assertTrue(s.new_record)
        self.assertEqual(self.g.slot['hill'], 101.5)
        self.assertEqual(s.record, (101.5, 'DAG'))
        s.draw(self.g.screen)

    def test_the_puffins_jumps_and_friends_and_the_winter_games_set_no_record(self):
        s = self.scene()
        self.land(s, 130.0)             # the puffin's turn
        self.assertEqual(self.g.slot['hill'], 0.0)
        s = self.scene(friend=True)
        s.contest.points = [[], [100.0]]
        self.land(s, 130.0)
        self.assertEqual(self.g.slot['hill'], 0.0)

    def test_b_in_the_air_waves(self):
        s = self.scene(friend=True)
        s.jump.state, s.jump.air_t, s.jump.x, s.jump.y = sj.AIR, 40, sj.LIP + 10, sj.ground(sj.LIP + 10) - 60
        s.jump.vx = 2.0
        press(self.g, 'B')
        self.assertEqual(s.jump.waves, 1)
        self.assertFalse(s.stopped)
        s.draw(self.g.screen)

    def test_the_flags_and_cards_draw_in_any_wind(self):
        s = self.scene()
        for wind in (-1.0, 0.0, 0.6):
            s.contest.wind = wind
            s.cam = [sj.LIP + 300.0, 0.0]
            s.draw(self.g.screen)
        s.jump.cards = [10.0, 11.0, 12.0, 11.0, 10.5]
        s.jump.state = sj.DONE
        s.draw(self.g.screen)
