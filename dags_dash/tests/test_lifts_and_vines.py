"""Falling planks, balance lifts, the rowan vine and the sky garden."""
import unittest

from tests.helpers import T, flat_level, inp, run, stand, world
from game import level as level_mod, levelcheck
from game.world import World


def ride(w, pl):
    """Put Dag standing on a platform."""
    P = w.P
    P.x = pl.x + pl.w / 2 - P.w / 2
    P.y = pl.y - P.h
    P.vy = 0
    P.on = True
    w.P.riding = pl
    return P


class FallingPlank(unittest.TestCase):
    def setUp(self):
        self.w = world(flat_level(rows={8: '.' * 10 + '_'}))
        self.pl = self.w.platforms[0]

    def test_standing_on_it_shakes_it_then_it_drops_with_dag_on_it(self):
        w, pl = self.w, self.pl
        self.assertEqual(pl.state, 'still')
        P = ride(w, pl)
        w.step(inp())
        self.assertEqual(pl.state, 'shake')
        run(w, 20)
        self.assertEqual(pl.state, 'fall')
        run(w, 10)
        self.assertGreater(pl.y, 8 * T)
        self.assertAlmostEqual(P.y + P.h, pl.y, delta=1, msg='he rides it down')

    def test_a_jump_off_it_is_a_normal_jump(self):
        w, pl = self.w, self.pl
        P = ride(w, pl)
        run(w, 25)
        w.step(inp(jump=True, jump_pressed=True))
        self.assertLess(P.vy, -4)

    def test_it_comes_back_after_falling_away_but_not_onto_dag(self):
        w, pl = self.w, self.pl
        ride(w, pl)
        w.step(inp())
        stand(w, 3)
        for _ in range(200):
            w.step(inp())
        self.assertEqual(pl.state, 'gone')
        P = w.P
        P.x, P.y, P.on = pl.ox + 10, pl.oy - 4, False
        pl.t = 1
        w.update_platforms()
        self.assertEqual(pl.state, 'gone', 'it waits while Dag is in its spot')
        stand(w, 3)
        for _ in range(20):
            w.update_platforms()
        self.assertEqual((pl.state, pl.x, pl.y), ('still', pl.ox, pl.oy))


class BalanceLift(unittest.TestCase):
    def lift(self):
        w = world(flat_level(rows={7: '.' * 10 + 'b' + '.' * 5 + 'b'}))
        a, b = w.platforms
        return w, a, b

    def test_two_bs_make_a_pair(self):
        w, a, b = self.lift()
        self.assertIs(a.mate, b)
        self.assertIs(b.mate, a)

    def test_standing_on_one_lowers_it_and_hauls_up_the_other(self):
        w, a, b = self.lift()
        ride(w, a)
        for _ in range(30):
            w.step(inp())
        self.assertGreater(a.y, a.oy)
        self.assertAlmostEqual(a.y - a.oy, b.oy - b.y, places=6)

    def test_stepping_off_lets_them_drift_to_a_stop(self):
        w, a, b = self.lift()
        ride(w, a)
        run(w, 20)
        stand(w, 3)
        w.P.riding = None
        run(w, 120)
        self.assertEqual(a.v, 0.0)

    def test_hauled_up_to_the_pulleys_the_rope_snaps_and_they_come_back(self):
        w, a, b = self.lift()
        ride(w, a)
        heard = []
        for _ in range(300):
            w.step(inp())
            heard += w.take_events()
            w.P.inv = 10
            if a.state != 'rope':
                break
        self.assertEqual(a.state, 'fall')
        self.assertEqual(b.state, 'fall')
        self.assertIn(('sfx', 'snap'), heard)
        stand(w, 3)
        for _ in range(500):
            w.update_platforms()
            if a.state == 'rope':
                break
        self.assertEqual((a.y, b.y), (a.oy, b.oy))

    def test_the_checker_wants_lifts_hung_with_room_to_move(self):
        for row in (2, 12):
            L = flat_level(rows={row: '.' * 10 + 'b' + '.' * 5 + 'b'})
            self.assertTrue(any('balance lift' in p for p in levelcheck.problems(L)), row)
        L = flat_level(rows={7: '.' * 10 + 'b' + '.' * 5 + 'b'})
        self.assertFalse(any('balance lift' in p for p in levelcheck.problems(L)))

    def test_an_odd_b_is_a_parse_error(self):
        with self.assertRaises(level_mod.LevelError):
            flat_level(rows={7: '.' * 10 + 'b'})
        with self.assertRaises(level_mod.LevelError):
            flat_level(rows={7: '.' * 10 + 'b' + '.' * 20 + 'b'})      # too far apart


