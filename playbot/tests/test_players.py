"""The players: do they finish what can be finished, and see what is wrong with a broken level?"""
import hashlib
import os
import subprocess
import tempfile
import unittest
from collections import Counter
from unittest import mock

from playbot import checks, dagsdash as D, expert, fuzz, monkey, shots, sweep


def level(width=60, rows=None, id='T-1', **settings):
    """Flat ground with a flag near the end; `rows` replaces rows of the map."""
    grid = ['.' * width for _ in range(13)] + ['G' * width] * 2
    for y, s in (rows or {}).items():
        grid[y] = s.ljust(width, '.')[:width]
    flag = width - 12
    grid[12] = grid[12][:flag] + 'S' + grid[12][flag + 1:]
    head = dict({'name': 'T-1', 'theme': 'meadow', 'time': 300, 'start': 3, 'flag': flag, 'hut': flag + 4}, **settings)
    return D.level_mod.parse('\n'.join(f'{k} = {v}' for k, v in head.items()) + '\n[map]\n' + '\n'.join(grid), id)


def ground(width, *gaps):
    return ''.join('.' if any(a <= x < b for a, b in gaps) else 'G' for x in range(width))


class Expert(unittest.TestCase):
    def test_it_runs_to_the_flag_and_the_same_buttons_do_it_again(self):
        got, log = expert.solve('1-1')
        self.assertTrue(got.ok, log)
        w = D.play(D.start('1-1'), got.spans)
        self.assertEqual(w.state, 'flag')
        self.assertEqual((w.frame, w.level_score, w.hits), (got.w.frame, got.w.level_score, []))
        self.assertEqual(D.see_out(w), 'cleared')
        self.assertEqual(expert.solve('1-1')[0].spans, got.spans)

    def test_it_jumps_a_gap_that_can_be_jumped_and_not_one_that_cannot(self):
        ok, too_wide = (level(rows={13: ground(60, g), 14: ground(60, g)}) for g in ((20, 25), (20, 34)))
        self.assertTrue(expert.solve(ok)[0].ok)
        got, _ = expert.solve(too_wide, budget=400)
        self.assertFalse(got.ok)
        self.assertTrue(got.spans)
        w = D.play(D.start(too_wide), got.spans)       # how it got to its furthest can be played again
        self.assertEqual(D.column(w), D.column(got.w))
        self.assertTrue(10 < D.column(w) <= 34 and not D.finished(w))

    def test_a_whole_tour_can_be_played_again_errand_after_errand(self):
        got, _ = expert.solve('1-1', 'mittens')
        w = D.play(D.start('1-1'), got.spans)
        self.assertEqual((w.frame, w.mittens_found, w.state), (got.w.frame, {0, 1, 2}, 'flag'))

    def test_a_mitten_out_of_reach_is_missed_but_the_flag_is_not(self):
        L = level(rows={2: '.' * 20 + '*', 10: '.' * 30 + '*'})
        got, log = expert.solve(L, 'mittens', budget=300)
        self.assertEqual([(n, ok) for n, _, ok in log], [('mitten 1', False), ('mitten 2', True), ('flag', True)])

    def test_it_beats_the_moose(self):
        got, _ = expert.solve('1-B')
        self.assertTrue(got.ok)
        self.assertEqual(D.see_out(got.w), 'cleared')

    def test_it_finds_the_hidden_flag_in_the_sky(self):
        got, _ = expert.solve('1-3', 'secret')
        self.assertTrue(got.ok)
        self.assertEqual(D.see_out(got.w), 'secret')

    def test_a_copy_is_a_world_of_its_own(self):
        w = D.start('1-2')
        v = D.twin(w)
        D.play(v, [[D.RIGHT | D.RUN, 200]])
        v.rows[13][5] = '.'
        self.assertEqual((w.frame, w.rows[13][5]), (0, 'G'))
        self.assertIs(v.L, w.L)


