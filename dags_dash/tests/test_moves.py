"""Ground pound, carrying shells, the lunchbox and troll switches."""
import unittest

from tests.helpers import T, critter, flat_level, inp, run, stand, world
from game import level as level_mod, levelcheck
from game.world import Body, STAR_TIME, SWITCH_TIME, World


def pound(w, tx, size=1, up=5):
    """Drop Dag at column tx into a ground pound and let it land."""
    P = stand(w, tx, size)
    P.y -= up * T
    P.on = False
    w.step(inp(down=True))
    for _ in range(80):
        if not P.pound:
            break
        w.step(inp(down=True))
    return P


def shell(w, x, y=13 * T - 14):
    e = critter(x, y, 'snail')
    e.state, e.vx, e.t = 'shell', 0.0, 480
    w.enemies.append(e)
    return e


def carrying(tx=10, size=1, **rows):
    w = world(flat_level(**rows))
    P = stand(w, tx, size)
    e = shell(w, P.x + P.w - 2)
    w.step(inp(run=True))
    return w, P, e


class GroundPound(unittest.TestCase):
    def test_down_in_the_air_hangs_then_drops_fast(self):
        w = world()
        P = stand(w, 10)
        P.y -= 5 * T
        P.vx, P.on = 2.0, False
        w.step(inp(down=True))
        y = P.y
        w.step(inp(down=True))
        self.assertEqual((P.y, P.vx), (y, 0), 'he hangs for a moment')
        run(w, 12, down=True)
        self.assertGreater(P.vy, 5.5, 'faster than any fall')
        run(w, 30, down=True)
        self.assertTrue(P.on)
        self.assertEqual(P.pound, 0)

    def test_down_held_since_the_ground_is_not_a_pound(self):
        w = world()
        P = stand(w, 10, 1)
        w.step(inp(down=True))
        w.step(inp(down=True, jump=True, jump_pressed=True))
        run(w, 8, down=True, jump=True)
        self.assertFalse(P.pound, 'a crouching jump stays a crouching jump')

    def test_down_just_above_the_ground_is_an_early_crouch(self):
        w = world()
        P = stand(w, 10, 1)
        P.y -= 6
        P.on = False
        w.step(inp(down=True))
        self.assertFalse(P.pound)

    def test_big_dag_goes_through_bricks_and_small_dag_does_not(self):
        rows = {8: '.' * 9 + 'BBB', 10: '.' * 9 + 'BBB'}
        w = world(flat_level(rows=rows))
        P = pound(w, 10, 1, up=7)
        self.assertEqual((w.rows[8][10], w.rows[10][10]), (' ', ' '))
        self.assertEqual(P.y + P.h, 13 * T)
        w = world(flat_level(rows=rows))
        P = pound(w, 10, 0, up=7)
        self.assertEqual(w.rows[8][10], 'B')
        self.assertEqual(P.y + P.h, 8 * T)

    def test_it_opens_a_box_from_above(self):
        w = world(flat_level(rows={10: '.' * 10 + '?'}))
        pound(w, 10, 0)
        self.assertEqual(w.rows[10][10], 'U')
        self.assertEqual(w.run['gems'], 1)

    def test_the_thump_flips_hedgehogs_nearby_but_not_far_off_or_other_enemies(self):
        w = world()
        near, far = critter(12 * T, 13 * T - 14, 'hedgehog'), critter(16 * T, 13 * T - 14, 'hedgehog')
        lemming = critter(8 * T, 13 * T - 14)
        for e in (near, far, lemming):
            e.vx = 0
        w.enemies = [near, far, lemming]
        pound(w, 10)
        self.assertEqual((near.state, far.state, lemming.state), ('flip', 'walk', 'walk'))

    def test_landing_right_on_a_hedgehog_flips_it_but_a_fox_still_bites(self):
        for kind, size in (('hedgehog', 1), ('urchin', 1), ('lemming', 1)):
            w = world()
            e = critter(10 * T, 13 * T - 14, kind)
            e.vx = 0
            w.enemies = [e]
            P = pound(w, 10)
            self.assertEqual((e.state, P.size), ('flip', size), kind)
        w = world()
        fox = Body(10 * T, 13 * T - 16, 14, 16, type='fox', den=13 * T, vx=0.0, state='up', active=True, t=70, grace=0, chain=0)
        w.enemies = [fox]
        self.assertEqual(pound(w, 10).size, 0)

    def test_pounding_past_the_edge_of_the_map_is_safe(self):
        # a boss can shove him a little over the end; big Dag then looks for bricks under him
        for x in (-6, 60 * T - 6):
            w = world()
            P = stand(w, 10, 1)
            P.x, P.y, P.vy, P.pound, P.on = x, 8 * T, 0, 1, False
            run(w, 40)
            self.assertTrue(0 <= P.x <= 60 * T - P.w)

    def test_no_pounding_under_water(self):
        w = world(flat_level(water=3))
        P = stand(w, 10)
        P.y -= 5 * T
        P.on = False
        w.step(inp(down=True))
        self.assertFalse(P.pound)