# a sky garden: a row of cloud on row 13 (nothing under it) with a two-tall gate near the end
SKY = ['.' * 30] * 13 + ['.' + 'A' * 28 + '.'] + ['.' * 30]
SKY = [r[:25] + 'D' + r[26:] if i in (11, 12) else r for i, r in enumerate(SKY)]


def sky_text(vine_col=12, sky_exit=40, sky=SKY):
    rows = ['.' * 60 for _ in range(13)] + ['G' * 60] * 2
    rows[9] = rows[9][:vine_col] + 'V' + rows[9][vine_col + 1:]
    rows[12] = rows[12][:48] + 'S' + rows[12][49:]
    rows[10] = rows[10][:20] + '**' + rows[10][22:]
    hdr = f'name = T-1\ntheme = meadow\ntime = 300\nstart = 3\ncheckpoint = 25\nflag = 48\nhut = 52\nsky_exit = {sky_exit}\nsky_start = 3\n'
    sky = list(sky)
    sky[11] = sky[11][:10] + '*' + sky[11][11:]
    return hdr + '[map]\n' + '\n'.join(rows) + '\n[sky]\n' + '\n'.join(sky) + '\n'


def sky_level():
    return level_mod.parse(sky_text(), 'T-1')


def grow(w, col=12):
    """Bump the V box from below and let the vine grow all the way up."""
    P = stand(w, col)
    P.x = col * T + 2
    w.step(inp(jump=True, jump_pressed=True))
    for _ in range(40):
        w.step(inp(jump=True))
        if w.vines:
            break
    run(w, 80)
    return w.vines[0]


class Vine(unittest.TestCase):
    def test_bumping_the_box_grows_a_vine_to_the_top(self):
        w = World(sky_level())
        v = grow(w)
        self.assertEqual(w.rows[9][12], 'U')
        self.assertEqual((v.top, v.bottom), (0, 9 * T))

    def test_up_grabs_the_vine_without_jumping(self):
        w = World(sky_level())
        v = grow(w)
        P = w.P
        P.x, P.y, P.vy, P.on = v.x, v.bottom - P.h, 0, True      # standing on the used box
        w.step(inp(up=True, jump=True, jump_pressed=True))       # Up also counts as a jump press
        self.assertTrue(P.climb)
        self.assertLessEqual(P.vy, 0)
        self.assertGreater(P.vy, -2, 'a climb, not a jump')

    def test_he_climbs_up_and_down_and_stops_at_the_foot(self):
        w = World(sky_level())
        v = grow(w)
        P = w.P
        P.x, P.y, P.on = v.x, v.bottom - P.h, True
        w.step(inp(up=True))
        y = P.y
        run(w, 20, up=True)
        self.assertAlmostEqual(P.y, y - 20, delta=1)
        run(w, 60, down=True)
        self.assertFalse(P.climb, 'down at the foot: off the vine, on the box')
        self.assertAlmostEqual(P.y + P.h, v.bottom)

    def test_a_jump_lets_go(self):
        w = World(sky_level())
        v = grow(w)
        P = w.P
        P.x, P.y, P.on = v.x, v.bottom - 60, False
        w.step(inp(up=True))
        self.assertTrue(P.climb)
        w.step(inp(right=True, jump=True, jump_pressed=True, a_pressed=True))
        self.assertFalse(P.climb)
        self.assertLess(P.vy, -3)
        self.assertGreater(P.vx, 0, 'pushed off the way he leans')

    def test_a_jump_off_while_holding_up_really_lets_go(self):
        w = World(sky_level())
        v = grow(w)
        P = w.P
        P.x, P.y, P.on = v.x, v.bottom - 60, False
        w.step(inp(up=True))
        self.assertTrue(P.climb)
        w.step(inp(up=True, right=True, jump=True, jump_pressed=True, a_pressed=True))
        for _ in range(5):
            w.step(inp(up=True, right=True, jump=True))
            self.assertFalse(P.climb, 'still holding Up, but he leapt off')
        self.assertLess(P.vy, -2)

    def test_reaching_the_flag_on_a_vine_ends_the_climbing(self):
        w = World(sky_level())
        v = grow(w)
        P = w.P
        P.x, P.y = v.x, v.bottom - 60
        w.step(inp(up=True))
        self.assertTrue(P.climb)
        w.start_flag()
        self.assertFalse(P.climb)

    def test_enemies_still_hurt_him_on_the_vine(self):
        w = World(sky_level())
        v = grow(w)
        P = w.P
        w.set_size(1)
        P.x, P.y = v.x, v.bottom - 60
        w.step(inp(up=True))
        w.hurt()
        self.assertEqual(P.size, 0)

    def test_without_a_sky_the_vine_is_a_ladder_that_stops_at_the_top(self):
        L = flat_level(rows={9: '.' * 12 + 'V'})
        w = World(L)
        v = grow(w)
        P = w.P
        P.x, P.y = v.x, 40
        for _ in range(100):
            w.step(inp(up=True))
        self.assertIsNone(w.trans)
        self.assertGreaterEqual(P.y, -P.h / 2 - 0.01)


