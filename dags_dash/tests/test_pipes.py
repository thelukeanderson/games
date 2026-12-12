"""Hollow-log pipes: Down on one takes Dag through to the other (as in the Forest Troll's arena)."""
import unittest

import pygame

from tests.helpers import T, flat_level, game, inp, stand, world
from tests.test_bosses import enter_arena
from game import level as level_mod, levelcheck
from game.assets import Assets
from game.consts import H, W
from game.render import Renderer
from game.world import World

PIPES = {11: '.' * 5 + 'EE' + '.' * 30 + 'EE', 12: '.' * 5 + 'JJ' + '.' * 30 + 'JJ'}


def on_pipe(w, tx):
    """Dag standing on the pipe whose left column is tx."""
    P = w.P
    P.x, P.y, P.vy, P.on = tx * T + T - P.w / 2, 11 * T - P.h, 0, True
    return P


def go_through(w, frames=120):
    w.step(inp(down=True))
    for _ in range(frames):
        if not w.trans:
            break
        w.step(inp())


class Pipes(unittest.TestCase):
    def test_down_on_one_pipe_comes_out_of_the_other(self):
        w = world(flat_level(rows=dict(PIPES)))
        P = on_pipe(w, 5)
        w.step(inp(down=True))
        self.assertEqual(w.trans, 'pipe')
        self.assertIn(('sfx', 'hatch'), w.take_events())
        go_through(w)
        self.assertIsNone(w.trans)
        self.assertAlmostEqual(P.x + P.w / 2, 38 * T)
        self.assertAlmostEqual(P.y + P.h, 11 * T)
        self.assertTrue(P.on)
        self.assertGreater(P.inv, 0, 'a moment to get his bearings')
        # and back again
        go_through(w)
        self.assertAlmostEqual(P.x + P.w / 2, 6 * T)

    def test_the_trip_takes_a_moment_and_he_sinks_then_rises(self):
        w = world(flat_level(rows=dict(PIPES)))
        P = on_pipe(w, 5)
        w.step(inp(down=True))
        ys = []
        for _ in range(200):
            if not w.trans:
                break
            w.step(inp())
            ys.append(P.y)
        self.assertGreaterEqual(len(ys), 2 * World.HATCH_T + World.PIPE_WAIT - 2)
        self.assertGreaterEqual(max(ys), 11 * T, 'all the way in, out of sight')

    def test_down_beside_a_pipe_or_on_the_ground_does_nothing(self):
        w = world(flat_level(rows=dict(PIPES)))
        stand(w, 10)
        w.step(inp(down=True))
        self.assertIsNone(w.trans)

    def test_it_waits_while_the_boss_stands_on_the_other_pipe(self):
        w = enter_arena('4-B')
        b, P = w.boss, w.P
        b.state, b.t = 'dazed', 999
        b.x, b.y = 54 * T - 2, 11 * T - b.h
        on_pipe(w, 36)
        w.step(inp(down=True))
        self.assertIsNone(w.trans)
        b.x, b.y = 46 * T, 13 * T - b.h
        w.step(inp(down=True))
        self.assertEqual(w.trans, 'pipe')

    def test_the_last_two_arenas_have_a_pipe_at_each_end(self):
        for lid in ('4-B', '5-B'):
            w = enter_arena(lid)
            L = w.L
            mouths = w.pipe_mouths()
            self.assertEqual(len(mouths), 2, lid)
            (a, _), (b, _) = mouths
            self.assertEqual((a, b + 1), (L.arena, L.len - 1), lid)
            P = on_pipe(w, a)
            w.P.inv = 999
            go_through(w)
            self.assertGreaterEqual(P.x, b * T, lid)

    def test_shockwaves_and_thrown_things_stop_at_a_pipe(self):
        for lid in ('4-B', '5-B'):
            w = enter_arena(lid)
            b = w.boss
            b.x, b.face = 44 * T, 1
            w.hazards.clear()
            b.slam(w)
            b.throw(w)
            past = set()
            for _ in range(200):
                w.P.inv = 999
                b.state, b.t = 'dazed', 999          # nothing new thrown meanwhile
                w.step(inp())
                past |= {h.kind for h in w.hazards if h.x + h.w > 54 * T}
            self.assertEqual(past, set(), lid)

    def test_pipes_come_in_a_pair_of_two_wide_mouths(self):
        for rows in ({11: '.' * 5 + 'EE'}, {11: '.' * 5 + 'E' + '.' * 10 + 'E'},
                     {11: '.' * 5 + 'EE..EE..EE'}, {11: '.' * 5 + 'EEE' + '.' * 10 + 'EE'}):
            with self.assertRaises(level_mod.LevelError, msg=rows):
                flat_level(rows=rows)
        self.assertEqual([p for p in levelcheck.problems(flat_level(rows=dict(PIPES))) if 'mitten' not in p], [])

    def test_a_pipe_draws_even_with_its_left_half_off_screen(self):
        game()
        r = Renderer(Assets(2, 'norway'))
        w = World(flat_level(rows=dict(PIPES)))
        drawn = []
        r.sprite = lambda surf, name, *a, **k: drawn.append(name)
        w.cam = 6 * T + 4                   # the pipe at columns 5-6 is half off screen
        r.tiles(pygame.Surface((W * 2, H * 2)), w, w.cam, 0)
        self.assertEqual(drawn.count('pipe_top'), 1)
        self.assertEqual(drawn.count('pipe_trunk'), 1)


if __name__ == '__main__':
    unittest.main()
