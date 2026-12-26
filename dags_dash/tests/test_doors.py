"""Doors on the main map, the haunted church they were made for, and the trolls' armoury."""
import unittest

from tests.helpers import T, flat_level, game, inp, run, stand, world
from game import campaign, level as level_mod, levelcheck, saves, scenes
from game.level import LevelError
from game.world import World

HALL = dict(rows={11: '.' * 10 + 'D' + '.' * 9 + 'D' + '.' * 9 + 'D', 12: '.' * 10 + 'D' + '.' * 9 + 'D' + '.' * 9 + 'D'},
            extra='door = 10 30\ndoor = 30 10\n')


def at_door(col, size=0, **kw):
    w = world(flat_level(**HALL), **kw)
    stand(w, col, size)
    w.step(inp())
    return w


def knock(w):
    w.step(inp(up=True, jump=True, jump_pressed=True))


class Doors(unittest.TestCase):
    def test_up_goes_through_and_comes_out_of_the_other_small_or_big(self):
        for size in (0, 1):
            w = at_door(10, size)
            knock(w)
            self.assertEqual(w.trans, 'dark')
            run(w, 60, up=True)             # still holding the button: he does not go back in, or jump
            self.assertIsNone(w.trans)
            self.assertEqual(int((w.P.x + w.P.w / 2) // T), 30)
            self.assertEqual((w.P.y + w.P.h, w.P.on), (13 * T, True))
            self.assertTrue(w.cam <= w.P.x <= w.cam + 320)
            run(w, 2)
            knock(w)
            run(w, 60)
            self.assertEqual(int((w.P.x + w.P.w / 2) // T), 10)

    def test_walking_past_and_jumping_with_a_do_nothing(self):
        w = at_door(9)
        run(w, 20, right=True)
        self.assertIsNone(w.trans)
        w = at_door(10)
        w.step(inp(jump=True, jump_pressed=True, a_pressed=True))
        self.assertIsNone(w.trans)
        self.assertLess(w.P.vy, 0)

    def test_he_must_stand_in_front_of_it(self):
        w = at_door(10)
        w.P.y -= 8
        w.P.on = False
        knock(w)
        self.assertIsNone(w.trans)

    def test_a_false_door_goes_up_in_smoke_and_lets_a_ghost_out_behind_him(self):
        w = at_door(20)
        w.P.face = 1
        knock(w)
        self.assertIsNone(w.trans)
        self.assertNotIn('D', [w.rows[11][20], w.rows[12][20]])
        ghost, = [e for e in w.enemies if e.type == 'shade']
        self.assertLess(ghost.x, w.P.x - 2 * T)
        self.assertIn(('banner', 'NOBODY HOME!'), w.take_events())
        run(w, 20)
        self.assertEqual(w.state, 'play')       # time enough to turn round
        w.step(inp(left=True))
        w.step(inp())
        self.assertTrue(ghost.shy)

    def test_the_lines_have_to_make_sense(self):
        rows = HALL['rows']
        for extra in ('door = 10 40\ndoor = 40 10\n', 'door = 10 30\n', 'door = 10\n', 'door = 10 30\ndoor = 10 20\n', 'door = 10 99\n'):
            with self.assertRaises(LevelError, msg=extra):
                flat_level(rows=rows, extra=extra)

    def test_the_checker_goes_through_doors(self):
        wall = {y: '.' * 25 + 'S' for y in range(13)}
        wall[11] = wall[12] = HALL['rows'][12][:25] + 'S' + HALL['rows'][12][26:]
        self.assertTrue(levelcheck.reaches_goal(flat_level(rows=wall, extra=HALL['extra'])))
        self.assertFalse(levelcheck.reaches_goal(flat_level(rows=wall)))
        hanging = flat_level(rows={8: '.' * 10 + 'D', 9: '.' * 10 + 'D'})
        self.assertIn('the door at column 10, row 9 hangs over nothing', levelcheck.problems(hanging))


class Church(unittest.TestCase):
    def setUp(self):
        self.L = level_mod.load('8-4')

    def through(self, w, col):
        w.P.x, w.P.on = col * T + 2, True
        w.P.y = (w.door_row(col) + 1) * T - w.P.h
        w.enemies, w.hazards, w.teachers = [], [], []
        w.P.up_was = False
        knock(w)
        run(w, 60)
        return int((w.P.x + w.P.w / 2) // T)

    def test_the_only_way_to_the_flag_is_through_the_right_doors(self):
        self.assertFalse(levelcheck.problems(self.L))
        w = World(self.L)
        self.assertEqual([self.through(w, c) for c in (27, 88, 138)], [50, 98, 156])
        self.assertEqual([self.through(w, c) for c in (36, 122)], [8, 98])      # and these go back
        for right in (27, 88, 138):
            L = level_mod.load('8-4')
            back = L.doors.pop(right)
            self.assertFalse(levelcheck.reaches_goal(L), (right, back))

    def test_a_false_wall_hides_a_way_to_the_giants(self):
        w = World(self.L)
        stand(w, 140)
        w.enemies = []
        run(w, 80, right=True)
        self.assertGreater(w.P.x, 144 * T)      # through the wall
        w.P.x = 147 * T + 2
        run(w, 1)
        run(w, 80, down=True)
        self.assertEqual(w.result, 'warp')

    def test_going_that_way_opens_jotunheimen_and_shows_the_tunnel(self):
        slot = saves.new_slot()
        self.assertFalse(campaign.known(slot, '8-4', '5-1'))
        slot['cleared'] = ['8-4']
        self.assertFalse(campaign.is_open(slot, '5-1'))         # not by the front door
        saves.record_warp(slot, '8-4', 0, [], '5-1')
        self.assertTrue(campaign.is_open(slot, '5-1') and campaign.known(slot, '8-4', '5-1'))

    def test_it_has_its_own_song_and_draws_in_every_look(self):
        g = game()
        g.slot = saves.new_slot()
        scene = scenes.PlayScene(g, self.L)
        self.assertEqual(scene.song(), 'church')
        try:
            for look in ('norway', 'colorful', 'dark'):
                g.set_look(look)
                scene.draw(g.canvas if hasattr(g, 'canvas') else g.screen)
        finally:
            g.set_look('norway')


class Armoury(unittest.TestCase):
    def test_one_blow_on_the_drum_clears_the_three_throwers_round_it(self):
        w = World(level_mod.load('10-5'))
        stand(w, 59)
        w.P.inv = 99999
        w.snap_camera()
        run(w, 3)
        foes = [e for e in w.enemies if e.type == 'thrower' and 48 * T < e.x < 72 * T]
        self.assertEqual(len(foes), 3)
        for _ in range(90):
            w.step(inp(jump=True, jump_pressed=w.P.on))
            if w.rows[9][59] == 'U':
                break
        self.assertEqual([e.state for e in foes], ['flip'] * 3)

    def test_a_keg_opens_the_strongbox(self):
        w = World(level_mod.load('10-5'))
        keg = next(e for e in w.enemies if e.type == 'keg')
        keg.x, keg.y = 26.5 * T, 13 * T - keg.h
        w.blow(keg)
        self.assertNotIn('T', [w.rows[11][28], w.rows[12][28]])


if __name__ == '__main__':
    unittest.main()
