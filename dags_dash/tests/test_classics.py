"""The thunder drum, the rowan ring and the gjenganger."""
import unittest

import pygame

from tests.helpers import T, critter, flat_level, game, inp, run, stand, world
from game import classics, level as level_mod, levelcheck
from game.assets import Assets
from game.render import Renderer
from game.world import STAR_TIME

BERRIES = '.' * 22 + 'aaaaaaaa'


def drum_world():
    w = world(flat_level(rows={9: '.' * 10 + '!'}))
    stand(w, 10)
    return w


def add(w, x, kind='lemming', **kw):
    e = critter(x * T, 13 * T - 14, kind)
    e.on, e.vx = True, 0.0
    e.__dict__.update(kw)
    w.enemies.append(e)
    return e


class Drum(unittest.TestCase):
    def test_a_bump_from_below_knocks_out_everyone_on_the_ground_once(self):
        w = drum_world()
        w.P.inv = 9999
        foes = [add(w, 4), add(w, 15, 'hedgehog'), add(w, 18, 'snail', state='shell', t=400)]
        for _ in range(60):
            w.step(inp(jump=True, jump_pressed=w.P.on))
            if w.rows[9][10] == 'U':
                break
        self.assertEqual(w.rows[9][10], 'U')
        self.assertEqual([e.state for e in foes], ['flip'] * 3)
        self.assertEqual(w.level_score, 100 + 200 + 400)
        late = add(w, 6)
        w.bump_tile(10, 9)
        self.assertEqual(late.state, 'walk')

    def test_it_spares_the_air_the_shy_and_what_is_off_the_screen(self):
        w = drum_world()
        flying = add(w, 6, on=False)
        far = add(w, 40)
        den = add(w, 8, 'fox', state='hide')
        ghost = w.place_shade(12, 11)
        ghost.active = ghost.on = True
        w.enemies.append(ghost)
        w.beat_drum(10, 9)
        self.assertNotIn('flip', [e.state for e in (flying, far, den, ghost)])

    def test_a_shell_and_a_pound_set_it_off_too(self):
        w = drum_world()
        e = add(w, 4)
        w.bump_tile(10, 9, strong=True)
        self.assertEqual(e.state, 'flip')
        w = drum_world()
        e = add(w, 4)
        P = w.P
        P.y, P.on, P.inv = 5 * T, False, 9999
        w.step(inp(down=True))
        for _ in range(60):
            w.step(inp(down=True))
        self.assertEqual((w.rows[9][10], e.state), ('U', 'flip'))


class Ring(unittest.TestCase):
    def setUp(self):
        self.w = world(flat_level(rows={12: BERRIES, 10: '.' * 20 + '('}))
        stand(self.w, 5)

    def through(self, size=0):
        stand(self.w, 20, size).y = 10 * T
        self.w.update_ring()

    def grab(self, n):
        for b in self.w.berries[:n]:
            self.w.P.x, self.w.P.y = b.x, b.y
            self.w.update_ring()

    def test_no_berry_can_be_had_before_the_ring(self):
        self.grab(8)
        self.assertEqual((self.w.berries_got(), self.w.ring_t, self.w.items), (0, 0, []))

    def test_all_eight_give_small_dag_a_heart_and_big_dag_a_crystal(self):
        for size, prize in ((0, 'berry'), (1, 'crystal')):
            self.setUp()
            self.through(size)
            self.assertEqual(self.w.ring_t, classics.RING_TIME)
            self.grab(7)
            self.assertEqual((self.w.berries_got(), self.w.items), (7, []))
            self.grab(8)
            self.assertEqual([i.type for i in self.w.items], [prize])
            self.assertTrue(self.w.ring.dead)
            run(self.w, 5)
            self.assertEqual(self.w.P.size, size + 1)

    def test_the_best_equipped_dag_gets_a_life(self):
        self.through(2)
        lives = self.w.run['lives']
        self.grab(8)
        self.assertEqual((self.w.run['lives'], self.w.items), (lives + 1, []))

    def test_too_slow_and_the_ring_and_every_berry_are_back(self):
        self.through()
        self.grab(3)
        stand(self.w, 5)
        run(self.w, classics.RING_TIME)
        self.assertEqual((self.w.ring_t, self.w.ring.dead), (0, False))
        self.through()
        self.assertEqual(self.w.berries_got(), 0)

    def test_each_map_keeps_its_own_ring(self):
        self.assertTrue({'ring', 'berries', 'ring_t'} <= set(self.w.AREA))

    def test_the_checker(self):
        def says(**rows):
            return ' '.join(levelcheck.ring_problems(L := flat_level(rows={int(k[1:]): v for k, v in rows.items()}), levelcheck.reachable(L)))
        ring = '.' * 20 + '('
        self.assertEqual(says(r12=BERRIES, r10=ring), '')
        self.assertEqual(says(), '')
        self.assertIn('7 berries', says(r12=BERRIES[:-1], r10=ring))
        self.assertIn('0 rings', says(r12=BERRIES))
        self.assertIn('out of reach', says(r2=BERRIES, r10=ring))
        self.assertIn('too far', says(r12=BERRIES, r10='...('))


