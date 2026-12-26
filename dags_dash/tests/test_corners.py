"""The corners of the rules: what happens when two things meet, at the edges of the map, and when it
goes wrong for Dag."""
import unittest

from tests.helpers import Body, T, critter, flat_level, inp, run, stand, world
from tests.test_bosses import drop_on_boss, enter_arena
from tests.test_lifts_and_vines import ride
from tests.test_rooms import go_down, text as room_text, through
from game import bosses, level as level_mod, moves
from game.consts import H
from game.world import STAR_TIME, World


def sounds(w):
    return [e[1] for e in w.take_events() if e[0] == 'sfx']


def add(w, x, kind='lemming', **kw):
    e = critter(x, 13 * T - 14, kind)
    e.on, e.wings = True, False
    for k, v in kw.items():
        setattr(e, k, v)
    w.enemies.append(e)
    return e


class Giants(unittest.TestCase):
    """Each state a giant only reaches when Dag does not hurry it along."""
    def until(self, w, state, frames=1500, **held):
        for _ in range(frames):
            w.P.inv = 999
            if w.boss.state == state:
                return w.boss
            w.step(inp(**held))
        self.fail(f'{w.boss.name} never came to {state}')

    def test_the_moose_winds_up_charges_hits_the_wall_and_comes_round(self):
        w = enter_arena('1-B')
        b = self.until(w, 'windup')
        self.assertEqual(b.vx, 0)
        self.until(w, 'charge')
        self.assertGreater(abs(b.vx), 2.5)
        self.assertFalse(b.stompable(), 'those antlers!')
        self.until(w, 'dazed')
        self.assertTrue(b.stompable())
        self.until(w, 'walk')
        self.assertGreater(b.t, 80)

    def test_a_hurt_moose_shakes_snails_out_of_the_trees(self):
        w = enter_arena('1-B')
        b = self.until(w, 'walk')
        b.hp = 4
        w.enemies = []
        self.until(w, 'dazed')
        self.assertEqual([e.type for e in w.enemies], ['snail'])

    def test_the_mole_throws_three_shards_rests_and_digs_down_again(self):
        w = enter_arena('2-B')
        b = self.until(w, 'throw')
        seen = []           # the shards themselves: an id can be used again once one has gone
        while b.state == 'throw':
            w.P.inv = 999
            w.step(inp())
            seen += [h for h in w.hazards if h.kind == 'shard' and not any(h is s for s in seen)]
        self.assertEqual((len(seen), b.state), (3, 'rest'))
        self.until(w, 'sink')
        self.until(w, 'under')
        self.assertFalse(b.shown)

    def test_a_tired_out_mole_throws_one_more_and_rests_less(self):
        w = enter_arena('2-B')
        b = self.until(w, 'up')
        b.hp = 3
        self.until(w, 'throw')
        self.assertEqual(b.count, 4)

    def test_the_mole_hurts_anyone_it_comes_up_under(self):
        w = enter_arena('2-B')
        b = self.until(w, 'rumble')
        w.P.inv = 0
        w.set_size(1)
        b.t = 1
        w.P.x, w.P.y = b.x + 4, b.y + 4
        w.step(inp())
        self.assertEqual(w.P.size, 0)

    def test_the_eagle_flies_up_again_if_nobody_takes_the_chance(self):
        w = enter_arena('3-B')
        b = self.until(w, 'landed', 4000)
        self.until(w, 'rise')
        self.assertFalse(b.stompable())

    def test_a_beaten_giant_cannot_be_beaten_again(self):
        w = enter_arena('1-B')
        w.boss.hit(w, 99)
        score = w.level_score
        w.boss.hit(w, 99)
        self.assertEqual((w.boss.hp, w.level_score), (0, score))

    def test_a_plain_boss_has_no_picture_and_does_not_mind_a_hit(self):
        b = bosses.Boss(100, 200)
        with self.assertRaises(NotImplementedError):
            b.sprite(None)
        b.after_hit(None)

    def test_a_snowball_hurts_only_a_giant_that_is_open_to_it(self):
        w = enter_arena('1-B')
        b = self.until(w, 'dazed')
        hp = b.hp
        w.snowballs = [Body(b.x + 10, b.y + 10, 6, 6, t=0, bounces=0)]
        w.snowballs[0].vx = w.snowballs[0].vy = 0.5
        w.step(inp())
        self.assertEqual((b.hp, w.snowballs), (hp - 1, []))
        b.state, b.inv = 'charge', 0
        w.snowballs = [Body(b.x + 10, b.y + 10, 6, 6, t=0, bounces=0)]
        w.snowballs[0].vx = w.snowballs[0].vy = 0.5
        w.step(inp())
        self.assertEqual(b.hp, hp - 1)

    def test_a_kicked_shell_hurts_a_giant_and_is_spent(self):
        w = enter_arena('1-B')
        b = self.until(w, 'dazed')
        hp = b.hp
        e = add(w, b.x + 4, 'snail', state='kicked', vx=3.6)
        w.step(inp())
        self.assertEqual(b.hp, hp - 1)
        self.assertNotIn(e, w.enemies)


