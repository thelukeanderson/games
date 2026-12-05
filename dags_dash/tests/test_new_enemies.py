"""The five new enemies: the arctic fox in its den, the winged lemming, the tørrfisk cannon,
the herring gull with its sea urchins, and the will-o'-the-wisps."""
import unittest

from tests.helpers import Body, T, flat_level, inp, run, stand, world
from game import levelcheck
from game.world import FISH_EVERY, FOX_DOWN, FOX_RISE, FOX_UP, GULL_EVERY, Wisps


def one(w, kind):
    return next(e for e in w.enemies if e.type == kind)


def snowball_at(w, e):
    """A snowball right on top of an enemy."""
    b = Body(e.x + 2, e.y + 2, 6, 6, t=0, bounces=0)
    b.vx, b.vy = 0.1, 0
    w.snowballs.append(b)
    w.update_snowballs()


class Fox(unittest.TestCase):
    def fox_world(self):
        w = world(flat_level(rows={12: '.' * 14 + 'v'}))     # on screen: off it, enemies wait
        stand(w, 3)
        e = one(w, 'fox')
        e.active = True
        return w, e

    def until(self, w, e, state, frames=400):
        for _ in range(frames):
            w.step(inp())
            if e.state == state:
                return
        raise AssertionError(f'the fox never got to {state}, it is {e.state}')

    def test_it_rises_looks_round_and_goes_back_down(self):
        w, e = self.fox_world()
        self.assertEqual((e.state, e.y), ('hide', 13 * T), 'it starts hidden in the ground')
        self.until(w, e, 'rise')
        self.until(w, e, 'up', FOX_RISE + 2)
        self.assertEqual(e.y, 13 * T - e.h, 'all the way out')
        self.until(w, e, 'sink', FOX_UP + 2)
        self.until(w, e, 'hide', FOX_RISE + 2)
        self.assertEqual(e.t, FOX_DOWN)

    def test_it_waits_while_dag_stands_by_the_den(self):
        w, e = self.fox_world()
        P = stand(w, 15)
        for _ in range(FOX_DOWN * 3):
            w.step(inp())
            P.x = 15 * T + 2               # he stays put
        self.assertEqual(e.state, 'hide')
        self.assertEqual(w.state, 'play')

    def test_hidden_it_is_harmless_and_cannot_be_hit(self):
        w, e = self.fox_world()
        self.assertFalse(w.hittable(e))
        snowball_at(w, e)
        self.assertEqual(e.state, 'hide')

    def test_out_of_its_den_it_bites_even_when_stomped(self):
        w, e = self.fox_world()
        self.until(w, e, 'up')
        stand(w, 3, size=1)
        P = w.P
        P.x, P.y, P.vy = e.x, e.y - P.h + 4, 3
        w.touch_enemy(e, inp())
        self.assertEqual(P.size, 0, 'a stomp on a fox still hurts')
        self.assertNotEqual(e.state, 'flip')

    def test_a_snowball_knocks_it_out_while_it_is_up(self):
        w, e = self.fox_world()
        self.until(w, e, 'up')
        snowball_at(w, e)
        self.assertEqual(e.state, 'flip')


class WingedLemming(unittest.TestCase):
    def setUp(self):
        self.w = world(flat_level(rows={12: '.' * 14 + 'w'}))
        stand(self.w, 3)
        self.e = one(self.w, 'lemming')
        self.e.active = True

    def test_it_hops_along(self):
        w, e = self.w, self.e
        self.assertTrue(e.wings)
        tops = []
        for _ in range(120):
            w.step(inp())
            tops.append(e.y)
        self.assertLess(min(tops), 13 * T - e.h - 20, 'it springs well up off the ground')
        self.assertLess(e.x, 14 * T, 'and moves along')

    def test_the_first_stomp_takes_its_wings_the_second_flattens_it(self):
        w, e = self.w, self.e
        P = w.P
        P.x, P.y, P.vy = e.x, e.y - P.h + 4, 3
        w.touch_enemy(e, inp())
        self.assertFalse(e.wings)
        self.assertEqual(e.state, 'walk', 'an ordinary lemming now')
        self.assertLess(P.vy, 0, 'Dag bounced')
        P.x, P.y, P.vy = e.x, e.y - P.h + 4, 3
        w.touch_enemy(e, inp())
        self.assertEqual(e.state, 'flat')

    def test_a_snowball_knocks_it_out_at_once(self):
        snowball_at(self.w, self.e)
        self.assertEqual(self.e.state, 'flip')


