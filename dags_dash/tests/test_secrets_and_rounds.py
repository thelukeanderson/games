"""Secret troll-tunnel shortcuts, fireworks at the hut, and the harder second round."""
import unittest

from tests.helpers import T, flat_level, game, inp, stand, world
from game import campaign, level as level_mod, levelcheck, saves, scenes
from game.world import FIREWORK_POINTS, HARD_PACE, World


def tunnel_level(level_id='', warp='3-1'):
    rows = {13: 'G' * 20 + 'Z'}
    L = flat_level(rows=rows, warp=warp)
    L.id = level_id
    return L


def wait(g, frames):
    for _ in range(frames):
        g.step()


def press(g, *actions):
    c = g.controls
    for a in actions:
        c.pressed.add(a)
        c.sources['keys'].add(a)
    g.step()
    for a in actions:
        c.sources['keys'].discard(a)


class Tunnel(unittest.TestCase):
    def test_down_on_a_tunnel_leads_through_it(self):
        w = world(tunnel_level())
        stand(w, 20)
        w.step(inp(down=True))
        self.assertEqual(w.trans, 'down')
        self.assertIn(('banner', 'TROLL TUNNEL TO WORLD 3!'), w.events)
        for _ in range(100):
            w.step(inp())
            if w.result:
                break
        self.assertEqual(w.result, 'warp')

    def test_down_on_ordinary_ground_does_nothing(self):
        w = world(tunnel_level())
        stand(w, 18)
        w.step(inp(down=True))
        self.assertIsNone(w.trans)

    def test_a_tunnel_needs_a_warp_to_the_first_level_of_a_later_world(self):
        text = lambda warp: ('name = 1-2\ntime = 300\nstart = 3\ncheckpoint = 20\nflag = 48\nhut = 52\n'
                             + (f'warp = {warp}\n' if warp else '') + '[map]\n'
                             + '\n'.join(['.' * 60] * 12 + ['.' * 48 + 'S' + '.' * 11] + ['G' * 20 + 'Z' + 'G' * 39] * 2))
        self.assertEqual(level_mod.parse(text('3-1'), '1-2').warp, '3-1')
        for bad in (None, '3-2', '2-B', '1-1', 'nowhere'):
            with self.assertRaises(level_mod.LevelError, msg=bad):
                level_mod.parse(text(bad), '1-2')

    def test_the_checker_wants_a_tunnel_dag_can_reach(self):
        L = tunnel_level()
        self.assertEqual([p for p in levelcheck.problems(L) if 'mitten' not in p], [])
        L.rows[12][20] = 'S'
        L.rows[11][20] = 'S'
        L.rows[10][20] = 'S'
        L.rows[9][20] = 'S'
        L.rows[8][20] = 'S'
        self.assertTrue(any('troll tunnel' in p for p in levelcheck.problems(L)))