class Thrown(unittest.TestCase):
    def test_what_a_giant_throws_stops_for_a_moment_with_the_world(self):
        w = world()
        p = bosses.Projectile('log', 100, 100, 8, 8, vx=2)
        w.easy, w.frame = True, 4
        p.update(w)
        self.assertEqual(p.x, 100)
        w.frame = 5
        p.update(w)
        self.assertEqual(p.x, 102)

    def test_it_bounces_then_breaks_and_off_the_map_it_is_gone(self):
        w = world()
        p = bosses.Projectile('egg', 100, 12 * T, 8, 8, bounces=1)
        for _ in range(60):
            p.update(w)
            if p.vy < 0:
                break
        self.assertEqual(p.bounces, 0)
        for _ in range(60):
            p.update(w)
        self.assertTrue(p.dead)
        p = bosses.Projectile('log', 100, H + 30, 8, 8)
        p.update(w)
        self.assertTrue(p.dead)

    def test_it_does_not_last_for_ever(self):
        w = world()
        p = bosses.Projectile('log', 100, 12 * T, 8, 8, rolls=True, life=5)
        for _ in range(7):
            p.update(w)
        self.assertTrue(p.dead)


class Checkpoint(unittest.TestCase):
    def test_everything_before_it_is_left_out_but_mittens_and_planks_stay(self):
        row = '.' * 6 + 'l.s.h.v.g.w.*._.y'
        deep = {10: row, 12: '.' * 7 + 'm', 11: '.' * 8 + 'e'}
        gap = 'G' * 9 + '.' * 4 + 'G' * 47
        L = flat_level(checkpoint=20, water=12, rows={**deep, 13: gap, 14: gap})
        L.ents.append(('salmon', 10, 12))
        fresh, late = World(L), World(L, from_checkpoint=True)
        self.assertEqual({e.type for e in fresh.enemies}, {'lemming', 'snail', 'hedgehog', 'fox', 'gull', 'jelly', 'salmon', 'eel'})
        self.assertEqual(late.enemies, [])
        self.assertEqual((len(late.mittens), len(late.platforms), len(late.hazards)), (1, 1, 1))
        self.assertEqual(late.cp_raise, 1.0)

    def test_the_second_round_is_harder_in_the_cellar_too(self):
        rows = level_mod.parse(room_text(), 'T-1')
        rows.room.rows[9][5] = rows.room.rows[9][8] = 'P'
        w = World(rows, hard=True)
        self.assertEqual([w.other['rows'][9][x] for x in (5, 8)], ['P', '?'])


class Hatches(unittest.TestCase):
    def level(self):
        return level_mod.parse(room_text(), 'T-1')

    def test_he_lets_go_of_a_shell_and_stands_up_going_in(self):
        w = World(self.level())
        w.set_size(1)
        e = add(w, 10 * T, 'snail', state='shell', t=600)
        w.pick_up(e)
        stand(w, 10, 1)
        w.step(inp(down=True, run=True))
        self.assertEqual(w.trans, 'down')
        self.assertEqual((w.P.carry, e.state), (None, 'shell'))
        through(w)
        self.assertEqual((w.area, w.P.crouch, w.P.h), ('room', False, 21))

    def test_the_lunchbox_stays_shut_on_the_way(self):
        w = World(self.level(), {'lives': 3, 'gems': 0, 'score': 0, 'size': 0, 'reserve': 3})
        stand(w, 10)
        w.step(inp(down=True))
        self.assertFalse(w.use_reserve())
        through(w)
        self.assertTrue(w.use_reserve())
        self.assertEqual(w.P.star, STAR_TIME)

    def test_down_on_the_way_out_only_or_off_the_map_does_nothing(self):
        w = World(self.level())
        stand(w, 40)
        w.step(inp(down=True))
        self.assertIsNone(w.trans)
        w.P.x, w.P.y, w.P.on = -40, 13 * T - 14, True
        self.assertFalse(w.try_hatch(w.P, inp(down=True)))

    def test_a_column_with_no_floor_is_at_the_bottom(self):
        gap = 'G' * 30 + '.' * 3 + 'G' * 27
        w = world(flat_level(rows={13: gap, 14: gap}))
        self.assertEqual((w.ground_at(31), w.ground_at(5)), (15 * T, 13 * T))


