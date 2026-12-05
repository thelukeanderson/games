"""Crouching: big Dag ducks, slides under low gaps, and only stands up where there is room."""
import unittest

from game.world import CRAWL
from tests.helpers import T, critter, flat_level, inp, run, stand, world


def tunnel():
    """Flat ground with a one-tile-high tunnel: a ceiling over row 12 from column 20 to 25."""
    return world(flat_level(rows={11: '.' * 20 + 'S' * 6}))


class Crouch(unittest.TestCase):
    def test_holding_down_makes_big_dag_short(self):
        w = world()
        P = stand(w, 5, size=1)
        w.step(inp(down=True))
        self.assertTrue(P.crouch)
        self.assertEqual(P.h, 14)
        self.assertEqual(P.y + P.h, 13 * T, 'feet stay on the ground')
        w.step(inp())
        self.assertFalse(P.crouch)
        self.assertEqual((P.h, P.y + P.h), (21, 13 * T))

    def test_small_dag_cannot_crouch(self):
        w = world()
        P = stand(w, 5)
        w.step(inp(down=True))
        self.assertFalse(P.crouch)

    def test_crouching_only_starts_on_the_ground(self):
        w = world()
        P = stand(w, 5, size=1)
        P.y -= 30
        P.on = False
        w.step(inp(down=True))
        self.assertFalse(P.crouch)

    def test_crouched_he_only_crawls_and_slides(self):
        w = world()
        P = stand(w, 5, size=1)
        w.step(inp(down=True, right=True))
        run(w, 60, down=True, right=True)
        self.assertLessEqual(P.vx, CRAWL + 0.01)
        self.assertGreater(P.vx, 0)
        P.vx = 2.5
        w.step(inp(down=True))
        self.assertGreater(P.vx, 0)
        self.assertLess(P.vx, 2.5)

    def test_a_running_slide_gets_under_a_low_gap_standing_does_not(self):
        w = tunnel()
        P = stand(w, 14, size=1)
        run(w, 80, right=True, run=True)
        self.assertLessEqual(P.x + P.w, 20 * T + 0.01, 'standing, he bumps into it')
        w = tunnel()
        P = stand(w, 18, size=1)
        P.vx = 2.7                          # running flat out
        run(w, 90, down=True)
        self.assertGreater(P.x, 20 * T, 'sliding, he goes under')
        run(w, 200, down=True, right=True)
        run(w, 10, right=True)
        self.assertGreater(P.x, 26 * T, 'and crawls out the other side')
        self.assertFalse(P.crouch)

    def test_he_stays_crouched_under_a_ceiling_until_there_is_room(self):
        w = tunnel()
        P = stand(w, 22, size=1)
        w.step(inp(down=True))
        self.assertTrue(P.crouch)
        run(w, 10)
        self.assertTrue(P.crouch, 'no room to stand')
        self.assertEqual(P.h, 14)
        P.x = 30 * T
        w.step(inp())
        self.assertFalse(P.crouch)

    def test_a_crouch_jump_stays_crouched_and_lands_crouched_under_a_ceiling(self):
        w = world()
        P = stand(w, 5, size=1)
        w.step(inp(down=True))
        w.step(inp(down=True, jump=True, jump_pressed=True))
        self.assertLess(P.vy, 0)
        run(w, 5, down=True, jump=True)
        self.assertTrue(P.crouch and not P.on)
        w = tunnel()
        P = stand(w, 18, size=1)
        w.step(inp(down=True))
        w.step(inp(down=True, jump=True, jump_pressed=True, right=True))
        run(w, 40, down=True, right=True)
        run(w, 5)
        if 20 * T < P.x < 25 * T:
            self.assertTrue(P.crouch, 'landed in the tunnel: still crouched')

    def test_being_hurt_while_crouched_leaves_small_dag_on_the_floor(self):
        w = world()
        P = stand(w, 5, size=1)
        w.step(inp(down=True))
        w.hurt()
        self.assertEqual((P.size, P.h, P.crouch), (0, 14, False))
        self.assertEqual(P.y + P.h, 13 * T, 'not sunk into the ground')

    def test_frost_dag_throws_no_snowballs_while_crouched(self):
        w = world()
        P = stand(w, 5, size=2)
        w.step(inp(down=True))
        w.step(inp(down=True, run=True, run_pressed=True))
        self.assertEqual(w.snowballs, [])

    def test_a_crouched_dag_ducks_under_a_hazard_at_head_height(self):
        w = world()
        P = stand(w, 5, size=1)
        w.step(inp(down=True))
        hit = critter(P.x, 13 * T - 32)      # at the height of a standing Dag's head
        self.assertFalse(P.overlaps(hit))
        w.step(inp())
        self.assertTrue(P.overlaps(hit), 'standing, it would hit him')

    def test_the_flag_stands_him_up(self):
        w = world()
        P = stand(w, w.L.flag - 1, size=1)
        P.x = w.L.flag * T - 6
        P.y = 12 * T - P.h                  # on the stone at the foot of the pole
        w.step(inp(down=True))
        P.vx = 1
        run(w, 20, down=True)
        self.assertEqual(w.state, 'flag')
        self.assertFalse(P.crouch)
        self.assertEqual(P.h, 21)



class Drawing(unittest.TestCase):
    def test_crouched_dag_is_drawn_in_every_look(self):
        from game import looks, scenes, saves, level as level_mod
        from tests.helpers import game
        g = game()
        g.slot_i, g.slot = 0, saves.new_slot()
        for look in looks.LOOKS:
            g.set_look(look)
            for size in (1, 2):
                g.replace(scenes.PlayScene(g, level_mod.load('1-1')))
                w = g.scene.world
                stand(w, 8, size)
                w.step(inp(down=True))
                self.assertTrue(w.P.crouch)
                g.scene.draw(g.screen)
        g.set_look('norway')


class Levels(unittest.TestCase):
    def test_some_levels_have_a_low_tunnel_with_gems_in_it(self):
        from game import level as level_mod
        found = []
        for lid in ('2-1', '4-1', '5-1'):
            rows = level_mod.load(lid).rows
            for x in range(len(rows[0]) - 3):
                if all(rows[11][x + i] == 'S' and rows[12][x + i] == 'C' and rows[13][x + i] in 'GI' for i in range(3)):
                    found.append(lid)
                    break
        self.assertEqual(found, ['2-1', '4-1', '5-1'])

if __name__ == '__main__':
    unittest.main()
