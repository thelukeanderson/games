"""Towers (floors stacked a screen at a time) and levels that run backwards."""
import unittest

from tests.helpers import T, flat_level, inp, run, stand, world
from game import level as level_mod, levelcheck, trials
from game.consts import H
from game.world import World

TOP = ['.' * 30] * 12 + ['..........l...S', 'GGGG...GGGGGGGGGGGGGGGGGGGGGGG', 'GGGG...GGGGGGGGGGGGGGGGGGGGGGG']
BOTTOM = ['', '...SSS', '', '.............*', '.....SSS', '', '', '.........SSS', '', '.......*', '.............SSS', '.............h', '',
          'G' * 30, 'G' * 30]       # steps up to the hole in the top floor


def tower_text(top=TOP, bottom=BOTTOM, **extra):
    hdr = dict(name='T-1', theme='cave', time=300, start=3, flag=14, hut=18, floors=2)
    hdr.update(extra)
    return '\n'.join(f'{k} = {v}' for k, v in hdr.items() if v is not None) + '\n[map]\n' + '\n'.join(r.ljust(30, '.')[:30] for r in top + bottom)


def tower(**kw):
    return level_mod.parse(tower_text(**kw), 'T-1')


def dressed(L, size, form):
    w = World(L)
    w.set_size(size)
    if form:
        w.set_form(form)
    return w


class Reading(unittest.TestCase):
    def test_the_floors_are_kept_bottom_first_with_the_flag_on_top(self):
        L = tower()
        self.assertEqual(len(L.rows), 30)
        bottom, top = L.storeys
        self.assertEqual(bottom.rows[4][5:8], ['S'] * 3)
        self.assertEqual((bottom.flag, top.flag, top.hut), (0, 14, 18))
        self.assertEqual([k for k, _, _ in bottom.ents], ['mitten', 'mitten', 'hedgehog'])
        self.assertEqual(top.ents, [('lemming', 10, 12)])

    def test_what_a_tower_cannot_have(self):
        for bad, words in ((dict(floors=9), 'floors'), (dict(checkpoint=8), 'checkpoint'), (dict(water=13), 'water'),
                           (dict(backwards='yes'), 'backwards'), (dict(top=TOP[1:]), 'rows, not 30')):
            with self.assertRaisesRegex(level_mod.LevelError, words):
                tower(**bad)

    def test_the_checker_climbs_from_floor_to_floor(self):
        L = tower()
        self.assertTrue(levelcheck.reaches_goal(L))
        self.assertIn('there are 2 mittens, not 3', levelcheck.problems(L))
        cut = ['', '', '', '.............*', '', '', '', '', '', '.......*'] + BOTTOM[10:]      # no steps up
        self.assertFalse(levelcheck.reaches_goal(tower(bottom=cut)))


