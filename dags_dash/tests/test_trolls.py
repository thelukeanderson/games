"""The stone-throwing trolls: in a level, and wandering the roads of the map."""
import unittest

from tests.helpers import T, Body, flat_level, game, inp, run, stand, world
from game import campaign, level as level_mod, levelcheck, saves, scenes, trolls, worldmap
from game.level import LevelError


def meet(col=20, dag=12, **kw):
    w = world(flat_level(rows={12: '.' * col + '+'}, **kw))
    stand(w, dag)
    w.P.inv = 99999
    e, = w.enemies
    e.active, e.t = True, 0
    return w, e


class Thrower(unittest.TestCase):
    def test_it_holds_the_stone_up_first_then_lobs_it_at_him(self):
        w, e = meet()
        held = 0
        while not w.hazards:
            held += w.lifting(e)
            w.step(inp())
            self.assertLess(w.frame, 200)
        self.assertGreaterEqual(held, trolls.THROW_WARN - 1)
        stone, = w.hazards
        self.assertTrue(stone.vx < 0 and stone.vy < 0)
        while not stone.dead:
            w.step(inp())
            x = stone.x
        self.assertLess(abs(x - w.P.x), 2 * T)          # it comes down about where he stood

    def test_a_stone_hurts(self):
        w, e = meet()
        w.P.inv = 0
        w.set_size(1)
        w.throw_stone(e, 0)
        w.hazards[0].x, w.hazards[0].y = w.P.x, w.P.y
        w.step(inp())
        self.assertEqual(w.P.size, 0)

    def test_it_keeps_to_its_post_and_off_the_edge(self):
        w, e = meet()
        for _ in range(900):
            w.step(inp())
            self.assertLess(abs(e.x - e.home), trolls.POST + 3)
        rows = {9: '.' * 20 + 'SS', 8: '.' * 20 + '+'}
        w = world(flat_level(rows=rows))
        stand(w, 12)
        w.P.inv = 99999
        e, = w.enemies
        e.active = True
        for _ in range(900):
            w.step(inp())
        self.assertEqual((e.state, w.L.rows[9][20]), ('walk', 'S'))
        self.assertLess(e.y, 9 * T)

    def test_a_stomp_knocks_it_out_and_its_side_hurts(self):
        w, e = meet()
        w.P.inv = 0
        w.P.x, w.P.y, w.P.vy, w.P.on = e.x, e.y - w.P.h - 3, 3, False
        run(w, 4)
        self.assertEqual((e.state, w.state), ('flip', 'play'))
        w, e = meet()
        w.P.inv = 0
        w.P.x = e.x - 4
        w.step(inp())
        self.assertEqual(w.state, 'dying')


class Fight(unittest.TestCase):
    def test_every_arena_is_sound_and_one_screen_wide(self):
        for name, troll in trolls.TROLLS.items():
            L = level_mod.load(troll.fight)
            self.assertEqual((levelcheck.problems(L), L.len, L.fight), ([], 20, True), name)

    def test_every_troll_has_an_arena_of_its_own(self):
        fights = [t.fight for t in trolls.TROLLS.values()]
        self.assertEqual(len(set(fights)), len(fights))

    def test_on_the_ice_three_stay_at_their_posts_and_all_must_fall(self):
        w = world(level_mod.load('fight-4'))
        w.P.inv = 99999
        foes = [e for e in w.enemies if e.type == 'thrower']
        self.assertEqual(len(foes), 3)
        for _ in range(900):
            w.P.inv = 99999
            w.step(inp())
            for e in foes:
                self.assertLess(abs(e.x - e.home), trolls.POST + 4)
        self.assertEqual([e.state for e in foes], ['walk'] * 3)
        for e in foes:
            self.assertEqual(w.state, 'play')
            w.flip_kill(e)
            run(w, 2)
        self.assertEqual(w.state, 'won')

    def test_a_fight_needs_somebody_to_fight(self):
        with self.assertRaises(LevelError):
            flat_level(extra='fight = yes\n')

    def test_it_is_won_when_the_last_thrower_falls_and_not_before(self):
        w = world(level_mod.load('fight-2'))
        w.P.inv = 99999
        foes = [e for e in w.enemies if e.type == 'thrower']
        self.assertEqual(len(foes), 2)
        w.flip_kill(foes[0])
        run(w, 2)
        self.assertEqual(w.state, 'play')
        w.flip_kill(foes[1])
        run(w, 2)
        self.assertEqual((w.state, w.hazards), ('won', []))
        run(w, 200)
        self.assertEqual(w.result, 'cleared')

    def test_an_ordinary_level_with_a_thrower_is_not_over_when_it_falls(self):
        w, e = meet()
        w.flip_kill(e)
        run(w, 5)
        self.assertEqual(w.state, 'play')


