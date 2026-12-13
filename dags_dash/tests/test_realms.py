"""What the outer realms add: tides and currents, lightning, light gravity, belts and presses."""
import unittest

from tests.helpers import T, critter, flat_level, game, inp, run, stand, world
from game import campaign, level as level_mod, levelcheck
from game.world import (BELT, BOLT_EVERY, BOLT_LAST, BOLT_WARN, PRESS_EVERY, SWITCH_TIME, TIDE_TIME, Body)


class Settings(unittest.TestCase):
    def test_the_new_settings_are_read_and_checked(self):
        L = flat_level(water=12, tide=4, current=-0.3, gravity=0.5, storm='yes')
        self.assertEqual((L.tide, L.current, L.gravity, L.storm), (4, -0.3, 0.5, True))
        plain = flat_level()
        self.assertEqual((plain.tide, plain.current, plain.gravity, plain.storm), (0, 0, 1, False))
        for bad in ({'tide': 3}, {'current': 0.2}, {'gravity': 0}, {'gravity': 'low'}, {'water': 12, 'current': 5}):
            with self.assertRaises(level_mod.LevelError, msg=bad):
                flat_level(**bad)

    def test_each_outer_realm_uses_its_own_trick(self):
        for w in campaign.REALMS:
            for lid in w.levels:
                L = level_mod.load(lid)
                self.assertEqual(L.theme, w.theme)
                tiles = {c for row in L.rows for c in row}
                trick = {'deep': L.current, 'storm': L.storm or L.tide, 'moon': L.gravity < 1, 'work': tiles & set('<>')}[w.theme]
                self.assertTrue(trick, lid)


class Water(unittest.TestCase):
    def test_the_tide_rises_and_falls(self):
        w = world(flat_level(water=13, tide=5))
        self.assertEqual(w.surface(), 13 * T)
        w.frame = TIDE_TIME // 2
        self.assertAlmostEqual(w.surface(), 8 * T)
        w.frame = TIDE_TIME
        self.assertAlmostEqual(w.surface(), 13 * T)
        P = stand(w, 10)
        self.assertFalse(w.in_water(P))
        w.frame = TIDE_TIME // 2
        self.assertTrue(w.in_water(P), 'high water covers him')

    def test_dry_land_has_no_surface(self):
        self.assertIsNone(world().surface())

    def test_a_current_carries_dag_but_he_can_swim_against_it(self):
        def drift(current, **held):
            w = world(flat_level(width=200, water=2, current=current))
            P = stand(w, 80)
            x = P.x
            run(w, 120, **held)
            return P.x - x
        self.assertGreater(drift(0.4), 30)
        self.assertLess(drift(-0.4), -30)
        self.assertAlmostEqual(drift(0.0), 0)
        self.assertGreater(drift(-0.9, right=True), 10)

    def test_a_current_does_not_push_him_on_dry_land(self):
        w = world(flat_level(water=2, shore=5, current=0.5, width=80))
        P = stand(w, 20)
        x = P.x
        run(w, 60)
        self.assertEqual(P.x, x)


class Gravity(unittest.TestCase):
    def height(self, **kw):
        w = world(flat_level(**kw))
        P = stand(w, 10)
        low = P.y
        w.step(inp(jump=True, jump_pressed=True))
        top = low
        for _ in range(200):
            w.step(inp(jump=True))
            top = min(top, P.y)
            if P.on:
                return low - top
        raise AssertionError('he never came down')

    def test_half_the_gravity_is_twice_the_jump(self):
        self.assertAlmostEqual(self.height(gravity=0.5) / self.height(), 2, delta=0.15)

    def test_the_checker_knows_he_leaps_further(self):
        rows = {13: 'G' * 20 + '.' * 8 + 'G' * 32, 14: 'G' * 20 + '.' * 8 + 'G' * 32}
        self.assertFalse(levelcheck.reaches_goal(flat_level(rows=rows)))
        self.assertTrue(levelcheck.reaches_goal(flat_level(rows=rows, gravity=0.5)))


class Belts(unittest.TestCase):
    def setUp(self):
        self.w = world(flat_level(rows={13: 'G' * 10 + '>' * 20 + '<' * 20 + 'G' * 10}))

    def test_a_belt_carries_whoever_stands_on_it(self):
        P = stand(self.w, 15)
        x = P.x
        run(self.w, 20)
        self.assertAlmostEqual(P.x - x, 20 * BELT, delta=BELT + 0.1)
        self.assertEqual(P.vx, 0, 'he is standing still on it')

    def test_it_does_not_carry_him_in_the_air_or_off_the_belt(self):
        P = stand(self.w, 4)
        self.assertEqual(self.w.belt(P), 0)
        P = stand(self.w, 15)
        P.on = False
        self.assertEqual(self.w.belt(P), 0)

    def test_enemies_ride_too_and_stop_at_a_wall(self):
        e = critter(20 * T, 13 * T - 14)
        e.vx = 0.0
        self.w.enemies = [e]
        self.w.P.x = 10 * T
        run(self.w, 10)
        self.assertGreater(e.x, 20 * T + 4)
        self.w.rows[12][25] = 'S'
        for _ in range(200):
            e.on = True
            self.w.carry_along(e)
        self.assertEqual(e.x + e.w, 25 * T)

    def test_a_troll_switch_turns_every_belt_round(self):
        P = stand(self.w, 15)
        self.assertGreater(self.w.belt(P), 0)
        self.w.switch_t = SWITCH_TIME
        self.assertLess(self.w.belt(P), 0)


