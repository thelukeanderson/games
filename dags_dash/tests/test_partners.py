"""Two players helping each other: lifting and throwing, and the race to the flag."""
import unittest

from tests.helpers import T, critter, flat_level, game, inp
from tests.test_two_players import go, two
from game import level as level_mod, saves, scenes
from game.partners import RACE

LIFT = inp(down=True, run=True, run_pressed=True)
HOLD = inp(run=True)


def lifted(who=0, **kw):
    """Two side by side, and one has just lifted the other."""
    w, *ps = two(b=5, **kw)
    p, q = ps[who], ps[1 - who]
    buttons(w, p, LIFT)
    return w, p, q


def buttons(w, p, mine, theirs=None, n=1):
    for _ in range(n):
        w.step(*((mine, theirs or inp()) if p is w.dag else (theirs or inp(), mine)))


class Lifting(unittest.TestCase):
    def test_either_can_lift_the_other(self):
        for who in (0, 1):
            w, p, q = lifted(who)
            self.assertIs(p.load, q)
            self.assertIs(q.lifted, p)
            buttons(w, p, inp(run=True, right=True), n=20)
            self.assertGreater(p.x, 5 * T + 10)
            self.assertEqual(q.x, p.x)
            self.assertLess(q.y + q.h, p.y + 6, 'overhead')
            self.assertIs(w.P, w.dag)

    def test_running_past_each_other_lifts_nobody(self):
        w, A, B = two(b=5)
        go(w, 1, inp(run=True, run_pressed=True), inp(run=True, run_pressed=True))
        go(w, 1, inp(down=True), inp())
        self.assertEqual((A.load, B.load), (None, None))

    def test_not_from_afar_in_the_air_or_as_a_mouse(self):
        w, A, B = two(b=9)
        go(w, 1, LIFT)
        self.assertIsNone(A.load)
        w, A, B = two(b=5)
        A.on, A.y = False, A.y - 6
        go(w, 1, LIFT)
        self.assertIsNone(A.load)
        w, A, B = two(b=5)
        w.set_size(0), w.set_form('mouse')
        go(w, 1, LIFT)
        self.assertIsNone(A.load)

    def test_when_both_try_only_one_is_lifted(self):
        w, A, B = two(b=5)
        go(w, 1, LIFT, LIFT)
        self.assertIs(A.load, B)
        self.assertIsNone(B.load)

    def test_letting_go_throws_them_forwards(self):
        for face in (1, -1):
            w, p, q = lifted()
            p.x, p.face = 20 * T, face
            buttons(w, p, HOLD)
            buttons(w, p, inp())
            self.assertEqual((p.load, q.lifted), (None, None))
            at = q.x
            buttons(w, p, inp(), n=40)
            self.assertGreater((q.x - at) * face, 4 * T)
            self.assertEqual((q.on, q.flung), (True, 0))

    def test_up_throws_higher_than_a_jump(self):
        w, p, q = lifted()
        buttons(w, p, HOLD)
        buttons(w, p, inp(up=True))
        top = min((go(w), q.y)[1] for _ in range(30))
        self.assertLess(top, 13 * T - 14 - 50)
        self.assertLess(abs(q.x - p.x), 8)

    def test_down_sets_them_down(self):
        w, p, q = lifted()
        buttons(w, p, inp(down=True))
        self.assertIsNone(p.load)
        buttons(w, p, inp(), n=5)
        self.assertEqual((q.y + q.h, q.flung, q.vx), (13 * T, 0, 0))

    def test_the_one_up_there_can_jump_off(self):
        w, p, q = lifted()
        buttons(w, p, HOLD, inp(jump=True, jump_pressed=True))
        self.assertIsNone(p.load)
        self.assertLess(q.vy, -4)

    def test_and_throws_snowballs(self):
        w, p, q = lifted()
        w.P = q
        w.set_size(2)
        w.P = w.main
        buttons(w, p, HOLD, inp(run=True, run_pressed=True, left=True))
        self.assertEqual([(f.by, f.vx < 0) for f in w.snowballs], [(q, True)])
        self.assertIs(p.load, q)

    def test_thrown_they_knock_out_what_they_hit(self):
        w, p, q = lifted()
        p.face = 1
        w.enemies = [critter(p.x + 34, 13 * T - 40)]
        w.enemies[0].vx = 0
        buttons(w, p, HOLD)
        buttons(w, p, inp())
        for _ in range(12):
            w.enemies[0].y = q.y
            go(w)
            if w.enemies[0].state == 'flip':
                break
        self.assertEqual(w.enemies[0].state, 'flip')
        self.assertIn(q, w.players)

    def test_a_knock_lets_them_go(self):
        for hit in (0, 1):
            w, p, q = lifted()
            for o in (p, q):
                w.P = o
                w.set_size(1)
            w.P = (p, q)[hit]
            w.hurt()
            w.P = w.main
            self.assertEqual((p.load, q.lifted), (None, None))
            self.assertEqual((p.size, q.size), (0, 1) if hit == 0 else (1, 0))

    def test_under_a_low_ceiling_they_are_held_lower_and_never_in_the_stone(self):
        for size in (0, 1):
            w, p, q = lifted()
            w.P = q
            w.set_size(size)
            w.P = w.main
            for x in range(9, 30):
                w.rows[11][x] = '#'         # a passage one tile high
            for _ in range(90):
                buttons(w, p, inp(run=True, right=True))
                self.assertTrue(w.fits(q.x, q.y, q.w, q.h))
            self.assertGreater(p.x, 12 * T)

    def test_going_home_or_into_a_globe_lets_go(self):
        for who in (0, 1):
            for what in ('home', 'globe'):
                w, p, q = lifted(who)
                w.remove_player() if what == 'home' else w.globe(q)
                self.assertEqual((p.load, p.lifted, q.load, q.lifted), (None,) * 4)
                go(w, 5)


