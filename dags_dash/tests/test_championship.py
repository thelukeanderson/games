"""The Championship in the Winter Games: three cups a sport against sharper and sharper rivals,
then the final; where it has got to is kept beside the saves."""
import os
import random
import unittest

from tests.helpers import game
from tests.test_scenes import draws, press, wait
from game import biathlon as bi, curling, jumping, racing, skijump as sj, village, wintergames as wg


def fresh():
    try:
        os.remove(wg.ladder_path())
    except OSError:
        pass


class Ladder(unittest.TestCase):
    def setUp(self):
        fresh()

    def test_a_new_ladder_has_only_the_first_cups_open(self):
        data = wg.load_ladder()
        self.assertEqual(data, {'cups': {v: 0 for v in wg.EVENTS}, 'champion': False})
        for v in wg.EVENTS:
            self.assertTrue(wg.can_play(data, (v, 0)))
            self.assertFalse(wg.can_play(data, (v, 1)))
        self.assertFalse(wg.can_play(data, wg.FINAL))

    def test_each_cup_won_opens_the_next_and_all_nine_open_the_final(self):
        data = wg.load_ladder()
        self.assertFalse(wg.won(data, ('3-V', 1)), 'a cup not yet open counts for nothing')
        for v in wg.EVENTS:
            for i in range(len(wg.CUPS)):
                self.assertTrue(wg.won(data, (v, i)))
                self.assertFalse(wg.won(data, (v, i)), 'winning it again is no new cup')
        self.assertTrue(wg.final_open(data))
        self.assertTrue(wg.won(data, wg.FINAL))
        self.assertFalse(wg.won(data, wg.FINAL))
        wg.save_ladder(data)
        self.assertEqual(wg.load_ladder(), data)

    def test_a_damaged_file_starts_again(self):
        for raw in (None, [], {'cups': 'x'}, {'cups': {'1-V': 9, '3-V': -1, '4-V': 'two'}, 'champion': 'yes'}):
            fresh()
            if raw is not None:
                wg.storage.write_json(wg.ladder_path(), raw)
            self.assertEqual(wg.load_ladder(), {'cups': {v: 0 for v in wg.EVENTS}, 'champion': False})

    def test_the_cups_get_harder_and_the_final_is_all_three(self):
        cups = [wg.cup_for(('1-V', i)) for i in range(3)]
        self.assertEqual([c.events for c in cups], [['1-V']] * 3)
        self.assertTrue(cups[0].skill > cups[1].skill > cups[2].skill)
        final = wg.cup_for(wg.FINAL)
        self.assertEqual(final.events, list(wg.EVENTS))
        self.assertLess(final.skill, cups[2].skill)
        self.assertFalse(final.friend)


class Rivals(unittest.TestCase):
    def test_the_skill_sharpens_every_rival_and_one_is_as_in_the_village(self):
        self.assertEqual(curling.Curling(skill=1.0).AIM_OFF, curling.Curling.AIM_OFF)
        self.assertLess(curling.Curling(skill=0.5).AIM_OFF, curling.Curling.AIM_OFF)
        self.assertEqual((sj.Pilot(skill=1.0).LATE, sj.Pilot(skill=1.0).SLOW), (sj.Pilot.LATE, sj.Pilot.SLOW))
        self.assertLess(sj.Pilot(skill=0.5).HASTE, sj.Pilot.HASTE)
        self.assertEqual((bi.Hare(skill=1.0).STROKE, bi.Hare(skill=1.0).NERVES), (bi.Hare.STROKE, bi.Hare.NERVES))
        self.assertGreaterEqual(bi.Hare(skill=0.1).STROKE, bi.RIPE, 'never strokes too soon to be worth it')
        self.assertLess(bi.Hare(skill=0.5).NERVES, bi.Hare.NERVES)

    def test_a_sharper_puffin_jumps_further(self):
        def mean(skill):
            total = 0
            for seed in range(30):
                rand = random.Random(seed)
                j, p = sj.Jump(0.0, rand), sj.Pilot(rand, skill)
                while j.state != sj.DONE:
                    p.step(j)
                total += j.points
            return total / 30
        self.assertGreater(mean(0.5), mean(1.4))

    def test_a_sharper_hare_is_quicker_home(self):
        def mean(skill):
            total = 0
            for seed in range(12):
                race = bi.Race(random.Random(seed), skill=skill)
                race.wait = 0
                race.other.state = bi.SKI
                while race.other.state != bi.DONE:
                    race.driver.step(race.other)
                total += race.other.time
            return total / 12
        self.assertLess(mean(0.5), mean(1.4))


