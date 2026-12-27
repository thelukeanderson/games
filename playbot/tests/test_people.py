"""The human-like players: they have human limits, and what is said about them follows from what they did."""
import json
import random
import unittest
from collections import Counter
from unittest import mock

from playbot import dagsdash as D, fuzz, people, sweep
from playbot.people import TYPES, Player, Try, session

from .test_players import ground, level


def one(L, type='regular', seed=0, **more):
    p = Player(TYPES[type], seed)
    return (p, *p.attempt(L, 0, **more))


class Playing(unittest.TestCase):
    def test_everybody_finishes_an_empty_level_at_the_first_try(self):
        L = level()
        for type in TYPES:
            tries = session(L, type)
            self.assertEqual([(t.end, t.hurts) for t in tries], [('cleared', 0)], type)

    def test_the_same_player_does_the_same_again_and_the_buttons_can_be_replayed(self):
        a, b = session('1-1', 'child', 3, tries=2), session('1-1', 'child', 3, tries=2)
        self.assertEqual(a, b)
        t = a[0]
        w = D.play(D.start('1-1', **t.start), t.spans)
        self.assertEqual((w.frame, t.end == 'died'), (t.frames, not D.alive(w)))
        self.assertNotEqual(a[0].spans, session('1-1', 'child', 4, tries=1)[0].spans)

    def test_a_level_of_gaps_is_harder_for_the_clumsy(self):
        gaps = [(20, 24), (30, 34), (40, 44), (50, 54)]
        L = level(80, rows={13: ground(80, *gaps), 14: ground(80, *gaps)})
        died = {type: sum(session(L, type, n, tries=1)[0].end == 'died' for n in range(8)) for type in ('skilled', 'child')}
        self.assertLessEqual(died['skilled'], 2)
        self.assertGreaterEqual(died['child'], died['skilled'] + 3)

    def test_everybody_dies_at_a_gap_nobody_can_jump(self):
        L = level(rows={13: ground(60, (20, 34)), 14: ground(60, (20, 34))})
        tries = session(L, 'regular', tries=2)
        self.assertEqual(len(tries), 2)
        for t in tries:
            self.assertIn(t.end, ('died', 'gave up'))

    def test_they_beat_the_moose(self):
        self.assertEqual(session('1-B', 'skilled')[-1].end, 'cleared')

    def test_after_the_checkpoint_they_go_on_from_there(self):
        L = level(80, rows={12: '.' * 50 + 'h'}, checkpoint=30)
        real, seen = Player.attempt, []

        def doomed(self, L, n, checkpoint=False, **start):
            seen.append(checkpoint)
            w = D.start(L, checkpoint=checkpoint)
            w.checkpoint, w.state = n > 0, 'dying'
            return w, [], 'died'
        with mock.patch.object(Player, 'attempt', doomed):
            tries = session(L, 'regular', tries=4)
        self.assertEqual(seen, [False, False, True, True])
        self.assertEqual([t.start for t in tries], [{}, {}, {'checkpoint': True}, {'checkpoint': True}])
        self.assertIsNot(real, None)