class Careless(unittest.TestCase):
    def test_an_empty_level_is_called_quiet_and_one_full_of_hedgehogs_is_not(self):
        L = level(90)
        run = expert.solve(L)[0].spans
        self.assertEqual(len(sweep.stretches(fuzz.danger(L, run, tries=6))), 1)
        L = level(90, rows={12: '.' * 12 + '...hh' * 12})
        run = expert.solve(L)[0].spans
        self.assertEqual(sweep.stretches(fuzz.danger(L, run, tries=6)), [])

    def test_a_giants_arena_is_not_called_quiet(self):
        for lid, kinds in (('1-1', ['quiet']), ('1-B', [])):
            s = sweep.Sweep([lid])
            s.solved[lid, 'flag', 'small'] = {'spans': [[2, 9]], 'start': {}}
            s.danger[lid] = [fuzz.Place('main', n, n, 24, {}, {}) for n in range(3, 50)]
            with self.subTest(lid):
                self.assertEqual([f['kind'] for f in sweep.careless_say(s)], kinds)

    def test_a_wide_gap_is_a_hot_spot_where_it_is(self):
        L = level(80, rows={13: ground(80, (40, 45)), 14: ground(80, (40, 45))})
        spots = sweep.hot_spots(fuzz.danger(L, expert.solve(L)[0].spans, tries=24))
        for col, _, why, *_ in spots:
            self.assertTrue(38 <= col <= 46 and why == 'fell', spots)

    def test_the_share_is_of_those_who_came_by_and_there_are_buttons_to_see_it(self):
        def places(*ns):
            return [fuzz.Place('main', c, c * 6, 96, {(at, 'hit'): n}, {(at, 'hit'): [[2, c]]}) for c, at, n in ns]
        got = sweep.hot_spots(places((26, 40, 90), (32, 40, 90), (38, 40, 90)))
        self.assertEqual([(c, round(share, 2), why, how) for c, share, why, _, how in got], [(40, .94, 'hit', [[2, 26]])])
        # somebody who starts beyond the spot has not come by it
        self.assertEqual(sweep.hot_spots(places((26, 40, 48), (32, 40, 48), (38, 40, 48), (41, 42, 96))), [])

    def test_the_buttons_of_a_careless_player_end_in_harm(self):
        run = expert.solve('1-4')[0].spans
        found = sweep.hot_spots(fuzz.danger('1-4', fuzz.cut(run, 750), tries=96))
        self.assertTrue(found)
        for col, _, _, p, how in found:
            w = D.play(D.start('1-4'), fuzz.cut(run, p.frame) + how)
            self.assertTrue(w.hits and abs(w.hits[-1][2] - col) <= 2, (col, w.hits))