class Screens(unittest.TestCase):
    def setUp(self):
        fresh()
        self.g = game()

    def test_from_the_winter_games_to_the_ladder_and_back(self):
        g = self.g
        g.replace(wg.GamesScene(g))
        g.scene.menu.sel = g.scene.menu.items.index('THE CHAMPIONSHIP')
        press(g, 'A')
        self.assertIsInstance(g.scene, wg.LadderScene)
        draws(g)
        press(g, 'B')
        self.assertIsInstance(g.scene, wg.GamesScene)

    def test_a_locked_cup_does_not_start_and_an_open_one_does_with_its_rival(self):
        g = self.g
        g.replace(wg.LadderScene(g))
        press(g, 'DOWN')
        press(g, 'A')
        self.assertIsInstance(g.scene, wg.LadderScene)
        press(g, 'DOWN')
        press(g, 'DOWN')                # the final
        self.assertEqual(g.scene.rung, wg.FINAL)
        draws(g)
        press(g, 'A')
        self.assertIsInstance(g.scene, wg.LadderScene)
        press(g, 'UP')
        press(g, 'UP')
        press(g, 'UP')
        press(g, 'RIGHT')               # ski jumping's first cup
        press(g, 'A')
        self.assertIsInstance(g.scene, wg.CupScene)
        self.assertEqual(g.scene.cup.rung, ('3-V', 0))
        self.assertEqual(g.scene.who(1), 'LUNDE')
        draws(g)
        press(g, 'A')
        self.assertIsInstance(g.scene, jumping.JumpScene)
        self.assertEqual(g.scene.skill, wg.SKILL[0])

    def test_winning_a_cup_is_kept_and_back_on_the_ladder(self):
        g = self.g
        cup = wg.cup_for(('4-V', 0))
        cup.wins.append(0)
        g.replace(wg.CupScene(g, cup))
        self.assertTrue(g.scene.new)
        draws(g)
        self.assertEqual(wg.load_ladder()['cups']['4-V'], 1)
        wait(g, 45)
        press(g, 'A')
        self.assertIsInstance(g.scene, wg.LadderScene)
        self.assertEqual(g.scene.rung, ('4-V', 0))

    def test_losing_keeps_nothing_and_giving_up_goes_back_to_the_ladder(self):
        g = self.g
        cup = wg.cup_for(('1-V', 0))
        cup.wins.append(1)
        g.replace(wg.CupScene(g, cup))
        self.assertFalse(g.scene.new)
        self.assertEqual(wg.load_ladder()['cups']['1-V'], 0)
        cup = wg.cup_for(('1-V', 0))
        g.replace(village.event_for(g, '1-V', False, cup))
        self.assertEqual(g.scene.match.AIM_OFF, curling.Curling.AIM_OFF * wg.SKILL[0])
        g.scene.give_up()
        self.assertIsInstance(g.scene, wg.LadderScene)

    def test_the_final_is_three_events_against_the_champions(self):
        g = self.g
        data = wg.load_ladder()
        for v in wg.EVENTS:
            data['cups'][v] = 3
        wg.save_ladder(data)
        g.replace(wg.LadderScene(g, wg.FINAL))
        draws(g)
        press(g, 'A')
        self.assertIsInstance(g.scene, wg.CupScene)
        self.assertEqual(g.scene.who(1), 'THE CHAMPIONS')
        cup = g.scene.cup
        cup.wins += [0, 0, 1]
        g.replace(wg.CupScene(g, cup))
        self.assertTrue(wg.load_ladder()['champion'])
        draws(g)
        g.replace(wg.LadderScene(g))
        draws(g)

    def test_the_race_uses_the_cups_hare(self):
        g = self.g
        g.replace(racing.RaceScene(g, '4-V', games=wg.cup_for(('4-V', 2))))
        self.assertEqual(g.scene.race.driver.NERVES, bi.Hare.NERVES * wg.SKILL[2])
