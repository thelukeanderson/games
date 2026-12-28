"""Two players in one world (future_enhancements.md, step 2): whoever is meant, is the one it happens to."""
import unittest

from tests.helpers import T, critter, flat_level, inp, stand, world
from game import level as level_mod
from game.body import Body
from game.world import SHELL_TIME


def two(L=None, a=5, b=12, **kw):
    """A world with Dag at column a and a friend at column b, both on the ground."""
    w = world(L, **kw)
    B = w.add_player()
    stand(w, a)
    for p, x in ((w.players[0], a), (B, b)):
        p.x, p.y, p.vx, p.vy, p.on, p.inv = x * T + 2, 13 * T - p.h, 0, 0, True, 0
    return w, w.players[0], B


def go(w, n=1, a=None, b=None):
    for _ in range(n):
        w.step(a or inp(), b or inp())


class Two(unittest.TestCase):
    def size(self, w, p, n):
        w.P = p
        w.set_size(n)
        w.P = w.main

    # ---------- moving ----------
    def test_each_has_buttons_of_their_own(self):
        w, A, B = two()
        go(w, 30, inp(right=True), inp(left=True))
        self.assertGreater(A.x, 5 * T + 10)
        self.assertLess(B.x, 12 * T - 8)
        self.assertIs(w.P, A)
        at = B.x
        B.vx = 0
        for _ in range(5):
            w.step(inp(right=True))             # nothing said about the other: nothing pressed
        self.assertEqual(B.x, at)

    def test_a_late_jump_and_a_held_down_are_not_shared(self):
        w, A, B = two()
        go(w, 3)
        A.on, A.coyote, A.y = False, 0, 60
        go(w, 1, inp(jump=True, jump_pressed=True), inp(jump=True, jump_pressed=True))
        self.assertGreaterEqual(A.vy, 0)
        self.assertLess(B.vy, 0)

    def test_both_have_snowballs_to_throw(self):
        w, A, B = two()
        self.size(w, A, 2), self.size(w, B, 2)
        for _ in range(4):
            go(w, 1, inp(run=True, run_pressed=True), inp(run=True, run_pressed=True))
        self.assertEqual(sorted(sum(f.by is p for f in w.snowballs) for p in (A, B)), [2, 2])

    # ---------- touching ----------
    def test_what_one_walks_into_hurts_only_that_one(self):
        for one, other in ((0, 1), (1, 0)):
            w, *ps = two()
            for p in ps:
                self.size(w, p, 1)
            w.enemies = [critter(ps[one].x + 4, 13 * T - 14)]
            go(w)
            self.assertEqual((ps[one].size, ps[other].size), (0, 1))
            self.assertEqual((ps[one].inv > 0, ps[other].inv), (True, 0))
            self.assertIs(w.P, ps[0])

    def test_a_stomp_belongs_to_the_one_who_stomped(self):
        w, A, B = two()
        e = critter(B.x, 13 * T - 14)
        w.enemies = [e]
        B.y, B.vy, B.on = e.y - B.h - 1, 3, False
        go(w)
        self.assertEqual(e.state, 'flat')
        self.assertLess(B.vy, 0)
        self.assertEqual((A.combo, B.combo, A.vy), (0, 1, 0))

    def test_a_shell_stomped_by_one_is_not_kicked_by_the_other_in_the_same_moment(self):
        w, A, B = two(a=12, b=12)
        e = critter(A.x + 2, 13 * T - 14, 'snail')
        w.enemies = [e]
        A.y, A.vy, A.on, B.inv = e.y - A.h + 2, 3, False, 60
        w.meet(e, inp())
        self.assertEqual(e.state, 'shell')

    def test_one_who_blinks_does_not_shield_an_enemy_from_the_other(self):
        w, A, B = two(a=12, b=12)
        e = critter(A.x, 13 * T - 14)
        A.inv = 60
        B.y, B.vy, B.on = e.y - B.h + 2, 3, False
        w.enemies = [e]
        w.meet(e, inp())
        self.assertEqual(e.state, 'flat')

    def test_each_can_carry_a_shell(self):
        w, A, B = two()
        for p in (A, B):
            e = critter(p.x, 13 * T - 14, 'snail')
            e.state, e.vx, e.t = 'shell', 0, SHELL_TIME
            w.enemies.append(e)
        go(w, 2, inp(run=True), inp(run=True))
        self.assertTrue(A.carry and B.carry and A.carry is not B.carry)
        thrown = B.carry
        go(w, 1, inp(run=True), inp())
        self.assertTrue(A.carry)
        self.assertEqual((B.carry, thrown.state), (None, 'kicked'))

    # ---------- being the target ----------
    def test_creatures_go_for_the_nearer_one(self):
        w, A, B = two(b=30)
        gull = Body(28 * T, 30, 16, 12, type='gull', state='fly', active=True, t=99, grace=0, chain=0)
        w.enemies = [gull]
        w.cam = 20.0 * T
        w.update_enemies(inp())
        self.assertIs(w.nearest(gull), B)
        self.assertGreater(gull.vx, 0)
        self.assertIs(w.P, A)

    def test_lightning_takes_turns(self):
        w, A, B = two(flat_level(storm='yes'))
        aimed = set()
        for _ in range(1500):
            A.inv = B.inv = 60
            go(w)
            if w.bolt_t:
                aimed.add(min((A, B), key=lambda p: abs(p.x + 6 - w.bolt_x)) is A)
        self.assertEqual(aimed, {True, False})

    def test_an_icicle_shakes_for_either(self):
        w, A, B = two()
        ice = Body(B.x, 3 * T, 8, 14, kind='icicle', state='hang', t=0)
        w.hazards = [ice]
        go(w)
        self.assertEqual(ice.state, 'shake')

    def test_an_avalanche_goes_by_the_one_behind(self):
        w, A, B = two(flat_level(120, chase='avalanche'), a=60, b=40)
        w.chase.going, w.chase.x = True, B.x - 3
        go(w, 4)
        self.assertEqual((w.state, w.players, w.globes), ('play', [A], [B]))

    # ---------- the level ----------
    def test_a_plank_feels_them_both(self):
        w, A, B = two()
        a = Body(5 * T, 9 * T, 48, 8, axis='pair', ox=5 * T, oy=9 * T, dx=0.0, dy=0.0, state='rope', lead=True, v=0.0, t=0)
        b = Body(20 * T, 9 * T, 48, 8, axis='pair', ox=20 * T, oy=9 * T, dx=0.0, dy=0.0, state='rope', lead=False, v=0.0, t=0)
        a.mate, b.mate = b, a
        w.platforms = [a, b]
        A.riding, B.riding = a, b
        w.update_pair(a)
        self.assertEqual(a.v, 0, 'one on each: in balance')
        B.riding = a
        w.update_pair(a)
        self.assertGreater(a.v, 0)

    def test_what_one_picks_up_is_theirs_and_only_dags_is_saved(self):
        w, A, B = two()
        w.items = [Body(B.x, B.y, 14, 14, type='crystal', rise=0)]
        go(w)
        self.assertEqual((A.size, B.size, w.run['size']), (0, 2, 0))
        w.items = [Body(A.x, A.y, 14, 14, type='cloak', rise=0)]
        go(w)
        self.assertEqual((A.form, B.form, w.run['size'], w.run['form']), ('cloak', '', 2, 'cloak'))
        w.P = B
        w.hurt()
        self.assertEqual((B.size, w.run['size'], w.run['form']), (1, 2, 'cloak'))

    def test_gems_and_berries_are_everybodys(self):
        w, A, B = two()
        w.rows[12][12] = 'C'
        w.place_ring(5, 11)
        w.berries = [Body(B.x, B.y, 14, 14), Body(A.x + 200, A.y, 14, 14)]
        go(w, 2)
        self.assertEqual((w.gems_got, w.berries_got()), (1, 1))

    def test_a_door_taken_by_one_takes_both(self):
        for who in (0, 1):
            L = level_mod.load('8-4')
            w = world(L)
            w.add_player()
            ps = w.players
            col, to = next((c, d) for c, d in L.doors.items())
            p = ps[who]
            p.x, p.y, p.vy, p.on = col * T + 2, (w.door_row(col) + 1) * T - p.h, 0, True
            w.enemies = []
            press = [inp(), inp()]
            go(w)
            press[who] = inp(up=True)
            go(w, 1, *press)
            self.assertEqual(w.trans, 'dark')
            self.assertIs(w.P, p)
            for _ in range(60):
                go(w)
            self.assertIsNone(w.trans)
            self.assertIs(w.P, ps[0])
            for q in ps:
                self.assertLess(abs(q.x - to * T), 20)

    def test_climbing_out_of_a_towers_floor_takes_both(self):
        w = world(level_mod.load('5-4'))
        B = w.add_player()
        w.enemies = []
        go(w, 40)
        B.x, B.y, B.vy, B.on = 13.5 * T, -B.h - 1, -5, False         # under the gap in the ground of the next floor
        go(w)
        self.assertEqual(w.storey, 1)
        self.assertEqual({p.y + p.h for p in w.players}, {B.y + B.h})

    def test_a_surprise_carries_the_one_who_set_it_off(self):
        w = world(level_mod.load('2-S'))
        B = w.add_player()
        s, A = w.surprise, w.players[0]
        B.x, B.y, B.vy = s.x - 6, s.ground - B.h, 0
        w.cam, w.enemies = max(0, B.x - 160), []
        go(w, 3)
        self.assertIs(B.mount, s)
        self.assertIsNone(A.mount)
        at = B.x
        go(w, 20)
        self.assertGreater(B.x, at)

    # ---------- the end of it ----------
    def test_the_first_at_the_flag_ends_the_level(self):
        for who in (0, 1):
            w, *ps = two()
            p, q = ps[who], ps[1 - who]
            p.x, p.y, p.on = w.L.flag * T - 2, 9 * T, False     # (above the stone the pole stands on)
            q.y, q.on = 60, False
            go(w, 2)
            self.assertEqual(w.state, 'flag')
            self.assertIs(w.P, p)
            for _ in range(900):
                go(w)
            self.assertEqual(w.result, 'cleared')
            self.assertEqual(q.y + q.h, 13 * T, 'the other one has landed')

    def test_when_both_have_fallen_a_life_is_lost_and_the_last_one_is_shown(self):
        w, A, B = two(b=40)
        A.y = 400
        go(w)
        self.assertEqual((w.state, w.P), ('play', B))
        B.y = 400
        go(w)
        self.assertEqual(w.state, 'dying')
        self.assertIs(w.P, B)
        go(w, 200)
        self.assertEqual(w.result, 'died')

    def test_out_of_time_both_are_down(self):
        w, A, B = two()
        w.time = 1
        go(w, 24)
        self.assertEqual((w.state, w.globes), ('dying', []))

    # ---------- snow globes ----------
    def test_the_other_one_bursts_the_globe(self):
        w, A, B = two()
        self.size(w, B, 2)
        B.y = 400
        go(w)
        self.assertEqual((w.globes, B.size, w.run['lives']), ([B], 0, 3))
        n = 0
        while w.globes:
            go(w)
            n += 1
            self.assertLess(n, 900, 'it comes by itself, even if nobody moves')
        self.assertGreater(n, 40)
        self.assertEqual(w.players, [A, B])
        self.assertGreater(B.inv, 0)
        go(w, 120)
        self.assertEqual((w.state, B.y + B.h), ('play', 13 * T))

    def test_dag_in_a_globe_leaves_the_rest_to_her(self):
        w, A, B = two(b=30)
        A.y = 400
        go(w)
        self.assertEqual((w.P, w.players, w.globes), (B, [B], [A]))
        at = B.x
        go(w, 20, inp(left=True), inp(right=True))
        self.assertGreater(B.x, at, 'his buttons steer the globe, hers steer her')
        self.assertLess(A.vx, 0)
        w.burst_globe(A, B)
        self.assertEqual(w.players, [A, B], 'Dag first again')
        go(w)
        self.assertIs(w.P, A)

    def test_nothing_sees_whoever_is_in_a_globe(self):
        w, A, B = two(b=30)
        w.globe(B)
        w.enemies = [critter(B.x, B.y)]
        w.enemies[0].vx = 0
        w.items = [Body(B.x, B.y, 14, 14, type='life', rise=0)]
        go(w, 3)
        self.assertEqual((w.globes, w.run['lives'], len(w.enemies)), ([B], 3, 1))

    def test_a_globe_burst_inside_a_wall_lets_go_beside_the_other(self):
        w, A, B = two()
        w.globe(B)
        B.x, B.y = 20 * T, 13 * T + 4
        w.burst_globe(B, A)
        self.assertEqual((B.x, B.y + B.h), (A.x, A.y + A.h))

    def test_the_one_left_behind_is_fetched_and_loses_nothing(self):
        w, A, B = two(flat_level(120))
        self.size(w, B, 1)
        A.x, w.cam = 60 * T, 50.0 * T
        go(w, 100)
        self.assertEqual(w.globes, [])
        go(w, 40)
        self.assertEqual((w.globes, B.size), ([B], 1))
        self.assertGreater(B.x, w.cam)

    def test_nobody_is_shut_out_of_a_giants_hall(self):
        w = world(level_mod.load('1-B'))
        B, A = w.add_player(), w.dag
        A.x = w.L.arena * T + 170
        w.cam = float(w.L.arena * T)
        go(w, 5)
        self.assertTrue(w.gate)
        self.assertEqual(w.globes, [B])

    def test_a_shell_and_a_ride_are_let_go_of(self):
        w, A, B = two()
        e = critter(B.x, B.y, 'snail')
        w.enemies = [e]
        w.P = B
        w.pick_up(e)
        w.P = A
        w.globe(B)
        self.assertEqual((B.carry, e.state), (None, 'shell'))

    # ---------- the camera ----------
    def test_the_camera_goes_with_the_one_in_front_and_never_jumps(self):
        w, A, B = two(flat_level(160), a=60, b=70)
        w.cam = 55.0 * T
        for f in range(300):
            was = w.cam
            go(w, 1, inp(), inp(right=True, run=True))
            self.assertLessEqual(abs(w.cam - was), 6.01)
        self.assertTrue(w.cam < B.x < w.cam + 320)
        A.x, B.y = w.cam + 10, 400              # and now the one in front falls
        A.y, A.vy = 13 * T - A.h, 0
        w.players, w.globes, A.globe = [A, B], [], 0
        for f in range(120):
            was = w.cam
            go(w)
            self.assertLessEqual(abs(w.cam - was), 6.01)
        self.assertTrue(w.cam <= A.x < w.cam + 320)

    # ---------- helping ----------
    def test_landing_on_the_others_head_is_a_way_up(self):
        tops = []
        for hold in (False, True):
            w, A, B = two(a=12, b=12)
            B.y, B.vy, B.on = A.y - B.h - 2, 3, False
            top = 999
            for _ in range(60):
                go(w, 1, inp(), inp(jump=hold))
                top = min(top, B.y)
            tops.append(top)
        self.assertLess(tops[1], tops[0] - 20)
        self.assertLess(tops[0], 13 * T - 40)

    def test_left_alone_she_does_not_bounce_on_his_head_for_ever(self):
        w = world()
        stand(w, 5)
        go(w, 5)
        B = w.add_player()
        hops = 0
        for _ in range(180):
            go(w)
            hops += sum(e == ('sfx', 'spring') for e in w.take_events())
        self.assertLessEqual(hops, 2)
        self.assertEqual((B.on, B.y + B.h), (True, 13 * T))

    def test_a_box_has_one_for_each_and_nobody_gets_both(self):
        w, A, B = two()
        self.size(w, A, 1)
        w.rows[9][8] = 'P'
        w.bump_tile(8, 9)
        self.assertEqual(sorted(it.type for it in w.items), ['berry', 'crystal'])
        for it in w.items:
            it.rise, it.x, it.y, it.vx = 0, A.x, A.y, 0
        w.update_items()
        self.assertEqual(len(w.items), 1)
        w.update_items()
        self.assertEqual(len(w.items), 1, 'the other one is not for him')
        w.items[0].x, w.items[0].y = B.x, B.y
        w.update_items()
        self.assertEqual(w.items, [])
        self.assertGreater(B.size, 0)

    def test_alone_a_box_has_one(self):
        w = world()
        w.rows[9][8] = 'P'
        w.bump_tile(8, 9)
        self.assertEqual([(it.type, it.x) for it in w.items], [('berry', 8 * T + 1)])

    def test_a_giant_is_tougher_against_two_but_only_once(self):
        w = world(level_mod.load('1-B'))
        hp = w.boss.hp
        w.add_player()
        w.remove_player()
        w.add_player()
        self.assertEqual((w.boss.hp, w.boss.hp_max), (hp + 2, hp + 2))

    # ---------- going home ----------
    def test_she_can_leave_at_any_moment(self):
        w, A, B = two(b=30)
        A.y = 400
        go(w)
        w.remove_player()                       # with Dag in a globe
        self.assertEqual((w.players, w.globes, w.guest, w.P), ([A], [], None, A))
        self.assertLess(A.y, 13 * T)
        go(w, 60)
        self.assertEqual(w.state, 'play')
        w.remove_player()                       # nobody there: nothing happens
        self.assertEqual(w.players, [A])

    def test_a_giant_faces_the_nearer_and_either_can_beat_it(self):
        w = world(level_mod.load('1-B'))
        B = w.add_player()
        boss, A = w.boss, w.players[0]
        A.x = B.x = w.L.arena * T + 40
        w.cam = float(w.L.arena * T)
        go(w, 130)
        boss.state, boss.t, boss.inv, boss.hp = boss.STOMP[0], 50, 0, 1
        A.x, B.x = boss.x - 120, boss.x + 6
        B.y, B.vy, B.on, B.inv = boss.y - B.h + 3, 3, False, 0
        go(w)
        self.assertEqual((boss.state, w.state), ('defeated', 'won'))
        for _ in range(260):
            go(w)
        self.assertEqual(w.result, 'cleared')

    def test_alone_nothing_is_different(self):
        w = world()
        self.assertEqual(w.players, [w.P])
        w.step(inp(right=True))
        self.assertIs(w.P, w.main)


if __name__ == '__main__':
    unittest.main()
