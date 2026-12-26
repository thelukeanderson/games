"""The restless walls: they lift, block, shove and squeeze, but never shut Dag in."""
import unittest

from tests.helpers import T, critter, flat_level, game, inp, run, stand, world
from game import level as level_mod, levelcheck, saves, scenes, walls
from game.level import LevelError
from game.world import World

HIGH = walls.REST + walls.MOVE          # frames into the round when a wall has got to its second row


def hall(line, col=10, size=0, **kw):
    w = world(flat_level(extra=f'wall = {line}\n', checkpoint=40, **kw))      # (a checkpoint makes him big)
    stand(w, col, size)
    return w, w.walls[0]


class Rising(unittest.TestCase):
    def test_it_lifts_him_and_sets_him_down_again(self):
        w, wall = hall('20 up 13 6', 20)
        top = 99 * T
        for _ in range(walls.ROUND):
            w.step(inp())
            self.assertLessEqual(abs(w.P.y + w.P.h - wall.y), 1)
            self.assertTrue(w.P.on)
            top = min(top, wall.y)
        self.assertEqual((top, wall.y, w.state), (6 * T, 13 * T, 'play'))

    def test_he_can_jump_off_the_top(self):
        w, wall = hall('20 up 13 6', 20)
        run(w, HIGH + 5)
        w.step(inp(jump=True, jump_pressed=True))
        run(w, 5, jump=True)
        self.assertLess(w.P.y + w.P.h, wall.y - 10)

    def test_its_side_stops_him_from_either_way(self):
        for col, way in ((16, 'right'), (25, 'left')):
            w, wall = hall(f'20 up 13 6 {HIGH}', col)
            run(w, 90, **{way: True, 'run': True})
            self.assertFalse(w.P.overlaps(wall))
            self.assertAlmostEqual(w.P.x, 20 * T - w.P.w if way == 'right' else 22 * T, delta=1)

    def test_an_enemy_turns_round_at_it(self):
        w, wall = hall(f'20 up 13 6 {HIGH}', 5)
        e = critter(23 * T, 13 * T - 14)
        w.enemies.append(e)
        run(w, 60)
        self.assertGreaterEqual(e.x, 22 * T)
        self.assertGreater(e.vx, 0)


class Falling(unittest.TestCase):
    def test_it_hurts_whoever_it_comes_down_on_and_puts_him_out_at_the_side(self):
        for size, state in ((1, 'play'), (0, 'dying')):
            w, wall = hall('20 down 4 13', 20, size)
            run(w, HIGH + 5)
            self.assertEqual(w.state, state)
            if size:
                self.assertEqual(w.P.size, 0)
                self.assertFalse(w.P.overlaps(wall))

    def test_it_passes_him_by_while_nothing_can_hurt_him(self):
        w, wall = hall('20 down 4 13', 20)
        w.P.inv = 9999
        run(w, HIGH + 5)
        self.assertEqual(w.state, 'play')
        self.assertFalse(w.P.overlaps(wall))

    def test_one_that_is_down_is_only_a_wall_and_one_that_is_up_lets_him_through(self):
        w, wall = hall(f'20 down 4 13 {HIGH}', 16)
        run(w, 70, right=True)
        self.assertEqual(w.state, 'play')
        self.assertLessEqual(w.P.x + w.P.w, 20 * T)
        w, wall = hall('20 down 4 13', 18)
        run(w, 60, right=True, run=True)
        self.assertGreater(w.P.x, 22 * T)

    def test_a_jump_into_its_foot_is_a_bump_on_the_head(self):
        w, wall = hall('20 down 10 13', 20)
        for _ in range(40):
            w.step(inp(jump=True, jump_pressed=w.P.on))
            self.assertGreaterEqual(w.P.y, 10 * T - 1)
        self.assertEqual(w.state, 'play')

    def test_it_flattens_enemies_too(self):
        w, wall = hall('20 down 4 13', 5)
        e = critter(20 * T, 13 * T - 14)
        e.on, e.vx = True, 0.0
        w.enemies.append(e)
        for _ in range(HIGH):
            w.step(inp())
            if e.state == 'flip':
                break
            e.x, e.vx = 20 * T + 2, 0.0
        self.assertEqual(e.state, 'flip')