class Gjenganger(unittest.TestCase):
    def setUp(self):
        self.w = world(flat_level(rows={10: '.' * 26 + 'i'}))
        stand(self.w, 20).inv = 9999
        self.w.cam = 12 * T
        self.e = self.w.enemies[0]

    def test_it_stops_when_he_looks_and_comes_when_he_turns_away(self):
        e, P = self.e, self.w.P
        P.face = 1
        run(self.w, 60)
        self.assertEqual((e.x, e.y, e.shy), (e.ox, e.oy, True))
        P.face = -1
        run(self.w, 60)
        self.assertLess(e.x, e.ox)
        self.assertFalse(e.shy)
        x = e.x
        P.face = 1
        run(self.w, 30)
        self.assertEqual(e.x, x)

    def test_it_goes_through_walls_but_not_far_from_its_haunt(self):
        e, P = self.e, self.w.P
        for y in range(13):
            self.w.rows[y][23] = 'S'
        P.face = -1
        run(self.w, 200)
        self.assertLess(e.x, 23 * T)
        P.x = e.ox - classics.SHADE_LEASH - 40
        for _ in range(600):
            self.w.update_shade(e)
        self.assertLess(abs(e.x - e.ox), 1)

    def test_it_hurts_from_above_and_only_a_star_beats_it(self):
        e, P = self.e, self.w.P
        self.assertFalse(self.w.hittable(e))
        for star, want in ((0, ('dying', 'walk')), (STAR_TIME, ('play', 'flip'))):
            self.setUp()
            e, P = self.e, self.w.P
            P.inv, P.star, P.face = 0, star, 1
            P.x, P.y, P.vy, P.on = e.x, e.y - P.h + 2, 3.0, False
            e.active = True
            self.w.touch_enemy(e, inp())
            self.assertEqual((self.w.state, e.state), want)

    def test_a_ground_pound_does_not_beat_it(self):
        P = self.w.P
        P.inv, P.pound, P.vy, P.x, P.y = 0, 1, 6.0, self.e.x, self.e.y - P.h + 4
        self.w.touch_enemy(self.e, inp())
        self.assertEqual((self.w.state, self.e.state), ('dying', 'walk'))


class InTheLevels(unittest.TestCase):
    def test_each_is_somewhere_in_the_campaign(self):
        for lid, what in (('1-3', 'ring'), ('3-1', 'ring'), ('4-2', 'shade'), ('4-3', 'shade')):
            self.assertIn(what, [k for k, _, _ in level_mod.load(lid).ents], lid)
        for lid in ('1-2', '5-1', '5-2'):
            self.assertTrue(any('!' in row for row in level_mod.load(lid).rows), lid)

    def test_they_are_drawn(self):
        game()                          # opens the display
        r = Renderer(Assets(1))
        surf = pygame.Surface((320, 240))
        names = set()
        for how in ('sprite', 'shaded'):
            def spy(*a, _was=getattr(r, how), _at=1 if how == 'sprite' else 0, **kw):
                names.add(a[_at])
                return _was(*a, **kw)
            setattr(r, how, spy)

        def drawn(w):
            names.clear()
            r.draw_world(surf, w)
            return set(names)
        w = world(flat_level(rows={12: BERRIES, 10: '.' * 20 + '(..i', 9: '.' * 18 + '!'}, dark='yes'))
        stand(w, 19)
        w.cam = 10 * T
        w.enemies[0].active = True
        seen = drawn(w)
        self.assertTrue({'rowan_ring', 'shade_shy', 'drum'} <= seen, seen)
        self.assertNotIn('rowan_berry', seen)
        w.ring_t, w.enemies[0].shy = 300, False
        seen = drawn(w)
        self.assertTrue({'rowan_berry', 'shade'} <= seen, seen)
        self.assertNotIn('rowan_ring', seen)
        w.ring.dead, w.ring_t = True, 0
        self.assertFalse({'rowan_berry', 'rowan_ring'} & drawn(w))