class Presses(unittest.TestCase):
    def setUp(self):
        self.w = world(flat_level(rows={4: '.' * 20 + 'SS', 5: '.' * 20 + 'p'}))
        self.p = next(h for h in self.w.hazards if h.kind == 'press')

    def cycle(self, at=2):
        """Run one stamp with Dag standing somewhere, keeping his place."""
        P = stand(self.w, at, size=1)
        seen = []
        for _ in range(PRESS_EVERY * 3):
            P.x = at * T + 2
            self.w.step(inp())
            if not seen or seen[-1] != self.p.state:
                seen.append(self.p.state)
        return P, seen

    def test_it_hangs_stamps_rests_and_rises(self):
        _, seen = self.cycle()
        self.assertEqual([s for s in seen][1:5] if seen[0] == 'up' else seen[:4], ['fall', 'down', 'rise', 'up'])

    def test_it_flattens_whoever_is_under_it(self):
        P, _ = self.cycle(at=20)
        self.assertEqual(P.size, 0)

    def test_beside_it_is_safe_and_so_is_under_it_while_it_hangs_or_rises(self):
        P, _ = self.cycle(at=23)
        self.assertEqual(P.size, 1)
        P = stand(self.w, 20, size=1)
        for state in ('up', 'rise'):
            self.p.state, self.p.t = state, 0
            self.p.y = 13 * T - 25
            self.p.touch(self.w)
            self.assertEqual((P.size, P.inv), (1, 0))

    def test_it_comes_down_to_the_floor_and_no_further(self):
        low = 0
        for _ in range(PRESS_EVERY * 2):
            self.w.step(inp())
            low = max(low, self.p.y + self.p.h)
        self.assertEqual(low, 13 * T)

    def test_the_checker_wants_room_for_it_to_fall(self):
        def about(y):
            L = flat_level(rows={y: '.' * 20 + 'p'})
            return [p for p in levelcheck.problems(L) if 'press' in p]
        self.assertTrue(about(11))
        self.assertFalse(about(5))


class Lightning(unittest.TestCase):
    def strike(self, roof=False, move=False):
        w = world(flat_level(storm='yes', rows={8: '.' * 8 + 'S' * 6} if roof else None))
        P = stand(w, 10, size=1)
        w.frame = BOLT_EVERY - 1
        sounds = []
        for i in range(BOLT_WARN + BOLT_LAST + 5):
            if move and i == 5:
                P.x += 6 * T
            w.step(inp())
            sounds += [e[1] for e in w.take_events() if e[0] == 'sfx']
        return P, sounds

    def test_it_crackles_first_and_then_strikes_where_he_stood(self):
        P, sounds = self.strike()
        self.assertEqual(P.size, 0)
        self.assertLess(sounds.index('crackle'), sounds.index('thunder'))

    def test_moving_away_or_a_roof_saves_him(self):
        self.assertEqual(self.strike(move=True)[0].size, 1)
        self.assertEqual(self.strike(roof=True)[0].size, 1)

    def test_it_strikes_enemies_too(self):
        w = world(flat_level(storm='yes'))
        stand(w, 10)
        e = critter(20 * T, 13 * T - 14)
        w.enemies = [e]
        w.bolt_x, w.bolt_t = 20 * T + 7, BOLT_LAST
        w.update_storm()
        self.assertEqual(e.state, 'flip')

    def test_the_bolt_ends_at_the_water(self):
        w = world(flat_level(storm='yes', water=10))
        self.assertEqual(w.bolt_foot(10 * T), 10 * T)

    def test_no_storm_no_lightning(self):
        w = world()
        w.frame = BOLT_EVERY
        w.update_storm()
        self.assertEqual(w.bolt_t, 0)


class Drawing(unittest.TestCase):
    def test_every_level_of_the_outer_realms_draws_all_the_way_along(self):
        g = game()
        for w_ in campaign.REALMS:
            for lid in w_.levels:
                w = world(level_mod.load(lid))
                for x in range(0, w.L.len * T - 320, 480):
                    w.cam = float(x)
                    g.renderer.draw_world(g.screen, w)

    def test_lightning_and_presses_draw_in_every_state(self):
        g = game()
        w = world(flat_level(storm='yes', rows={5: '.' * 10 + 'p'}))
        w.bolt_x = 60.0
        for t in (BOLT_WARN + BOLT_LAST, BOLT_LAST + 1, BOLT_LAST, 1):
            w.bolt_t = t
            for state in ('up', 'fall', 'down', 'rise'):
                w.hazards[0].state = state
                w.hazards[0].y += 4
                w.hazards[0].t = PRESS_EVERY - 3
                g.renderer.draw_world(g.screen, w)
