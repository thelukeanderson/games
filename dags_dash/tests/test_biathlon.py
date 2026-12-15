"""Biathlon: the course, the pulse, the range, the hare, the balance and the screens."""
import math
import random
import unittest

from tests.helpers import game
from tests.test_scenes import draws, press, wait
from game import biathlon as bi, campaign, racing, saves, village


class Skier:
    """A person at the buttons. gap: frames between strokes (with jitter). ease: how far before the
    range the strokes stop. calm: the pulse waited for before aiming (None: fires at once)."""

    def __init__(self, rand, gap, jitter, tuck, ease, calm, error):
        self.rand = rand
        self.gap, self.jitter, self.tuck, self.ease, self.calm, self.error = gap, jitter, tuck, ease, calm, error
        self.next, self.fire = gap, None

    def buttons(self, race):
        """(press, tuck) for this frame."""
        m = race.me
        if m.state == bi.SKI:
            tuck = self.tuck and bi.slope(m.x) > 0.08
            left = (m.leg + 1) * bi.LEG - m.x
            if tuck or m.since < self.next or m.leg < 2 and left < self.ease:
                return False, tuck
            self.next = max(1, self.gap + self.rand.gauss(0, self.jitter))
            return not (self.ease and m.pulse > 0.85), False
        if m.state != bi.AIM or m.reload:
            return False, False
        if self.calm is None:
            return True, False
        if self.fire is not None:
            self.fire -= 1
            if self.fire <= 0:
                self.fire = None
                return True, False
        elif m.pulse <= self.calm:
            now, m.phase = m.phase, m.phase + 10        # he sees where the sight is going
            near = math.hypot(*m.sight) < 3.5 + self.error / 2
            m.phase = now
            if near:
                self.fire = 10 + round(self.rand.gauss(0, self.error))
        return False, False


MASHER = (9, 2, False, 0, None, 0)
WILD = (26, 4, False, 0, None, 0)
FLAT_OUT = (26, 3, True, 0, 1, 5)
BEGINNER = (34, 8, False, 0, 1, 8)
AVERAGE = (28, 5, True, 0, 0.75, 5)
GOOD = (26, 3, True, 230, 0.6, 4)
TOO_CAREFUL = (27, 3, True, 600, 0.12, 3)


def ski(kind, seed):
    rand = random.Random(seed)
    race, who = bi.Race(rand), Skier(rand, *kind)
    for _ in range(60000):
        race.step(*who.buttons(race))
        if race.over:
            return race
    raise AssertionError('the race never ended')


def wins(kind, n=40):
    return sum(bi.medal(ski(kind, i).lead) > 0 for i in range(n)) / n


