"""Every world: are all levels known, and does the bot understand what each kind of level asks for?"""
import unittest

from playbot import __main__ as cli, dagsdash as D, expert, sweep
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
