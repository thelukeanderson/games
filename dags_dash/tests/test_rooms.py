"""Bonus rooms: a hatch down into a root cellar, a door out, and a hatch to climb out of."""
import unittest

from tests.helpers import T, inp, run, stand
from game import level as level_mod, levelcheck
from game.world import World

ROOM = ['G' * 24] * 2 + ['G' + '.' * 22 + 'G'] * 9 + \
       ['G' + '.' * 18 + 'D...G', 'G..CCCC*' + '.' * 11 + 'D...G'] + ['G' * 24] * 2


def text(entry=10, exit_=40, room=ROOM, extra='', mittens=2):
    """A flat level with hatches at `entry` and `exit_` and a room below."""
    rows = ['.' * 60 for _ in range(13)] + ['G' * 60] * 2
    rows[13] = ''.join('K' if x in (entry, exit_) else 'G' for x in range(60))
    rows[12] = rows[12][:48] + 'S' + rows[12][49:]
    rows[10] = rows[10][:20] + '*' * mittens + rows[10][20 + mittens:]
    hdr = f'name = T-1\ntheme = meadow\ntime = 300\nstart = 3\ncheckpoint = 25\nflag = 48\nhut = 52\nexit = {exit_}\n{extra}'
    return hdr + '[map]\n' + '\n'.join(rows) + '\n[room]\n' + '\n'.join(room) + '\n'


def level(**kw):
    return level_mod.parse(text(**kw), 'T-1')


def through(w, frames=200, **held):
    """Step until the hatch or door transition is over."""
    for _ in range(frames):
        w.step(inp(**held))
        if not w.trans:
            return
    raise AssertionError('still going through')


def go_down(w):
    stand(w, 10)
    w.step(inp(down=True))
    assert w.trans == 'down', w.trans
    through(w)


class Format(unittest.TestCase):
    def test_a_room_is_read_as_a_level_of_its_own(self):
        L = level()
        R = L.room
        self.assertEqual((R.len, R.theme, R.start, R.id, R.time), (24, 'cave', 2, 'T-1', 300))
        self.assertEqual(L.exit, 40)
        self.assertEqual(L.len, 60, 'the main map stops at [room]')
        self.assertEqual([k for k, _, _ in R.ents], ['mitten'])

    def test_levels_without_a_room_have_none(self):
        self.assertIsNone(level_mod.load('1-1').room)

    def test_mistakes_are_reported(self):
        def bad(t, word):
            with self.assertRaises(level_mod.LevelError) as e:
                level_mod.parse(t, 'T-1')
            self.assertIn(word, str(e.exception))
        bad(text().replace('D', '.'), 'door')
        bad(text(room=[r[:15] for r in ROOM]).replace('..D', 'D..'), 'wide')
        bad(text(exit_=41).replace('exit = 41', 'exit = 30'), 'exit')
        bad(text().split('[room]')[0], 'no [room]')
        bad(text(extra='room_theme = lava\n'), 'room_theme')
        rows = text().split('\n')
        bad(text().replace('K', 'G', 1), 'hatch')


