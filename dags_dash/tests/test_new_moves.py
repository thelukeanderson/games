"""Wall jumps, the cloak, the horns, the brew, slopes, skis, the mine cart and the chases."""
import unittest

from tests.helpers import Body, T, critter, flat_level, inp, run, stand, world
from game import level as level_mod, moves, saves
from game.world import World


def shaft(gap=4):
    """Two tall walls, `gap` columns of air between them, the left one at column 20."""
    row = '.' * 20 + 'S' + '.' * gap + 'S'
    return flat_level(rows={y: row for y in range(2, 13)})


def air(w, x, y, size=0, form=''):
    if form:
        w.set_form(form)
    else:
        w.set_size(size)
    P = w.P
    P.x, P.y, P.on, P.vx, P.vy = x, y, False, 0.0, 0.0
    w.P.coyote = 0
    return P


class Walls(unittest.TestCase):
    def test_holding_towards_a_wall_slides_slowly_down_it(self):
        w = world(shaft())
        P = air(w, 21 * T, 60)
        run(w, 50, left=True)
        self.assertEqual(P.wall, -1)
        self.assertAlmostEqual(P.vy, moves.WALL_SINK)
        run(w, 10)
        self.assertGreater(P.vy, 3, 'let go, and he falls')

    def test_a_wall_jump_springs_away_from_the_wall(self):
        w = world(shaft())
        P = air(w, 21 * T, 100)
        run(w, 20, left=True)
        w.step(inp(left=True, jump=True, jump_pressed=True))
        self.assertGreater(P.vx, 1.5)
        self.assertLess(P.vy, -4)
        self.assertEqual(P.face, 1)

    def test_two_walls_can_be_climbed_but_not_one(self):
        def climb(L):
            w = world(L)
            P = air(w, 21 * T, 150)
            best = P.y
            for n in range(400):
                side = w.wall_side(P)
                w.step(inp(jump=True, jump_pressed=bool(side) and P.vy > -2, left=P.face < 0, right=P.face > 0))
                best = min(best, P.y)
            return best
        self.assertLess(climb(shaft()), 60)
        one = flat_level(rows={y: '.' * 20 + 'S' for y in range(2, 13)})
        self.assertGreater(climb(one), 60)

    def test_no_wall_jump_by_the_ground_off_ice_or_off_the_edge_of_the_map(self):
        w = world(shaft())
        P = air(w, 21 * T, 13 * T - 14 - 6)
        self.assertEqual(w.wall_side(P), 0)
        row = '.' * 20 + 'I'
        w = world(flat_level(rows={y: row for y in range(2, 13)}))
        self.assertEqual(w.wall_side(air(w, 21 * T, 100)), 0)
        w = world()
        self.assertEqual(w.wall_side(air(w, 0, 100)), 0)

    def test_a_single_step_is_not_a_wall_for_big_dag(self):
        w = world(flat_level(rows={6: '.' * 20 + 'S'}))
        self.assertEqual(w.wall_side(air(w, 21 * T, 6 * T - 12, size=1)), 0)


class Cloak(unittest.TestCase):
    def test_holding_jump_glides(self):
        w = world()
        P = air(w, 100, 20, form='cloak')
        run(w, 60, jump=True, right=True)
        self.assertTrue(P.glide)
        self.assertEqual(P.vy, moves.GLIDE)
        run(w, 10, right=True)
        self.assertGreater(P.vy, 3)

    def test_nobody_else_can(self):
        for size in (0, 1, 2):
            w = world()
            P = air(w, 100, 20, size=size)
            run(w, 30, jump=True)
            self.assertGreater(P.vy, 3)

    def test_a_warm_wind_lifts_him_only_under_the_cloak(self):
        L = flat_level(rows={y: '.' * 6 + '^^^' for y in range(2, 13)})
        w = world(L)
        P = air(w, 7 * T, 150, form='cloak')
        run(w, 30, jump=True)
        self.assertLess(P.y, 120)
        w = world(L)
        P = air(w, 7 * T, 150, size=1)
        run(w, 30, jump=True)
        self.assertGreater(P.y, 160)

    def test_he_throws_no_snowballs_in_it(self):
        w = world()
        stand(w, 10)
        w.set_form('cloak')
        w.step(inp(run=True, run_pressed=True))
        self.assertEqual(w.snowballs, [])


