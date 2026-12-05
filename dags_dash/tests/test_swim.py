"""Swimming: water levels, strokes, sinking, the surface, enemies and snowballs under water."""
import unittest

from tests.helpers import T, critter, flat_level, inp, run, stand, world
from game import level as level_mod, levelcheck
from game.world import Body, STROKE, SWIM_MAX


def sea(**kw):
    """Water from row 4 down over flat ground, ending at column 40 unless told otherwise."""
    kw.setdefault('water', 4)
    kw.setdefault('shore', 40)
    return world(flat_level(**kw))


def afloat(w, tx=10, ty=8, size=0):
    P = stand(w, tx, size)
    P.y = ty * T
    P.on = False
    P.vy = 0
    return P


class Water(unittest.TestCase):
    def test_water_is_read_from_the_level(self):
        L = flat_level(water=4, shore=40)
        self.assertEqual((L.water, L.shore), (4, 40))
        self.assertIsNone(flat_level().water)

    def test_in_water_means_the_middle_is_below_the_surface_and_before_the_shore(self):
        w = sea()
        b = Body(10 * T, 4 * T - 9, 12, 14)     # middle just above the surface
        self.assertFalse(w.in_water(b))
        b.y += 4
        self.assertTrue(w.in_water(b))
        b.x = 41 * T
        self.assertFalse(w.in_water(b), 'past the shore')
        self.assertFalse(world().in_water(b), 'a dry level')


class Swimming(unittest.TestCase):
    def test_dag_sinks_slowly(self):
        w = sea()
        P = afloat(w)
        y = P.y
        run(w, 30)
        self.assertGreater(P.y, y)
        self.assertLessEqual(P.vy, 1.3)
        self.assertLess(P.y - y, 30)

    def test_every_press_is_a_stroke_up(self):
        w = sea()
        P = afloat(w)
        w.step(inp(jump=True, jump_pressed=True))
        self.assertAlmostEqual(P.vy, STROKE + 0.08)
        y = P.y
        for _ in range(4):
            run(w, 8)
            w.step(inp(jump=True, jump_pressed=True))
        self.assertLess(P.y, y, 'stroke after stroke, he rises')
        self.assertIn(('sfx', 'stroke'), w.events)

    def test_swimming_is_slow_and_running_does_not_help(self):
        w = sea()
        P = afloat(w)
        for _ in range(120):
            w.step(inp(right=True, run=True, jump_pressed=(w.frame % 15 == 0)))
        self.assertLessEqual(P.vx, SWIM_MAX + 0.01)

    def test_he_walks_slowly_on_the_bottom(self):
        w = sea()
        P = stand(w, 10)
        run(w, 60, right=True)
        self.assertTrue(P.on)
        self.assertLessEqual(P.vx, SWIM_MAX + 0.01)

    def test_a_stroke_at_the_surface_lifts_him_out_onto_a_ledge(self):
        w = sea(rows={4: '.' * 14 + 'S' * 6})        # a ledge at the water line
        P = afloat(w, 12, 4)
        P.y = 4 * T - 4                              # bobbing at the surface
        w.step(inp(jump=True, jump_pressed=True, right=True))
        self.assertLess(P.vy, -4)
        for _ in range(80):
            w.step(inp(right=True, jump=True))
        self.assertTrue(P.on)
        self.assertEqual(P.y + P.h, 4 * T, 'standing on the ledge')

    def test_no_crouching_in_water(self):
        w = sea()
        P = stand(w, 10, size=1)
        w.step(inp(down=True))
        self.assertFalse(P.crouch)

    def test_a_fall_out_of_the_bottom_still_kills(self):
        gap = 'G' * 10 + '.' * 4 + 'G' * 46
        w = sea(rows={13: gap, 14: gap})
        P = afloat(w, 11, 11)
        run(w, 200)
        self.assertEqual(w.state, 'dying')

    def test_bubbles_rise_and_pop_at_the_surface(self):
        w = sea()
        afloat(w)
        run(w, 60)
        bubbles = [p for p in w.parts if p.k == 'bubble']
        self.assertTrue(bubbles)
        run(w, 200, jump_pressed=False)
        self.assertTrue(all(p.y >= 4 * T for p in w.parts if p.k == 'bubble'))