class Edges(unittest.TestCase):
    def test_he_stops_at_both_ends_of_the_map(self):
        w = world()
        P = stand(w, 1)
        run(w, 60, left=True, run=True)
        self.assertEqual((P.x, P.vx <= 0.01), (0, True))
        w.L.flag = 0                    # (or he would slide down the pole)
        P.x, P.vx = w.L.len * T - P.w - 1, 2.5
        w.state, w.P.inv = 'play', 99
        w.update_player(inp(right=True, run=True))
        self.assertEqual((P.x, P.vx), (w.L.len * T - P.w, 0))

    def test_in_a_giants_arena_the_screen_stops_him(self):
        w = enter_arena('1-B')
        P = w.P
        P.x = w.cam + 2
        for _ in range(40):
            P.inv = 99
            w.step(inp(left=True))
            self.assertGreaterEqual(P.x, w.cam)

    def test_a_charge_at_the_edge_of_the_map_is_a_bump(self):
        w = world()
        w.set_form('horns')
        P = w.P
        P.x, P.face, P.charge = 0, -1, 10
        self.assertFalse(w.ram_wall(P))
        self.assertEqual(P.charge, 0)
        self.assertGreater(P.vx, 0)

    def test_there_are_no_slopes_off_the_map(self):
        w = world(flat_level(rows={12: '.' * 10 + '/'}))
        self.assertIsNone(w.slope_ground(Body(-40, 190, 10, 14)))
        self.assertIsNotNone(w.slope_ground(Body(10 * T, 13 * T - 18, 12, 14)))


class Storm(unittest.TestCase):
    def test_lightning_comes_down_to_the_ground_the_water_or_the_bottom(self):
        gap = 'G' * 30 + '.' * 10 + 'G' * 20
        w = world(flat_level(storm='yes', rows={13: gap, 14: gap}))
        self.assertEqual((w.bolt_foot(5 * T), w.bolt_foot(32 * T)), (13 * T, H))
        w = world(flat_level(storm='yes', water=13, rows={13: gap, 14: gap}))
        self.assertLess(w.bolt_foot(32 * T), 15 * T)

    def test_it_strikes_him_unless_there_is_something_overhead(self):
        for roof, state in (('', 'dying'), ('.' * 8 + 'SSSSS', 'play')):
            w = world(flat_level(rows={5: roof}))
            P = stand(w, 10)
            w.bolt_x, w.bolt_t = P.x + 6, 10
            run(w, 12)
            self.assertEqual(w.state, state)

    def test_it_knocks_out_enemies_but_not_jellyfish(self):
        w = world()
        stand(w, 3)
        a, b = add(w, 200, vx=0), add(w, 200, 'jelly', oy=13 * T - 14)
        w.bolt_x, w.bolt_t = 207, 10
        w.update_storm()
        self.assertEqual((a.state, b.state), ('flip', 'walk'))


class Pounding(unittest.TestCase):
    def drop(self, w, x, y):
        P = w.P
        P.x, P.y, P.on, P.vy = x, y, False, 1.0
        w.step(inp(down=True))
        return P

    def test_hitting_water_ends_it(self):
        w = world(flat_level(water=8, shore=0, rows={}))
        w.set_size(1)
        P = self.drop(w, 100, 60)
        self.assertTrue(P.pound)
        run(w, 60, down=True)
        self.assertFalse(P.pound)
        self.assertEqual(w.state, 'play')

    def test_on_a_spring_or_a_plank_there_is_nothing_to_smash(self):
        w = world(flat_level(rows={9: '.' * 10 + '_'}))
        w.set_size(1)
        P = self.drop(w, 10 * T + 12, 40)
        w.take_events()
        run(w, 40, down=True)
        self.assertIsNotNone(w.P.riding)
        self.assertFalse(P.pound)
        self.assertNotIn('break', sounds(w))