class Limits(unittest.TestCase):
    def test_a_decision_takes_a_reaction_time_to_reach_the_fingers(self):
        L = level()
        for type in ('skilled', 'child'):
            looked = []

            def decide(self, w, r, plan, was):
                looked.append(w.frame)
                return [[D.RIGHT, 300]]
            with mock.patch.object(Player, 'decide', decide):
                _, _, spans, _ = one(L, type)
            t = TYPES[type]
            self.assertEqual(spans[0][0], 0)
            self.assertGreaterEqual(spans[0][1], looked[0] + t.react - 4 * t.jitter)

    def test_what_is_not_on_the_screen_yet_is_not_reckoned_with(self):
        L = level(90, rows={12: '.' * 8 + 'l' + '.' * 40 + 'l'})
        kinds = [e[0] for e in L.ents if e[0] == 'lemming']
        self.assertEqual(len(kinds), 2)
        p, w = Player(TYPES['regular']), D.start(L)
        people.label(w)
        p.noticed = {}
        p.look(w)
        self.assertEqual(len(p.picture(w).enemies), 1)
        self.assertEqual(len(w.enemies), 2)             # (the real world still has both)
        w = D.start(L)                                  # the next try: the one they met is remembered
        people.label(w)
        p.noticed = {}
        self.assertEqual(len(p.picture(w).enemies), 1)

    def test_what_hides_is_not_known(self):
        w = D.start('1-3')
        people.label(w)
        fox = next(e for e in w.enemies if e.type == 'fox')
        w.cam = fox.x - 100
        p = Player(TYPES['skilled'])
        p.noticed = {}
        p.look(w)
        self.assertNotIn(id(fox), p.noticed)
        fox.state = 'up'
        p.look(w)
        self.assertIn(id(fox), p.noticed)

    def test_they_know_what_a_springboard_is_for(self):
        w = D.start('5-4')
        while w.storey < 3:
            w.change_storey(1)
        w.enemies, w.P.x, w.P.y = [], 2 * D.T, 14 * D.T - w.P.h
        D.play(w, [[0, 3]])
        top = w.P.y
        for n in range(20):
            v = D.twin(w)
            plan = Player.off_the_board(w, w.springs[0], random.Random(n), 0)
            self.assertTrue(plan)
            high = []
            D.play(v, plan[:-1], lambda v: high.append(v.P.y))
            self.assertLess(min(high), top - 6 * D.T)       # far higher than he can jump
        self.assertEqual((w.P.y, w.frame), (top, D.twin(w).frame))

    def test_a_skilled_player_finds_the_way_up_the_tower(self):
        self.assertEqual(session('5-4', 'skilled', 4, tries=1)[0].end, 'cleared')

    def test_fingers_are_off_by_a_little_and_practice_helps(self):
        plan = [[D.RIGHT, 20], [D.RIGHT | D.JUMP, 15], [D.RIGHT, 100]]
        self.assertEqual(Player.fumbled(plan, random.Random(1), 0, [0] * 5), [0] * 5 + fuzz.frames(plan))
        for n in range(50):
            got = fuzz.squeezed(Player.fumbled(plan, random.Random(n), 5, [0] * 28))
            self.assertEqual([m for m, _ in got if m], [m for m, _ in plan])        # nothing they meant to press is lost
        p, w = Player(TYPES['child']), D.start(level())
        before = p.clumsy(w)
        p.deaths = [D.column(w), D.column(w) + 3, 50]
        self.assertAlmostEqual(p.clumsy(w), before * people.PRACTICE ** 2)

    def test_a_crash_is_reported_with_the_buttons_that_did_it(self):
        real = D.World.step

        def step(w, *a):
            if w.P.x > 20 * D.T:
                raise KeyError('oops')
            return real(w, *a)
        with mock.patch.object(D.World, 'step', step):
            broken = []
            L = level()
            tries = session(L, 'regular', tries=1, mishaps=broken)
            self.assertEqual((tries[0].end, broken[0].kind), ('broken', 'crash'))
            with self.assertRaises(KeyError):
                D.play(D.start(L), broken[0].spans)


def tried(end, column=0, why='', start=None, **more):
    return Try(**dict(dict(end=end, column=column, why=why, frames=100, hurts=0, start=start or {}, spans=[[2, 100]]), **more))


