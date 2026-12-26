"""Bukken the goat: getting on and off, what he does, and how he comes along."""
import unittest

from tests.helpers import Body, T, critter, flat_level, inp, run, stand, world
from game import campaign, goat, level as level_mod, saves


def riding(size=0, **kw):
    w = world(flat_level(rows={12: '.' * 10 + 'n'}, **kw))
    P = stand(w, 10, size)
    P.y, P.vy, P.on = w.goats[0].y - P.h - 4, 2.0, False
    run(w, 6)
    assert P.goat
    return w


class GettingOn(unittest.TestCase):
    def test_landing_on_him_mounts_and_walking_into_him_does_not(self):
        for size, tall in ((0, 14), (1, 21)):
            w = riding(size)
            self.assertEqual((w.P.h, w.goats, w.run['goat']), (tall + goat.UP, [], True))
            self.assertEqual(w.P.y + w.P.h, 13 * T)
        w = world(flat_level(rows={12: '.' * 10 + 'n'}))
        stand(w, 8)
        run(w, 60, right=True)
        self.assertFalse(w.P.goat)

    def test_not_under_a_low_roof(self):
        w = world(flat_level(rows={11: '.' * 9 + 'SSS', 12: '.' * 10 + 'n'}))
        P = w.P
        P.x, P.y, P.vy, P.on = w.goats[0].x, w.goats[0].y - 8, 2.0, False
        at = P.y
        w.get_on(w.goats[0])
        self.assertEqual((P.goat, P.y, len(w.goats)), (False, at, 1))

    def test_down_and_jump_hops_off_high_and_he_waits(self):
        w = riding(1)
        w.step(inp(down=True, jump=True, jump_pressed=True))
        P = w.P
        self.assertEqual((P.goat, P.h, w.run['goat'], len(w.goats)), (False, 21, False, 1))
        self.assertLess(P.vy, -5)
        run(w, 60)
        self.assertTrue(P.goat, 'he comes down on his back again')


class Riding(unittest.TestCase):
    def test_a_second_hop_in_the_air_but_not_a_third(self):
        w = riding()
        w.step(inp(jump=True, jump_pressed=True))
        run(w, 12)
        self.assertGreater(w.P.vy, 0)
        w.step(inp(jump=True, jump_pressed=True))
        self.assertLess(w.P.vy, -3)
        run(w, 14)
        w.step(inp(jump=True, jump_pressed=True))
        self.assertGreater(w.P.vy, -3)
        run(w, 90)
        self.assertFalse(w.P.hopped)

    def test_he_eats_what_is_in_front_for_a_gem(self):
        for kind, eaten in (('lemming', True), ('hedgehog', True), ('fox', False), ('keg', False)):
            w = riding()
            e = critter(w.P.x + 24, 13 * T - 14, kind)
            e.vx = 0.0
            w.enemies.append(e)
            w.ride_goat(w.P, inp(run=True, run_pressed=True), False)
            self.assertEqual((e.dead, w.run['gems']), (eaten, int(eaten)), kind)

    def test_his_hooves_do_not_mind_spikes(self):
        w = riding()
        P = w.P
        e = critter(P.x, 13 * T - 14, 'hedgehog')
        w.enemies.append(e)
        P.y, P.vy = e.y - P.h + 2, 3.0
        w.touch_enemy(e, inp())
        self.assertEqual((e.state, P.goat), ('flip', True))
        self.assertLess(P.vy, 0)

    def test_he_takes_the_hit_and_bolts_and_can_be_caught(self):
        w = riding(1)
        w.hurt()
        P = w.P
        self.assertEqual((P.goat, P.size, w.goats[0].state, w.state), (False, 1, 'bolt', 'play'))
        self.assertGreater(P.inv, 60)
        x = w.goats[0].x
        run(w, goat.FRIGHT + 5)
        g = w.goats[0]
        self.assertGreater(g.x, x)
        P.x, P.y, P.vy, P.on = g.x, g.y - P.h - 1, 2.0, False
        run(w, 4)
        self.assertTrue(P.goat)

    def test_no_pound_crouch_snowball_or_charge_on_his_back(self):
        w = riding(2)
        run(w, 10, down=True)
        self.assertFalse(w.P.crouch)
        w.step(inp(run=True, run_pressed=True))
        self.assertEqual(w.snowballs, [])
        w.P.form = 'horns'
        w.step(inp(run=True, run_pressed=True))
        self.assertEqual(w.P.charge, 0)
        w.P.y -= 60
        w.P.on = w.P.down_was = False
        w.step(inp(down=True))
        self.assertEqual(w.P.pound, 0)

    def test_growing_with_no_room_above_gets_him_off(self):
        w = riding()
        P = w.P
        for x in range(8, 13):
            w.rows[11][x] = 'S'
        w.set_size(1)
        self.assertEqual((P.goat, P.size, P.crouch), (False, 1, True))

    def test_he_is_left_behind_for_a_vine_and_the_brew(self):
        w = riding()
        w.set_form('mouse')
        self.assertEqual((w.P.goat, w.P.form, len(w.goats)), (False, 'mouse', 1))
        w = riding()
        w.vines.append(Body(w.P.x, 0, 8, 13 * T, top=0, bottom=13 * T, grow=False))
        w.step(inp(up=True))
        self.assertEqual((w.P.climb, w.P.goat), (True, False))


class ComingAlong(unittest.TestCase):
    def test_from_flag_to_the_next_start(self):
        w = riding()
        w.P.x, w.P.y = w.L.flag * T - 8, 9 * T        # over the stone the pole stands on
        run(w, 12, right=True)
        self.assertEqual((w.state, w.P.goat, w.goats[0].state, w.run['goat']), ('flag', False, 'home', True))
        for _ in range(3000):
            if w.result:
                break
            w.step(inp())
        self.assertEqual(w.result, 'cleared')
        w2 = world(flat_level(), run=w.run)
        self.assertTrue(w2.P.goat)
        run(w2, 5)
        self.assertEqual((w2.P.y + w2.P.h, w2.P.on), (13 * T, True))

    def test_he_waits_outside_a_giants_door_even_if_dag_falls(self):
        w = world(level_mod.load('1-B'), run={'lives': 3, 'gems': 0, 'score': 0, 'size': 0, 'goat': True})
        self.assertFalse(w.P.goat)
        w.kill(False)
        self.assertTrue(w.run['goat'])
        w = riding()
        w.kill(True)
        self.assertEqual((w.run['goat'], w.P.goat, w.P.h), (False, False, 14))

    def test_the_save_remembers_him(self):
        s = saves.new_slot()
        self.assertIs(s['goat'], False)
        self.assertIs(saves.tidy(dict(s, goat=True))['goat'], True)
        self.assertIs(saves.tidy(dict(s, goat='yes'))['goat'], False)
        self.assertIs(saves.carried(dict(s, goat=True))['goat'], True)
        s['goat'] = True
        saves.game_over(s)
        self.assertIs(s['goat'], False)

    def test_he_can_start_every_level_that_welcomes_him(self):
        for lid in campaign.LEVELS:
            L = level_mod.load(lid)
            w = world(L, run={'lives': 3, 'gems': 0, 'score': 0, 'size': 1, 'goat': True})
            self.assertEqual(w.P.goat, not (L.boss or L.skis or L.cart), lid)
            run(w, 30)
            self.assertEqual(w.state, 'play', lid)