class Shells(unittest.TestCase):
    def test_holding_run_picks_a_shell_up_and_it_goes_where_he_goes(self):
        w, P, e = carrying()
        self.assertIs(w.P.carry, e)
        self.assertEqual(e.state, 'carried')
        run(w, 40, run=True, right=True)
        self.assertLess(abs(e.x - P.x), 16)
        run(w, 30, run=True, left=True)
        self.assertLess(e.x, P.x, 'in front of him whichever way he faces')

    def test_without_run_it_is_kicked_as_before(self):
        w = world()
        P = stand(w, 10)
        e = shell(w, P.x + P.w - 2)
        w.step(inp())
        self.assertEqual(e.state, 'kicked')

    def test_letting_go_throws_it_ahead(self):
        w, P, e = carrying()
        w.step(inp())
        self.assertIsNone(w.P.carry)
        self.assertEqual(e.state, 'kicked')
        self.assertGreater(e.vx, 3)
        run(w, 20)
        self.assertEqual(P.size, 1, 'it does not hurt him on the way out')

    def test_down_sets_it_on_the_ground(self):
        w, P, e = carrying()
        run(w, 2, run=True, down=True)
        run(w, 25, down=True)
        self.assertEqual((e.state, e.vx, P.size), ('shell', 0, 1))

    def test_up_throws_it_up_into_a_box_and_it_comes_down_harmless(self):
        w, P, e = carrying(rows={9: '.' * 11 + '??'})
        w.step(inp(up=True))
        run(w, 90)
        self.assertEqual(w.run['gems'], 1)
        self.assertEqual((e.state, P.size), ('shell', 1))

    def test_a_held_shell_knocks_out_what_it_touches_and_is_spent(self):
        w, P, e = carrying()
        o = critter(P.x + 24, 13 * T - 14, 'hedgehog')
        w.enemies.append(o)
        run(w, 6, run=True)
        self.assertEqual((o.state, e.state, w.P.carry, P.size), ('flip', 'flip', None, 1))

    def test_a_snail_kept_too_long_wakes_and_nips(self):
        w, P, e = carrying()
        e.t = 1
        w.step(inp(run=True))
        self.assertIsNone(w.P.carry)
        self.assertEqual((e.state, P.size), ('walk', 0))

    def test_being_hurt_drops_it(self):
        w, P, e = carrying()
        w.hurt()
        self.assertIsNone(w.P.carry)
        self.assertEqual(e.state, 'shell')

    def test_it_never_ends_up_inside_a_wall(self):
        w, P, e = carrying(rows={y: '.' * 14 + 'S' for y in range(6, 13)})
        run(w, 60, run=True, right=True)
        self.assertLessEqual(e.x + e.w, 14 * T)

    def test_a_sliding_shell_breaks_bricks_and_opens_boxes_even_for_small_dag(self):
        for tile, after in (('B', ' '), ('?', 'U'), ('S', 'S')):
            w = world(flat_level(rows={12: '.' * 16 + tile}))
            P = stand(w, 10, 0)
            P.inv = 999
            e = shell(w, 13 * T)
            e.state, e.vx = 'kicked', 3.6
            run(w, 30)
            self.assertEqual(w.rows[12][16], after)
            self.assertLess(e.vx, 0, 'and it bounces back')

    def test_the_bricked_up_ways_in_the_levels_open_to_a_shell(self):
        for lid, area, brick, start in (('4-S', 'main', 42, 38), ('2-2', 'room', 28, 25), ('2-1', 'main', 65, 62)):
            w = World(level_mod.load(lid))
            if area == 'room':
                w.swap_area()
            self.assertEqual(w.rows[12][brick], 'B', lid)
            w.enemies = []
            stand(w, start - 4)
            w.snap_camera()
            e = shell(w, start * T)
            e.state, e.vx = 'kicked', 3.6
            run(w, 40)
            self.assertEqual(w.rows[12][brick], ' ', lid)