class OnTheMap(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.g.slot_i = 0
        s = self.g.slot = saves.new_slot()
        s['cleared'], s['journey'], s['at'] = ['1-1', '1-3'], ['1-1', '1-3', '1-4'], '1-3'
        s['journey'] = s['journey'][:1]                 # one level in: 'moss' is between 1-3 and 1-4

    def tearDown(self):
        saves.delete(0)

    def walk(self, m, to, frames=300):
        m.walk_to(to)
        for _ in range(frames):
            if self.g.scene is not m or not m.target:
                return
            m.update()

    def fight(self):
        m = scenes.MapScene(self.g)
        self.g.replace(m)
        self.walk(m, '1-4')
        f = self.g.scene
        self.assertIsInstance(f, scenes.FightScene)
        return f

    def test_their_roads_are_real_and_none_shares_one(self):
        links = {frozenset(x) for x in campaign.LINKS}
        roads = [frozenset(r) for t in trolls.TROLLS.values() for r in t.roads]
        self.assertTrue(set(roads) <= links)
        self.assertEqual(len(set(roads)), len(roads))
        for t in trolls.TROLLS.values():
            self.assertTrue(level_mod.exists(t.fight))

    def test_a_troll_moves_on_when_a_level_is_cleared(self):
        s = self.g.slot
        self.assertEqual(trolls.in_the_way(s, '1-4', '1-3'), 'moss')
        s['journey'].append('1-3')
        self.assertIsNone(trolls.in_the_way(s, '1-3', '1-4'))
        self.assertEqual(trolls.road_of(s, 'moss'), ('1-4', '1-B'))

    def test_winning_clears_the_road_gives_a_prize_and_he_walks_on(self):
        f = self.fight()
        for e in f.world.enemies:
            e.state = 'flip'
        for _ in range(400):
            self.g.scene.update()
            if self.g.scene is not f:
                break
        m, s = self.g.scene, self.g.slot
        self.assertIsInstance(m, worldmap.MapScene)
        self.assertEqual((s['trolls'], s['reserve'], m.target), (['moss'], 1, '1-4'))
        self.assertIn('WAFFLE HEART', m.news)
        for _ in range(200):
            m.update()
        self.assertEqual(m.at, '1-4')
        self.assertNotIn('', s['cleared'] + list(s['best']) + s['journey'])

    def test_losing_costs_a_life_and_the_third_time_it_wanders_off(self):
        s = self.g.slot
        s['lives'] = 9
        for n in (1, 2, 3):
            f = self.fight()
            f.died()
            self.assertEqual((s['lives'], s['at']), (9 - n, '1-3'))
        self.assertEqual((s['trolls'], s['reserve'], s['falls']), (['moss'], 0, {}))
        m = self.g.scene
        self.walk(m, '1-4')
        self.assertEqual(m.at, '1-4')

    def test_the_last_life_is_a_game_over(self):
        self.g.slot['lives'] = 1
        self.fight().died()
        self.assertIsInstance(self.g.scene, scenes.GameOverScene)
        self.assertEqual(self.g.slot['lives'], saves.LIVES)

    def test_leaving_it_changes_nothing_but_quitting_after_the_win_counts(self):
        s = self.g.slot
        f = self.fight()
        s['gems'] += 7
        f.abandon()
        self.assertEqual((s['gems'], s['trolls']), (0, []))
        f = self.fight()
        f.world.celebrate(100)
        f.quitting()
        self.assertEqual((s['trolls'], s['reserve']), (['moss'], 1))

    def test_the_relaxed_way_there_is_one_to_a_fight(self):
        for name, road, n, theme in (('grus', ('2-1', '2-3'), 2, 'cave'), ('ur', ('5-1', '5-2'), 3, 'snow')):
            for easy in (False, True):
                self.g.slot['easy'] = easy
                f = scenes.FightScene(self.g, name, *road)
                self.assertEqual(sum(e.type == 'thrower' for e in f.world.enemies), 1 if easy else n)
                self.assertEqual(f.L.theme, theme)

    def test_he_never_sets_off_into_one_by_himself(self):
        s = self.g.slot
        s['cleared'] = ['1-1', '1-2', '1-3', '1-4', '6-1', '7-1']
        s['journey'] = s['cleared'][:2]                 # 'moss' is on the road to the Great Moose
        s['at'] = '1-4'
        ways = [x for x in campaign.LEVELS if campaign.is_open(s, x)]
        m = scenes.MapScene(self.g, '1-4', True, found='1-B')
        self.assertIn('1-B', ways)
        self.assertIsNone(m.target)

    def test_the_save_remembers_and_round_two_brings_them_back(self):
        s = self.g.slot
        s['trolls'], s['falls'] = ['moss'], {'grus': 2, 'nobody': 4}
        t = saves.tidy(dict(s, trolls=['moss', 'nobody']))
        self.assertEqual((t['trolls'], t['falls']), (['moss'], {'grus': 2}))
        self.assertEqual(saves.tidy(dict(s, trolls='moss'))['trolls'], [])
        saves.start_round_two(t)
        self.assertEqual(t['trolls'], [])

    def test_the_map_and_the_fight_draw(self):
        m = scenes.MapScene(self.g)
        self.g.replace(m)
        self.assertTrue(trolls.shown(self.g.slot))
        self.assertEqual(m.note(), 'A TROLL IN THE ROAD: IT WANTS A FIGHT')
        m.draw(self.g.screen)
        f = self.fight()
        for _ in range(130):
            f.world.P.inv = 99
            f.update()
        f.draw(self.g.screen)


if __name__ == '__main__':
    unittest.main()
