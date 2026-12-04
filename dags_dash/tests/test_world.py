"""Gameplay: Dag's movement, blocks, enemies, power-ups, the goal and the new mechanics."""
import unittest

from tests.helpers import Body, T, beetle, flat_level, inp, run, stand, world
from game import level as level_mod


class Movement(unittest.TestCase):
    def test_running_is_faster_than_walking(self):
        w = world()
        stand(w, 3)
        run(w, 60, right=True)
        walked = w.P.x
        w = world()
        stand(w, 3)
        run(w, 60, right=True, run=True)
        self.assertGreater(w.P.x, walked + 20)

    def test_holding_jump_jumps_higher(self):
        def peak(hold):
            w = world()
            P = stand(w, 3)
            w.step(inp(jump=True, jump_pressed=True))
            top = P.y
            for _ in range(60):
                w.step(inp(jump=hold))
                top = min(top, P.y)
            return 13 * T - P.h - top
        self.assertGreater(peak(True), peak(False) * 1.5)

    def test_dag_cannot_walk_back_off_the_left_of_the_screen(self):
        w = world()
        w.cam = 100
        P = stand(w, 8)
        run(w, 120, left=True)
        self.assertGreaterEqual(P.x, w.cam)

    def test_falling_into_a_pit_loses_the_level(self):
        L = flat_level(rows={13: 'GGGGGGGG' + '.' * 6 + 'G' * 46, 14: 'GGGGGGGG' + '.' * 6 + 'G' * 46})
        w = world(L)
        stand(w, 9)
        w.P.y = 300 - 50
        w.P.x = 10 * T
        for _ in range(400):
            w.step(inp())
            if w.result:
                break
        self.assertEqual(w.result, 'died')

    def test_running_out_of_time_loses_the_level(self):
        w = world()
        stand(w, 3)
        w.time = 1
        run(w, 30)
        self.assertEqual(w.state, 'dying')


class Ice(unittest.TestCase):
    def slide(self, tile, vx):
        L = flat_level(rows={13: tile * 60})
        w = world(L)
        P = stand(w, 10)
        P.vx = vx
        x0 = P.x
        for _ in range(600):
            if P.vx == 0:
                break
            w.update_player(inp())
        return P.x - x0

    def test_level_5_1_has_ice(self):
        self.assertIn('I', level_mod.load('5-1').rows[13])

    def test_dag_slides_much_further_on_ice(self):
        self.assertGreater(self.slide('I', 2.7), self.slide('G', 2.7) * 4)

    def test_standing_on_ice_is_detected_under_either_foot(self):
        L = flat_level(rows={13: 'G' * 10 + 'I' + 'G' * 49})
        w = world(L)
        P = stand(w, 9)
        P.x = 10 * T - P.w + 2       # right foot on the ice
        self.assertTrue(w.on_ice(P))
        P.x = 11 * T - 2             # left foot on the ice
        self.assertTrue(w.on_ice(P))
        P.x = 12 * T
        self.assertFalse(w.on_ice(P))

    def test_turning_around_on_ice_is_slower(self):
        def turn(tile):
            w = world(flat_level(rows={13: tile * 60}))
            P = stand(w, 20)
            P.vx = 2
            n = 0
            while P.vx > 0 and n < 300:
                w.update_player(inp(left=True))
                n += 1
            return n
        self.assertGreater(turn('I'), turn('G') * 2)


class Leaves(unittest.TestCase):
    def leafy(self):
        w = world()
        stand(w, 6, size=2)
        return w

    def test_the_run_button_throws_a_leaf_in_leaf_form(self):
        w = self.leafy()
        w.step(inp(run=True, run_pressed=True))
        self.assertEqual(len(w.leaves), 1)

    def test_no_leaf_without_the_flower(self):
        w = world()
        stand(w, 6, size=1)
        w.step(inp(run=True, run_pressed=True))
        self.assertEqual(w.leaves, [])

    def test_only_two_leaves_at_once(self):
        w = self.leafy()
        for _ in range(4):
            w.step(inp(run=True, run_pressed=True))
        self.assertEqual(len(w.leaves), 2)

    def test_a_leaf_flies_the_way_dag_faces(self):
        w = self.leafy()
        w.P.face = -1
        w.cam = 0
        w.step(inp(run=True, run_pressed=True))
        self.assertLess(w.leaves[0].vx, 0)

    def test_a_leaf_sinks_and_skims_the_ground_without_bouncing(self):
        w = self.leafy()
        w.step(inp(run=True, run_pressed=True))
        leaf = w.leaves[0]
        start, low, frames = leaf.y, leaf.y, 0
        while w.leaves and frames < 200:
            w.step(inp())
            frames += 1
            low = max(low, leaf.y)
            self.assertGreater(leaf.y, start - 4)
        self.assertEqual(w.leaves, [])
        self.assertLess(frames, 120)
        self.assertGreater(low, start)
        self.assertGreater(leaf.x, w.P.x + 60)

    def test_a_leaf_knocks_out_an_enemy_and_is_used_up(self):
        w = self.leafy()
        w.step(inp(run=True, run_pressed=True))
        e = beetle(w.P.x + 50, w.P.y + 7)
        w.enemies = [e]
        for _ in range(40):
            if e.state == 'flip':
                break
            w.step(inp())
        self.assertEqual(e.state, 'flip')
        self.assertEqual(w.leaves, [])


