"""One surprise in every level: that each starts, ends, pays, and leaves Dag alive and well."""
import unittest

from tests.helpers import T, flat_level, game, inp, world
from tests.test_scenes import draws, wait
from game import campaign, level as level_mod, saves, scenes
from game.consts import SOLID
from game.surprises import SURPRISES
from game.world import World

LEVELS = [lid for lid in campaign.LEVELS if campaign.has_mittens(lid)]


def stuck(w):
    P = w.P
    return any(w.solid_at(int(x // T), int(y // T)) for x in (P.x + 1, P.x + P.w - 1) for y in (P.y + 1, P.y + P.h / 2, P.y + P.h - 1))


def arrive(lid, **kw):
    """Dag, standing where the level's surprise is about to happen, with nothing else about."""
    w = World(level_mod.load(lid), **kw)
    s = w.surprise
    w.enemies, w.hazards, w.cannons = [], [], []
    P = w.P
    P.x = s.x - P.w / 2
    P.y = min(s.ground, 13 * T) - P.h
    w.cam = max(0, P.x - 140)
    return w, s


class Everywhere(unittest.TestCase):
    def test_every_level_with_mittens_has_one_of_its_own(self):
        self.assertEqual(set(SURPRISES), set(LEVELS))
        for lid in LEVELS:
            self.assertEqual(level_mod.load(lid).surprise[1], lid)
        self.assertEqual(len({s.text for s in SURPRISES.values()}), len(LEVELS))
        self.assertEqual(len({(s.kind, s.sprite) for s in SURPRISES.values()}), len(LEVELS), 'no two alike')

    def test_each_one_runs_to_its_end_and_leaves_him_safe(self):
        for lid in LEVELS:
            for size in (0, 1):
                w, s = arrive(lid, run={'lives': 3, 'gems': 0, 'score': 0, 'size': size})
                for n in range(1500):
                    w.step(inp(right=s.kind in ('catch', 'parade')))
                    if s.state == 'done' or w.state != 'play':
                        break
                    if not (w.P.mount or w.P.held):
                        self.assertFalse(stuck(w), (lid, n))
                self.assertIsNone(w.P.mount, lid)
                self.assertIsNone(w.P.held, lid)
                self.assertIn(w.state, ('play', 'flag') if s.kind not in ('lift', 'catch', 'parade') else ('play', 'flag', 'dying'), lid)
                self.assertGreater(s.t, 0, lid)

    def test_a_ride_can_be_left_at_any_moment_without_landing_in_a_wall(self):
        for lid in [x for x in LEVELS if SURPRISES[x].kind == 'ride']:
            for when in range(16, 300, 12):
                w, s = arrive(lid)
                for n in range(when + 40):
                    w.step(inp(jump_pressed=n > when, jump=n > when))
                    if n > 1 and not w.P.mount:
                        self.assertFalse(stuck(w), (lid, when))
                        break

    def test_every_one_draws(self):
        g = game()
        g.slot = saves.new_slot()
        for lid in LEVELS:
            g.replace(scenes.PlayScene(g, level_mod.load(lid)))
            w, s = arrive(lid)
            g.scene.world = w
            for frames in (1, 40, 90):
                wait(g, frames)
                w.P.inv = 0
                draws(g)


class Kinds(unittest.TestCase):
    def on(self, name, **kw):
        w = world(flat_level(width=160, surprise=f'20 {name}', **kw))
        w.P.x = 20 * T
        w.step(inp())
        return w, w.surprise

    def test_it_happens_once(self):
        w, s = self.on('5-4')
        for _ in range(700):
            w.step(inp(right=True))
        self.assertEqual(s.state, 'done')
        w.P.x = 20 * T
        w.step(inp())
        self.assertEqual(s.state, 'done')

    def test_nothing_hurts_him_on_a_ride_and_it_pays(self):
        w, s = self.on('1-1')
        self.assertIs(w.P.mount, s)
        x = w.P.x
        for _ in range(120):
            w.step(inp())
        w.hurt()
        self.assertEqual(w.state, 'play')
        self.assertGreater(w.P.x, x + 200)
        self.assertGreater(w.run['gems'], 5)

    def test_he_can_jump_off(self):
        w, s = self.on('1-1')
        for _ in range(30):
            w.step(inp())
        w.step(inp(jump=True, jump_pressed=True))
        self.assertIsNone(w.P.mount)
        self.assertLess(w.P.vy, 0)

    def test_greeting_the_whole_parade_gives_a_life(self):
        w, s = self.on('1-4')
        for _ in range(500):
            w.step(inp())
        self.assertEqual(w.run['lives'], 4)

    def test_the_picture_goes_away_and_finishing_it_gives_a_life(self):
        w, s = self.on('1-2')
        self.assertTrue(s.placed)
        for x, y in s.placed:
            w.rows[y][x] = ' '
        w.step(inp())
        self.assertEqual(w.run['lives'], 4)
        w, s = self.on('1-2')
        w.P.x = 5 * T
        for _ in range(620):
            w.step(inp())
        self.assertFalse(any('C' in r for r in w.rows))

    def test_presents_reach_him(self):
        for name, has in (('8-1', 'cloak'), ('10-3', 'horns')):
            w, s = self.on(name)
            for _ in range(160):
                w.step(inp(left=w.items and w.items[0].x < w.P.x, right=bool(w.items) and w.items[0].x > w.P.x))
            self.assertEqual(w.P.form, has)

    def test_the_prize_can_be_caught(self):
        w, s = self.on('6-3')
        for _ in range(900):
            w.step(inp(right=True, run=True))
            if s.state == 'done':
                break
        self.assertTrue(w.items or w.P.star, 'he ran it down')

    def test_settings_are_checked(self):
        for bad in ('20 unicorns', 'x 1-1', '20'):
            with self.assertRaises(level_mod.LevelError):
                flat_level(surprise=bad)

    def test_the_relaxed_way_and_round_two_have_them_too(self):
        for kw in (dict(easy=True), dict(hard=True)):
            self.assertIsNotNone(World(level_mod.load('1-1'), **kw).surprise)