class ShortcutCampaign(unittest.TestCase):
    def test_a_shortcut_opens_its_world_and_clears_the_level(self):
        s = saves.new_slot()
        s['cleared'] = ['1-1']
        saves.record_warp(s, '1-2', 500, [1], '3-1')
        self.assertEqual(s['cleared'], ['1-1', '1-2'])
        self.assertEqual(s['opened'], ['3-1'])
        self.assertEqual(s['at'], '3-1')
        self.assertEqual(s['mittens']['1-2'], [1])
        self.assertTrue(campaign.unlocked(s['cleared'], '3-1', s['opened']))
        self.assertTrue(campaign.unlocked(s['cleared'], '1-3', s['opened']))
        self.assertFalse(campaign.unlocked(s['cleared'], '2-1', s['opened']))
        self.assertEqual(campaign.ORDER[campaign.furthest_open(s['cleared'], s['opened'])], '3-1')

    def test_saves_keep_opened_levels_and_tidy_them(self):
        old = saves.new_slot()
        for k in ('opened', 'round', 'won'):
            old.pop(k)
        self.assertEqual(saves.tidy(old)['opened'], [], 'an old save loads')
        raw = dict(saves.new_slot(), cleared=['1-1', '1-2'], opened=['3-1', 'nope', '3-2', 7], at='3-1')
        s = saves.tidy(raw)
        self.assertEqual(s['opened'], ['3-1'])
        self.assertEqual(s['at'], '3-1', 'a level opened by a shortcut is a fine place to be')

    def test_a_save_made_on_a_locked_level_after_a_shortcut_stays_there(self):
        raw = dict(saves.new_slot(), cleared=['1-1', '1-2'], opened=['3-1'], at='2-B')
        self.assertEqual(saves.tidy(raw)['at'], '2-B')
        raw = dict(saves.new_slot(), cleared=['1-1', '1-2'], opened=['3-1'], at='3-2')
        self.assertEqual(saves.tidy(raw)['at'], '1-1', 'nothing past the furthest open level')

    def test_the_map_walks_past_locked_levels_but_will_not_start_one(self):
        g = game()
        g.slot_i, g.slot = 0, saves.new_slot()
        g.slot.update(cleared=['1-1', '1-2'], opened=['3-1'], at='3-1')
        g.replace(scenes.MapScene(g))
        c = g.controls
        c.sources['keys'].add('LEFT')
        for _ in range(60):
            g.step()
            if g.scene.at != '3-1' and not g.scene.target:
                break
        c.sources['keys'].discard('LEFT')
        wait(g, 2)
        self.assertEqual(g.scene.at, '2-B')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene, 'a locked level does not start')
        c.sources['keys'].add('RIGHT')
        for _ in range(60):
            g.step()
            if g.scene.at == '3-1':
                break
        c.sources['keys'].discard('RIGHT')
        wait(g, 2)
        self.assertEqual(g.scene.at, '3-1')
        c.sources['keys'].add('RIGHT')
        wait(g, 30)
        c.sources['keys'].discard('RIGHT')
        self.assertEqual(g.scene.at, '3-1', 'nothing past it is open')

    def test_taking_a_tunnel_in_play_goes_to_its_world(self):
        g = game()
        g.slot_i, g.slot = 0, saves.new_slot()
        g.slot['cleared'] = ['1-1']
        L = tunnel_level('1-2')
        g.replace(scenes.PlayScene(g, L))
        w = g.scene.world
        stand(w, 20)
        w.step(inp(down=True))
        for _ in range(100):
            g.step()
            if not isinstance(g.scene, scenes.PlayScene):
                break
        self.assertIsInstance(g.scene, scenes.CardScene)
        self.assertEqual(g.scene.level_id, '3-1')
        s = saves.load(0)
        self.assertEqual((s['opened'], s['at']), (['3-1'], '3-1'))
        self.assertIn('1-2', s['cleared'])


class Fireworks(unittest.TestCase):
    def finish_with(self, time):
        w = world()
        w.time = time
        P = stand(w, w.L.flag - 1)
        P.y, P.on = 8 * T, False           # in the air, over the stone at the pole's foot
        heard = []
        for _ in range(3000):
            w.step(inp(right=True))
            heard += w.take_events()
            if w.result:
                break
        return w, heard

    def test_a_1_3_or_6_on_the_clock_sets_off_that_many(self):
        for digit in (1, 3, 6):
            plain, _ = self.finish_with(250)
            w, heard = self.finish_with(250 + digit)
            self.assertEqual(w.result, 'cleared')
            self.assertEqual(heard.count(('sfx', 'boom')), digit)
            # the extra clock seconds are worth 50 each in the tally
            self.assertEqual(w.level_score - plain.level_score, digit * FIREWORK_POINTS + digit * 50)

    def test_other_digits_set_off_none(self):
        for digit in (0, 2, 5, 9):
            w, heard = self.finish_with(250 + digit)
            self.assertEqual(w.result, 'cleared')
            self.assertNotIn(('sfx', 'boom'), heard)

    def test_closing_the_game_at_the_flag_still_counts_the_fireworks(self):
        g = game()
        g.slot_i, g.slot = 0, saves.new_slot()
        g.replace(scenes.PlayScene(g, level_mod.load('1-1')))
        w = g.scene.world
        w.time = 203
        P = stand(w, w.L.flag - 1)
        P.y, P.on = 8 * T, False
        for _ in range(30):
            w.step(inp(right=True))
        self.assertEqual(w.state, 'flag')
        g.scene.quitting()
        self.assertEqual(w.result, 'cleared')
        self.assertGreaterEqual(g.slot['best']['1-1'], 3 * FIREWORK_POINTS)

    def test_no_fireworks_in_a_boss_level(self):
        w = World(level_mod.load('1-B'))
        w.time = 203
        self.assertEqual(w.fireworks, 0)


