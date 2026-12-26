"""The map as a web: the links, what opens what, the many ways to the King, and both map screens."""
import unittest

from tests.helpers import game
from tests.test_scenes import draws, press, wait
from game import campaign, saves, scenes, worldmap


def slot(**kw):
    return dict(saves.new_slot(), **kw)


def mittens(n):
    return {lid: [0, 1, 2] for lid in campaign.LEVELS[:n]}


class Web(unittest.TestCase):
    def test_every_stop_has_its_place_and_at_most_four_roads(self):
        stops = set(campaign.LEVELS) | set(campaign.HOUSES) | set(campaign.VILLAGES) | {campaign.CABIN}
        self.assertEqual(set(campaign.SPOTS), stops)
        for s in stops:
            self.assertTrue(1 <= len(campaign.linked(s)) <= 4, s)
        self.assertEqual(len(set(map(campaign.node_pos, stops))), len(stops))

    def test_realms_do_not_share_a_place(self):
        self.assertEqual(len(set(campaign.CELLS.values())), len(campaign.ALL_WORLDS))
        self.assertTrue(all(x < campaign.MAP_COLS and y < campaign.MAP_ROWS for x, y in campaign.CELLS.values()))

    def test_roads_lead_roughly_where_their_arrow_points(self):
        for stop in campaign.SPOTS:
            x, y = campaign.node_pos(stop)
            for d, to in campaign.compass(stop, tuple(campaign.linked(stop))).items():
                tx, ty = campaign.node_pos(to)
                dx, dy = campaign.DIRS[d]
                self.assertGreater(dx * (tx - x) + dy * (ty - y), 0, (stop, d, to))

    def test_there_are_very_many_ways_to_the_king(self):
        """Along open roads only: no secrets, no tunnels, no mitten gates."""
        hidden = set(campaign.HOUSES) | set(campaign.SECRETS) | set(campaign.GATES)
        tunnels = {frozenset(t) for t in campaign.TUNNELS.items()}
        web = {s: [n for n in campaign.linked(s) if n not in hidden and frozenset((s, n)) not in tunnels] for s in campaign.SPOTS}
        found = []

        def walk(stop, seen):
            if stop == campaign.KING:
                giants = sum(campaign.is_boss(s) for s in seen) - 1
                if giants >= campaign.BOSSES_NEEDED:
                    found.append(len([s for s in seen if s not in campaign.VILLAGES]))
                return
            if len(seen) < 17 and len(found) < 400:
                for n in web[stop]:
                    if n not in seen:
                        walk(n, seen | {n})
        walk('1-1', {'1-1'})
        self.assertGreater(len(found), 100)

    def test_the_whole_web_can_be_opened_by_playing_it(self):
        s = slot()
        while True:
            new = [lid for lid in campaign.LEVELS if lid not in s['cleared'] and campaign.is_open(s, lid)]
            if not new:
                break
            for lid in new:
                saves.record_clear(s, lid, 0, [] if campaign.is_boss(lid) else [0, 1, 2])
        self.assertEqual(set(campaign.LEVELS) - set(s['cleared']), set(campaign.SECRETS), 'only hidden levels are left')

    def test_the_king_waits_for_two_other_giants(self):
        s = slot(cleared=['5-4', '1-B'])
        self.assertFalse(campaign.is_open(s, '5-B'))
        s['cleared'].append('3-B')
        self.assertTrue(campaign.is_open(s, '5-B'))
        self.assertFalse(campaign.is_open(slot(cleared=['1-B', '3-B']), '5-B'), 'and the road has to reach him')

    def test_a_level_already_cleared_is_never_shut(self):
        self.assertTrue(campaign.is_open(slot(cleared=['5-B']), '5-B'))
        self.assertTrue(campaign.is_open(slot(cleared=['6-2']), '6-2'))

    def test_a_village_leads_on_once_its_giant_is_beaten(self):
        self.assertFalse(campaign.is_open(slot(cleared=['3-4']), '10-1'))
        self.assertTrue(campaign.is_open(slot(cleared=['3-B']), '10-1'))

    def test_newly_open_lists_only_what_this_level_opened(self):
        self.assertEqual(campaign.newly_open(slot(cleared=['1-1']), '1-1'), ['1-2', '1-3'])
        self.assertEqual(campaign.newly_open(slot(cleared=['1-1', '1-2', '1-3']), '1-3'), [], '1-4 was open by 1-2')

    def test_a_tunnel_opens_nothing_until_it_is_taken(self):
        s = slot(cleared=['1-1', '1-2'])
        self.assertFalse(campaign.is_open(s, '3-1'))
        self.assertFalse(campaign.known(s, '1-2', '3-1'))
        saves.record_warp(s, '1-2', 0, [], '3-1')
        self.assertTrue(campaign.known(s, '1-2', '3-1'))


