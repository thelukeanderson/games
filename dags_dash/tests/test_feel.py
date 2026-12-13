"""How a blow feels: the picture's short hold, the squash, the pad's shake, the melt between
screens, and the songs."""
import os
import re
import sys
import unittest

import pygame

from tests.helpers import T, critter, flat_level, game, inp, run, stand, world
from tests.test_scenes import draws, wait
from game import campaign, engine, level as level_mod, saves, scenes
from game.audio import MUSIC

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
import make_audio  # noqa: E402


class Pad:
    def __init__(self, error=None):
        self.shakes, self.error = [], error

    def rumble(self, low, high, ms):
        if self.error:
            raise self.error
        self.shakes.append((low, high, ms))


class Hold(unittest.TestCase):
    def setUp(self):
        self.g = g = game()
        g.slot_i, g.slot = None, saves.new_slot()
        g.replace(scenes.PlayScene(g, level_mod.load('1-1')))
        wait(g, 5)
        self.play = g.scene

    def test_the_world_waits_and_then_goes_on(self):
        self.play.hold = 4
        at = self.play.world.frame
        wait(self.g, 4)
        self.assertEqual(self.play.world.frame, at)
        wait(self.g, 1)
        self.assertEqual(self.play.world.frame, at + 1)

    def test_a_button_pressed_while_it_holds_is_not_lost(self):
        g, w = self.g, self.play.world
        wait(g, 60)
        self.assertTrue(w.P.on)
        self.play.hold = 4
        g.controls.pressed.add('A')
        g.controls.sources['keys'].add('A')
        wait(g, 4)
        self.assertTrue(w.P.on)
        wait(g, 2)
        g.controls.sources['keys'].discard('A')
        self.assertLess(w.P.vy, 0, 'he jumps as soon as it is over')

    def test_every_blow_the_world_names_has_a_feel(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        named = set()
        for name in ('world.py', 'bosses.py', 'moves.py', 'surprises.py', 'creatures.py'):
            with open(os.path.join(root, 'game', name), encoding='utf-8') as f:
                for call in re.findall(r'\.feel\((.*)\)', f.read()):
                    named |= set(re.findall(r"'(\w+)'", call))
        self.assertEqual(named, set(scenes.FEEL))


class Squash(unittest.TestCase):
    def test_dag_stretches_to_jump_and_flattens_on_landing(self):
        w = world()
        P = stand(w, 10)
        w.step(inp(jump=True, jump_pressed=True))
        self.assertGreater(P.squash, 0)
        low = 0.0
        for _ in range(120):
            w.step(inp(jump=True))
            low = min(low, P.squash)
        self.assertLess(low, 0)
        self.assertEqual(P.squash, 0, 'and it wears off')

    def test_it_changes_the_picture_and_never_the_body(self):
        g, w = game(), world()
        P = stand(w, 10)
        size = (P.w, P.h)
        pictures = []
        for k in (0.0, 0.2, -0.24):
            P.squash = k
            g.renderer.draw_world(g.screen, w)
            pictures.append(pygame.image.tostring(g.screen, 'RGB'))
        self.assertEqual(len(set(pictures)), 3)
        self.assertEqual((P.w, P.h), size)

    def test_a_stomp_is_felt(self):
        w = world()
        P = stand(w, 10)
        e = critter(10 * T, 13 * T - 14)
        w.enemies = [e]
        P.y, P.vy, P.on = e.y - P.h - 2, 3.0, False
        run(w, 3)
        self.assertIn(('feel', 'stomp'), w.take_events())


class Rumble(unittest.TestCase):
    def setUp(self):
        self.c = game().controls
        self.was = self.c.joysticks, self.c.last_device

    def tearDown(self):
        self.c.joysticks, self.c.last_device = self.was

    def shake(self, pad, device='pad'):
        self.c.joysticks, self.c.last_device = {0: pad}, device
        self.c.rumble(0.5, 100)
        return getattr(pad, 'shakes', None)

    def test_it_shakes_the_pad_only_while_the_pad_is_in_use(self):
        self.assertEqual(len(self.shake(Pad())), 1)
        self.assertEqual(self.shake(Pad(), 'keys'), [])

    def test_a_pad_that_cannot_is_no_trouble(self):
        self.shake(Pad(pygame.error('no')))
        self.shake(object())                    # pygame before 2.0.2: no rumble at all


class Fade(unittest.TestCase):
    def test_the_old_picture_melts_away(self):
        g = game()
        g.replace(scenes.TitleScene(g))
        g.screen.fill((255, 0, 0))
        g.replace(scenes.TitleScene(g))
        self.assertEqual(g.fade_t, engine.FADE)
        g.screen.fill((0, 0, 0))
        g.fade_t = engine.FADE // 2
        g.draw_fade()
        self.assertTrue(80 < g.screen.get_at((5, 5))[0] < 180)
        wait(g, engine.FADE)
        g.draw_fade()
        self.assertIsNone(g.fade_from)

    def test_a_new_window_size_drops_it(self):
        g = game()
        g.replace(scenes.TitleScene(g))
        g.fade_from, g.fade_t = pygame.Surface((10, 10)), 5
        g.draw_fade()
        self.assertIsNone(g.fade_from)
        draws(g)


class Songs(unittest.TestCase):
    def test_every_tune_fits_its_chords_and_bars(self):
        for name, song in make_audio.SONGS.items():
            notes, chords, n = make_audio.score(song)
            self.assertEqual(len(chords) % n, 0, name)
            self.assertTrue(all(45 <= m <= 91 for m, _, _ in notes), name)
            self.assertLessEqual(max(i + long for _, i, long in notes), len(chords), name)

    def test_a_tune_with_a_short_bar_is_refused(self):
        with self.assertRaises(ValueError):
            make_audio.score(dict(style='folk', chords='C G', mel='60 . . . . . . . | 60 . .'))

    def test_a_song_renders(self):
        band = make_audio.render_song(dict(style='folk', step=0.05, chords='C', mel='60 - 64 . 67 . . .'))
        self.assertGreater(max(map(abs, band.buf)), 0.05)

    def test_every_moment_of_the_game_has_its_song(self):
        have = {f[:-4] for f in os.listdir(MUSIC) if f.endswith('.wav')}
        g = game()
        g.slot_i, g.slot = None, saves.new_slot()
        wanted = {'title', 'map', 'ending', 'star', 'switch'}
        for lid in campaign.LEVELS:
            L = level_mod.load(lid)
            g.replace(scenes.PlayScene(g, L))
            w = g.scene.world
            wanted.add(g.scene.song())
            w.hurry = True
            wanted.add(g.scene.song())
        self.assertEqual(wanted - have, set())

    def test_each_giant_has_a_song_of_its_own(self):
        g = game()
        g.slot_i, g.slot = None, saves.new_slot()
        songs = {}
        for lid in filter(campaign.is_boss, campaign.LEVELS):
            L = level_mod.load(lid)
            g.replace(scenes.PlayScene(g, L))
            songs[L.boss] = g.scene.song()
        self.assertEqual(len(set(songs.values())), len(songs))
        self.assertEqual(songs['king'], 'final')
