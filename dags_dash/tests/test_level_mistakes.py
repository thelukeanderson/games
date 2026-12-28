"""Every mistake a level file can hold: the reader refuses what it cannot play, and the checker
points at what can be read but not finished."""
import unittest

from tests.helpers import flat_level, inp, world
from tests.test_rooms import ROOM, text as room_text
from game import campaign, level as level_mod, levelcheck

SKY = ['.' * 24] * 11 + ['.' * 20 + 'D...'] * 2 + ['A' * 24] * 2


def grid(width=60, **at):
    """A flat map, with rows replaced by r<number>=..."""
    rows = ['.' * width for _ in range(13)] + ['G' * width] * 2
    rows[12] = rows[12][:48] + 'S' + rows[12][49:]
    for k, s in at.items():
        rows[int(k[1:])] = s.ljust(width, '.')[:width]
    return '\n'.join(rows)


HEAD = 'name = T\ntheme = meadow\ntime = 300\nstart = 3\ncheckpoint = 25\nflag = 48\nhut = 52\n'


def sky_text(sky=SKY, extra='sky_exit = 40\n', **at):
    at.setdefault('r9', '.' * 10 + 'V')
    return HEAD + extra + '[map]\n' + grid(**at) + '\n[sky]\n' + '\n'.join(sky) + '\n'


class Reading(unittest.TestCase):
    def refuses(self, text, *words, level_id='T-1'):
        with self.assertRaises(level_mod.LevelError) as e:
            level_mod.parse(text, level_id)
        for w in (level_id, *words):
            self.assertIn(w, str(e.exception))

    def test_the_plain_ones_are_read(self):
        self.assertEqual(level_mod.parse(HEAD + '\n# a note\n[map]\n' + grid(), 'T-1').len, 60)
        self.assertTrue(level_mod.parse(sky_text(), 'T-1').room.sky)

    def test_settings(self):
        g = '[map]\n' + grid()
        self.refuses(HEAD + grid(), 'no [map]')
        self.refuses(HEAD + 'hello\n' + g, "'hello'")
        self.refuses(HEAD + 'jelly = 4\n' + g, 'jelly')
        self.refuses(HEAD + 'time = soon\n' + g, 'number')
        self.refuses(HEAD + 'gravity = 40\n' + g, 'gravity')
        self.refuses(HEAD + 'lesson = 9 dancing\n' + g, 'lesson')
        self.refuses(HEAD + 'lesson = 90 skis\n' + g, 'outside the map')
        self.refuses(HEAD + 'chase = a bear\n' + g, 'avalanche')
        self.refuses(HEAD + 'boss = bear\n' + g, 'moose')
        self.refuses(HEAD + 'theme = pink\n' + g, 'pink')
        self.refuses(HEAD + 'current = 0.5\n' + g, 'needs water')
        self.refuses(HEAD.replace('flag = 48', 'flag = 99') + g, 'flag')

    def test_maps(self):
        self.refuses(HEAD + '[map]\n' + grid()[61:], '14 rows')
        self.refuses(HEAD + '[map]\n' + grid() + '.', 'same length')
        self.refuses(HEAD + '[map]\n' + grid(r5='....@'), "'@'", 'column 4')
        self.refuses(HEAD + '[map]\n' + grid(r5='....b'), 'pairs')
        self.refuses(HEAD + '[map]\n' + grid(r5='....b.b'), 'pairs')
        self.refuses(HEAD + '[map]\n' + grid(r5='....E'), 'side by side')
        self.refuses(HEAD + '[map]\n' + grid(r5='....EE'), '1 pipes')

    def test_rooms_and_skies_come_after_the_map_and_never_both(self):
        self.refuses(HEAD + '# a = b\n[map]\n' + grid() + '\n[room]\n[sky]\n', 'not both')
        self.refuses(HEAD + 'exit = 9\n[map]\n' + grid(), 'no [room]')
        self.refuses(HEAD + 'sky_exit = 9\n[map]\n' + grid(), 'no [sky]')

    def test_skies(self):
        self.refuses(sky_text([r[:12] + 'D' + r[13:15] for r in SKY]), 'wide')
        self.refuses(sky_text([r.replace('D', '.') for r in SKY]), 'gate')
        self.refuses(sky_text(extra='sky_exit = 90\n'), 'sky_exit')
        self.refuses(sky_text(r9=''), 'vine box')
        self.refuses(sky_text(extra='sky_exit = 40\nboss = moose\narena = 40\n'), 'boss levels')
        self.refuses(room_text(extra='boss = moose\narena = 40\n'), 'boss levels')

    def test_secret_exits(self):
        lid = next(iter(campaign.SECRETS))
        where = campaign.SECRETS[lid].parent
        self.refuses(HEAD + 'secret_flag = 5\n[map]\n' + grid(), 'need secret')
        self.refuses(HEAD + 'secret = 9-9\n[map]\n' + grid(), 'hidden level')
        self.refuses(HEAD + f'secret = {lid}\n[map]\n' + grid(), where, 'not here')
        self.refuses(HEAD + f'secret = {lid}\n[map]\n' + grid(), '[room]', level_id=where)
        self.refuses(room_text(extra=f'secret = {lid}\nsecret_flag = 12\nsecret_hut = 9\n'), 'flag first', level_id=where)

    def test_tunnels(self):
        self.refuses(HEAD + 'warp = 2-1\n[map]\n' + grid(), 'no Z')
        z = 'G' * 20 + 'Z' + 'G' * 39
        self.refuses(HEAD + '[map]\n' + grid(r13=z), 'warp =')
        self.refuses(HEAD + 'warp = 2-1\n[map]\n' + grid(r13=z), 'campaign.TUNNELS')

    def test_which_levels_there_are(self):
        self.assertTrue(level_mod.exists('1-1'))
        self.assertFalse(level_mod.exists('11-1'))


