"""Ground that is not what it seems: thin ice, snowdrifts, stashes and fake walls."""
import unittest

from tests.helpers import T, flat_level, inp, run, stand, world
from game import levelcheck
from game.world import Body


def with_floor(cols, c, row=13, width=60, **kw):
    """Flat ground with tiles c in the given columns of a row."""
    r = ['G'] * width if row >= 13 else ['.'] * width
    for x in cols:
        r[x] = c
    return world(flat_level(width, rows={row: ''.join(r)}, **kw))


class ThinIce(unittest.TestCase):
    def test_it_holds_a_moment_cracks_and_breaks_under_him(self):
        w = with_floor(range(5, 9), '~')
        P = stand(w, 6)
        run(w, 2)
        self.assertIn(('sfx', 'crack'), w.events)
        self.assertEqual(w.rows[13][6], '~')
        run(w, w.ICE_HOLDS)
        self.assertNotEqual(w.rows[13][6], '~')
        run(w, 30)
        self.assertGreater(P.y, 13 * T - P.h + 4, 'down through the hole')

    def test_running_across_gets_him_over(self):
        w = with_floor(range(5, 12), '~')
        P = stand(w, 3)
        run(w, 100, right=True, run=True)
        self.assertGreater(P.x, 13 * T)
        self.assertEqual(w.rows[13][5:12], ['~'] * 7, 'no tile was stood on long enough')
        self.assertLessEqual(P.y, 13 * T - P.h + 0.5)

    def test_cracks_stay_when_he_steps_off(self):
        w = with_floor(range(5, 9), '~')
        stand(w, 6)
        run(w, 10)
        self.assertGreaterEqual(w.cracks[(6, 13)], 10)
        w.P.y -= 40
        w.P.on = False
        run(w, 5)
        self.assertGreaterEqual(w.cracks[(6, 13)], 10)

    def test_riding_a_platform_over_it_cracks_nothing(self):
        w = with_floor(range(5, 9), '~')
        stand(w, 6)
        w.P.riding = Body(0, 0, 48, 8, dx=0, dy=0)
        w.update_thin_ice()
        self.assertEqual(w.cracks, {})


class Snowdrifts(unittest.TestCase):
    def test_running_into_one_digs_through(self):
        w = world(flat_level(rows={11: '.' * 10 + '%', 12: '.' * 10 + '%'}))
        P = stand(w, 5, 1)
        run(w, 50, right=True, run=True)
        self.assertEqual((w.rows[11][10], w.rows[12][10]), (' ', ' '))
        self.assertGreater(P.x, 11 * T)
        self.assertIn(('sfx', 'crunch'), w.events)

    def test_walking_into_one_does_not(self):
        w = world(flat_level(rows={12: '.' * 10 + '%'}))
        P = stand(w, 7)
        run(w, 60, right=True)
        self.assertEqual(w.rows[12][10], '%')
        self.assertLess(P.x, 10 * T)

    def test_a_drift_with_stone_behind_it_stops_him(self):
        w = world(flat_level(rows={11: '.' * 10 + '%', 12: '.' * 10 + 'S'}))
        stand(w, 5, 1)
        run(w, 50, right=True, run=True)
        self.assertEqual(w.rows[11][10], '%', 'stone is no snow')

    def test_small_dag_bumps_one_open_from_below_and_its_gem_comes_too(self):
        w = world(flat_level(rows={8: '.' * 6 + 'C', 9: '.' * 6 + '%'}))
        stand(w, 6)
        gems = w.run['gems']
        w.bump_tile(6, 9)
        self.assertEqual((w.rows[9][6], w.rows[8][6]), (' ', ' '))
        self.assertEqual(w.run['gems'], gems + 1)

    def test_a_stamp_goes_straight_down_through_drifts_whatever_his_size(self):
        w = world(flat_level(rows={10: '.' * 6 + '%%', 11: '.' * 6 + '%%'}))
        P = stand(w, 6)
        P.y, P.on = 5 * T, False
        run(w, 2)
        w.step(inp(down=True))
        run(w, 40)
        self.assertEqual((w.rows[10][6], w.rows[11][6]), (' ', ' '))
        self.assertAlmostEqual(P.y + P.h, 13 * T, delta=1)

    def test_bricks_and_drifts_together_stop_small_dag_s_stamp(self):
        w = world(flat_level(rows={11: '.' * 6 + 'B%'}))
        P = stand(w, 6)
        P.x, P.y, P.on = 6 * T + 8, 5 * T, False
        run(w, 2)
        w.step(inp(down=True))
        run(w, 40)
        self.assertEqual(w.rows[11][6:8], ['B', '%'])


class Stashes(unittest.TestCase):
    def test_stamping_on_one_brings_up_a_power_up(self):
        w = with_floor([6], 'W')
        P = stand(w, 6)
        P.x, P.y, P.on = 6 * T + 1, 6 * T, False
        run(w, 2)
        w.step(inp(down=True))
        run(w, 30)
        self.assertEqual(w.rows[13][6], 'G')
        self.assertEqual([it.type for it in w.items], ['berry'])

    def test_walking_or_jumping_on_it_shows_nothing(self):
        w = with_floor([6], 'W')
        P = stand(w, 4)
        run(w, 40, right=True)
        P.vy, P.on = -4, False
        run(w, 40)
        self.assertEqual((w.rows[13][6], w.items), ('W', []))

    def test_big_dag_gets_a_crystal(self):
        w = with_floor([6], 'W')
        stand(w, 6, 1)
        w.open_stash(6, 13)
        self.assertEqual(w.items[0].type, 'crystal')


class FakeWalls(unittest.TestCase):
    def test_he_walks_straight_through(self):
        w = world(flat_level(rows={y: '.' * 10 + 'FF' for y in range(9, 13)}))
        P = stand(w, 7)
        run(w, 60, right=True)
        self.assertGreater(P.x, 12 * T)

    def test_the_checker_counts_tricky_ground_rightly(self):
        # a wall of drift from top to bottom does not shut the way: Dag digs through
        rows = {y: '.' * 20 + '%' for y in range(13)}
        self.assertTrue(levelcheck.reaches_goal(flat_level(rows=rows)))
        rows = {y: '.' * 20 + 'W' for y in range(13)}
        self.assertFalse(levelcheck.reaches_goal(flat_level(rows=rows)))
        self.assertTrue(levelcheck.reaches_goal(flat_level(rows={y: '.' * 20 + 'F' for y in range(13)})))


class PowerUps(unittest.TestCase):
    def test_the_checker_says_when_every_power_up_is_in_the_middle_of_its_row(self):
        middle = flat_level(rows={9: '.....?P?.....BPB'})
        self.assertTrue(any('middle of its row' in p for p in levelcheck.problems(middle)))
        for fine in ({9: '.....P??.....BPB'}, {9: '.....?P?'}, {9: '.....?P?', 5: '....P'}):
            self.assertFalse(any('middle of its row' in p for p in levelcheck.problems(flat_level(rows=fine))), fine)