class Blocks(unittest.TestCase):
    def head_butt(self, tile, size=0):
        L = flat_level(rows={9: '.' * 10 + tile})
        w = world(L)
        P = stand(w, 10, size)
        P.x = 10 * T + 2
        w.step(inp(jump=True, jump_pressed=True))
        run(w, 40, jump=True)
        return w

    def test_a_gem_box_gives_a_gem_and_is_used_up(self):
        w = self.head_butt('?')
        self.assertEqual(w.run['gems'], 1)
        self.assertEqual(w.rows[9][10], 'U')

    def test_a_power_box_gives_a_berry_to_small_dag(self):
        w = self.head_butt('P')
        self.assertEqual([i.type for i in w.items], ['berry'])

    def test_a_power_box_gives_a_flower_to_big_dag(self):
        w = self.head_butt('P', size=1)
        self.assertEqual([i.type for i in w.items], ['flower'])

    def test_small_dag_only_bumps_bricks_and_big_dag_breaks_them(self):
        self.assertEqual(self.head_butt('B').rows[9][10], 'B')
        self.assertEqual(self.head_butt('B', size=1).rows[9][10], ' ')

    def test_a_multi_gem_brick_gives_six_gems(self):
        L = flat_level(rows={9: '.' * 10 + 'M'})
        w = world(L)
        for _ in range(8):
            w.bump_tile(10, 9)
        self.assertEqual(w.run['gems'], 6)
        self.assertEqual(w.rows[9][10], 'U')

    def test_a_hundred_gems_give_an_extra_life(self):
        w = world()
        w.run['gems'] = 99
        lives = w.run['lives']
        w.add_gem()
        self.assertEqual((w.run['gems'], w.run['lives']), (0, lives + 1))


class Enemies(unittest.TestCase):
    def drop_on(self, kind):
        w = world()
        P = stand(w, 10)
        e = beetle(P.x, P.y + 20, kind)
        e.y = 13 * T - 14
        w.enemies = [e]
        P.y = e.y - P.h - 1
        P.vy = 3
        P.on = False
        w.step(inp())
        return w, e

    def test_stomping_a_beetle_flattens_it_and_bounces_dag(self):
        w, e = self.drop_on('beetle')
        self.assertEqual(e.state, 'flat')
        self.assertLess(w.P.vy, 0)

    def test_stomping_a_snail_leaves_a_shell_that_can_be_kicked(self):
        w, e = self.drop_on('snail')
        self.assertEqual(e.state, 'shell')
        P = w.P
        P.y = 13 * T - P.h
        P.vy = 0
        P.x = e.x - P.w + 2
        w.touch_enemy(e, inp())
        self.assertEqual(e.state, 'kicked')
        self.assertGreater(e.vx, 0)

    def test_a_kicked_shell_knocks_out_other_enemies(self):
        w = world()
        stand(w, 3)
        shell = beetle(10 * T, 13 * T - 14, 'snail')
        shell.state, shell.vx = 'kicked', 3.6
        other = beetle(13 * T, 13 * T - 14)
        w.enemies = [shell, other]
        run(w, 30)
        self.assertEqual(other.state, 'flip')

    def test_stomping_a_thornback_hurts(self):
        w, e = self.drop_on('spiky')
        self.assertEqual(w.state, 'dying')

    def test_a_hit_shrinks_big_dag_and_he_blinks_for_a_while(self):
        w = world()
        P = stand(w, 10, size=2)
        w.hurt()
        self.assertEqual((P.size, P.h, w.state), (0, 14, 'play'))
        self.assertGreater(P.inv, 0)
        w.hurt()
        self.assertEqual(w.state, 'play')

    def test_a_hit_on_small_dag_loses_the_level(self):
        w = world()
        stand(w, 10)
        w.hurt()
        self.assertEqual(w.state, 'dying')
        run(w, 200)
        self.assertEqual(w.result, 'died')

    def test_stomps_in_a_row_score_more_each_time(self):
        w = world()
        a, b = w.bounce(inp()), w.bounce(inp())
        self.assertGreater(b, a)