class OldSaves(unittest.TestCase):
    def test_a_save_from_before_the_web_keeps_its_place_and_can_go_on(self):
        for n in range(1, len(campaign.ORDER)):
            old = slot(version=3, cleared=campaign.ORDER[:n], at=campaign.ORDER[n - 1])
            del old['tunnels']
            s = saves.tidy(old)
            self.assertEqual(s['cleared'], campaign.ORDER[:n])
            self.assertEqual(s['at'], campaign.ORDER[n - 1])
            self.assertTrue(campaign.is_open(s, campaign.ORDER[n]), campaign.ORDER[n] + ' was open before and still is')

    def test_a_tunnel_taken_before_the_web_shows_on_it(self):
        old = slot(version=3, cleared=['1-1', '1-2'], opened=['3-1'], at='3-1')
        del old['tunnels']
        s = saves.tidy(old)
        self.assertEqual((s['tunnels'], s['at']), (['1-2'], '3-1'))
        self.assertEqual(saves.tidy(slot(tunnels=['1-2', 'x', 3]))['tunnels'], ['1-2'])
        self.assertEqual(saves.tidy(slot(tunnels='x'))['tunnels'], [])

    def test_round_two_closes_the_tunnels_again(self):
        s = slot(tunnels=['1-2'], opened=['3-1'])
        saves.start_round_two(s)
        self.assertEqual(s['tunnels'], [])


class Roads(unittest.TestCase):
    def test_a_road_runs_from_stop_to_stop_the_same_both_ways(self):
        for a, b in campaign.LINKS:
            there, back = worldmap.road(a, b), worldmap.road(b, a)
            self.assertEqual(there, back[::-1])
            for got, want in zip(there[0] + there[-1], campaign.node_pos(a) + campaign.node_pos(b)):
                self.assertAlmostEqual(got, want)