class Cannon(unittest.TestCase):
    def cannon_world(self, col=30, start=3):
        L = flat_level(rows={12: '.' * col + 'O'})
        w = world(L)
        stand(w, start)
        return w

    def fish(self, w):
        return [e for e in w.enemies if e.type == 'fish']

    def test_the_cannon_is_solid(self):
        w = self.cannon_world()
        self.assertTrue(w.solid_at(30, 12))

    def test_it_fires_a_fish_toward_dag_on_a_timer(self):
        w = self.cannon_world(col=12)
        w.cannons[0].t = 1
        w.step(inp())
        f = self.fish(w)
        self.assertEqual(len(f), 1)
        self.assertLess(f[0].vx, 0, 'Dag is to the left')
        self.assertIn(('sfx', 'boom'), w.events)
        x = f[0].x
        run(w, 10)
        self.assertLess(f[0].x, x)

    def test_it_holds_fire_while_dag_is_right_in_front_of_it(self):
        w = self.cannon_world(col=12, start=10)
        for _ in range(FISH_EVERY * 2):
            w.step(inp())
            stand(w, 10)
        self.assertEqual(self.fish(w), [])

    def test_never_more_than_two_fish_at_once(self):
        w = self.cannon_world(col=18)
        for _ in range(FISH_EVERY * 4):
            w.cannons[0].t = min(w.cannons[0].t, 1)
            w.step(inp())
            stand(w, 3)
            w.P.inv = 10
            self.assertLessEqual(len(self.fish(w)), 2)

    def test_a_fish_flies_through_walls(self):
        L = flat_level(rows={11: '.' * 8 + 'S', 12: '.' * 8 + 'S' + '.' * 9 + 'O'})
        w = world(L)
        stand(w, 3)
        w.cannons[0].t = 1
        w.step(inp())
        f = self.fish(w)[0]
        run(w, 120)
        self.assertLess(f.x, 8 * T, 'it went straight through the stones')

    def test_a_stomp_knocks_a_fish_down_and_a_side_hit_hurts(self):
        w = self.cannon_world(col=12)
        w.cannons[0].t = 1
        w.step(inp())
        f = self.fish(w)[0]
        P = w.P
        P.x, P.y, P.vy = f.x, f.y - P.h + 4, 3
        w.touch_enemy(f, inp())
        self.assertEqual(f.state, 'flip')
        stand(w, 3)
        w.cannons[0].t = 1
        w.cannons[0].shots = []
        w.step(inp())
        f2 = [e for e in self.fish(w) if e.state == 'fly'][0]
        stand(w, 3, size=1)
        P.x, P.y, P.vy = f2.x - 4, f2.y - 2, 0
        w.touch_enemy(f2, inp())
        self.assertEqual(P.size, 0)

    def test_a_fish_off_the_screen_is_gone(self):
        w = self.cannon_world(col=12)
        w.cannons[0].t = 1
        w.step(inp())
        f = self.fish(w)[0]
        f.x = w.cam - 100
        w.step(inp())
        self.assertNotIn(f, w.enemies)