class Goal(unittest.TestCase):
    def jump_at_flag(self, w):
        P = stand(w, w.L.flag - 1)
        P.y = 8 * T
        P.on = False
        return P

    def test_reaching_the_flag_walks_dag_home_and_clears_the_level(self):
        w = world()
        P = self.jump_at_flag(w)
        for _ in range(1500):
            w.step(inp(right=True))
            if w.result:
                break
        self.assertEqual(w.result, 'cleared')
        self.assertTrue(P.hidden)

    def test_time_left_turns_into_points(self):
        w = world()
        self.jump_at_flag(w)
        w.time = 100
        score = w.run['score']
        for _ in range(1500):
            w.step(inp(right=True))
            if w.result:
                break
        self.assertEqual(w.time, 0)
        self.assertGreaterEqual(w.run['score'] - score, 100 * 50)

    def test_passing_the_checkpoint_is_remembered(self):
        w = world()
        stand(w, w.L.checkpoint + 1)
        w.step(inp())
        self.assertTrue(w.checkpoint)

    def test_starting_from_the_checkpoint_skips_the_enemies_behind_it(self):
        L = level_mod.load('1-1')
        w = world(L, from_checkpoint=True)
        self.assertEqual(w.P.x, L.checkpoint * T + 2)
        self.assertTrue(all(e.x > (L.checkpoint + 10) * T for e in w.enemies))

    def test_points_scored_count_toward_the_level_best(self):
        w = world()
        w.add_score(300)
        self.assertEqual(w.level_score, 300)


class Mittens(unittest.TestCase):
    def mitten_level(self):
        return flat_level(rows={12: '.' * 8 + '*' + '.' * 20 + '*'})

    def test_walking_into_a_mitten_collects_it(self):
        w = world(self.mitten_level())
        stand(w, 6)
        run(w, 60, right=True)
        self.assertEqual(w.mittens_found, {0})
        self.assertIn(('sfx', 'mitten'), w.events)

    def test_mittens_are_numbered_left_to_right(self):
        L = self.mitten_level()
        self.assertEqual(L.mittens(), [(8, 12), (29, 12)])

    def test_mittens_found_before_a_death_stay_found(self):
        w = world(self.mitten_level(), mittens_taken=[1])
        self.assertEqual(w.mittens_found, {1})
        self.assertTrue(w.mittens[1].dead)


class Mechanics(unittest.TestCase):
    def test_a_moving_platform_carries_dag(self):
        L = flat_level(rows={10: '.' * 10 + '='})
        w = world(L)
        pl = w.platforms[0]
        w.update_platforms()
        P = w.P
        P.x, P.y, P.vy = pl.x + 10, pl.y - P.h - 0.5, 1
        P.on = False
        w.step(inp())
        self.assertIs(w.riding, pl)
        offset = P.x - pl.x
        run(w, 60)
        self.assertIs(w.riding, pl)
        self.assertAlmostEqual(P.x - pl.x, offset, delta=0.5)
        self.assertAlmostEqual(P.y + P.h, pl.y, delta=0.01)

    def test_dag_can_jump_up_through_a_platform(self):
        L = flat_level(rows={11: '.' * 10 + '='})
        w = world(L)
        P = stand(w, 11)
        w.step(inp(jump=True, jump_pressed=True))
        run(w, 20, jump=True)
        self.assertLess(P.y + P.h, w.platforms[0].y + 1)

    def test_a_vertical_platform_moves_up_and_down(self):
        L = flat_level(rows={8: '.' * 10 + '|'})
        w = world(L)
        ys = set()
        for _ in range(240):
            w.update_platforms()
            w.frame += 1
            ys.add(round(w.platforms[0].y))
        self.assertGreater(max(ys) - min(ys), 70)

    def test_an_icicle_drops_when_dag_walks_under_it_and_hurts(self):
        L = flat_level(rows={2: '.' * 12 + 'y'})
        w = world(L)
        P = stand(w, 8, size=1)
        ice = w.hazards[0]
        self.assertEqual(ice.state, 'hang')
        P.x = 12 * T
        for _ in range(200):
            w.step(inp())
            if P.size == 0 or ice.dead:
                break
        self.assertEqual(P.size, 0, 'the falling icicle should have hit Dag')

    def test_an_icicle_shatters_on_the_ground(self):
        L = flat_level(rows={2: '.' * 12 + 'y'})
        w = world(L)
        stand(w, 3)
        w.hazards[0].state = 'fall'
        run(w, 120)
        self.assertEqual(w.hazards, [])

    def test_wind_pushes_dag_back_in_gusts(self):
        still = world()
        stand(still, 20)
        windy = world(flat_level(wind=-0.8))
        stand(windy, 20)
        run(still, 200)
        run(windy, 200)
        self.assertEqual(still.P.x, 20 * T + 2)
        self.assertLess(windy.P.x, 20 * T - 20)
        self.assertEqual(windy.gust(), windy.L.wind * max(0, __import__('math').sin(windy.frame * 6.283185307179586 / 300)))

    def test_dark_levels_are_marked_dark(self):
        self.assertTrue(level_mod.load('4-3').dark)
        self.assertFalse(level_mod.load('4-1').dark)


if __name__ == '__main__':
    unittest.main()