class Saying(unittest.TestCase):
    def sweep(self, *levels, **crowds):
        s = sweep.Sweep(list(levels))
        for lid in levels:
            for type in TYPES:
                s.people[lid, type] = crowds.get(type, [[tried('cleared', hurts=1)]] * 12)
        return s

    def kinds(self, s):
        return Counter(f['kind'] for f in sweep.people_say(s))

    def test_a_place_where_many_die_is_named_once_and_shown(self):
        s = self.sweep('1-1', regular=[[tried('died', 70 + n % 3, 'fell'), tried('cleared')] for n in range(24)])
        found = [f for f in sweep.people_say(s) if f['kind'] == 'hot']
        self.assertEqual([(f['column'], f['type']) for f in found], [(71, 'too hard')])
        self.assertIn('regular 24 of 48', found[0]['what'])
        self.assertIn('by falling', found[0]['what'])
        self.assertTrue(found[0]['replay']['spans'])

    def test_a_fight_is_one_comment_wherever_in_the_arena_they_die(self):
        s = self.sweep('10-B', regular=[[tried('died', 36 + 17 * (n % 2), 'hit')] * 4 + [tried('cleared', 40)] for n in range(24)])
        (f,) = [f for f in sweep.people_say(s) if f['kind'] == 'hot']
        self.assertIn('regular 96 of 120', f['what'])
        self.assertIn('lose to the giant', f['title'])
        s = self.sweep('10-B', regular=[[tried('died', 40, 'hit'), tried('cleared', 40)]] * 12 + [[tried('cleared', 40)]] * 12)
        self.assertEqual(self.kinds(s)['hot'], 0)           # a third of the tries is no more than a giant may take

    def test_a_place_only_beginners_die_at_is_called_that(self):
        s = self.sweep('1-1', beginner=[[tried('died', 70, 'hit'), tried('cleared')]] * 12)
        self.assertEqual([f['type'] for f in sweep.people_say(s) if f['kind'] == 'hot'], ['hard for beginners'])

    def test_a_few_unlucky_ones_are_no_trouble_spot(self):
        s = self.sweep('1-1', regular=[[tried('died', 70, 'hit'), tried('cleared')]] * 2 + [[tried('cleared')]] * 10)
        self.assertEqual(self.kinds(s)['hot'], 0)

    def test_only_those_who_came_by_count(self):
        L = D.level_mod.load('1-1')
        late = {'checkpoint': True}
        crowd = [[tried('died', 20), tried('died', 70), tried('died', 180, start=late), tried('cleared', start=late)]]
        came, died = sweep.came_by(crowd, '1-1', 70)
        self.assertGreater(L.checkpoint, 70)
        self.assertEqual((came, len(died)), (1, 1))

    def test_a_level_beginners_do_not_finish_and_one_that_is_no_trouble(self):
        lost = [[tried('died', n, 'hit') for n in range(20, 120, 10)]] * 12
        self.assertEqual(self.kinds(self.sweep('1-1', beginner=lost))['unfinished'], 1)
        easy = [[tried('cleared')]] * 12
        got = self.kinds(self.sweep('1-1', beginner=easy, child=easy))
        self.assertEqual((got['unfinished'], got['no-trouble']), (0, 1))

    def test_a_big_step_from_one_level_to_the_next(self):
        s = self.sweep('1-1', '1-2')
        self.assertEqual(self.kinds(s)['curve'], 0)
        for type in ('regular', 'beginner'):
            s.people['1-2', type] = [[tried('died', 10 + 30 * n % 170, 'hit') for n in range(3)] + [tried('cleared')]] * 12
        self.assertEqual(self.kinds(s)['curve'], 1)
        del s.people['1-1', 'regular']
        self.assertEqual(self.kinds(s)['curve'], 0)         # with nothing to compare it with, nothing is said

    def test_where_they_are_at_a_loss_is_said(self):
        s = self.sweep('1-1', skilled=[[tried('gave up', 101)]] * 4)
        self.assertEqual(self.kinds(s)['stuck'], 1)

    def test_players_at_a_loss_do_not_make_a_level_too_hard(self):
        s = self.sweep('5-4', regular=[[tried('gave up', 7)] * 10] * 24)
        got = self.kinds(s)
        self.assertEqual((got['at-a-loss'], got['unfinished']), (1, 0))

    def test_nor_a_big_step_up(self):
        s = self.sweep('5-3', '5-4')
        s.people['5-4', 'beginner'] = [[tried('died', 20 + 30 * n % 80, 'hit') for n in range(10)]] * 12
        self.assertEqual(self.kinds(s)['curve'], 1)
        s.people['5-4', 'beginner'] = [[tried('gave up', 7)] * 10] * 12
        self.assertEqual(self.kinds(s)['curve'], 0)

    def test_a_late_world_may_be_harder_than_the_first(self):
        half = [[tried('died', 20 + 15 * n, 'hit') for n in range(10)]] * 12 + [[tried('cleared', hurts=1)]] * 12
        self.assertEqual(self.kinds(self.sweep('1-1', beginner=half))['unfinished'], 1)
        self.assertEqual(self.kinds(self.sweep('5-1', beginner=half))['unfinished'], 0)
        self.assertEqual(self.kinds(self.sweep('5-1', regular=half[:16]))['unfinished'], 1)

    def test_only_the_worst_places_of_a_level_are_named(self):
        crowd = [[tried('died', col, 'hit') for col in (30, 60, 90, 120, 150)] + [tried('cleared')]] * 24
        found = [f for f in sweep.people_say(self.sweep('1-1', regular=crowd)) if f['kind'] == 'hot']
        self.assertEqual(len(found), sweep.SPOTS)
        self.assertIn('1 more place like it', found[0]['what'])

    def test_the_table_has_a_line_for_every_level_and_keeps_those_not_played_now(self):
        s = self.sweep('1-1', '5-4')
        for lid in s.levels:
            s.solved[lid, 'flag', 'small'] = {'ok': False, 'frames': 60}
        s.speed['1-1'] = (1.0, 2.5, 30)
        known = json.loads(json.dumps(sweep.facts(s, 'abc')))
        text = sweep.summary(dict(known, **{'2-1': dict(known['1-1'], commit='old')}))
        self.assertEqual([line.split()[1] for line in text.split('\n') if line.startswith('| ') and '-' in line.split()[1]], ['1-1', '2-1', '5-4'])
        self.assertEqual(text.count('100% (1.0)'), 12)
        self.assertIn('2.5 ms', text)
        self.assertIn('abc, old', text)
        self.assertIn('guesses', text)

    def known(self, **tries):
        """What is known when every level of world n took n's number of tries."""
        return {lid: {'people': {type: [.5, .9, n] for type in TYPES}, 'lost': []} for num, n in tries.items() for w in D.campaign.ALL_WORLDS if w.num == int(num[1:])
                for lid in w.levels + ([w.boss] if w.boss else [])}

    def test_worlds_are_compared_by_how_hard_they_are_meant_to_be(self):
        def said(**tries):
            return [(f['level'], f['type']) for f in sweep.worlds_say(self.known(**tries))]
        self.assertEqual(said(w1=2, w2=3, w3=4), [])
        self.assertEqual(said(w1=4, w2=2.5), [('2-1', 'too easy')])
        self.assertEqual(said(w1=2, w2=6), [('2-1', 'too hard')])
        self.assertEqual(said(w2=3, w7=3.5, w5=6, w4=5), [])        # 7 lies between 2 and 4
        self.assertEqual(said(w1=4), [])

    def test_a_world_is_only_judged_whole_and_without_levels_they_lost_the_way_in(self):
        known = self.known(w1=2, w2=6)
        for lid in ('2-1', '2-2'):
            known[lid]['lost'] = ['regular', 'beginner']
        self.assertEqual(sweep.climb(known), {1: 2, 2: 6})
        del known['2-3']
        self.assertEqual((sweep.climb(known), sweep.worlds_say(known)), ({1: 2}, []))

    def test_a_slow_place_is_named_and_a_quick_one_is_not(self):
        s = self.sweep('1-1', '1-2')
        s.speed = {'1-1': (1.0, sweep.SLOW - 1, 30), '1-2': (2.0, sweep.SLOW + 1, 40)}
        self.assertEqual([(f['level'], f['column']) for f in sweep.stopwatch_says(s)], [('1-2', 40)])
        ms, worst, _ = sweep.speed('1-1', [[D.RIGHT, 120]], {})
        self.assertGreaterEqual(worst, ms)
        self.assertGreater(ms, 0)


if __name__ == '__main__':
    unittest.main()