class Horns(unittest.TestCase):
    def ram(self, rows, frames=24):
        w = world(flat_level(rows=rows))
        P = stand(w, 10)
        w.set_form('horns')
        P.y = 13 * T - P.h
        w.step(inp(run=True, run_pressed=True))
        run(w, frames, run=True)
        return w

    def test_a_charge_breaks_a_whole_heap_of_cracked_rock(self):
        w = self.ram({y: '.' * 14 + 'TTT' for y in range(9, 13)})
        self.assertFalse(any('T' in r for r in w.rows))
        self.assertGreater(w.P.x, 14 * T)

    def test_stone_stops_him_and_nothing_else_breaks_cracked_rock(self):
        w = self.ram({y: '.' * 14 + 'S' for y in range(9, 13)})
        self.assertEqual(w.P.charge, 0)
        self.assertLess(w.P.x + w.P.w, 14 * T + 1)
        w = world(flat_level(rows={12: '.' * 14 + 'T', 11: '.' * 14 + 'T'}))
        stand(w, 10, size=2)
        run(w, 90, run=True, right=True)
        self.assertEqual(w.rows[12][14], 'T')

    def test_it_knocks_over_even_a_hedgehog_and_is_over_in_half_a_second(self):
        w = world()
        stand(w, 10)
        w.set_form('horns')
        w.enemies = [critter(13 * T, 13 * T - 14, 'hedgehog')]
        w.step(inp(run=True, run_pressed=True))
        run(w, 23, run=True)
        self.assertEqual(w.enemies[0].state, 'flip')
        self.assertEqual((w.P.size, w.P.form, w.P.charge), (2, 'horns', 0))

    def test_one_charge_in_the_air_until_he_lands(self):
        w = world()
        P = air(w, 100, 40, form='horns')
        w.step(inp(run=True, run_pressed=True))
        self.assertTrue(P.charge)
        y = P.y
        run(w, 20, run=True)
        self.assertEqual(P.y, y, 'he flies flat')
        run(w, moves.CHARGE_REST + 6, run=True)
        w.step(inp(run=True, run_pressed=True))
        self.assertFalse(P.charge)

    def test_a_giant_that_is_open_takes_a_hit_and_one_that_is_not_does_not(self):
        from tests.test_bosses import enter_arena
        for state, lost in (('dazed', 1), ('intro', 0)):
            w = enter_arena('1-B')
            b = w.boss
            w.set_form('horns')
            b.state, b.t, b.inv = state, 100, 0
            w.P.x, w.P.y, w.P.face, w.P.charge = b.x - 4, b.y + b.h - w.P.h, 1, 10
            w.ram_boss(w.P)
            self.assertEqual(b.hp_max - b.hp, lost if b.vulnerable() or lost else 0)


class Mouse(unittest.TestCase):
    def test_he_fits_a_mouse_hole_and_nobody_else_does(self):
        rows = {11: '.' * 14 + 'SSSSSS', 12: '.' * 14 + 'QQQQQQ'}
        for size, form, through in ((0, 'mouse', True), (0, '', False), (1, '', False)):
            w = world(flat_level(rows=rows))
            P = stand(w, 12, size)
            if form:
                w.set_form(form)
            run(w, 160, right=True)
            self.assertEqual(P.x > 20 * T, through, (size, form))

    def test_he_never_grows_inside_one(self):
        w = world(flat_level(rows={11: '.' * 14 + 'SSSSSS', 12: '.' * 14 + 'QQQQQQ'}))
        P = stand(w, 15)
        w.set_form('mouse')
        w.hurt()
        self.assertEqual((P.form, P.h, w.state), ('mouse', moves.MOUSE_H, 'play'))
        w.run['reserve'] = 1
        self.assertFalse(w.reserve_useful())
        w.items = [Body(P.x, P.y, 14, 7, type='berry', rise=0)]
        w.step(inp())
        self.assertEqual(P.form, 'mouse')

    def test_a_hit_makes_him_himself_again(self):
        w = world()
        P = stand(w, 12)
        w.set_form('mouse')
        w.hurt()
        self.assertEqual((P.form, P.size, P.h, w.state, w.run['form']), ('', 0, 14, 'play', ''))

    def test_running_he_stays_on_top_of_the_water_and_standing_he_sinks(self):
        L = flat_level(water=10, rows={y: '.' * 6 + '.' * 40 for y in range(13)})
        w = world(L)
        P = air(w, 60, 140, form='mouse')
        P.vx = 1.6
        run(w, 120, right=True)
        self.assertEqual(P.y + P.h, 10 * T)
        run(w, 120)
        self.assertGreater(P.y, 10 * T)

    def test_he_bounces_off_creatures_without_hurting_them(self):
        w = world()
        P = stand(w, 12)
        w.set_form('mouse')
        w.enemies = [critter(12 * T, 13 * T - 14)]
        P.y, P.vy, P.on = 13 * T - 14 - 9, 3.0, False
        run(w, 3)
        self.assertLess(P.vy, 0)
        self.assertEqual((w.enemies[0].state, w.state), ('walk', 'play'))