class Shells(unittest.TestCase):
    def test_a_shell_knocked_out_of_his_hands_is_forgotten(self):
        w = world()
        stand(w, 10)
        e = add(w, 11 * T, 'snail', state='shell')
        w.pick_up(e)
        e.state = 'flip'
        w.step(inp(run=True))
        self.assertIsNone(w.P.carry)

    def test_stepping_into_water_he_lets_go(self):
        w = world(flat_level(water=11, shore=0))
        P = w.P
        e = add(w, P.x, 'snail', state='shell')
        P.y = 12 * T
        w.pick_up(e)
        w.update_carry(inp(run=True))
        self.assertIsNone(w.P.carry)
        self.assertEqual(e.state, 'shell')

    def test_one_just_set_down_is_not_kicked_straight_away(self):
        w = world()
        P = stand(w, 10)
        e = add(w, P.x + 4, 'snail', state='shell', t=300, grace=10, vx=0)
        w.touch_enemy(e, inp())
        self.assertEqual(e.state, 'shell')
        e.grace = 0
        w.touch_enemy(e, inp())
        self.assertEqual(e.state, 'kicked')

    def test_stomping_a_still_one_kicks_it_and_stomping_a_sliding_one_stops_it(self):
        w = world()
        P = stand(w, 10)
        e = add(w, P.x + 4, 'snail', state='shell', t=300, vx=0)
        P.y, P.vy, P.on = e.y - P.h + 3, 2.0, False
        w.touch_enemy(e, inp())
        self.assertEqual((e.state, P.vy), ('kicked', -4))
        P.vy = 2.0
        w.touch_enemy(e, inp())
        self.assertEqual((e.state, e.vx), ('shell', 0))

    def test_one_thrown_straight_up_can_be_caught(self):
        w = world()
        P = stand(w, 10)
        e = add(w, P.x, 'snail', state='kicked', lobbed=True, vy=2.0)
        w.touch_enemy(e, inp())
        self.assertIsNone(w.P.carry, 'only with run held')
        w.touch_enemy(e, inp(run=True))
        self.assertIs(w.P.carry, e)

    def test_it_wakes_up_by_itself(self):
        w = world()
        stand(w, 3)
        e = add(w, 200, 'snail', state='shell', t=2, vx=0)
        run(w, 4)
        self.assertEqual(e.state, 'walk')
        self.assertLess(e.vx, 0.01, 'towards Dag, behind it' if e.vx else '')


class Crowds(unittest.TestCase):
    def test_two_that_meet_turn_round_whichever_comes_first(self):
        for order in (1, -1):
            w = world()
            stand(w, 3)
            for x, vx in [(200, 0.5), (208, -0.5)][::order]:
                add(w, x, vx=vx)
            w.step(inp())
            left, right = sorted(w.enemies, key=lambda e: e.x)
            self.assertLess(left.vx, 0)
            self.assertGreater(right.vx, 0)

    def test_one_that_meets_a_shell_turns_and_the_shell_stays(self):
        for wx, sx in ((200, 208), (208, 200)):
            w = world()
            stand(w, 3)
            shell = add(w, sx, 'snail', state='shell', t=300, vx=0)
            e = add(w, wx, vx=0.5 if wx < sx else -0.5)
            if wx > sx:
                w.enemies.reverse()
            w.step(inp())
            self.assertEqual(e.vx < 0, wx < sx)
            self.assertEqual(shell.vx, 0)

    def test_one_that_falls_off_the_map_is_gone(self):
        w = world()
        stand(w, 3)
        e = add(w, 200)
        e.y = H + 40
        w.step(inp())
        self.assertNotIn(e, w.enemies)

    def test_a_stomped_lemming_lies_flat_for_a_moment(self):
        w = world()
        stand(w, 3)
        e = add(w, 200, state='flat', t=3)
        run(w, 2)
        self.assertIn(e, w.enemies)
        run(w, 2)
        self.assertNotIn(e, w.enemies)