class Gull(unittest.TestCase):
    def gull_world(self):
        w = world(flat_level(width=120, rows={3: '.' * 10 + 'g'}))
        stand(w, 8)
        return w, one(w, 'gull')

    def test_it_follows_a_walking_dag_but_a_running_one_gets_away(self):
        w, g = self.gull_world()
        for _ in range(400):
            w.step(inp(right=True))
            w.P.inv = 10
        self.assertLess(g.y, 3 * T)
        self.assertLess(abs(g.x - w.P.x), 80, 'it stays over a walking Dag')
        for _ in range(500):
            w.step(inp(right=True, run=True))
            w.P.inv = 10
            if w.P.x > (w.L.flag - 14) * T:
                break
        self.assertGreater(w.P.x - g.x, 80, 'running, he slowly leaves it behind')

    def test_it_throws_urchins_three_at_most(self):
        w, g = self.gull_world()
        g.active = True
        for _ in range(GULL_EVERY * 6):
            w.step(inp())
            stand(w, 8)
            w.P.inv = 10
            self.assertLessEqual(sum(e.type == 'urchin' for e in w.enemies), 3)
        self.assertEqual(sum(e.type == 'urchin' for e in w.enemies), 3)

    def test_urchins_left_far_behind_do_not_stop_the_gull_throwing(self):
        w, g = self.gull_world()
        g.active = True
        for x in (1, 2, 3):                 # three urchins, long left behind
            w.enemies.append(Body(x * T, 12 * T + 2, 14, 14, type='urchin', state='walk', active=True,
                                  vx=0.0, t=0, grace=0, chain=0, wings=False))
        stand(w, 60)
        w.cam = 60 * T - 150
        g.x, g.t = 60 * T, 1
        w.P.inv = 999
        w.step(inp())
        self.assertEqual(sum(e.type == 'urchin' for e in w.enemies), 4, 'it threw another')

    def test_an_urchin_lands_and_walks_and_stomping_it_hurts(self):
        w, g = self.gull_world()
        g.active, g.t = True, 1
        w.P.inv = 999
        w.step(inp())
        u = one(w, 'urchin')
        run(w, 60)
        self.assertTrue(u.on, 'it landed')
        x = u.x
        run(w, 20)
        self.assertNotEqual(u.x, x, 'and walks')
        stand(w, 3, size=1)
        P = w.P
        P.inv = 0
        P.x, P.y, P.vy = u.x, u.y - P.h + 4, 3
        w.touch_enemy(u, inp())
        self.assertEqual(P.size, 0)

    def test_a_snowball_or_a_stomp_knocks_the_gull_out(self):
        w, g = self.gull_world()
        g.active = True
        snowball_at(w, g)
        self.assertEqual(g.state, 'flip')
        w2, g2 = self.gull_world()
        P = w2.P
        P.x, P.y, P.vy = g2.x, g2.y - P.h + 4, 3
        w2.touch_enemy(g2, inp())
        self.assertEqual(g2.state, 'flip')

    def test_it_flies_away_near_the_flag(self):
        w, g = self.gull_world()
        g.active = True
        stand(w, w.L.flag - 10)
        w.cam = w.P.x - 100
        g.x = w.P.x                        # it has been following him
        for _ in range(200):
            w.step(inp())
        self.assertNotIn(g, w.enemies)


class WillOTheWisps(unittest.TestCase):
    def test_the_r_leaves_a_stone_and_a_chain_of_lights(self):
        L = flat_level(rows={6: '.' * 20 + 'r'})
        self.assertEqual(L.rows[6][20], 'S')
        w = world(L)
        h = next(h for h in w.hazards if h.kind == 'wisps')
        self.assertEqual(len(h.lights()), Wisps.N)

    def test_r_turns_clockwise_and_capital_r_the_other_way(self):
        for ch, d in (('r', 1), ('R', -1)):
            w = world(flat_level(rows={6: '.' * 20 + ch}))
            h = next(h for h in w.hazards if h.kind == 'wisps')
            h.a = 0.0
            for _ in range(Wisps.PERIOD // 4):
                h.update(w)
            x, y = h.lights()[-1]
            self.assertAlmostEqual(x, h.cx, places=3)
            self.assertAlmostEqual(y, h.cy + d * Wisps.N * Wisps.GAP, places=3, msg='a quarter turn: down for r (screen y grows downward)')

    def test_a_light_hurts_and_the_gaps_do_not(self):
        w = world(flat_level(rows={6: '.' * 20 + 'r'}))
        h = next(h for h in w.hazards if h.kind == 'wisps')
        h.a = 0.0
        P = stand(w, 3, size=1)
        P.x, P.y = h.cx + 2 * Wisps.GAP - P.w / 2, h.cy + 20     # under the chain: clear of it
        h.touch(w)
        self.assertEqual(P.size, 1)
        P.y = h.cy - P.h / 2                                    # right on a light
        h.touch(w)
        self.assertEqual(P.size, 0)

    def test_the_star_goes_through_them(self):
        w = world(flat_level(rows={6: '.' * 20 + 'r'}))
        h = next(h for h in w.hazards if h.kind == 'wisps')
        h.a = 0.0
        P = stand(w, 3)
        P.star = 100
        P.x, P.y = h.cx + 2 * Wisps.GAP - P.w / 2, h.cy - P.h / 2
        h.touch(w)
        self.assertEqual(w.state, 'play')


class Checker(unittest.TestCase):
    def test_a_den_or_a_winged_lemming_over_nothing_is_reported(self):
        L = flat_level(rows={5: '.' * 20 + 'v' + '.' * 5 + 'w'})
        probs = levelcheck.problems(L)
        self.assertTrue(any('fox' in p for p in probs))
        self.assertTrue(any('winglemming' in p for p in probs))

    def test_a_good_level_with_all_five_passes(self):
        L = flat_level(width=80, rows={3: '.' * 50 + 'g', 6: '.' * 30 + 'r', 11: '.' * 40 + 'O',
                                      12: '.' * 10 + 'v' + '.' * 9 + 'w' + '.' * 19 + 'O'})
        self.assertEqual([p for p in levelcheck.problems(L) if 'mittens' not in p], [])


if __name__ == '__main__':
    unittest.main()