class Carrying(unittest.TestCase):
    def test_the_boxes_hold_what_they_say(self):
        for c, form, size in (('1', 'cloak', 2), ('2', 'horns', 2), ('3', 'mouse', 0)):
            w = world(flat_level(rows={9: '.' * 12 + c}))
            P = stand(w, 12)
            w.bump_tile(12, 9)
            it = w.items[0]
            it.rise = 0
            it.y -= T
            P.x, P.y = it.x, it.y
            w.step(inp())
            self.assertEqual((P.form, P.size, w.run['form']), (form, size, form))

    def test_what_he_had_is_packed_and_can_be_put_on_again(self):
        w = world()
        P = stand(w, 12)
        w.set_form('cloak')
        w.items = [Body(P.x, P.y, 14, 14, type='horns', rise=0)]
        w.step(inp())
        self.assertEqual((P.form, w.run['reserve']), ('horns', 4))
        self.assertTrue(w.use_reserve())
        self.assertEqual((P.form, P.size), ('cloak', 2))

    def test_a_star_in_the_lunchbox_is_not_thrown_out_for_a_cloak(self):
        w = world()
        w.run['reserve'] = 3
        w.store(4, 0, 0)
        self.assertEqual(w.run['reserve'], 3)
        w.run['reserve'] = 1
        w.store(4, 0, 0)
        self.assertEqual(w.run['reserve'], 4)

    def test_a_hit_leaves_him_big_in_his_own_clothes(self):
        w = world()
        stand(w, 12)
        w.set_form('horns')
        w.hurt()
        self.assertEqual((w.P.form, w.P.size), ('', 1))

    def test_it_goes_with_him_to_the_next_level_and_into_the_save(self):
        w = world()
        w.set_form('mouse')
        again = World(flat_level(), run=w.run)
        self.assertEqual((again.P.form, again.P.h), ('mouse', moves.MOUSE_H))
        s = saves.new_slot()
        for size, form, kept in ((2, 'cloak', 'cloak'), (0, 'mouse', 'mouse'), (0, 'cloak', ''), (2, 'wings', ''), (2, 7, '')):
            self.assertEqual(saves.tidy(dict(s, size=size, form=form))['form'], kept)
        old = {k: v for k, v in s.items() if k != 'form'}
        self.assertEqual(saves.tidy(old)['form'], '')
        self.assertEqual(saves.give(dict(s, reserve=4), 'crystal'), 'life', 'one as good is there already')


def hill():
    """Flat, ten tiles down, flat, three up, flat."""
    rows = {}
    for i in range(10):
        rows[3 + i] = 'G' * (10 + i) + '\\' + '.' * 80
    g = [list(rows.get(y, '').ljust(80, '.')) for y in range(13)]
    for i in range(3):
        g[12 - i][50 + i] = '/'
        for y in range(13 - i, 13):
            g[y][50 + i] = 'G'
    for y in range(10, 13):
        for x in range(53, 80):
            g[y][x] = 'G'
    return {y: ''.join(r) for y, r in enumerate(g)}


class Slopes(unittest.TestCase):
    def level(self, **kw):
        rows = hill()
        L = flat_level(width=80, rows=rows, flag=76, checkpoint=40, **kw)
        return L

    def walk(self, w, x, y, frames, **held):
        P = w.P
        P.x, P.y, P.vx, P.vy, P.on = x, y, 0.0, 0.0, True
        off = 0
        for _ in range(frames):
            w.step(inp(**held))
            off += not P.on
            if not 8 * T < P.x < 62 * T and w.frame > 200:
                break
        return off

    def test_he_walks_and_runs_down_and_up_without_ever_leaving_the_ground(self):
        for held in (dict(right=True), dict(right=True, run=True)):
            w = world(self.level())
            off = self.walk(w, 5 * T, 3 * T - 14, 600, **held)
            self.assertLessEqual(off, 2, held)
            self.assertGreater(w.P.x, 60 * T)
            self.assertEqual(w.P.y + w.P.h, 10 * T)

    def test_and_back_again(self):
        w = world(self.level())
        self.walk(w, 60 * T, 10 * T - 14, 900, left=True, run=True)
        self.assertLess(w.P.x, 8 * T)
        self.assertEqual(w.P.y + w.P.h, 3 * T)

    def test_standing_still_on_one_he_stays_put_and_can_jump(self):
        w = world(self.level())
        P = w.P
        P.x, P.y = 15 * T, 3 * T
        run(w, 60)
        x, y = P.x, P.y
        self.assertTrue(P.on)
        run(w, 60)
        self.assertEqual((P.x, P.y), (x, y))
        w.step(inp(jump=True, jump_pressed=True))
        self.assertLess(P.vy, -4)

    def test_enemies_walk_them_too(self):
        w = world(self.level())
        w.P.x, w.P.y = 40 * T, 13 * T - 14
        e = critter(48 * T, 13 * T - 14)
        e.vx = 0.5
        w.enemies = [e]
        w.P.inv = 9999
        run(w, 300)
        self.assertGreater(e.x, 53 * T)
        self.assertEqual(e.y + e.h, 10 * T)