class Going(unittest.TestCase):
    def test_down_on_the_hatch_takes_dag_into_the_room(self):
        w = World(level())
        go_down(w)
        self.assertEqual(w.area, 'room')
        self.assertEqual(w.L.len, 24)
        P = w.P
        self.assertEqual(int(P.x // T), 2)
        self.assertTrue(P.on)
        self.assertEqual(P.y + P.h, 13 * T)

    def test_the_hatch_needs_down_and_dag_on_it(self):
        w = World(level())
        stand(w, 10)
        run(w, 5)
        self.assertIsNone(w.trans)
        stand(w, 12)
        w.step(inp(down=True))
        self.assertIsNone(w.trans)
        stand(w, 10)
        w.P.y -= 20
        w.P.on = False
        w.step(inp(down=True))
        self.assertIsNone(w.trans)

    def test_the_exit_hatch_does_not_lead_in(self):
        w = World(level())
        stand(w, 40)
        w.step(inp(down=True))
        self.assertIsNone(w.trans)

    def test_the_door_leads_out_of_the_exit_hatch(self):
        w = World(level())
        go_down(w)
        P = w.P
        P.x = 17 * T
        for _ in range(120):
            w.step(inp(right=True))
            if w.trans:
                break
        self.assertEqual(w.trans, 'dark')
        through(w, 300)
        self.assertEqual(w.area, 'main')
        self.assertEqual(int((P.x + P.w / 2) // T), 40)
        self.assertEqual(P.y + P.h, 13 * T, 'standing on the exit hatch')
        self.assertTrue(w.cam <= P.x <= w.cam + 320)

    def test_each_map_keeps_its_own_things(self):
        w = World(level())
        main_mittens = [m.idx for m in w.mittens]
        go_down(w)
        self.assertEqual([m.idx for m in w.mittens], [2], 'room mittens are numbered after the main map')
        self.assertEqual(main_mittens, [0, 1])
        w.rows[12][3] = ' '                  # a gem picked up in the room
        P = w.P
        P.x = 17 * T
        for _ in range(400):
            w.step(inp(right=True))
            if w.area == 'main' and not w.trans:
                break
        self.assertEqual(w.other['rows'][12][3], ' ', 'the room remembers it')
        self.assertEqual(w.rows[12][3], ' ', 'and the main map has its own row')
        self.assertEqual(w.L.len, 60)

    def test_the_clock_keeps_running_and_nothing_else_moves_meanwhile(self):
        w = World(level())
        stand(w, 10)
        t = w.time
        w.step(inp(down=True))
        run(w, 120)
        self.assertLess(w.time, t)

    def test_the_screen_fades_and_dag_sinks(self):
        w = World(level())
        stand(w, 10)
        y = w.P.y
        w.step(inp(down=True))
        run(w, 15)
        self.assertGreater(w.P.y, y)
        run(w, 25)
        self.assertGreater(w.fade, 0)

    def test_dying_in_the_room_restarts_in_the_main_level(self):
        w = World(level())
        go_down(w)
        w.kill(False)
        run(w, 200)
        self.assertEqual(w.result, 'died')
        self.assertEqual(World(level()).area, 'main')

    def test_snowballs_do_not_follow_dag_into_the_room(self):
        w = World(level())
        stand(w, 10, size=2)
        w.step(inp(run=True, run_pressed=True))
        self.assertTrue(w.snowballs)
        stand(w, 10, size=2)
        w.step(inp(down=True))
        through(w)
        self.assertEqual(w.snowballs, [])

    def test_the_hatch_wins_over_crouching(self):
        w = World(level())
        stand(w, 10, size=1)
        w.step(inp(down=True))
        self.assertEqual(w.trans, 'down')
        through(w)
        self.assertFalse(w.P.crouch)
        self.assertEqual(w.P.h, 21)


    def test_the_level_has_three_mittens_whichever_map_dag_is_in(self):
        w = World(level())                   # two mittens up top, one in the room
        self.assertEqual(w.mitten_count, 3)
        go_down(w)
        self.assertEqual(w.area, 'room')
        self.assertEqual(w.mitten_count, 3)

    def test_running_out_of_time_in_a_hatch_leaves_no_fade_behind(self):
        w = World(level())
        stand(w, 10)
        w.time = 2                           # runs out partway through the hatch
        w.step(inp(down=True))
        for _ in range(300):
            w.step(inp())
            if w.state != 'play':
                break
        self.assertEqual(w.state, 'dying')
        self.assertIsNone(w.trans)
        self.assertEqual(w.fade, 0)

class Checker(unittest.TestCase):
    def test_a_good_room_passes(self):
        self.assertEqual(levelcheck.problems(level()), [])

    def test_mittens_count_across_both_maps(self):
        self.assertEqual(levelcheck.problems(level(mittens=3)), ['there are 4 mittens, not 3'])

    def test_a_door_out_of_reach_is_reported(self):
        room = list(ROOM)                    # the door up on a ledge far out of reach
        room[3] = 'G' + '.' * 19 + 'D..G'
        room[4] = 'G' + '.' * 19 + 'D..G'
        room[5] = 'G' + '.' * 19 + 'S..G'
        room[11] = 'G' + '.' * 22 + 'G'
        room[12] = 'G..CCCC*' + '.' * 15 + 'G'
        self.assertIn('the room door cannot be reached', levelcheck.problems(level(room=room)))

    def test_an_exit_hatch_under_a_wall_is_reported(self):
        L = level()
        L.rows[12][40] = 'S'
        self.assertIn('the exit hatch needs two open tiles above it to climb out into', levelcheck.problems(L))

    def test_an_exit_hatch_in_the_top_row_has_no_room_above_it(self):
        L = level()
        L.rows[13][40] = 'G'
        L.rows[1][40] = 'K'                  # one open tile above, and nothing above that
        L.rows[14][40] = '.'                 # (an open bottom row must not count as the second)
        self.assertIn('the exit hatch needs two open tiles above it to climb out into', levelcheck.problems(L))

    def test_the_campaign_has_rooms(self):
        self.assertEqual([lid for lid in ('1-2', '3-1') if level_mod.load(lid).room], ['1-2', '3-1'])


class Drawing(unittest.TestCase):
    def test_a_room_and_every_step_of_the_way_can_be_drawn_in_every_look(self):
        from game import looks, saves, scenes
        from tests.helpers import game
        g = game()
        g.slot_i, g.slot = 0, saves.new_slot()
        for look in looks.LOOKS:
            g.set_look(look)
            g.replace(scenes.PlayScene(g, level_mod.load('1-2')))
            w = g.scene.world
            stand(w, 67)
            w.step(inp(down=True))
            seen = set()
            for _ in range(300):
                g.scene.draw(g.screen)
                seen.add((w.area, w.trans))
                w.step(inp(right=True))
            self.assertIn(('room', None), seen)
            self.assertIn(('main', 'down'), seen)
            self.assertIn(('room', 'light'), seen)
        g.set_look('norway')


if __name__ == '__main__':
    unittest.main()