class Rules(unittest.TestCase):
    def test_it_shakes_before_it_moves_and_only_then(self):
        w, wall = hall('20 up 13 6', 5)
        for t in range(walls.ROUND):
            soon = any(walls.edge(wall, t) != walls.edge(wall, t + n) for n in range(1, walls.SHAKE + 2))
            still = walls.edge(wall, t) == walls.edge(wall, t + 1)
            wall.t = t
            if w.shaking(wall):
                self.assertTrue(soon and still or t % HIGH == walls.REST - 1, t)

    def test_lines_that_make_no_sense_are_refused(self):
        for line in ('20 up 13', '20 left 13 6', '20 up 14 6', 'x up 13 6', '20 up 13 6 z', '59 up 13 6'):
            with self.assertRaises(LevelError, msg=line):
                flat_level(extra=f'wall = {line}\n')

    def test_the_checker_wants_room_round_them(self):
        def told(line, **rows):
            L = flat_level(extra=line, rows={int(k[1:]): v for k, v in rows.items()})
            return [p for p in levelcheck.problems(L) if p.startswith('the wall')]
        self.assertEqual(told('wall = 20 up 13 6\nwall = 30 down 4 13\n'), [])
        for bad, rows in (('wall = 20 up 13 6\nwall = 22 up 13 6\n', {}), ('wall = 20 up 9 6\n', {}), ('wall = 20 down 11 13\n', {}),
                          ('wall = 20 up 13 6\n', dict(r4='.' * 20 + 'S')), ('wall = 20 up 13 6\n', dict(r12='.' * 23 + 'S'))):
            self.assertTrue(told(bad, **rows), (bad, rows))


class Crypt(unittest.TestCase):
    def setUp(self):
        self.L = level_mod.load('8-5')

    def test_the_wall_is_the_only_way_over_the_tomb_and_a_door_the_only_way_on(self):
        self.assertEqual(levelcheck.problems(self.L), [])
        for spoil in (lambda L: L.walls.remove(next(x for x in L.walls if x[0] == 48)), lambda L: L.doors.pop(110)):
            L = level_mod.load('8-5')
            spoil(L)
            self.assertFalse(levelcheck.reaches_goal(L))

    def test_he_really_gets_over_the_tomb(self):
        for size in (0, 1):
            w = World(self.L)
            w.enemies = []
            stand(w, 48, size)
            w.snap_camera()
            lifted = next(x for x in w.walls if x.x == 48 * T)
            for _ in range(walls.ROUND):
                w.step(inp())
                if lifted.y == 5 * T:
                    break
            while w.P.x + w.P.w < 50 * T - 4:
                w.step(inp(right=True, run=True))
            w.step(inp(right=True, run=True, jump=True, jump_pressed=True))
            run(w, 120, right=True, run=True, jump=True)
            self.assertGreater(w.P.x, 58 * T, size)
            self.assertEqual(w.state, 'play')

    def test_walls_wait_while_he_is_in_a_doorway(self):
        w = World(self.L)
        stand(w, 110)
        w.step(inp())
        w.step(inp(up=True))
        self.assertEqual(w.trans, 'dark')
        t = w.walls[0].t
        run(w, 10)
        self.assertEqual(w.walls[0].t, t)

    def test_it_draws(self):
        g = game()
        g.slot = saves.new_slot()
        s = scenes.PlayScene(g, self.L)
        for t in (0, 90, 120, 200):
            for wall in s.world.walls:
                wall.t = t
            s.world.update_walls()
            s.draw(g.screen)


if __name__ == '__main__':
    unittest.main()
