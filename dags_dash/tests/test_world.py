"""Gameplay: Dag's movement, blocks, enemies, power-ups, the goal and the new mechanics."""
import unittest

from game.consts import W
from tests.helpers import Body, T, critter, flat_level, inp, run, stand, world
from game import campaign, level as level_mod
from game.world import World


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

    def test_dag_can_walk_back_and_the_camera_follows_him(self):
        w = world()
        P = stand(w, 30)
        run(w, 5)
        far = w.cam
        self.assertGreater(far, 0)
        run(w, 150, left=True)
        self.assertLess(P.x, 30 * T - 100, 'Dag walked back')
        self.assertLess(w.cam, far, 'the camera came back with him')
        self.assertGreaterEqual(P.x - w.cam, 100 - 3, 'and kept him on screen')

    def test_dag_stops_at_the_left_edge_of_the_level(self):
        w = world()
        P = stand(w, 3)
        run(w, 120, left=True)
        self.assertEqual(P.x, 0)
        self.assertEqual(w.cam, 0)

    def test_the_camera_never_goes_past_either_end_of_the_level(self):
        w = world()
        P = stand(w, 3)
        for x in range(0, w.L.len * T, 7):
            P.x = x
            w.update_camera()
            self.assertGreaterEqual(w.cam, 0)
            self.assertLessEqual(w.cam, w.max_cam())

    def test_enemies_left_behind_wait_off_screen_instead_of_vanishing(self):
        w = world()
        stand(w, 50)
        e = critter(5 * T, 13 * T - 14)
        w.enemies = [e]
        w.cam = 40 * T
        before = e.x
        run(w, 30)
        self.assertIn(e, w.enemies)
        self.assertEqual(e.x, before, 'it is paused while far away')

    def ledge(self):
        """Dag running off the end of a ledge into a pit."""
        row = 'G' * 12 + '.' * 10 + 'G' * 38
        w = world(flat_level(rows={13: row, 14: row}))
        P = stand(w, 10)
        P.vx = 1.6
        frames = 0
        while P.on and frames < 60:
            w.step(inp(right=True))
            frames += 1
        self.assertFalse(P.on, 'he ran off the ledge')
        return w, P

    def test_a_jump_just_after_running_off_a_ledge_still_counts(self):
        w, P = self.ledge()
        run(w, 3, right=True)
        w.step(inp(right=True, jump=True, jump_pressed=True))
        self.assertLess(P.vy, -4)

    def test_a_jump_long_after_leaving_the_ledge_does_not(self):
        w, P = self.ledge()
        run(w, 9, right=True)
        w.step(inp(right=True, jump=True, jump_pressed=True))
        self.assertEqual(w.state, 'play')
        self.assertGreater(P.vy, 0)

    def test_there_is_no_second_jump_in_the_air(self):
        w = world()
        P = stand(w, 6)
        w.step(inp(jump=True, jump_pressed=True))
        run(w, 2, jump=True)
        vy = P.vy
        w.step(inp(jump=True, jump_pressed=True))
        self.assertGreater(P.vy, vy, 'still slowing down, not a fresh jump')

    def test_a_jump_pressed_just_before_landing_happens_on_landing(self):
        w = world()
        P = stand(w, 6)
        P.y -= 12
        P.vy, P.on = 3, False
        w.step(inp(jump=True, jump_pressed=True))      # still in the air
        self.assertFalse(P.on)
        for _ in range(5):
            w.step(inp(jump=True))
            if P.vy < -4:
                break
        self.assertLess(P.vy, -4, 'the press was remembered and he jumped as he landed')

    def test_an_old_press_is_forgotten(self):
        w = world()
        P = stand(w, 6)
        P.y -= 60
        P.vy, P.on = 0, False
        w.step(inp(jump=True, jump_pressed=True))
        while not P.on:
            w.step(inp())
        self.assertGreaterEqual(P.vy, 0)

    def test_a_stomp_leaves_no_ground_jump_behind(self):
        w = world()
        P = stand(w, 6)
        P.y -= 20
        P.vy, P.on = 2, False
        w.P.coyote = 5                      # he had only just stepped off a ledge
        w.enemies = [critter(P.x, P.y + P.h - 4)]
        w.step(inp())
        self.assertLess(P.vy, 0, 'bounced')
        vy = P.vy
        w.step(inp(jump=True, jump_pressed=True))
        self.assertGreater(P.vy, vy, 'no second, full jump in mid-air')

    def test_the_camera_looks_ahead_the_way_dag_runs(self):
        w = world()
        P = stand(w, 30)
        run(w, 150)                      # let the camera catch up with where Dag was put
        run(w, 60, right=True)
        self.assertLess(P.x - w.cam, W / 2, 'running right: more of the level to his right')
        run(w, 200, left=True)
        self.assertGreater(P.x - w.cam, W / 2, 'running left: more of the level to his left')

    def test_the_camera_glides_when_dag_turns(self):
        w = world()
        P = stand(w, 30)
        run(w, 150)                      # let the camera catch up with where Dag was put
        run(w, 60, right=True)
        cam = w.cam
        w.step(inp(left=True))
        self.assertLessEqual(abs(w.cam - cam), 4)

    def screen_x_after_turning(self, frames):
        """Run right until the camera settles, then turn left for `frames` frames and stop.
        Returns how far the view moved, beyond what Dag himself moved."""
        w = world()
        P = stand(w, 30)
        run(w, 150)
        run(w, 120, right=True)
        before = P.x - w.cam
        run(w, frames, left=True)
        run(w, 60)
        return abs((P.x - w.cam) - before), w

    def test_a_quick_turn_barely_moves_the_view(self):
        moved, _ = self.screen_x_after_turning(10)
        self.assertLessEqual(moved, 12)

    def test_turning_for_good_shifts_the_view_only_a_little(self):
        moved, w = self.screen_x_after_turning(240)
        self.assertLessEqual(moved, 2 * w.LOOK + 2 * w.CAM_SLACK)

    def test_the_view_never_shifts_faster_than_dag_moves_plus_a_little(self):
        w = world()
        P = stand(w, 30)
        run(w, 150)
        run(w, 120, right=True)
        for i in range(200):
            x, cam = P.x, w.cam
            w.step(inp(left=True))
            self.assertLessEqual(abs((w.cam - cam) - (P.x - x)), abs(P.x - x) + w.LOOK_RATE + 0.01)

    def test_dag_always_stays_well_on_screen(self):
        w = world()
        P = stand(w, 30)
        run(w, 150)                      # let the camera catch up with where Dag was put
        for i in range(600):
            w.step(inp(right=(i // 50) % 2 == 0, left=(i // 50) % 2 == 1, run=True))
            if w.cam > 0:
                self.assertGreaterEqual(P.x - w.cam, w.CAM_EDGE - 0.01)
            self.assertLessEqual(P.x + P.w - w.cam, W - w.CAM_EDGE + 0.01)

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


class Snowballs(unittest.TestCase):
    def frosty(self):
        w = world()
        stand(w, 6, size=2)
        return w

    def test_the_run_button_throws_a_snowball_in_frost_form(self):
        w = self.frosty()
        w.step(inp(run=True, run_pressed=True))
        self.assertEqual(len(w.snowballs), 1)

    def test_no_snowball_without_the_frost_crystal(self):
        w = world()
        stand(w, 6, size=1)
        w.step(inp(run=True, run_pressed=True))
        self.assertEqual(w.snowballs, [])

    def test_only_two_snowballs_at_once(self):
        w = self.frosty()
        for _ in range(4):
            w.step(inp(run=True, run_pressed=True))
        self.assertEqual(len(w.snowballs), 2)

    def test_a_snowball_flies_the_way_dag_faces(self):
        w = self.frosty()
        w.P.face = -1
        w.step(inp(run=True, run_pressed=True))
        self.assertLess(w.snowballs[0].vx, 0)

    def test_a_snowball_bounces_along_the_ground(self):
        w = self.frosty()
        w.step(inp(run=True, run_pressed=True))
        ball = w.snowballs[0]
        ground = 13 * T - ball.h
        landings, rising, prev = 0, False, ball.y
        for _ in range(120):
            if not w.snowballs:
                break
            w.step(inp())
            self.assertLessEqual(ball.y, ground + 0.01, 'never sinks into the ground')
            if ball.vy < 0 and not rising:
                landings += 1
            rising = ball.vy < 0
        self.assertGreaterEqual(landings, 3, 'it bounced more than once')
        self.assertGreater(ball.x, 6 * T + 100, 'and kept going forward')

    def test_a_snowball_runs_out_of_bounce(self):
        w = self.frosty()
        w.cam = 0
        w.step(inp(run=True, run_pressed=True))
        ball = w.snowballs[0]
        ball.vx = 0.2                       # slow, so it stays on screen
        for _ in range(400):
            if not w.snowballs:
                break
            w.step(inp())
        self.assertEqual(w.snowballs, [])
        self.assertEqual(ball.bounces, w.SNOWBALL_BOUNCES + 1)

    def test_a_snowball_stops_at_a_wall(self):
        L = flat_level(rows={12: '.' * 12 + 'S', 11: '.' * 12 + 'S', 10: '.' * 12 + 'S'})
        w = world(L)
        stand(w, 6, size=2)
        w.step(inp(run=True, run_pressed=True))
        ball = w.snowballs[0]
        for _ in range(60):
            if not w.snowballs:
                break
            w.step(inp())
        self.assertEqual(w.snowballs, [])
        self.assertLess(ball.x, 12 * T)

    def test_a_snowball_knocks_out_an_enemy_and_is_used_up(self):
        w = self.frosty()
        w.step(inp(run=True, run_pressed=True))
        e = critter(w.P.x + 50, 13 * T - 14)
        w.enemies = [e]
        for _ in range(40):
            if e.state == 'flip':
                break
            w.step(inp())
        self.assertEqual(e.state, 'flip')
        self.assertEqual(w.snowballs, [])


    def test_a_snowball_bounces_on_a_moving_platform(self):
        L = flat_level(rows={13: 'G' * 8 + '.' * 30 + 'G' * 22, 14: 'G' * 8 + '.' * 30 + 'G' * 22})
        w = world(L)
        stand(w, 6, size=2)
        pl = Body(9 * T, 10 * T, 48, 8, axis='x', ox=9 * T, oy=10 * T, phase=0, dx=0.0, dy=0.0)
        w.platforms = [pl]
        w.step(inp(run=True, run_pressed=True))
        ball = w.snowballs[0]
        ball.x, ball.y, ball.vy = pl.x + 20, pl.y - 20, 2.0
        for _ in range(12):
            w.step(inp())
            self.assertLessEqual(ball.y + ball.h, pl.y + 0.01, 'never sinks into the platform')
        self.assertEqual(ball.bounces, 1)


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

    def test_a_power_box_gives_a_frost_crystal_to_big_dag(self):
        w = self.head_butt('P', size=1)
        self.assertEqual([i.type for i in w.items], ['crystal'])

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


    def test_lives_stop_at_99(self):
        w = world()
        w.run['lives'] = 99
        w.run['gems'] = 99
        w.add_gem()
        self.assertEqual(w.run['lives'], 99)

    def test_bumping_a_block_knocks_out_an_enemy_standing_on_it(self):
        L = flat_level(rows={9: '.' * 10 + 'B'})
        w = world(L)
        stand(w, 3)
        e = critter(10 * T + 1, 9 * T - 14)
        e.vx = 0
        w.enemies = [e]
        w.bump_tile(10, 9)
        self.assertEqual(e.state, 'flip')

    def test_bumping_a_block_makes_a_power_up_on_it_hop(self):
        w = world(flat_level(rows={9: '.' * 10 + 'B'}))
        it = Body(10 * T + 1, 9 * T - 14, 14, 14, type='berry', rise=0, vx=1.1)
        w.items = [it]
        w.bump_tile(10, 9)
        self.assertLess(it.vy, 0)

    def test_bumping_a_block_collects_a_gem_sitting_on_it(self):
        w = world(flat_level(rows={8: '.' * 10 + 'C', 9: '.' * 10 + 'B'}))
        w.bump_tile(10, 9)
        self.assertEqual(w.rows[8][10], ' ')
        self.assertEqual(w.run['gems'], 1)


class PowerUps(unittest.TestCase):
    def test_a_waffle_heart_slides_off_and_turns_at_walls(self):
        w = world(flat_level(rows={12: '.' * 16 + 'S'}))
        stand(w, 3)
        it = Body(12 * T, 13 * T - 14, 14, 14, type='berry', rise=0, vx=1.1)
        w.items = [it]
        for _ in range(80):
            w.update_items()
        self.assertLess(it.vx, 0, 'it bounced off the stone and came back')

    def test_a_waffle_heart_falls_into_a_pit_and_is_gone(self):
        row = 'G' * 14 + '.' * 4 + 'G' * 42
        w = world(flat_level(rows={13: row, 14: row}))
        stand(w, 3)
        w.items = [Body(12 * T, 13 * T - 14, 14, 14, type='berry', rise=0, vx=1.1)]
        for _ in range(200):
            w.update_items()
        self.assertEqual(w.items, [])

    def test_the_waffle_heart_makes_small_dag_big(self):
        w = world()
        P = stand(w, 6)
        w.items = [Body(P.x, P.y, 14, 14, type='berry', rise=0, vx=0)]
        w.update_items()
        self.assertEqual((P.size, P.h), (1, 21))

    def test_a_frost_crystal_taken_by_small_dag_makes_him_snowball_dag_at_full_height(self):
        w = world()
        P = stand(w, 6)
        w.items = [Body(P.x, P.y, 14, 14, type='crystal', rise=0, vx=0)]
        w.update_items()
        self.assertEqual((P.size, P.h, P.y + P.h), (2, 21, 13 * T))


class Enemies(unittest.TestCase):
    def drop_on(self, kind):
        w = world()
        P = stand(w, 10)
        e = critter(P.x, P.y + 20, kind)
        e.y = 13 * T - 14
        w.enemies = [e]
        P.y = e.y - P.h - 1
        P.vy = 3
        P.on = False
        w.step(inp())
        return w, e

    def test_stomping_a_lemming_flattens_it_and_bounces_dag(self):
        w, e = self.drop_on('lemming')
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
        shell = critter(10 * T, 13 * T - 14, 'snail')
        shell.state, shell.vx = 'kicked', 3.6
        other = critter(13 * T, 13 * T - 14)
        w.enemies = [shell, other]
        run(w, 30)
        self.assertEqual(other.state, 'flip')

    def test_stomping_a_hedgehog_hurts(self):
        w, e = self.drop_on('hedgehog')
        self.assertEqual(w.state, 'dying')

    def test_a_shell_left_alone_wakes_up_and_walks_again(self):
        w, e = self.drop_on('snail')
        w.P.x = 3 * T
        for _ in range(500):
            w.step(inp())
        self.assertEqual(e.state, 'walk')

    def test_a_kicked_shell_bounces_off_a_wall(self):
        w = world(flat_level(rows={12: '.' * 20 + 'S'}))
        stand(w, 3)
        shell = critter(15 * T, 13 * T - 14, 'snail')
        shell.state, shell.vx = 'kicked', 3.6
        w.enemies = [shell]
        run(w, 20)
        self.assertLess(shell.vx, 0)

    def test_a_kicked_shell_coming_back_hurts_dag(self):
        w = world()
        P = stand(w, 10, size=1)
        shell = critter(P.x + P.w + 1, 13 * T - 14, 'snail')
        shell.state, shell.vx, shell.grace = 'kicked', -3.6, 0
        w.enemies = [shell]
        w.step(inp())
        self.assertEqual(P.size, 0)

    def test_stomping_a_moving_shell_stops_it(self):
        w = world()
        P = stand(w, 10)
        shell = critter(P.x, 13 * T - 14, 'snail')
        shell.state, shell.vx = 'kicked', 0.0
        w.enemies = [shell]
        P.y, P.vy, P.on = shell.y - P.h - 1, 3, False
        w.step(inp())
        self.assertEqual((shell.state, shell.vx), ('shell', 0))
        self.assertLess(P.vy, 0)

    def test_enemies_walking_into_each_other_turn_around(self):
        w = world()
        stand(w, 3)
        a, b = critter(12 * T, 13 * T - 14), critter(12 * T + 10, 13 * T - 14)
        a.vx, b.vx = 0.5, -0.5
        w.enemies = [a, b]
        w.update_enemies(inp())
        self.assertLess(a.vx, 0)
        self.assertGreater(b.vx, 0)

    def test_a_kicked_shell_knocks_out_a_hedgehog(self):
        w = world()
        stand(w, 3)
        hog = critter(12 * T, 13 * T - 14, 'hedgehog')
        shell = critter(12 * T - 14, 13 * T - 14, 'snail')
        shell.state, shell.vx = 'kicked', 3.6
        w.enemies = [shell, hog]
        run(w, 5)
        self.assertEqual(hog.state, 'flip')

    def test_a_hit_shrinks_big_dag_and_he_blinks_for_a_while(self):
        w = world()
        P = stand(w, 10, size=1)
        w.hurt()
        self.assertEqual((P.size, P.h, w.state), (0, 14, 'play'))
        self.assertGreater(P.inv, 0)
        w.hurt()
        self.assertEqual(w.state, 'play')

    def test_a_hit_on_snowball_dag_only_takes_him_down_to_big_dag(self):
        w = world()
        P = stand(w, 10, size=2)
        w.hurt()
        self.assertEqual((P.size, w.state), (1, 'play'))
        self.assertEqual(P.y + P.h, 13 * T, 'still standing on the ground')
        self.assertGreater(P.inv, 0)
        P.inv = 0
        w.hurt()
        self.assertEqual((P.size, w.state), (0, 'play'))
        P.inv = 0
        w.hurt()
        self.assertEqual(w.state, 'dying')

    def test_a_hit_on_small_dag_loses_the_level(self):
        w = world()
        stand(w, 10)
        w.hurt()
        self.assertEqual(w.state, 'dying')
        run(w, 200)
        self.assertEqual(w.result, 'died')

    def test_stomps_in_a_row_score_more_each_time(self):
        w = world()
        w.bounce(inp())
        a = w.run['score']
        w.bounce(inp())
        self.assertGreater(w.run['score'] - a, a)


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

    def test_grabbing_the_pole_higher_is_worth_more(self):
        def points(feet_row):
            w = world()
            P = stand(w, w.L.flag - 1)
            P.y = feet_row * T - P.h
            before = w.run['score']
            w.start_flag()
            return w.run['score'] - before
        scores = [points(r) for r in (12, 10, 8, 6, 2)]
        self.assertEqual(scores, sorted(scores))
        self.assertEqual((scores[0], scores[-1]), (100, 5000))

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

    def test_passing_the_checkpoint_raises_its_pennant_and_tells_the_game(self):
        w = world()
        P = stand(w, w.L.checkpoint - 1)
        self.assertEqual(w.cp_raise, 0)
        run(w, 30, right=True)
        self.assertTrue(w.checkpoint)
        self.assertIn(('checkpoint',), w.events)
        run(w, 60)
        self.assertEqual(w.cp_raise, 1)

    def test_the_checkpoint_pole_stands_on_the_ground(self):
        w = world()
        self.assertEqual(w.checkpoint_ground(), 13 * T)

    def test_a_bouncing_snowball_makes_a_soft_sound(self):
        w = world()
        P = stand(w, 6)
        w.set_size(2)
        w.step(inp(run=True, run_pressed=True))
        run(w, 40)
        self.assertIn(('sfx', 'pat'), w.events)

    def test_the_checkpoint_pole_stands_on_the_floor_not_a_ceiling_or_a_box(self):
        w = world(flat_level(rows={0: 'G' * 60, 1: 'G' * 60, 9: '.' * 20 + '?'}))
        self.assertEqual(w.checkpoint_ground(), 13 * T)
        for lid in campaign.ORDER:
            L = level_mod.load(lid)
            if L.checkpoint and not L.boss:
                self.assertEqual(World(L).checkpoint_ground(), (8 if lid == '2-5' else 13) * T, lid)     # (that one is on a hill)

    def test_starting_from_a_checkpoint_he_stands_on_top_of_the_ground(self):
        hill = {y: '.' * 18 + 'G' * 6 for y in range(8, 13)}
        for L, top in ((flat_level(), 13), (flat_level(rows=hill), 8)):
            for size, form in ((0, ''), (1, ''), (2, 'horns'), (2, 'cloak'), (0, 'mouse')):
                w = world(L, run={'lives': 3, 'gems': 0, 'score': 0, 'size': size, 'form': form}, from_checkpoint=True)
                self.assertEqual(w.P.y + w.P.h, top * T, (top, size, form))
                run(w, 60)
                self.assertEqual((w.state, w.P.y + w.P.h, w.P.x), ('play', top * T, L.checkpoint * T + 2))

    def test_starting_from_the_checkpoint_the_camera_is_already_settled(self):
        w = world(from_checkpoint=True)
        cam = w.cam
        run(w, 30)
        self.assertEqual(w.cam, cam)

    def test_starting_from_the_checkpoint_shows_its_pennant_up(self):
        self.assertEqual(world(from_checkpoint=True).cp_raise, 1)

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
        self.assertIs(w.P.riding, pl)
        offset = P.x - pl.x
        run(w, 60)
        self.assertIs(w.P.riding, pl)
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