class SecondRound(unittest.TestCase):
    def test_lemmings_become_snails_but_winged_ones_keep_their_wings(self):
        L = flat_level(rows={12: '.' * 12 + 'l' + '.' * 3 + 'w'})
        easy, hard = World(L), World(L, hard=True)
        self.assertEqual([e.type for e in easy.enemies], ['lemming', 'lemming'])
        self.assertEqual([(e.type, e.wings) for e in hard.enemies], [('snail', False), ('lemming', True)])

    def test_enemies_are_faster(self):
        L = flat_level(rows={12: '.' * 12 + 's'})
        self.assertAlmostEqual(World(L, hard=True).enemies[0].vx, World(L).enemies[0].vx * HARD_PACE)
        self.assertEqual(World(L, hard=True).pace, HARD_PACE)

    def test_every_second_power_up_box_holds_a_gem(self):
        L = flat_level(rows={9: '.' * 10 + 'P' + '.' * 4 + 'P' + '.' * 4 + 'P' + '.' * 4 + 'P'})
        hard = World(L, hard=True)
        self.assertEqual([hard.rows[9][x] for x in (10, 15, 20, 25)], ['P', '?', 'P', '?'])
        self.assertEqual([World(L).rows[9][x] for x in (10, 15, 20, 25)], ['P'] * 4)

    def test_the_clock_starts_with_three_quarters_of_the_time(self):
        L = flat_level(time=300)
        self.assertEqual(World(L, hard=True).time, 220)
        self.assertEqual(World(L).time, 300)

    def test_the_hurry_warning_follows_the_shorter_clock(self):
        w = World(flat_level(time=130), hard=True)
        self.assertEqual(w.time, 100)
        self.assertTrue(w.hurry, 'already at the hurry mark: no HURRY! on the first tick')
        self.assertFalse(World(flat_level(time=130)).hurry)

    def test_bosses_take_two_more_hits(self):
        easy, hard = World(level_mod.load('1-B')), World(level_mod.load('1-B'), hard=True)
        self.assertEqual(hard.boss.hp_max, easy.boss.hp_max + 2)
        self.assertEqual(hard.boss.hp, hard.boss.hp_max)

    def test_the_second_round_keeps_and_resets_the_right_things(self):
        s = saves.new_slot()
        s.update(cleared=list(campaign.ORDER), mittens={'2-2': [1]}, best={'2-2': 50}, opened=['3-1'],
                 checkpoints={'1-1': []}, score=9000, lives=7, frames=100, at='5-B')
        saves.record_win(s)
        saves.start_round_two(s)
        self.assertEqual((s['round'], s['won'], s['cleared'], s['opened'], s['checkpoints'], s['at']),
                         (2, 1, [], [], {}, '1-1'))
        self.assertEqual((s['mittens'], s['best'], s['score'], s['lives'], s['frames']),
                         ({'2-2': [1]}, {'2-2': 50}, 9000, 7, 100))

    def test_an_odd_round_in_a_save_means_round_one(self):
        self.assertEqual(saves.tidy(dict(saves.new_slot(), round=5, won=-3))['round'], 1)
        self.assertEqual(saves.tidy(dict(saves.new_slot(), round=5, won=-3))['won'], 0)
        self.assertEqual(saves.tidy(dict(saves.new_slot(), round=2, won=1))['round'], 2)

    def test_play_uses_the_slots_round(self):
        g = game()
        g.slot_i, g.slot = 0, dict(saves.new_slot(), round=2)
        g.replace(scenes.PlayScene(g, level_mod.load('1-1')))
        self.assertTrue(g.scene.world.hard)
        g.slot = saves.new_slot()
        g.replace(scenes.PlayScene(g, level_mod.load('1-1')))
        self.assertFalse(g.scene.world.hard)


if __name__ == '__main__':
    unittest.main()