class Climbing(unittest.TestCase):
    def setUp(self):
        self.w = World(tower())

    def test_he_starts_on_the_bottom_floor_and_climbs_off_the_top_into_the_next(self):
        w = self.w
        P = w.P
        self.assertEqual((w.storey, w.where(), w.area), (0, 0, 'main'))
        self.assertEqual([e.type for e in w.enemies], ['hedgehog'])
        P.x, P.y, P.vy, P.on = 4.5 * T, -P.h - 3, -3.0, False
        w.step(inp())
        self.assertEqual((w.storey, w.where(), w.area), (1, 1, 'storey'))
        self.assertGreater(P.y, H - 40)
        self.assertEqual([e.type for e in w.enemies], ['lemming'])
        self.assertIn(('sfx', 'swoop'), w.events)

    def test_falling_off_a_floor_lands_him_on_the_one_below_and_the_bottom_one_is_a_pit(self):
        w = self.w
        P = w.P
        P.x, P.y, P.vy, P.on = 4.5 * T, -P.h - 3, -3.0, False
        w.step(inp())
        P.x, P.y, P.vy = 4.5 * T, 13 * T, 1.0          # over the hole in the top floor's ground
        run(w, 40)
        self.assertEqual((w.storey, w.state), (0, 'play'))
        self.assertLess(P.y, H)
        P.x, P.y, P.vy = 15 * T, H + 6, 3.0
        P.on = False
        w.step(inp())
        w.step(inp())
        self.assertEqual(w.state, 'dying')

    def test_each_floor_is_kept_as_he_left_it_and_a_shell_in_his_hands_comes_along(self):
        w = self.w
        P = w.P
        w.enemies[0].x = 200
        P.x, P.y, P.vy, P.on = 4.5 * T, -P.h - 3, -3.0, False
        shell = w.enemies[0].__class__(P.x, P.y, 14, 14, type='snail', state='carried', vx=0.0, vy=0.0, active=True, t=0, grace=0, chain=0)
        w.enemies.append(shell)
        w.P.carry = shell
        w.step(inp(run=True))
        self.assertIn(shell, w.enemies)
        self.assertEqual(len(w.enemies), 2)
        w.change_storey(-1)
        self.assertEqual([e.x for e in w.enemies if e.type == 'hedgehog'], [200])

    def test_the_flag_is_only_on_the_top_floor(self):
        w = self.w
        self.assertEqual(w.L.flag, 0)
        w.change_storey(1)
        stand(w, 11)
        for f in range(60):
            w.step(inp(right=True, jump=f < 20, jump_pressed=f == 0))
        self.assertEqual(w.state, 'flag')

    def test_he_does_not_come_up_through_the_ground_of_the_next_floor(self):
        for x in (15 * T, 3.6 * T, 6.6 * T):        # under it, and half under it at each side of the hole
            w = World(tower())
            P = w.P
            P.x, P.y, P.vy, P.on = x, -P.h - 3, -3.0, False
            w.step(inp())
            self.assertEqual(w.storey, 0)
            run(w, 60)
            self.assertEqual((w.storey, w.state), (0, 'play'))
            self.assertGreater(P.y, 0)

    def test_jumping_under_the_flag_of_the_frozen_peak_does_not_reach_it(self):
        for size, form in ((0, ''), (0, 'mouse'), (1, ''), (2, 'horns')):
            for x in range(10 * T, 13 * T, 4):          # all along the ledge, straight up, running and charging
                for held in ({}, {'right': True}, {'run': True}, {'right': True, 'run': True}):
                    w = dressed(level_mod.load('5-4'), size, form)
                    while w.storey < 4:
                        w.change_storey(1)
                    w.enemies, P = [], w.P
                    P.x, P.y, P.on = x, 5 * T - P.h, True
                    for f in range(60):
                        w.step(inp(jump=True, jump_pressed=f == 0, run_pressed=f == 0 and 'run' in held, **held))
                    self.assertEqual(w.state, 'play', (size, form, x, held))

    def test_wherever_the_pole_is_touched_he_gets_home(self):
        for size, form in ((0, ''), (0, 'mouse'), (1, '')):
            for feet in (15 * T, 13 * T, 12 * T + 4, 6 * T):
                w = dressed(flat_level(), size, form)
                w.P.x, w.P.y = w.L.flag * T - 6, feet - w.P.h
                w.start_flag()
                for _ in range(1500):
                    w.step(inp())
                    if w.result:
                        break
                self.assertEqual(w.result, 'cleared', (size, form, feet))

    def test_a_ghost_remembers_the_floor(self):
        m = [trials.Moment(1, 2, 'walk', 0, True, 1, floor) for floor in (0, 1, 2, 7)]
        self.assertEqual(trials.unpack(trials.pack(m)), m)
        self.assertEqual(trials.unpack('1,2,0,0,7'), [trials.Moment(1, 2, 'stand', 0, True, 1, 1)], 'old ghosts read the same')
        with self.assertRaises(ValueError):
            trials.unpack('1,2,0,0,108')


class Backwards(unittest.TestCase):
    def level(self, **kw):
        return flat_level(width=80, flag=10, hut=3, start=70, checkpoint=40, backwards='yes', **kw)

    def test_he_starts_at_the_right_with_the_view_ahead_of_him(self):
        w = world(self.level(rows={12: '.' * 50 + 'l'}))
        self.assertGreater(w.cam, 40 * T)
        self.assertLess(w.look, 0)
        run(w, 1)
        self.assertGreater([e.vx for e in w.enemies][0], 0, 'coming at him')

    def test_the_checkpoint_and_the_flag_are_reached_going_left_and_he_walks_left_to_the_hut(self):
        w = world(self.level())
        for _ in range(900):
            w.step(inp(left=True, run=True, jump=w.frame % 40 < 20, jump_pressed=w.frame % 40 == 0))
            if w.state != 'play':
                break
        self.assertTrue(w.checkpoint)
        self.assertEqual((w.state, w.P.face), ('flag', -1))
        for _ in range(900):
            w.step(inp())
            if w.result:
                break
        self.assertEqual(w.result, 'cleared')
        self.assertLess(w.P.x, 10 * T)

    def test_what_a_backwards_level_cannot_have(self):
        with self.assertRaisesRegex(level_mod.LevelError, 'backwards'):
            self.level(skis='yes')
        out = levelcheck.problems(flat_level(width=80, flag=10, hut=12, start=70, checkpoint=40, backwards='yes'))
        self.assertIn('the hut does not fit before the flag', out)
        out = levelcheck.problems(flat_level(width=80, flag=10, hut=3, start=70, checkpoint=40, backwards='yes', surprise='30 1-1'))
        self.assertTrue(any('surprise' in p for p in out))