class Race(unittest.TestCase):
    def race(self, who=0, back=10, top=9 * T):
        w, *ps = two()
        p, q = ps[who], ps[1 - who]
        p.x, p.y, p.on = w.L.flag * T - 2, top, False
        q.x = (w.L.flag - back) * T
        w.enemies = []
        go(w, 1)
        self.assertEqual(w.state, 'flag')
        self.assertIs(w.late, q)
        return w, p, q

    def run_in(self, w, q, n=RACE):
        for f in range(n):
            buttons(w, q, inp(right=True, run=True, jump=f % 40 < 20, jump_pressed=f % 40 == 0))
            if w.late is None:
                return f

    def test_the_second_one_gets_twice_the_points_and_both_go_home(self):
        for who in (0, 1):
            w, p, q = self.race(who)
            hut = p.x
            before = []
            real = w.pole_points
            w.pole_points = lambda P, times=1: (before.append((P, times)), real(P, times))
            self.assertLess(self.run_in(w, q), RACE - 1)
            self.assertEqual(before, [(q, 2)])
            self.assertEqual(q.pole, 1)
            self.assertIn(('banner', 'BOTH HOME!'), w.events)
            for _ in range(1200):
                go(w)
            self.assertEqual(w.result, 'cleared')
            self.assertTrue(p.hidden and q.hidden)
            self.assertGreater(q.x, hut)

    def test_the_first_one_waits_and_five_seconds_is_all(self):
        w, p, q = self.race()
        go(w, RACE - 2)
        self.assertIs(w.late, q)
        self.assertEqual((w.flag_phase, p.hidden), (1, False))
        go(w, 3)
        self.assertIsNone(w.late)
        go(w, 900)
        self.assertEqual((w.result, q.pole), ('cleared', 0))

    def test_nothing_can_hurt_the_one_who_runs(self):
        w, p, q = self.race()
        w.enemies = [critter(q.x + 40, 13 * T - 14)]
        self.run_in(w, q)
        self.assertEqual((q.pole, w.run['lives']), (1, 3))

    def test_a_fall_only_ends_the_race(self):
        w, p, q = self.race()
        q.y = 400
        go(w)
        self.assertEqual((w.state, w.late, w.globes, w.run['lives'], q.x), ('flag', None, [], 3, p.x))
        go(w, 900)
        self.assertEqual(w.result, 'cleared')

    def test_whoever_was_in_a_globe_has_no_race(self):
        w, A, B = two()
        w.globe(B)
        A.x, A.y, A.on = w.L.flag * T - 2, 9 * T, False
        go(w)
        self.assertEqual((w.state, w.late, w.globes), ('flag', None, []))

    def test_the_very_top_is_a_life_for_the_second_too(self):
        w, p, q = self.race()
        q.x, q.y, q.vy = w.L.flag * T - 4, 12 * T - 165 - q.h, 0
        go(w)
        self.assertEqual((q.pole, w.run['lives']), (1, 4))

    def test_the_camera_shows_the_one_who_runs(self):
        w, p, q = self.race(back=30)
        go(w, 100)
        self.assertTrue(w.cam < q.x < w.cam + 320)

    def test_leaving_in_the_middle_of_it(self):
        w, p, q = self.race()
        w.remove_player()
        go(w, 900)
        self.assertEqual(w.result, 'cleared')

    def test_alone_nobody_is_waited_for(self):
        w, A, B = two()
        w.remove_player()
        A.x, A.y, A.on = w.L.flag * T - 2, 9 * T, False
        go(w)
        self.assertEqual((w.state, w.late), ('flag', None))

    def test_closing_the_game_during_the_race_still_counts(self):
        g = game()
        g.slot_i, g.slot = None, saves.new_slot()
        g.controls.join('keys')
        self.addCleanup(g.controls.part)
        s = scenes.PlayScene(g, level_mod.load('1-1'))
        g.replace(s)
        w = s.world
        w.dag.x, w.dag.y = w.L.flag * T - 2, 8 * T
        w.guest.x = w.dag.x - 100
        w.step(inp(), inp())
        self.assertTrue(w.late)
        s.draw(g.screen)
        s.quitting()
        self.assertEqual(w.result, 'cleared')


if __name__ == '__main__':
    unittest.main()