class SkyGarden(unittest.TestCase):
    def climb_up(self, w):
        v = grow(w)
        P = w.P
        P.x, P.y = v.x, 30
        for _ in range(60):
            w.step(inp(up=True))
            if w.trans:
                break
        self.assertEqual(w.trans, 'climb')
        for _ in range(200):
            w.step(inp())
            if not w.trans:
                break
        return P

    def test_climbing_off_the_top_leads_to_the_sky(self):
        w = World(sky_level())
        P = self.climb_up(w)
        self.assertEqual(w.area, 'room')
        self.assertTrue(w.L.sky)
        self.assertAlmostEqual(P.x, 3 * T + (T - P.w) / 2)
        self.assertFalse(P.climb)

    def test_the_gate_drops_him_back_in_at_sky_exit(self):
        w = World(sky_level())
        P = self.climb_up(w)
        P.x, P.y = 25 * T, 13 * T - P.h
        for _ in range(200):
            w.step(inp())
            if w.area == 'main' and not w.trans:
                break
        self.assertEqual(w.area, 'main')
        self.assertAlmostEqual(P.x, 40 * T + (T - P.w) / 2)
        self.assertLess(P.y, 0, 'he drops in from above')
        self.assertGreater(P.inv, 0, 'safe as he lands')
        run(w, 90)
        self.assertTrue(P.on)
        self.assertEqual(w.state, 'play')

    def test_the_sky_needs_a_gate_a_vine_box_and_no_room(self):
        bad_sky = [r.replace('D', '.') for r in SKY]
        with self.assertRaises(level_mod.LevelError):
            level_mod.parse(sky_text(sky=bad_sky), 'T-1')
        with self.assertRaises(level_mod.LevelError):
            level_mod.parse(sky_text().replace('V', '.'), 'T-1')
        with self.assertRaises(level_mod.LevelError):
            level_mod.parse(sky_text() + '[room]\n' + '\n'.join(SKY) + '\n', 'T-1')

    def test_a_good_sky_level_passes_the_checker(self):
        self.assertEqual(levelcheck.problems(sky_level()), [])

    def test_the_checker_wants_open_sky_over_a_vine_box_and_ground_at_sky_exit(self):
        L = sky_level()
        L.rows[4][12] = 'S'
        self.assertTrue(any('no open sky' in p for p in levelcheck.problems(L)))
        L = sky_level()
        for y in range(15):
            L.rows[y][40] = '.'
        self.assertIn('there is no ground to land on at sky_exit', levelcheck.problems(L))


if __name__ == '__main__':
    unittest.main()