class Scrolling(unittest.TestCase):
    def test_the_screen_moves_on_by_itself_and_stops_at_the_end(self):
        w = world(flat_level(width=40, scroll=1.5))
        run(w, 20)
        self.assertAlmostEqual(w.cam, 30, delta=0.01)
        run(w, 400)
        self.assertEqual(w.cam, w.max_cam())

    def test_he_is_pushed_along_and_cannot_run_ahead_of_the_screen(self):
        w = world(flat_level(width=80, scroll=2))
        stand(w, 1)
        run(w, 60)
        self.assertGreaterEqual(w.P.x, w.cam)
        self.assertEqual(w.state, 'play')
        run(w, 300, right=True, run=True)
        self.assertLessEqual(w.P.x + w.P.w, w.cam + 320)

    def test_a_wall_that_pushes_him_off_the_edge_squashes_him(self):
        w = world(flat_level(width=80, scroll=2, rows={y: '.' * 6 + 'S' for y in range(13)}))
        stand(w, 4)
        for _ in range(200):
            w.step(inp())
            if w.state != 'play':
                break
        self.assertEqual(w.state, 'dying')

    def test_what_a_scrolling_level_cannot_have(self):
        with self.assertRaisesRegex(level_mod.LevelError, 'scrolls'):
            flat_level(scroll=1, skis='yes')
        with self.assertRaises(level_mod.LevelError):
            flat_level(scroll=3)


class Flooding(unittest.TestCase):
    def test_the_water_waits_under_the_screen_then_rises_to_its_row(self):
        w = world(flat_level(width=60, flood='20 9'))
        P = stand(w, 5)
        run(w, 30)
        self.assertEqual(w.surface(), 15 * T)
        self.assertFalse(w.in_water(P))
        P.x = 21 * T
        w.step(inp())
        self.assertIn(('banner', 'THE WATER IS RISING!'), w.events)
        run(w, 1000)
        self.assertEqual(w.surface(), 9 * T)
        self.assertTrue(w.in_water(P))

    def test_backwards_it_floods_once_he_is_past_going_left(self):
        w = world(flat_level(width=80, flag=10, hut=3, start=70, checkpoint=40, backwards='yes', flood='50 9'))
        run(w, 10)
        self.assertEqual(w.risen, 0)
        w.P.x = 49 * T
        run(w, 10)
        self.assertGreater(w.risen, 0)

    def test_what_a_flood_needs(self):
        for bad in ('20', 'x 9', '20 1', '20 14'):
            with self.assertRaisesRegex(level_mod.LevelError, 'flood'):
                flat_level(flood=bad)
        with self.assertRaisesRegex(level_mod.LevelError, 'no other water'):
            flat_level(flood='20 9', water=12)


class InTheGame(unittest.TestCase):
    """Each new kind of level and ground is in the real game at least once, and passes the checker there."""
    def test_every_new_trick_is_used_somewhere(self):
        from game import campaign, levelcheck
        levels = {lid: level_mod.load(lid) for lid in campaign.LEVELS}
        used = {
            'tower': [lid for lid, L in levels.items() if L.floors > 1],
            'backwards': [lid for lid, L in levels.items() if L.backwards],
            'scroll': [lid for lid, L in levels.items() if L.scroll],
            'flood': [lid for lid, L in levels.items() if L.flood],
        }
        for tile, name in (('~', 'thin ice'), ('%', 'snowdrift'), ('W', 'stash'), ('F', 'fake wall')):
            used[name] = [lid for lid, L in levels.items() if any(tile in row for row in L.rows)]
        for name, lids in used.items():
            self.assertTrue(lids, f'no level uses {name}')
            for lid in lids:
                self.assertEqual(levelcheck.problems(levels[lid]), [], lid)
        self.assertIn('5-4', used['tower'])
        self.assertIn('6-2', used['backwards'])

    def test_a_checkpoint_saved_for_a_level_that_has_none_starts_him_at_the_start(self):
        L = level_mod.load('5-4')
        w = World(L, from_checkpoint=True)
        fresh = World(L)
        self.assertFalse(w.checkpoint)
        self.assertEqual((w.P.x, w.P.y, w.cp_raise), (fresh.P.x, fresh.P.y, 0.0))
        self.assertEqual(len(w.enemies), len(fresh.enemies), 'nothing near the start is left out')
