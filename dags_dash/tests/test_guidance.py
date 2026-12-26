"""What the game shows without being asked: a button where one would do something, a troll that runs
off and leaves its prize, and the trolls on the whole map."""
import unittest

from tests.helpers import T, flat_level, game, inp, run, stand, world
from game import level as level_mod, saves, scenes, trolls, worldmap
from game.world import World

DOORS = dict(rows={11: '.' * 10 + 'D' + '.' * 19 + 'D', 12: '.' * 10 + 'D' + '.' * 19 + 'D'}, extra='door = 10 30\ndoor = 30 10\n', checkpoint=40)


def picture(g):
    g.scene.draw(g.screen)
    return g.screen.copy()


class ThroughADoor(unittest.TestCase):
    def test_he_is_seen_going_in_and_coming_out(self):
        g = game()
        w = world(flat_level(**DOORS))
        stand(w, 10)
        w.step(inp())
        w.step(inp(up=True))
        seen = []
        for _ in range(3 * w.FADE_T):
            w.step(inp())
            w.P.inv = 0                 # (he blinks for a moment on the way out)
            if w.trans and w.fade < 0.5:
                g.renderer.draw_world(g.screen, w)
                with_him = g.screen.copy()
                w.P.hidden = True
                g.renderer.draw_world(g.screen, w)
                w.P.hidden = False
                seen.append(with_him.get_buffer().raw != g.screen.get_buffer().raw)
        self.assertGreater(len(seen), 10)
        self.assertTrue(all(seen))


class Offers(unittest.TestCase):
    def test_a_door_true_or_false_says_up(self):
        for extra in (DOORS['extra'], ''):
            w = world(flat_level(**dict(DOORS, extra=extra)))
            stand(w, 10)
            self.assertEqual(w.offer(), 'UP')
            stand(w, 14)
            self.assertIsNone(w.offer())

    def test_a_hatch_says_down_but_not_the_one_out(self):
        L = level_mod.load('2-2')
        w = World(L)
        for col, want in ((36, 'DOWN'), (L.exit, None)):
            stand(w, col)
            self.assertEqual(w.offer(), want)

    def test_a_pipe_and_a_tunnel_say_down(self):
        w = world(flat_level(rows={12: '.' * 10 + 'EE' + '.' * 10 + 'EE'}))
        stand(w, 10)
        w.P.y -= T
        self.assertEqual(w.offer(), 'DOWN')
        w = World(level_mod.load('8-4'))
        stand(w, 147)
        self.assertEqual(w.offer(), 'DOWN')

    def test_nothing_in_the_air_or_on_the_way_through(self):
        w = world(flat_level(**DOORS))
        stand(w, 10)
        w.P.on = False
        self.assertIsNone(w.offer())
        stand(w, 10)
        w.step(inp())
        w.step(inp(up=True))
        self.assertIsNone(w.offer())

    def test_it_shows_once_he_stops_there_and_only_with_tips_on(self):
        g = game()
        g.slot = saves.new_slot()
        tips = g.settings['tips']
        try:
            for on in (True, False):
                g.settings['tips'] = on
                s = scenes.PlayScene(g, flat_level(**DOORS))
                g.scenes = [s]
                stand(s.world, 10)
                s.update()
                self.assertFalse(s.teaching.offering)       # not a flicker as he runs past
                for _ in range(40):
                    s.update()
                self.assertEqual(s.teaching.offering, on)
                s.draw(g.screen)
        finally:
            g.settings['tips'] = tips


class TheTrollLeaves(unittest.TestCase):
    def setUp(self):
        self.g = g = game()
        g.slot_i = 0
        g.slot = saves.new_slot()
        g.slot['cleared'], g.slot['at'] = ['1-1', '1-3'], '1-3'
        self.f = scenes.FightScene(g, 'moss', '1-3', '1-4')
        g.replace(self.f)

    def tearDown(self):
        saves.delete(0)

    def win(self):
        e = next(e for e in self.f.world.enemies if e.type == 'thrower')
        self.f.world.flip_kill(e)
        self.f.world.P.inv = 999
        for _ in range(30):
            self.f.update()
            if self.f.world.state == 'won':
                break
        self.f.update()
        self.assertEqual(self.f.world.state, 'won')

    def test_it_runs_off_the_screen_and_the_prize_ends_up_in_his_hands(self):
        self.win()
        self.assertEqual(self.f.got, 'berry')
        self.assertFalse([e for e in self.f.world.enemies if e.type == 'thrower'])
        last = None
        while self.g.scene is self.f:
            last = (self.f.troll.x, self.f.gift.x, self.f.gift.y)
            self.f.draw(self.g.screen)
            self.f.update()
        self.assertFalse(-20 < last[0] < 340)
        P = self.f.world.P
        self.assertLess(abs(last[1] - P.x - P.w / 2), 2)
        self.assertLess(last[2], P.y + 1)
        self.assertEqual((self.g.slot['trolls'], self.g.slot['reserve']), (['moss'], 1))

    def test_the_prize_is_given_once_however_he_leaves(self):
        lives = self.g.slot['lives']
        for leave in ('cleared', 'restart', 'quitting', 'abandon'):
            self.setUp()
            self.win()
            getattr(self.f, leave)()
            s = self.g.slot
            self.assertEqual((s['trolls'], s['reserve'], s['lives']), (['moss'], 1, lives), leave)
            self.assertNotIsInstance(self.g.scene if leave == 'restart' else None, scenes.FightScene)


class WholeMap(unittest.TestCase):
    def test_a_troll_shows_until_it_is_gone(self):
        g = game()
        g.slot = saves.new_slot()
        g.slot['cleared'] = ['1-1', '1-3']
        g.slot['journey'] = ['1-1']
        g.replace(worldmap.WholeMapScene(g))
        there = picture(g)
        self.assertEqual([n for n, _ in trolls.shown(g.slot)], ['moss'])
        g.slot['trolls'] = ['moss']
        self.assertNotEqual(there.get_buffer().raw, picture(g).get_buffer().raw)


if __name__ == '__main__':
    unittest.main()