class Climbing(unittest.TestCase):
    def vine(self):
        w = world()
        w.vines = [Body(20 * T + 5, 40, 6, 13 * T - 40, top=40, bottom=13 * T, grow=False)]
        P = stand(w, 20)
        return w, P

    def test_he_takes_hold_standing_up_and_can_turn(self):
        w, P = self.vine()
        w.set_size(1)
        stand(w, 20, 1)
        P.crouch = True
        w.set_height(14)
        run(w, 6, up=True)
        self.assertEqual((P.climb, P.crouch, P.h), (True, False, 21))
        w.step(inp(up=True, left=True))
        self.assertEqual(P.face, -1)
        w.step(inp(up=True, right=True))
        self.assertEqual(P.face, 1)

    def test_down_at_the_foot_steps_off(self):
        w, P = self.vine()
        run(w, 10, up=True)
        self.assertTrue(P.climb)
        run(w, 30, down=True)
        self.assertEqual((P.climb, P.on), (False, True))

    def test_hanging_still_at_the_foot_he_stays_on(self):
        w, P = self.vine()
        run(w, 2, up=True)
        P.y = 13 * T - P.h + 1
        w.update_climb(P, inp())
        self.assertEqual((P.climb, P.y), (True, 13 * T - P.h))


class Planks(unittest.TestCase):
    def test_a_balance_lift_waits_to_come_home_while_he_is_in_the_way(self):
        w = world(flat_level(rows={7: '.' * 10 + 'b.....b'}))
        a, b = w.platforms
        a.state, a.t = 'gone', 1
        P = w.P
        P.x, P.y = a.ox + 10, a.oy - 4
        w.update_pair(a)
        self.assertEqual((a.state, a.t), ('gone', 10))
        stand(w, 3)
        a.t = 1
        w.update_pair(a)
        self.assertEqual((a.state, b.state, a.y), ('rope', 'rope', a.oy))

    def test_a_spring_is_in_the_way_from_both_sides(self):
        w = world(flat_level(rows={12: '.' * 20 + 'j'}))
        s, P = w.springs[0], w.P
        for x, side in ((s.x - 4, -1), (s.x + s.w - 4, 1)):
            P.x, P.y, P.vx = x, s.y, -side * 2.0
            w.push_out_of_springs(P)
            self.assertEqual(P.x, s.x - P.w if side < 0 else s.x + s.w)
            self.assertEqual(P.vx, 0)


class Things(unittest.TestCase):
    def item(self, w, kind, x=200, y=100, **kw):
        it = Body(x, y, 12, 12, type=kind, rise=0, **kw)
        w.items.append(it)
        return it

    def test_whatever_falls_off_the_map_is_gone(self):
        gap = 'G' * 10 + '.' * 10 + 'G' * 40
        for kind, life in (('star', 0), ('berry', 0), ('life', 0), ('cloak', 1), ('gem', 900)):
            w = world(flat_level(rows={13: gap, 14: gap}))
            stand(w, 3)
            self.item(w, kind, x=15 * T, y=200, life=life)
            run(w, 90)
            self.assertEqual(w.items, [], kind)

    def test_a_dropped_gem_does_not_wait_for_ever_but_a_cloak_does(self):
        w = world()
        stand(w, 3)
        self.item(w, 'gem', life=20)
        c = self.item(w, 'cloak', life=20)
        run(w, 60)
        self.assertEqual(w.items, [c])
        self.assertTrue(c.on)

    def test_the_brew_packs_what_he_had(self):
        for size, kept in ((0, 0), (1, 1), (2, 2)):
            w = world()
            P = stand(w, 10, size)
            self.item(w, 'brew', x=P.x, y=P.y)
            w.update_items()
            self.assertEqual((P.form, w.run.get('reserve', 0)), ('mouse', kept))

    def test_a_snowball_goes_out_against_a_ceiling_a_wall_or_the_water(self):
        w = world(flat_level(rows={6: '.' * 10 + 'SSSS'}))
        f = Body(11 * T, 7 * T + 1, 6, 6, t=0, bounces=0)
        f.vx, f.vy = 0.5, -4.0
        w.snowballs = [f]
        w.update_snowballs()
        self.assertEqual(w.snowballs, [])
        w = world(flat_level(water=10, shore=0))
        f = Body(100, 11 * T, 6, 6, t=0, bounces=0)
        f.vx, f.vy = 3.4, 1.0
        w.snowballs = [f]
        for _ in range(70):
            w.cam = max(0, f.x - 100)
            w.update_snowballs()
        self.assertEqual(w.snowballs, [])
        self.assertAlmostEqual(f.y, 11 * T)

    def test_a_snowball_falls_through_a_plank_that_is_gone(self):
        for state, on in (('still', True), ('gone', False)):
            w = world(flat_level(rows={9: '.' * 10 + '_'}))
            w.platforms[0].state = state
            f = Body(10 * T + 10, 9 * T - 8, 6, 6, t=0, bounces=0)
            f.vx, f.vy = 0.5, 4.0
            w.snowballs = [f]
            w.update_snowballs()
            self.assertEqual(f.bounces, int(on))

    def test_a_thing_in_a_levels_own_cellar_still_counts_the_boss_question(self):
        self.assertTrue(World(level_mod.load('1-B')).is_boss)
        self.assertFalse(World(level_mod.load('1-1')).is_boss)
        self.assertFalse(world().is_boss)