class Skis(unittest.TestCase):
    level = Slopes.level

    def test_the_hill_does_the_work_and_tucking_is_faster(self):
        top = []
        for tuck in (False, True):
            w = world(self.level(skis='yes'))
            P = w.P
            P.x, P.y, P.vx = 9 * T, 3 * T - 14, 1.0
            fast = 0
            for _ in range(140):
                w.step(inp(down=tuck))
                fast = max(fast, P.vx)
            top.append(fast)
        self.assertGreater(top[0], 3.0)
        self.assertGreater(top[1], top[0] + 0.3)
        self.assertLessEqual(top[1], moves.TUCK_MAX + 0.2)

    def test_at_speed_he_knocks_enemies_over_and_slowly_he_does_not(self):
        for vx, state in ((4.0, 'flip'), (0.5, 'walk')):
            w = world(flat_level(skis='yes'))
            P = stand(w, 10, size=1)
            P.vx = vx
            w.enemies = [critter(11 * T + 4, 13 * T - 14, 'hedgehog')]
            run(w, 12)
            self.assertEqual(w.enemies[0].state, state)

    def test_a_spin_landed_pays_and_one_cut_short_costs_speed(self):
        for y, better in ((20, True), (150, False)):
            w = world(flat_level(skis='yes'))
            P = air(w, 60, y)
            P.vx = 3.0
            w.step(inp(run=True, run_pressed=True))
            run(w, 60)
            self.assertEqual(w.level_score >= 500, better)
            self.assertEqual(P.vx > 2, better)

    def test_down_never_pounds_on_skis(self):
        w = world(flat_level(skis='yes'))
        P = air(w, 60, 20)
        w.step(inp(down=True))
        self.assertEqual(P.pound, 0)


class Cart(unittest.TestCase):
    def test_it_never_stops_and_crashing_hurts(self):
        w = world(flat_level(width=90, cart='yes', rows={12: '.' * 40 + 'S'}))
        stand(w, 5, size=1)
        run(w, 100)
        self.assertAlmostEqual(w.P.vx, moves.CART[0], 1)
        run(w, 200)
        self.assertEqual(w.P.size, 0)
        self.assertGreater(w.P.x, 41 * T, 'and it hops over what it hit')

    def test_it_runs_over_lemmings_but_not_hedgehogs(self):
        for kind, size in (('lemming', 1), ('hedgehog', 0)):
            w = world(flat_level(cart='yes'))
            stand(w, 5, size=1)
            w.P.vx = 2.6
            w.enemies = [critter(9 * T, 13 * T - 14, kind)]
            run(w, 40)
            self.assertEqual(w.P.size, size)


class Chases(unittest.TestCase):
    def level(self, speed=2.0):
        return flat_level(width=120, chase='avalanche', chase_speed=speed)

    def test_it_waits_for_him_to_set_off_then_catches_a_dawdler(self):
        w = world(self.level())
        run(w, 60)
        self.assertFalse(w.chase.going)
        run(w, 60, right=True)
        self.assertTrue(w.chase.going)
        run(w, 400)
        self.assertEqual(w.state, 'dying')

    def test_it_never_waits_forever_and_never_falls_far_behind(self):
        w = world(self.level(0.5))
        run(w, 200)
        self.assertTrue(w.chase.going)
        run(w, 300, right=True, run=True)
        self.assertLessEqual(w.P.x - w.chase.x, w.chase.FAR + 4)

    def test_a_runner_gets_away_and_it_stops_before_the_flag(self):
        w = world(self.level())
        for _ in range(900):
            w.step(inp(right=True, run=True, jump=w.P.x > 100 * T, jump_pressed=w.P.x > 100 * T and w.P.on))
            if w.state != 'play':
                break
        self.assertEqual(w.state, 'flag')
        self.assertLess(w.chase.x, w.L.flag * T)

    def test_it_is_slower_the_relaxed_way(self):
        far = []
        for easy in (False, True):
            w = World(self.level(), easy=easy)
            w.chase.going = True
            w.P.x = w.chase.x + 150
            x = w.chase.x
            w.chase.update(w)
            far.append(w.chase.x - x)
        self.assertLess(far[1], far[0])

    def test_after_a_checkpoint_it_starts_behind_him_again(self):
        w = World(self.level(), from_checkpoint=True)
        self.assertLess(w.chase.x, w.P.x - 150)

    def test_settings_are_checked(self):
        for bad in (dict(chase='wolves'), dict(chase_speed=99)):
            with self.assertRaises(level_mod.LevelError):
                flat_level(**bad)