class Checking(unittest.TestCase):
    def says(self, L, *words):
        got = ' / '.join(levelcheck.problems(L))
        for w in words:
            self.assertIn(w, got)

    def test_the_start_the_checkpoint_the_flag_and_the_hut(self):
        self.says(flat_level(start=3, rows={12: '...S'}), 'the start is not')
        self.says(flat_level(checkpoint=55), 'not between the start and the flag')
        self.says(flat_level(rows={12: '.' * 20 + 'S'}), 'checkpoint is not on open')
        hill = {y: '.' * 18 + 'G' * 5 for y in range(8, 13)}
        self.assertNotIn('the checkpoint is not on open ground', levelcheck.problems(flat_level(rows=hill)))
        self.says(flat_level(rows={**hill, 6: '.' * 20 + 'S'}), 'checkpoint is not on open')      # no room for big Dag
        self.says(flat_level(checkpoint=18, rows=hill), 'checkpoint is not on open')              # on the edge of it
        self.says(flat_level(rows={13: 'G' * 20 + '.' + 'G' * 39, 14: 'G' * 20 + '.' + 'G' * 39}), 'checkpoint is not on open')
        self.says(flat_level(hut=40), 'the hut does not fit')
        L = flat_level()
        L.rows[12][L.flag] = ' '
        self.says(L, 'needs a stone')

    def test_the_wrong_number_of_mittens(self):
        self.says(flat_level(rows={11: '.....*'}), 'there are 1 mittens, not 3')
        self.says(flat_level(skis='yes', rows={11: '.....*'}), 'there are 1 mittens, not 0')

    def test_a_giants_arena(self):
        L = flat_level(boss='moose', arena=30, flag=48)
        self.says(L, 'last 20 columns', 'no X')
        L = flat_level(boss='moose', arena=40, rows={12: '.' * 10 + 'X'})
        self.says(L, 'starts outside')
        L.rows[13][50] = ' '
        self.says(L, 'holes')

    def test_things_with_nothing_under_them(self):
        for c, name in zip('lshjvwtecuxkq', ('lemming', 'snail', 'hedgehog', 'spring', 'fox', 'winglemming', 'switch', 'eel', 'crab',
                                              'sheep', 'hare', 'clock', 'kettle')):
            self.says(flat_level(rows={6: '.' * 30 + c}), f'the {name} at column 30, row 6')

    def test_lifts_presses_and_salmon(self):
        self.says(flat_level(rows={2: '.' * 30 + 'b....b'}), 'between rows 4 and 11')
        self.says(flat_level(rows={10: '.' * 30 + 'p'}), 'four tiles below')
        self.says(flat_level(rows={11: '.' * 30 + 'f'}), 'no open water')

    def test_a_wall_too_high_and_a_mitten_too_far(self):
        wall = {y: '.' * 30 + 'S' for y in range(13)}
        self.says(flat_level(rows=wall), 'no route from the start to the flag')
        self.assertNotIn('no route', ' '.join(levelcheck.problems(flat_level(rows={**wall, 12: '.' * 30 + 'B'}))), 'a brick can be broken')
        self.says(flat_level(rows={1: '.' * 30 + '*'}), 'mitten 1 at column 30, row 1 looks out of reach')
        L = flat_level(boss='moose', arena=40, rows={**wall, 12: '.' * 30 + 'S' + '.' * 22 + 'X'})
        self.says(L, 'to the arena')

    def test_nothing_is_solid_above_or_below_the_map_but_its_sides_are(self):
        L = flat_level()
        stand = levelcheck.standable(L)
        self.assertEqual([stand(x, y) for x, y in ((10, 12), (10, 13), (10, 5), (-1, 12), (L.len, 12), (10, -1), (10, 14))],
                         [True] + [False] * 6)

    def test_bestefar_stands_on_firm_quiet_ground(self):
        self.says(flat_level(lesson='30 skis', rows={12: '.' * 32 + 'h'}), 'a hedgehog is too near Bestefar')
        gap = 'G' * 29 + '...' + 'G' * 28
        self.says(flat_level(lesson='30 skis', rows={13: gap, 14: gap}), 'nothing to stand on', 'a pit is too near')

    def test_vine_boxes_and_tunnels(self):
        self.says(flat_level(rows={9: '.' * 30 + 'V', 4: '.' * 30 + 'S'}), 'no open sky above')
        self.says(flat_level(rows={2: '.' * 30 + 'V'}), 'cannot be bumped')
        z = flat_level(rows={13: 'G' * 30 + 'G' * 30})
        z.rows[2][30] = 'Z'
        self.says(z, 'the troll tunnel at column 30, row 2')

    def test_skies(self):
        ok = level_mod.parse(sky_text(), 'T-1')
        self.assertEqual(levelcheck.sky_problems(ok), [])

        def sky(**kw):
            return levelcheck.sky_problems(level_mod.parse(sky_text(**kw), 'T-1'))
        holes = SKY[:13] + ['...' + 'A' * 21] * 2
        self.assertEqual(sky(sky=holes), ['the sky start is not on a cloud'])
        cut = [r[:8] + '.' * 10 + r[18:] for r in SKY]
        self.assertIn('the sky gate cannot be reached', sky(sky=cut))
        self.assertIn('out of reach', ' '.join(sky(sky=SKY[:1] + ['.' * 5 + '*' + '.' * 18] + SKY[2:])))
        gap = 'G' * 39 + '...' + 'G' * 18
        self.assertIn('there is no ground to land on at sky_exit', sky(r13=gap, r14=gap))
        self.assertIn('sky_exit needs open sky to drop through', sky(r0='.' * 40 + 'S'))

    def test_rooms(self):
        def room(R=ROOM, **kw):
            L = level_mod.parse(room_text(room=R, **kw), 'T-1')
            return ' / '.join(levelcheck.problems(L))
        self.assertNotIn('room', room())
        pit = ROOM[:13] + ['G..' + '.' + 'G' * 20] * 2
        self.assertIn('the room start is not on open ground', room(pit))
        shut = [r[:10] + 'G' + r[11:] for r in ROOM]
        self.assertIn('the room door cannot be reached', room(shut))
        high = ROOM[:3] + ['G....*' + ROOM[3][6:]] + ROOM[4:]
        self.assertIn('of the room looks out of reach', room(high))

    def test_a_hatch_behind_a_wall(self):
        L = level_mod.parse(room_text(), 'T-1')
        for y in range(13):
            L.rows[y][7] = 'S'          # between the start and the hatch
        self.assertIn('no hatch into the room can be reached', levelcheck.problems(L))

    def test_secret_flags(self):
        R = level_mod.parse(room_text(), 'T-1').room
        R.flag, R.hut = 15, 21
        for y in range(15):
            R.rows[y][12] = 'G'
        self.assertEqual(levelcheck.secret_problems(R), ['the secret flag needs a stone (S) under it on row 12',
                                                         'the secret hut does not fit after its flag', 'the secret flag cannot be reached'])

    def test_a_swim_is_a_way_through(self):
        deep = {13: 'G' * 20 + '.' * 20 + 'G' * 20, 14: 'G' * 60}
        self.assertNotIn('no route', ' '.join(levelcheck.problems(flat_level(water=11, rows=deep))))


class Odd(unittest.TestCase):
    def test_a_lesson_is_only_drawn_where_there_is_ground(self):
        gap = 'G' * 29 + '...' + 'G' * 28
        w = world(flat_level(lesson='30 skis', rows={13: gap, 14: gap}))
        w.step(inp())
        self.assertEqual(w.teachers[0].y, 15 * 16)