class Moving(unittest.TestCase):
    def test_horns_open_a_box_but_stop_there(self):
        w = world(flat_level(rows={12: '.' * 12 + '?'}))
        w.set_form('horns')
        P = stand(w, 10, 2)
        P.form, P.face = 'horns', 1
        gems = w.run['gems']
        w.step(inp(run=True, run_pressed=True))
        run(w, 12, run=True)
        self.assertEqual((w.rows[12][12], w.run['gems']), ('U', gems + 1))
        self.assertFalse(P.charge)

    def test_horns_go_through_bricks(self):
        w = world(flat_level(rows={12: '.' * 12 + 'B', 11: '.' * 12 + 'B'}))
        P = stand(w, 10, 2)
        w.set_form('horns')
        P.face = 1
        w.step(inp(run=True, run_pressed=True))
        run(w, 12, run=True)
        self.assertEqual((w.rows[12][12], w.rows[11][12]), (' ', ' '))
        self.assertGreater(P.x, 12 * T)

    def test_a_mouse_cannot_run_on_dry_land_as_if_it_were_water(self):
        w = world(flat_level(water=11, shore=20))
        w.set_form('mouse')
        P = w.P
        for x, on in ((10 * T, True), (30 * T, False)):
            P.x, P.y, P.vx, P.vy, P.on = x, w.surface() - P.h + 2, 2.6, 1.0, False
            w.run_on_water(P)
            self.assertEqual(P.on, on)

    def test_on_skis_holding_back_brakes_and_pushing_gets_him_going(self):
        w = world(flat_level(width=160, skis='yes'))
        P = stand(w, 5)
        run(w, 60, right=True)
        fast = P.vx
        self.assertGreater(fast, 1.0)
        w.step(inp(left=True))
        self.assertTrue(P.skid)
        run(w, 10, left=True)
        self.assertLess(P.vx, fast - 0.5)

    def test_on_skis_he_can_lean_a_little_in_the_air(self):
        xs = []
        for held in ({}, {'right': True}):
            w = world(flat_level(width=160, skis='yes'))
            P = w.P
            P.x, P.y, P.on, P.vx = 200, 60, False, 1.0
            run(w, 25, **held)
            xs.append(P.x)
        self.assertGreater(xs[1], xs[0])

    def test_the_lip_of_a_jump_throws_him(self):
        ramp = {12: '.' * 20 + '/' + 'G', 11: '.' * 21 + '/'}
        w = world(flat_level(width=160, skis='yes', rows=ramp))
        P = stand(w, 12)
        P.vx = 4.0
        up = 0
        for _ in range(60):
            w.step(inp())
            up = min(up, P.vy)
        self.assertLess(up, -2)

    def test_a_cart_that_hits_something_hurts_him_once_or_kills_him_when_small(self):
        for size, state in ((1, 'play'), (0, 'dying')):
            w = world(flat_level(width=160, cart='yes', rows={12: '.' * 20 + 'S', 11: '.' * 20 + 'S'}))
            P = stand(w, 17, size)
            run(w, 40)
            self.assertEqual(w.state, state)
            if size:
                self.assertEqual(P.size, 0)