class Chaos(unittest.TestCase):
    def kinds(self, L, spans=(), **more):
        return {m.kind for m in fuzz.chaos(L, spans, **more)[0]}

    def test_nothing_is_wrong_with_a_plain_level_for_one_or_two(self):
        for guest in (False, True):
            self.assertEqual(self.kinds(level(), tries=8, guest=guest), set())

    def test_a_pit_with_no_way_out_is_a_dead_end(self):
        L = level(rows={y: '.' * 8 + 'S' for y in range(2, 13)})
        with mock.patch.object(fuzz, 'PATIENCE', ((300, 8, 4),)):
            self.assertIn('dead-end', self.kinds(L, tries=3, length=200))

    def test_a_crash_in_the_rules_is_caught_with_the_buttons_that_did_it(self):
        def bump(w, *a, **k):
            raise KeyError('oops')
        with mock.patch.object(D.World, 'bump_tile', bump):
            L = level(rows={9: 'B' * 40})
            found, _ = fuzz.chaos(L, (), tries=4)
            self.assertTrue(found and found[0].kind == 'crash' and 'bump' in found[0].text, found)
            with self.assertRaises(KeyError):
                D.play(D.start(L), found[0].spans)

    def test_a_crash_never_ends_the_search_or_the_report(self):
        real = D.World.bump_tile

        def bump(w, tx, *a, **k):
            if tx > 14:
                raise KeyError('oops')
            return real(w, tx, *a, **k)
        with mock.patch.object(D.World, 'bump_tile', bump):
            L, broken = level(rows={9: '.' * 12 + 'B' * 12}), []
            got, _ = expert.solve(L, mishaps=broken)
            self.assertTrue(got.ok and broken)
            fuzz.danger(L, got.spans, tries=6, mishaps=broken)
            for m in (broken[0], broken[-1]):
                self.assertEqual(m.sig.split(':')[1], 'bump')
                with self.assertRaises(KeyError):
                    D.play(D.start(L), m.spans)
            self.assertTrue(shots.strip(D.start(L), broken[-1].spans, os.path.join(tempfile.mkdtemp(), 'x.png'), sum(n for _, n in broken[-1].spans)))

    def test_a_crash_on_the_way_home_can_be_played_again(self):
        L = level()
        run = expert.solve(L)[0].spans
        with mock.patch.object(D.World, 'walk_home', side_effect=ZeroDivisionError('home')), mock.patch.object(fuzz, 'anything', lambda r: [D.RIGHT | D.RUN | r.choice((0, D.JUMP)), 15]):
            found, _ = fuzz.chaos(L, run, tries=2)
            self.assertEqual({m.kind for m in found}, {'crash'})
            with self.assertRaises(ZeroDivisionError):
                D.play(D.start(L), found[0].spans)

    def test_the_checks_see_what_they_are_for(self):
        def broken(**put):
            w = D.start(level())
            for k, v in put.items():
                setattr(w.P, k, v)
            for _ in range(200):
                checks.look(w)
        for kind, put in (('buried', {'y': 13 * D.T + 1}), ('off-the-map', {'x': -80}), ('not-a-number', {'vx': float('nan')}), ('odd-size', {'size': 7})):
            with self.assertRaises(checks.Trouble) as got:
                broken(**put)
            self.assertEqual(got.exception.kind, kind)
        broken()


class Monkey(unittest.TestCase):
    def test_it_wanders_about_and_a_broken_screen_is_reported(self):
        os.environ['DAGSDASH_DATA'] = os.path.join(os.environ['DAGSDASH_DATA'], 'playbot-monkey-test')
        out, seen, n = monkey.play(1, 1500)
        self.assertEqual((out, n), ([], 1500))
        self.assertGreater(len(seen), 2)
        from game import scenes
        with mock.patch.object(scenes.SlotScene, 'update', side_effect=ZeroDivisionError('menu')):
            out, _, _ = monkey.play(1, 3000)
        self.assertEqual({(k, s) for k, _, _, s, *_ in out}, {('crash', 'SlotScene')})

    def test_a_round_goes_the_same_by_itself_as_after_others(self):
        os.environ['DAGSDASH_DATA'] = os.path.join(os.environ['DAGSDASH_DATA'], 'playbot-monkey-test')
        alone, after = Counter(), Counter()
        n = monkey.one_round(3, 1, 1500, seen=alone)
        monkey.one_round(3, 0, 1500)
        self.assertEqual(monkey.one_round(3, 1, 1500, seen=after), n)
        self.assertEqual(alone, after)

    def test_it_never_clears_away_anybody_elses_saves(self):
        with mock.patch('game.paths.data_dir', return_value='/home/somebody/dagsdash'), mock.patch('shutil.rmtree') as rm:
            self.assertRaises(AssertionError, monkey.fresh)
            rm.assert_not_called()


class Untouched(unittest.TestCase):
    def test_the_bots_change_nothing_in_the_game(self):
        def state():
            out = subprocess.run(['git', '-C', D.GAME, 'status', '--porcelain', '.'], capture_output=True, text=True).stdout
            return hashlib.sha1(out.encode()).hexdigest()
        before = state()
        fuzz.chaos('1-1', [[D.RIGHT, 60]], tries=2)
        self.assertEqual(state(), before)


if __name__ == '__main__':
    unittest.main()