def skier(x=200.0, state=bi.SKI):
    r = bi.Racer(random.Random(1))
    r.state, r.x = state, x
    r.leg = int(x // bi.LEG)
    return r


class Course(unittest.TestCase):
    def test_it_is_flat_at_the_start_the_ranges_and_the_finish(self):
        for k in range(bi.LEGS + 1):
            self.assertAlmostEqual(bi.ground(k * bi.LEG), 0)
            self.assertLess(abs(bi.slope(k * bi.LEG)), 0.01)

    def test_it_has_hills_both_ways_and_no_cliffs(self):
        slopes = [bi.slope(x) for x in range(0, bi.FINISH, 5)]
        self.assertGreater(max(slopes), 0.15)
        self.assertLess(min(slopes), -0.15)
        self.assertLess(max(map(abs, slopes)), 1.0)


class Skiing(unittest.TestCase):
    def test_a_patient_stroke_is_worth_more_than_a_hurried_one(self):
        ripe, hasty = skier(), skier()
        hasty.since = bi.RIPE // 3
        ripe.press(), hasty.press()
        self.assertGreater(ripe.v, hasty.v * 3)
        self.assertEqual(ripe.pulse, hasty.pulse, 'but both cost the same breath')

    def test_a_winded_skier_has_little_push_left(self):
        fresh, winded = skier(), skier()
        winded.pulse = 0.95
        fresh.press(), winded.press()
        self.assertLess(winded.v, fresh.v)

    def test_tucking_is_faster_downhill_and_rests_the_heart(self):
        x = max(range(200, 1400), key=bi.slope)
        up, down = skier(x), skier(x)
        for r, tuck in ((up, False), (down, True)):
            r.pulse = 0.8
            for _ in range(30):
                r.step(tuck)
        self.assertGreater(down.x, up.x)
        self.assertLess(down.pulse, up.pulse)

    def test_he_always_gets_to_the_top_in_the_end(self):
        r = skier(0.0)
        for _ in range(60 * 600):
            r.step()
            if r.state == bi.AIM:
                return
        self.fail('he stood still')

    def test_the_pulse_stays_between_nothing_and_full(self):
        r = skier()
        for _ in range(50):
            r.press()
        self.assertEqual(r.pulse, 1.0)
        r = skier(state=bi.AIM)
        r.hits = [[]]
        for _ in range(5000):
            r.step()
        self.assertEqual(r.pulse, 0.0)


class Range(unittest.TestCase):
    def aiming(self, pulse=0.3):
        r = skier(float(bi.LEG), bi.AIM)
        r.hits, r.pulse = [[]], pulse
        return r

    def spread(self, pulse):
        r = self.aiming(pulse)
        far = []
        for i in range(2000):
            r.phase = i
            far.append(math.hypot(*r.sight))
        return sum(far) / len(far)

    def test_the_sight_sways_far_more_with_a_racing_heart(self):
        self.assertGreater(self.spread(0.9), 4 * self.spread(0.1))

    def test_arriving_stops_him_at_the_range(self):
        r = skier(bi.LEG - 0.5)
        r.v = 3.0
        r.step()
        self.assertEqual((r.state, r.x, r.v, r.hits), (bi.AIM, bi.LEG, 0.0, [[]]))
        r.press()
        self.assertEqual(r.hits, [[]], 'the rifle is not ready at once')

    def shoot(self, hits):
        r = self.aiming(0.0)
        for want in hits:
            r.reload = 0
            while (math.hypot(*r.sight) <= bi.TARGET) != want:
                r.phase += 1
                r.pulse = 0.0 if want else 1.0
            r.press()
        return r

    def test_hits_are_counted_where_the_sight_is(self):
        r = self.shoot([True, False, True, True, False])
        self.assertEqual(r.hits, [[True, False, True, True, False]])
        self.assertEqual((r.state, r.loops), (bi.LOOP, 2))

    def test_each_miss_is_one_lap_of_the_penalty_loop(self):
        def frames(hits):
            r = self.shoot(hits)
            n = 0
            while r.state == bi.LOOP:
                r.step()
                n += 1
            self.assertEqual(r.state, bi.SKI)
            return n
        clean = frames([True] * 5)
        self.assertEqual(frames([True, True, False, False, True]) - clean, 2 * bi.PENALTY)


class TheRace(unittest.TestCase):
    def test_nothing_moves_before_the_start(self):
        race = bi.Race(random.Random(1))
        for _ in range(bi.COUNTDOWN - 1):
            race.step(press=True)
        self.assertEqual((race.me.x, race.me.t, race.me.pulse), (0.0, 0, 0.1))

    def test_a_race_ends_with_two_times_and_ten_shots_each(self):
        race = ski(GOOD, 1)
        for r in (race.me, race.other):
            self.assertEqual(list(map(len, r.hits)), [5, 5])
            self.assertEqual(r.x, bi.FINISH)
        self.assertAlmostEqual(race.lead, (race.other.time - race.me.time) / 60, delta=0.06)

    def test_medals(self):
        self.assertEqual([bi.medal(x) for x in (-3, 0, 0.1, 3.9, 4, 9.9, 10, 60)], [0, 0, 1, 1, 2, 2, 3, 3])

    def test_the_clock_reads_minutes_seconds_and_tenths(self):
        self.assertEqual([bi.clock(f) for f in (0, 59, 60, 3600, 5436)], ['0:00.0', '0:00.9', '0:01.0', '1:00.0', '1:30.6'])

    def test_a_ghost_skis_the_same_race_again(self):
        first = ski(GOOD, 2)
        again = bi.Race(random.Random(5), bi.Ghost(first.trace, first.me.time))
        for _ in range(bi.COUNTDOWN + 900):
            again.step()
        self.assertAlmostEqual(again.other.x, first.trace[900][0], delta=4)
        again.finish()
        self.assertEqual(again.other.time, first.me.time)


class Balance(unittest.TestCase):
    """Skill decides it: the numbers are wide apart, so small changes of feel don't break these."""

    def test_mashing_never_wins(self):
        self.assertEqual(wins(MASHER, 15), 0)

    def test_shooting_wildly_hardly_ever_wins(self):
        self.assertLess(wins(WILD), 0.3)

    def test_better_players_win_more(self):
        beginner, average, good = wins(BEGINNER), wins(AVERAGE), wins(GOOD)
        self.assertLess(beginner, average)
        self.assertGreater(average, 0.5)
        self.assertGreater(good, 0.9)

    def test_easing_off_before_the_range_beats_going_flat_out_and_dawdling(self):
        def time(kind):
            return sum(ski(kind, i).me.time for i in range(25)) / 25
        self.assertLess(time(GOOD), time(FLAT_OUT))
        self.assertLess(time(GOOD), time(TOO_CAREFUL))

    def test_the_hare_is_not_perfect_and_not_hopeless(self):
        hits = [sum(map(sum, ski(GOOD, i).other.hits)) for i in range(30)]
        self.assertTrue(4 < sum(hits) / len(hits) < 8, hits)


class Screen(unittest.TestCase):
    def setUp(self):
        self.g = g = game()
        g.slot_i, g.slot = None, saves.new_slot()

    def drive(self, scene, kind=GOOD, seed=1, draw_every=97):
        """Play a race through the buttons."""
        g, c = self.g, self.g.controls
        who = Skier(random.Random(seed), *kind)
        race, n = scene.race, 0
        while not race.over:
            hit, tuck = who.buttons(race)
            (c.sources['keys'].add if tuck else c.sources['keys'].discard)('DOWN')
            press(g, 'A') if hit else g.step()
            n += 1
            if n % draw_every == 0:
                draws(g)
            self.assertLess(n, 60000)
        c.sources['keys'].discard('DOWN')

    def test_winning_gives_a_medal_and_goes_back_to_the_village(self):
        g = self.g
        g.replace(racing.RaceScene(g, '4-V', rand=random.Random(3)))
        self.assertEqual(g.audio.song, 'village_race') if g.audio.ok else None
        self.drive(g.scene)
        self.assertGreater(g.scene.lead, 0)
        self.assertGreater(g.slot['medals']['4-V'], 0)
        draws(g)
        press(g, 'A')
        self.assertIsInstance(g.scene, racing.RaceScene, 'the result stays up for a moment')
        wait(g, 45)
        press(g, 'A')
        self.assertIsInstance(g.scene, village.VillageScene)

    def test_losing_gives_nothing(self):
        g = self.g
        g.replace(racing.RaceScene(g, '4-V', rand=random.Random(3)))
        self.drive(g.scene, BEGINNER)
        self.assertEqual((g.scene.winner, g.slot['medals']), (1, {}))

    def test_two_friends_ski_one_after_the_other(self):
        g = self.g
        g.replace(racing.RaceScene(g, '4-V', friend=True, rand=random.Random(3)))
        scene = g.scene
        self.assertIsNone(scene.race.other)
        self.drive(scene, GOOD)
        self.assertFalse(scene.ended)
        draws(g)
        wait(g, 45)
        press(g, 'A')
        self.assertIsNotNone(scene.race.other, 'blue chases red')
        self.assertEqual(scene.turn, 1)
        self.drive(scene, BEGINNER)
        self.assertTrue(scene.ended)
        self.assertEqual(scene.winner, 0, 'red was the better skier')
        self.assertGreater(scene.lead, 0)
        self.assertEqual(g.slot['medals'], {}, 'no medals among friends')
        draws(g)

    def test_blue_can_win_too(self):
        g = self.g
        g.replace(racing.RaceScene(g, '4-V', friend=True, rand=random.Random(3)))
        self.drive(g.scene, BEGINNER)
        wait(g, 45)
        press(g, 'A')
        self.drive(g.scene, GOOD)
        self.assertEqual(g.scene.winner, 1)
        self.assertLess(g.scene.lead, 0)

    def test_b_asks_and_the_race_waits(self):
        g = self.g
        g.replace(racing.RaceScene(g, '4-V'))
        wait(g, 200)
        press(g, 'B')
        self.assertTrue(g.scene.stopped)
        t = g.scene.race.me.t
        wait(g, 30)
        draws(g)
        self.assertEqual(g.scene.race.me.t, t)
        press(g, 'B')
        wait(g, 5)
        self.assertGreater(g.scene.race.me.t, t)


class Village(unittest.TestCase):
    def test_it_opens_when_the_kings_guard_of_the_north_is_beaten(self):
        s = saves.new_slot()
        self.assertFalse(campaign.is_open(s, '4-V'))
        s['cleared'] = ['4-B']
        self.assertTrue(campaign.is_open(s, '4-V'))
        self.assertIn('4-V', campaign.neighbours(s, '4-B').values())

    def test_every_village_has_a_sport_words_and_a_song(self):
        import os
        from game.audio import MUSIC
        self.assertEqual(set(village.SPOTS), set(campaign.VILLAGES))
        for spot in village.SPOTS.values():
            for words in (spot.ASK, spot.DONE, spot.WON, spot.LOST, spot.HELP):
                for line in words:
                    self.assertLessEqual(len(village.wrap(line, 54)), 4, line)
            self.assertTrue(os.path.exists(os.path.join(MUSIC, spot.SONG + '.wav')))

    def test_every_village_draws_dark_and_lit_and_every_way_in_works(self):
        g = game()
        for v in campaign.VILLAGES:
            for medals in ({}, {v: 3}):
                g.slot_i, g.slot = None, dict(saves.new_slot(), medals=medals)
                g.replace(village.VillageScene(g, v))
                wait(g, 3)
                draws(g)
            for friend in (False, True):
                g.replace(village.event_for(g, v, friend))
                wait(g, 3)
                draws(g)


class Breath(unittest.TestCase):
    def aiming(self, visit=0):
        r = skier(bi.LEG * (visit + 1) - 1.0)
        r.hits = [[True] * bi.SHOTS for _ in range(visit)]
        r.v = 5.0
        r.step()
        self.assertEqual(r.state, bi.AIM)
        r.pulse = 0.6
        return r

    def test_holding_it_steadies_the_sight_until_he_has_to_gasp(self):
        r = self.aiming()
        loose = r.sway
        r.step(hold=True)
        self.assertTrue(r.holding)
        self.assertLess(r.sway, loose * 0.5)
        for _ in range(bi.HOLD):
            r.step(hold=True)
        self.assertFalse(r.holding)
        self.assertTrue(r.gasp)
        r.pulse = 0.6           # (it sank meanwhile)
        self.assertGreater(r.sway, loose * 1.2)
        r.step(hold=True)
        self.assertFalse(r.holding, 'no holding it again in the middle of a gasp')
        for _ in range(bi.GASP + bi.HOLD * 2):
            r.step()
        self.assertEqual(r.breath, 1.0, 'it comes back')

    def test_held_only_on_the_range(self):
        r = skier()
        r.step(hold=True)
        self.assertFalse(r.holding)
        self.assertEqual(r.breath, 1.0)

    def test_the_targets_move_only_on_the_last_range(self):
        r = self.aiming(0)
        drifts = set()
        for _ in range(100):
            r.step()
            drifts.add(r.drift)
        self.assertEqual(drifts, {0.0})
        r = self.aiming(1)
        for _ in range(100):
            r.step()
            drifts.add(round(r.drift, 3))
        self.assertGreater(max(drifts) - min(drifts), bi.MOVE)
        self.assertLessEqual(max(abs(d) for d in drifts), bi.MOVE)

    def test_the_sight_is_measured_from_the_moving_target(self):
        r = self.aiming(1)
        r.pulse, r.phase = 0.0, 0.0
        r.t = 45                # the targets well to one side
        x, _ = r.sight
        r.holding = False
        self.assertAlmostEqual(x, bi.SWAY[0] * 0.25 * math.sin(1) - r.drift)


class Drafting(unittest.TestCase):
    def race(self, gap):
        race = bi.Race(random.Random(1))
        race.wait = 0
        for r in (race.me, race.other):
            r.state, r.v = bi.SKI, 3.0
        race.me.x, race.other.x = 300.0, 300.0 + gap
        race.step()
        return race

    def test_right_behind_the_hare_the_skiing_is_easier(self):
        self.assertTrue(self.race(20).me.draft)
        self.assertFalse(self.race(20).other.draft, 'not for the one in front')
        self.assertFalse(self.race(80).me.draft, 'not too far behind')
        self.assertFalse(self.race(-20).me.draft)
        self.assertTrue(self.race(-20).other.draft, 'the hare drafts behind Dag too')

    def test_a_draft_keeps_more_speed(self):
        a, b = skier(), skier()
        a.v = b.v = 3.0
        b.draft = True
        a.step()
        b.step()
        self.assertGreater(b.v, a.v)

    def test_no_draft_behind_a_friends_ghost(self):
        race = bi.Race(random.Random(1), bi.Ghost([(320.0, bi.SKI, 0, False, 0)] * 5, 999))
        race.wait = 0
        race.me.state, race.me.x = bi.SKI, 300.0
        race.other.state, race.other.x = bi.SKI, 320.0
        race.step()
        self.assertFalse(race.me.draft)


class RangeScreen(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.g.slot_i, self.g.slot = None, dict(saves.new_slot(), cleared=list(campaign.ORDER[:20]), at='4-V')

    def test_b_holds_the_breath_on_the_range_and_gives_up_elsewhere(self):
        g = self.g
        g.replace(racing.RaceScene(g, '4-V', rand=random.Random(3)))
        s = g.scene
        s.race.wait = 0
        me = s.race.me
        me.state, me.x, me.leg = bi.AIM, float(bi.LEG * 2), 2
        me.hits = [[True] * 5, []]
        c = g.controls
        c.pressed.add('B')
        c.sources['keys'].add('B')
        for _ in range(10):
            g.step()
        c.sources['keys'].discard('B')
        self.assertFalse(s.stopped)
        self.assertTrue(me.holding)
        draws(g)
        g.step()
        self.assertFalse(me.holding)
        me.state = bi.SKI
        press(g, 'B')
        self.assertTrue(s.stopped)