class Lunchbox(unittest.TestCase):
    def give(self, w, kind):
        w.items = [Body(w.P.x, w.P.y, 14, 14, type=kind, rise=0)]
        w.step(inp())

    def test_spare_power_ups_are_packed(self):
        w = world()
        stand(w, 10, 1)
        self.give(w, 'berry')
        self.assertEqual((w.P.size, w.run['reserve']), (1, 1))
        self.give(w, 'crystal')
        self.assertEqual((w.P.size, w.run['reserve']), (2, 1))
        self.give(w, 'crystal')
        self.assertEqual(w.run['reserve'], 2)
        self.give(w, 'berry')
        self.assertEqual(w.run['reserve'], 2, 'never swapped for something worse')

    def test_small_dag_eats_it_on_the_spot(self):
        w = world()
        stand(w, 10, 0)
        self.give(w, 'berry')
        self.assertEqual((w.P.size, w.run.get('reserve', 0)), (1, 0))

    def test_opening_it(self):
        for reserve, size, works, after in ((0, 0, False, 0), (1, 0, True, 1), (1, 1, False, 1), (2, 0, True, 2), (2, 2, False, 2)):
            w = world()
            stand(w, 10, size)
            w.run['reserve'] = reserve
            self.assertEqual(w.use_reserve(), works, (reserve, size))
            self.assertEqual(w.P.size, after)
            self.assertEqual(w.run['reserve'], 0 if works else reserve)
        w.run['reserve'] = 3
        self.assertTrue(w.use_reserve())
        self.assertEqual(w.P.star, STAR_TIME)

    def test_growing_in_a_low_tunnel_keeps_him_crouched(self):
        w = world(flat_level(rows={11: '.' * 5 + 'S' * 12}))
        P = stand(w, 10, 0)
        w.run['reserve'] = 1
        w.use_reserve()
        run(w, 5)
        self.assertEqual((P.size, P.crouch, P.h), (1, True, 14))


class Switches(unittest.TestCase):
    LEVEL = dict(rows={12: '.' * 12 + 't' + '.' * 6 + 'B.C'})

    def press(self):
        w = world(flat_level(**self.LEVEL))
        P = stand(w, 12)
        P.y -= 30
        P.on = False
        for _ in range(40):
            w.step(inp())
            if w.switch_t:
                break
        return w

    def test_landing_on_it_swaps_bricks_and_gems_for_a_while(self):
        w = self.press()
        self.assertGreater(w.switch_t, 0)
        self.assertEqual((w.rows[12][19], w.rows[12][21]), ('C', 'B'))
        w.P.x = 5 * T
        run(w, SWITCH_TIME + 2)
        self.assertEqual((w.rows[12][19], w.rows[12][21], w.switch_t), ('B', 'C', 0))

    def test_a_gem_taken_under_the_spell_does_not_come_back_as_a_brick(self):
        w = self.press()
        P = stand(w, 19)
        w.step(inp())
        P.x = 5 * T
        run(w, SWITCH_TIME + 2)
        self.assertEqual(w.rows[12][19], ' ')

    def test_a_brick_coming_back_never_walls_dag_in_and_flips_enemies(self):
        w = self.press()
        e = critter(21 * T, 13 * T - 14)
        w.rows[12][21] = 'C'
        w.enemies = [e]
        stand(w, 19)
        w.swap_bricks()
        self.assertEqual(w.rows[12][19], ' ')
        self.assertEqual((w.rows[12][21], e.state), ('B', 'flip'))

    def test_leaving_the_map_ends_the_spell(self):
        w = World(level_mod.load('1-2'))
        before = [list(r) for r in w.rows]
        w.switch_t = 100
        w.swap_bricks()
        w.swap_area()
        self.assertEqual(w.switch_t, 0)
        w.swap_area()
        self.assertEqual(w.rows, before)

    def test_the_level_checker_knows_what_a_switch_opens(self):
        # a gap too wide to jump, with gems across it that turn to bricks
        gap = 'G' * 20 + '.' * 14 + 'G' * 26
        gems = 'G' * 20 + 'C' * 14 + 'G' * 26
        self.assertFalse(levelcheck.reaches_goal(flat_level(rows={13: gems, 14: gap})))
        self.assertTrue(levelcheck.reaches_goal(flat_level(rows={12: '.' * 12 + 't', 13: gems, 14: gap})))


if __name__ == '__main__':
    unittest.main()
