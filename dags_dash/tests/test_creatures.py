"""The creatures of the outer realms: what each does, and what it does to Dag."""
import unittest

from tests.helpers import T, flat_level, game, inp, run, stand, world
from tests.test_scenes import draws, wait
from game import campaign, creatures as cr, level as level_mod, saves, scenes


def meet(ch, x=30, row=12, **kw):
    w = world(flat_level(rows={row: '.' * x + ch}, **kw))
    e = w.enemies[0]
    stand(w, 20)
    w.cam, w.checkpoint = 13 * T, True
    e.active = True
    return w, e


def drop_on(w, e, hold=True):
    P = w.P
    P.x, P.y, P.vy, P.on = e.x + e.w / 2 - 6, e.y - P.h - 2, 3.0, False
    for _ in range(3):
        w.step(inp(jump=hold))
        if P.vy < 0:
            return


class Where(unittest.TestCase):
    def test_every_outer_realm_has_its_own_two(self):
        own = {7: {'eel', 'crab'}, 8: {'petrel', 'sheep'}, 9: {'hare', 'calf'}, 10: {'clock', 'kettle'}}
        for realm in campaign.REALMS:
            seen = {k for lid in realm.levels for k, _, _ in level_mod.load(lid).ents}
            self.assertTrue(own[realm.num] <= seen, (realm.num, seen & set(cr.ALL)))
        for lid in campaign.LEVELS:
            for k, _, _ in level_mod.load(lid).ents:
                if k in cr.ALL:
                    self.assertIn(k, own[campaign.world_of(lid).num])


class Eel(unittest.TestCase):
    def test_it_warns_then_darts_and_goes_home(self):
        w, e = meet('e', 24)
        e.t = 0
        w.P.inv = 9999
        states = []
        for _ in range(140):
            w.step(inp())
            if not states or states[-1] != e.state:
                states.append(e.state)
                reach = []
            reach.append(abs(e.x - e.ox))
            if e.state == 'peek':
                self.assertEqual(e.x, e.ox)
        self.assertEqual([s for i, s in enumerate(states) if i or s != 'hide'][:3], ['peek', 'dart', 'hide'])
        self.assertEqual(e.x, e.ox)

    def test_it_cannot_be_stomped(self):
        w, e = meet('e')
        e.state, e.t = 'dart', 24
        w.step(inp())
        drop_on(w, e)
        self.assertEqual(w.state, 'dying')


class Crab(unittest.TestCase):
    def test_it_scuttles_at_him_and_rests(self):
        w, e = meet('c', 25)
        w.P.inv = 9999
        x, moving = e.x, set()
        for _ in range(140):
            w.step(inp())
            moving.add(e.vx != 0)
        self.assertEqual(moving, {True, False})
        self.assertLess(e.x, x)


class Petrel(unittest.TestCase):
    def test_it_swoops_and_can_be_stomped(self):
        w, e = meet('d', 27, row=5)
        w.P.inv = 9999
        low = 0
        for _ in range(240):
            w.step(inp())
            low = max(low, e.y)
        self.assertGreater(low, 130)
        drop_on(w, e)
        self.assertEqual(e.state, 'flip')

    def test_it_comes_back_if_he_waits(self):
        w, e = meet('d', 27, row=5)
        w.P.inv = 9999
        ways = set()
        for _ in range(900):
            w.step(inp())
            ways.add(e.vx > 0)
        self.assertEqual(ways, {True, False})


class Sheep(unittest.TestCase):
    def test_its_wool_throws_him_high_and_it_does_not_mind(self):
        w, e = meet('u')
        e.t = 0
        drop_on(w, e)
        self.assertLess(w.P.vy, -7.5)
        self.assertEqual((e.state, w.state), ('walk', 'play'))

    def test_walking_into_a_calm_one_is_harmless_and_a_crackling_one_hurts(self):
        for t, state in ((0, 'play'), (cr.SHEEP_CYCLE - 60, 'dying')):
            w, e = meet('u')
            e.t = t
            w.P.x = e.x - 4
            run(w, 3)
            self.assertEqual(w.state, state)

    def test_lightning_sets_it_crackling(self):
        w, e = meet('u')
        e.t, e.active = 0, True
        w.bolt_x, w.bolt_t = e.x + 7, 6
        w.step(inp())
        self.assertTrue(w.crackling(e))
        self.assertEqual(e.state, 'walk')


class Moon(unittest.TestCase):
    def test_a_hare_leaps_right_over_him(self):
        w, e = meet('x', 24, gravity=0.5)
        side = e.x > w.P.x
        w.P.inv = 9999
        for _ in range(260):
            w.step(inp())
            if (e.x > w.P.x) != side:
                break
        self.assertNotEqual(e.x > w.P.x, side)

    def test_a_calf_is_a_balloon_that_never_wears_out(self):
        w, e = meet('o', row=9)
        for _ in range(3):
            drop_on(w, e)
            self.assertLess(w.P.vy, -6)
            self.assertEqual((e.state, w.state), ('float', 'play'))


class Workshop(unittest.TestCase):
    def test_a_stomped_clockwork_troll_bowls_the_others_over(self):
        w = world(flat_level(rows={12: '.' * 24 + 'k....l....l..S'}))
        e = next(e for e in w.enemies if e.type == 'clock')
        stand(w, 21)
        w.cam = 14 * T
        e.active = True
        drop_on(w, e)
        self.assertEqual(e.state, 'wound')
        w.P.x, w.P.y, w.P.inv, e.way = 20 * T, 13 * T - 14, 9999, 1
        for _ in range(110):
            w.step(inp())
        self.assertFalse([o for o in w.enemies if o.type == 'lemming' and o.state == 'walk'])
        self.assertEqual(w.state, 'play')
        run(w, cr.WIND_RUN)
        self.assertEqual(e.state, 'walk', 'and then it runs down')

    def test_a_kettles_steam_lifts_him_and_a_calm_one_can_be_stomped(self):
        w, e = meet('q')
        e.active, e.t = True, cr.KETTLE_CYCLE - cr.KETTLE_STEAM
        w.P.x, w.P.y = e.x, e.y - 40
        run(w, 20)
        self.assertLess(w.P.y, e.y - 60)
        self.assertEqual(w.state, 'play')
        w, e = meet('q')
        e.active, e.t = True, 0
        drop_on(w, e)
        self.assertEqual(e.state, 'flip')


class Drawing(unittest.TestCase):
    def test_they_all_draw_in_every_state(self):
        g = game()
        g.slot = saves.new_slot()
        for ch in 'ecduxokq':
            w, e = meet(ch, 22)
            g.replace(scenes.PlayScene(g, w.L))
            g.scene.world = w
            for _ in range(12):
                wait(g, 29)
                w.P.inv, w.state = 9, 'play'
                draws(g)
