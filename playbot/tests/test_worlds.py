"""Every world: are all levels known, and does the bot understand what each kind of level asks for?"""
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from playbot import __main__ as cli, dagsdash as D, expert, feedback, sweep
from playbot.tests.test_players import ground, level


class Worlds(unittest.TestCase):
    def test_every_level_of_the_game_is_played(self):
        known = [lid for world in D.WORLDS.values() for lid in world]
        self.assertEqual(sorted(known), sorted(D.campaign.LEVELS))
        self.assertEqual(len(known), len(set(known)))
        for lid in known:
            self.assertIn(D.danger(lid), sweep.DEADLY)
            self.assertIn(D.danger(lid), sweep.FINISH)

    def test_a_tower_counts_its_floors(self):
        w = D.start('5-4')
        n = w.whole.len
        self.assertEqual(D.column(w), round(w.P.x / D.T))
        self.assertEqual(D.place('5-4', 3 * n + 7), 'floor 4, column 7')
        self.assertEqual(D.place('1-1', 47), 'column 47')

    def test_a_copy_plays_on_alike_and_leaves_the_first_alone(self):
        for lid in ('5-4', '7-2', '8-5', '10-1'):
            w = D.start(lid)
            D.play(w, [[D.RIGHT, 60]])
            at, v = (w.frame, w.P.x, w.P.y), D.twin(w)
            D.play(v, [[D.RIGHT | D.JUMP, 40]])
            self.assertEqual((w.frame, w.P.x, w.P.y), at)
            D.play(w, [[D.RIGHT | D.JUMP, 40]])
            self.assertEqual((w.frame, w.P.x, w.P.y), (v.frame, v.P.x, v.P.y))

    def test_the_levels_can_be_asked_for_by_world(self):
        asked = []
        real, cli.update = cli.update, lambda levels, dry=False: asked.append(levels)
        try:
            cli.main(['world3', '1-2', '--dry'])
            cli.main(['--dry'])
        finally:
            cli.update = real
        self.assertEqual(asked[:2], [D.WORLDS['3'], ['1-2']])
        self.assertEqual(sorted(sum(asked[2:], [])), sorted(D.campaign.LEVELS))


class Changed(unittest.TestCase):
    def test_only_levels_whose_map_was_changed_are_played_again(self):
        with tempfile.TemporaryDirectory() as home:
            def git(*a):
                return subprocess.run(['git', '-C', home, '-c', 'user.name=t', '-c', 'user.email=t@example.com', *a], capture_output=True, text=True, check=True).stdout.strip()

            def put(path, text):
                path = os.path.join(home, 'dags_dash', path)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'w') as f:
                    f.write(text)
            git('init', '-q')
            for lid in ('1-1', '1-2', '1-3', '1-4'):
                put(f'levels/{lid}.txt', 'a map')
            put('game/world.py', 'rules')
            git('add', '-A')
            git('commit', '-qm', 'one')
            now = git('log', '-1', '--format=%h')
            known = {'1-1': {'commit': now}, '1-2': {'commit': now}, '1-3': {'commit': now + ' (with changes)'}}
            put('levels/1-2.txt', 'another map')
            with mock.patch.object(cli, 'HERE', os.path.join(home, 'playbot')), mock.patch('builtins.print') as said:
                self.assertEqual(cli.changed(known, ['1-1', '1-2', '1-3', '1-4']), ['1-2', '1-3', '1-4'])
                said.assert_not_called()
                put('game/world.py', 'other rules')
                self.assertEqual(cli.changed(known, ['1-1']), [])
                said.assert_called_once()

    def test_tidy_plays_nothing_and_keeps_comments_and_decisions(self):
        with tempfile.TemporaryDirectory() as home:
            file = os.path.join(home, 'dags_dash.md')
            f = sweep.comment('hot', 'too hard', '1-1', 40, 50, 'A spot', 'Ouch.', 'Look.', 'the bot')
            with open(file, 'w') as out:
                out.write(feedback.write(feedback.merge([], [f], 'aaa', lambda c: True), 'head').replace(feedback.ASK + '\n', feedback.ASK + ' do it\n'))
            with mock.patch.multiple(cli, OUT=home, FILE=file, LEVELS=os.path.join(home, 'l.json'), NOTES=os.path.join(home, 'n.json')), \
                    mock.patch.object(sweep, 'run', side_effect=AssertionError('it played')), mock.patch('builtins.print'):
                cli.main(['tidy'])
            with open(file) as got:
                (c,) = feedback.read(got.read())
            self.assertEqual((c.decision, feedback.GONE in c.body, 'aaa' in c.body), ('do it', False, True))


class Routes(unittest.TestCase):
    def test_a_jump_needs_room(self):
        wall = {y: '.' * 20 + 'S' for y in range(6, 13)}
        L = level(rows=wall)
        clear = expert.clears(L)
        self.assertTrue(clear(18, 12, 22, 12, 5))           # over it
        self.assertFalse(clear(18, 12, 22, 12, 6))          # not through it
        roofed = expert.clears(level(rows={**wall, 5: '.' * 16 + 'S' * 9}))
        self.assertFalse(roofed(18, 12, 22, 12, 4))

    def test_the_other_side_of_a_wall_is_not_near(self):
        # a chamber with a dead end: the ground beyond its wall is a step away, but not for him
        L = level(rows={9: '.' * 12 + 'S' * 9, 10: '.' * 20 + 'S', 11: '.' * 20 + 'S', 12: '.' * 20 + 'S'})
        far = expert.to_flag(L).far
        w = D.start(L)
        D.play(w, [[0, 5]])
        out = far(w)
        w.P.x = 19 * D.T - 2
        D.play(w, [[0, 2]])
        self.assertGreater(far(w), out - 8 * D.T / D.RUN_SPEED)

    def test_a_wall_of_bricks_is_broken_with_a_shell(self):
        got, log = expert.solve('2-2', 'secret')
        self.assertEqual([(name, ok) for name, _, ok in log], [('down the hatch', True), ('a shell through the wall', True), ('secret flag', True)])
        self.assertEqual(D.see_out(D.play(D.start('2-2'), got.spans)), 'secret')
        self.assertEqual(expert.through_the_wall(D.level_mod.load('3-1').room), [])

    def test_towers_water_doors_and_dough_are_finished(self):
        for lid in ('5-4', '2-S', '8-4', '7-2'):
            with self.subTest(lid):
                got, _ = expert.solve(lid)
                self.assertTrue(got.ok)
                w = D.start(lid)
                D.play(w, got.spans)
                self.assertEqual(D.see_out(w), 'cleared')


if __name__ == '__main__':
    unittest.main()