class Underwater(unittest.TestCase):
    def test_enemies_cannot_be_stomped_under_water(self):
        w = sea()
        P = afloat(w, 10, 9, size=1)
        P.vy = 1
        w.enemies = [critter(P.x, P.y + P.h - 3)]
        w.step(inp())
        self.assertEqual(P.size, 0)
        self.assertEqual(w.enemies[0].state, 'walk')

    def test_the_star_still_knocks_them_out(self):
        w = sea()
        P = afloat(w)
        P.star = 100
        e = critter(P.x, P.y)
        w.enemies = [e]
        w.step(inp())
        self.assertEqual(e.state, 'flip')

    def test_snowballs_glide_straight_and_melt(self):
        w = sea()
        P = afloat(w, 10, 8, size=2)
        w.step(inp(run=True, run_pressed=True))
        f = w.snowballs[0]
        y = f.y
        run(w, 20)
        self.assertEqual(f.y, y)
        self.assertGreater(f.x, P.x + 20)
        run(w, 60)
        self.assertEqual(w.snowballs, [])

    def test_items_sink_slowly(self):
        w = sea()
        it = Body(10 * T, 6 * T, 14, 14, type='berry', rise=0, vx=0)
        w.items = [it]
        run(w, 20)
        self.assertLessEqual(it.vy, 1.2)


class Jellyfish(unittest.TestCase):
    def jelly_world(self):
        return world(flat_level(water=4, shore=40, rows={10: '.' * 15 + 'm'}))

    def test_it_bobs_up_three_tiles_and_back(self):
        w = self.jelly_world()
        stand(w, 3)
        j = w.enemies[0]
        j.active = True
        ys = []
        for _ in range(240):
            w.step(inp())
            ys.append(j.y)
        self.assertAlmostEqual(max(ys) - min(ys), 48, delta=1)

    def test_it_stings_even_from_above_and_snowballs_knock_it_out(self):
        w = self.jelly_world()
        j = w.enemies[0]
        P = afloat(w, 15, 8, size=1)
        j.active, j.t = True, 0              # at the bottom of its bob, where it was placed
        P.x, P.y, P.vy = j.x, j.oy - P.h + 3, 1
        w.step(inp())
        self.assertEqual(P.size, 0)
        w.snowballs = [Body(j.x, j.y + 2, 6, 6, t=0, bounces=0, vx=2.2)]
        w.update_snowballs()
        self.assertEqual(j.state, 'flip')


class Levels(unittest.TestCase):
    def test_the_checker_lets_dag_swim_up_to_what_he_could_never_jump_to(self):
        rows = {3: '.' * 20 + 'C', 4: '.' * 18 + 'SSSS'}
        L = flat_level(rows=rows, water=2, shore=40)
        self.assertTrue(levelcheck.reachable(L) >= {(19, 3)})
        dry = flat_level(rows=rows)
        self.assertNotIn((19, 3), levelcheck.reachable(dry))

    def test_under_the_fjord_is_a_water_level_with_a_beach(self):
        L = level_mod.load('3-3')
        self.assertEqual(L.water, 3)
        self.assertTrue(L.water is not None and L.flag > L.shore)
        self.assertIn('jelly', {k for k, _, _ in L.ents})
        self.assertEqual(levelcheck.problems(L), [])

    def test_the_flooded_cellar(self):
        self.assertEqual(level_mod.load('3-1').room.water, 9)


class Scenes(unittest.TestCase):
    def test_under_the_fjord_has_its_own_music_and_draws_in_every_look(self):
        from game import looks, saves, scenes
        from tests.helpers import game
        g = game()
        g.slot_i, g.slot = 0, saves.new_slot()
        for look in looks.LOOKS:
            g.set_look(look)
            g.replace(scenes.PlayScene(g, level_mod.load('3-3')))
            self.assertEqual(g.scene.song(), 'underwater')
            w = g.scene.world
            afloat(w, 20, 8, size=2)
            for i in range(20):
                w.step(inp(right=True, jump_pressed=(i % 8 == 0)))
                g.scene.draw(g.screen)
        g.set_look('norway')


if __name__ == '__main__':
    unittest.main()