class Creatures(unittest.TestCase):
    def test_a_steaming_kettle_is_not_stomped_and_does_not_hurt_from_above(self):
        w = world(flat_level(rows={12: '.' * 20 + 'q'}))
        e, P = w.enemies[0], w.P
        e.active = True
        e.t = next(t for t in range(400) if setattr(e, 't', t) or w.steaming(e))
        P.x, P.y, P.vy, P.on = e.x, e.y - P.h + 3, 2.0, False
        w.touch_enemy(e, inp())
        self.assertNotEqual(e.state, 'flip')
        self.assertEqual(w.state, 'play')


class Rides(unittest.TestCase):
    def test_a_ride_knocks_over_whoever_is_in_its_way(self):
        w = world(flat_level(width=160, surprise='20 1-1'))
        w.P.x = 20 * T
        e = add(w, 24 * T, vx=0)
        run(w, 60)
        self.assertNotEqual(e.state, 'walk')

    def test_under_a_roof_the_floor_is_found_too(self):
        roof = {0: 'S' * 60, 1: 'S' * 60}
        w = world(flat_level(rows=roof))
        self.assertEqual(w.floor_y(10 * T), 13 * T)
        w = world(flat_level(rows={**roof, 14: 'G' * 30 + '.' * 30}))
        self.assertEqual(w.floor_y(40 * T), 13 * T)
        gap = 'G' * 30 + '.' * 30
        self.assertIsNone(world(flat_level(flag=20, rows={13: gap, 14: gap})).floor_y(40 * T))

    def test_one_that_is_not_caught_gets_away_at_the_flag(self):
        w = world(flat_level(width=160, surprise='20 6-3'))
        w.P.x = 20 * T
        w.step(inp())
        s = w.surprise
        s.actors[0].x = w.L.flag * T
        w.step(inp())
        self.assertEqual((s.state, w.items), ('done', []))


class Fighting(unittest.TestCase):
    def test_horns_hurt_a_giant_that_is_open_to_it(self):
        w = enter_arena('1-B')
        w.set_form('horns')
        b, P = w.boss, w.P
        b.state, b.t, b.inv = 'dazed', 50, 0
        P.x, P.y, P.charge, P.face = b.x, b.y, 10, 1
        hp = b.hp
        w.ram_boss(P)
        self.assertEqual((b.hp, P.charge), (hp - 1, 0))
        P.charge = 10
        w.ram_boss(P)
        self.assertEqual(b.hp, hp - 1, 'not twice in a row')

    def test_a_stomp_on_a_giant_that_is_not_open_hurts_dag(self):
        w = enter_arena('1-B')
        w.boss.state, w.boss.t, w.boss.vx = 'charge', 90, 0.5
        hp = w.boss.hp
        drop_on_boss(w)
        run(w, 6)
        self.assertEqual((w.boss.hp, w.state), (hp, 'dying'))


class Loose(unittest.TestCase):
    def test_wading_in_crouched_he_stands_up_to_swim(self):
        w = world(flat_level(water=9, shore=0))
        w.set_size(1)
        P = w.P
        P.crouch = True
        w.set_height(14)
        P.y, P.on = 11 * T, False
        w.update_player(inp(down=True))
        self.assertEqual((P.crouch, P.h), (False, 21))

    def test_nobody_is_touched_on_the_back_of_a_surprise(self):
        w = world(flat_level(width=160, surprise='20 1-1'))
        w.P.x = 20 * T
        w.step(inp())
        e = add(w, w.P.x, 'hedgehog')
        w.touch_enemy(e, inp())
        self.assertEqual((w.state, e.state), ('play', 'walk'))

    def test_a_thrower_left_far_behind_is_over(self):
        from game.surprises import SURPRISES
        name = next(n for n, s in SURPRISES.items() if s.kind == 'launch')
        w = world(flat_level(width=160, surprise=f'20 {name}'))
        w.P.x = 20 * T
        for _ in range(500):
            w.P.inv = 999
            w.step(inp())
        self.assertNotEqual(w.surprise.state, 'done', 'it waves as long as he can see it')
        w.P.x = 110 * T
        for _ in range(60):
            w.P.inv, w.cam = 999, 100 * T
            w.step(inp())
        self.assertEqual(w.surprise.state, 'done')