class Screens(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.g.slot_i, self.g.slot = None, slot()

    def map(self, *args, **kw):
        self.g.replace(scenes.MapScene(self.g, *args, **kw))
        return self.g.scene

    def test_with_one_way_on_dag_sets_off_by_himself(self):
        self.g.slot.update(cleared=['6-1', '1-1'], at='6-1', mittens=mittens(12))
        m = self.map('6-1', True)
        self.assertEqual((m.popped, m.target), (['6-2'], None))        # first the road is laid
        while m.paving:
            wait(self.g, 1)
        self.assertEqual(m.target, '6-2')
        wait(self.g, 120)
        self.assertEqual(self.g.slot['at'], '6-2')

    def test_dag_follows_the_road_to_its_end_and_can_turn_back(self):
        self.g.slot['cleared'] = ['1-1']
        m = self.map()
        for d, want in (('DOWN', '1-2'), ('LEFT', '1-1'), ('RIGHT', '1-3'), ('LEFT', '1-1')):
            press(self.g, d)
            wait(self.g, 80)
            self.assertEqual(m.at, want)
            self.assertEqual((m.x, m.y), campaign.node_pos(want))

    def test_a_realm_shows_on_the_map_only_once_a_road_reaches_it(self):
        self.assertEqual(worldmap.found_realms(self.g.slot), {1})
        self.g.slot['cleared'] = ['1-1', '1-2', '1-4']
        self.assertEqual(worldmap.found_realms(self.g.slot), {1, 7})

    def test_the_whole_map_takes_dag_to_any_realm_he_has_found(self):
        self.g.slot.update(cleared=['1-1', '1-2', '1-4', '1-B'])
        m = self.map()
        press(self.g, 'B')
        whole = self.g.scene
        self.assertIsInstance(whole, worldmap.WholeMapScene)
        draws(self.g)
        self.assertEqual(whole.sel, 1)
        press(self.g, 'UP')
        self.assertEqual(whole.sel, 1, 'Soria Moria has not been found')
        press(self.g, 'RIGHT')
        self.assertEqual(whole.sel, 3)
        press(self.g, 'A')
        self.assertIs(self.g.scene, m)
        self.assertEqual((m.at, self.g.slot['at']), ('3-1', '3-1'))
        self.assertEqual((m.x, m.y), campaign.node_pos('3-1'))

    def test_a_on_the_realm_he_is_in_only_goes_back(self):
        self.g.slot.update(cleared=['1-1'], at='1-2')
        m = self.map()
        press(self.g, 'B')
        press(self.g, 'A')
        self.assertIs(self.g.scene, m)
        self.assertEqual(m.at, '1-2')

    def test_every_found_realm_can_be_reached_on_the_whole_map_with_the_d_pad(self):
        self.g.slot.update(cleared=list(campaign.LEVELS), mittens=mittens(40))
        self.map()
        press(self.g, 'B')
        whole = self.g.scene
        self.assertEqual(whole.realms, set(campaign.CELLS))
        seen, todo = {whole.sel}, [whole.sel]
        while todo:
            whole.sel = todo.pop()
            for d in campaign.DIRS:
                n = whole.move(d)
                if n and n not in seen:
                    seen.add(n)
                    todo.append(n)
        self.assertEqual(seen, set(campaign.CELLS))

    def test_the_king_and_the_gates_say_what_they_want(self):
        self.g.slot.update(cleared=['5-4', '1-B'], at='5-4')
        self.assertIn('1 MORE', self.map().note())
        self.g.slot.update(cleared=['1-1'], at='1-1')
        self.assertIn('20 MITTENS', self.map().note())

    def test_every_corner_of_the_map_draws_in_every_state(self):
        for cleared in ([], ['1-1'], campaign.ORDER[:12], campaign.LEVELS):
            self.g.slot.update(cleared=list(cleared), at='1-1')
            m = self.map()
            for x in range(0, 961, 240):
                for y in range(0, 481, 120):
                    m.cam, m.cam_y = float(x), float(y)
                    draws(self.g)
            m.news, m.news_t = 'NEWS', 9
            draws(self.g)

    def test_the_scenery_follows_the_look(self):
        self.g.set_look('norway')       # whatever an earlier test left on
        self.map()
        draws(self.g)
        before = worldmap.scenery(self.g).key
        self.g.set_look('dark')
        try:
            draws(self.g)
            self.assertNotEqual(worldmap.scenery(self.g).key, before)
            self.assertLessEqual(len(worldmap.scenery(self.g).panels), worldmap.Scenery.KEEP)
        finally:
            self.g.set_look('norway')


class Advice(unittest.TestCase):
    """The green arrow: where to go next, for somebody who can't decide."""

    def test_every_realm_has_a_danger_and_giants_are_worse(self):
        self.assertEqual(set(campaign.DANGER), {w.num for w in campaign.ALL_WORLDS})
        self.assertTrue(all(1 <= d <= 5 for d in campaign.DANGER.values()))
        self.assertGreater(campaign.danger('1-B'), campaign.danger('1-4'))

    def test_it_starts_where_dag_stands_and_prefers_what_is_near_and_easy(self):
        self.assertEqual(campaign.suggest(slot(), '1-1'), ('1-1', []))
        self.assertIn(campaign.suggest(slot(cleared=['1-1']), '1-1'), [('1-2', ['1-2']), ('1-3', ['1-3'])])
        near_hard = slot(cleared=['5-1', '1-1'])
        to, _ = campaign.suggest(near_hard, '5-1')
        self.assertIn(campaign.world_of(to).num, (4, 5), 'no road from there to anything easier')

    def test_following_it_clears_every_level_that_can_be_opened(self):
        s, at, steps = slot(), '1-1', 0
        while campaign.suggest(s, at):
            to, way = campaign.suggest(s, at)
            for stop in way:
                self.assertIn(stop, campaign.neighbours(s, at).values(), 'a real road')
                at = stop
            self.assertEqual(at, to)
            self.assertTrue(campaign.is_open(s, to))
            saves.record_clear(s, to, 0, [] if campaign.is_boss(to) else [0, 1, 2])
            steps += 1
        self.assertEqual(steps, len(campaign.LEVELS) - len(campaign.SECRETS))

    def test_the_map_says_so_and_changes_its_mind_as_dag_walks(self):
        g = game()
        g.slot_i, g.slot = None, slot(cleared=['1-1'])
        g.replace(scenes.MapScene(g))
        m = g.scene
        self.assertIn('FOLLOW THE GREEN ARROW', m.advice())
        press(g, next(d for d, to in campaign.neighbours(g.slot, '1-1').items() if to == m.tip[0]))
        wait(g, 80)
        self.assertEqual(m.tip[1], [])
        self.assertIn('PRESS A', m.advice())
        draws(g)
        g.slot['cleared'] = list(campaign.LEVELS)
        m.advise()
        self.assertIsNone(m.advice())
        draws(g)
        press(g, 'B')
        draws(g)
