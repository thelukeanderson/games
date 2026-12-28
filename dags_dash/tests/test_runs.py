"""The runs (on skis, in a mine cart, and with something behind him), and the punch of it all."""
import os
import unittest
import wave

from tests.helpers import T, flat_level, game, inp, run, stand, world
from tests.test_scenes import draws, wait
from game import audio, campaign, level as level_mod, levelcheck, saves, scenes
from game.world import World


class TheRuns(unittest.TestCase):
    def test_each_is_the_kind_it_says_and_is_sound(self):
        kinds = {'2-5': (False, False, 'cavein'), '5-5': (True, False, None), '5-6': (True, False, 'avalanche'), '10-4': (False, True, None),
                 '8-4': (False, False, None), '8-5': (False, False, None), '10-5': (False, False, None)}
        self.assertEqual(set(kinds), set(campaign.RUNS))
        for lid, (skis, cart, chase) in kinds.items():
            L = level_mod.load(lid)
            self.assertEqual((bool(L.skis), bool(L.cart), L.chase or None), (skis, cart, chase), lid)
            self.assertFalse(levelcheck.problems(L), lid)

    def test_they_have_no_mittens_to_find(self):
        for lid in campaign.RUNS:
            self.assertFalse(campaign.has_mittens(lid))
            self.assertFalse([e for e in level_mod.load(lid).ents if e[0] == 'mitten'])
        self.assertEqual(campaign.TOTAL_MITTENS, 117)

    def test_the_map_draws_them_cleared(self):
        g = game()
        g.slot = saves.new_slot()
        g.slot['cleared'] = list(campaign.LEVELS)
        g.replace(scenes.MapScene(g))
        draws(g)

    def test_standing_still_lets_the_avalanche_catch_him(self):
        for lid in ('5-6', '2-5'):
            w = World(level_mod.load(lid))
            for _ in range(60 * 20):
                w.step(inp())
                if w.state != 'play':
                    break
            self.assertEqual(w.state, 'dying', lid)

    def test_their_checkpoints_are_about_halfway(self):
        for lid in campaign.RUNS:
            L = level_mod.load(lid)
            if L.checkpoint:
                self.assertTrue(0.35 < (L.checkpoint - L.start) / (L.flag - L.start) < 0.65, lid)

    def test_from_the_checkpoint_of_the_cave_in_he_can_run_on(self):
        for hard in (False, True):
            w = World(level_mod.load('2-5'), from_checkpoint=True, hard=hard)
            self.assertEqual((w.P.y + w.P.h, w.checkpoint_ground()), (8 * T, 8 * T))
            run(w, 60)
            self.assertEqual((w.state, w.chase.going), ('play', False), 'he has a moment to look first')
            self.assertGreater(w.P.x - w.chase.x, 150)

    def test_the_relaxed_way_it_waits_until_he_sets_off(self):
        w = World(level_mod.load('2-5'), easy=True)
        for _ in range(60 * 10):
            w.step(inp())
        self.assertEqual((w.state, w.chase.going), ('play', False))
        for _ in range(90):
            w.step(inp(right=True))
        self.assertTrue(w.chase.going)


class Punch(unittest.TestCase):
    def kinds(self, w):
        return {p.k for p in w.parts}

    def test_a_stomp_flashes_and_the_flash_fades(self):
        w = world(flat_level(rows={12: '.' * 24 + 'l'}))
        w.burst(100, 100)
        self.assertIn('hit', self.kinds(w))
        for _ in range(20):
            w.step(inp())
        self.assertNotIn('hit', self.kinds(w))

    def test_a_pound_sends_out_a_ring(self):
        w = world()
        P = stand(w, 10, 1)
        P.y -= 60
        P.on = False
        seen = set()
        w.step(inp(down=True, down_pressed=True))
        for _ in range(60):
            w.step(inp(down=True))
            seen |= self.kinds(w)
        self.assertIn('ring', seen)

    def test_the_new_marks_draw(self):
        g = game()
        g.slot = saves.new_slot()
        g.replace(scenes.PlayScene(g, flat_level()))
        w = g.scene.world
        from game.body import Body
        w.burst(60, 100)
        w.parts += [Body(80, 100, 0, 0, k='ring', t=16), Body(90, 100, 0, 0, k='streak', vx=2, t=10)]
        draws(g)


class Music(unittest.TestCase):
    def play(self, lid):
        g = game()
        g.slot = saves.new_slot()
        g.replace(scenes.PlayScene(g, level_mod.load(lid)))
        return g, g.scene, g.scene.world

    def test_a_layer_is_exactly_as_long_as_its_song(self):
        names = [f[:-9] for f in os.listdir(audio.MUSIC) if f.endswith('_beat.wav')]
        self.assertEqual(len(names), 12)
        for name in names:
            with wave.open(os.path.join(audio.MUSIC, name + '.wav')) as a, wave.open(os.path.join(audio.MUSIC, name + '_beat.wav')) as b:
                self.assertEqual(a.getparams()[:4], b.getparams()[:4], name)

    def test_the_runs_have_their_own_songs(self):
        for lid, song in (('2-5', 'chase'), ('5-5', 'ski'), ('5-6', 'chase'), ('10-4', 'cart')):
            self.assertEqual(self.play(lid)[1].song(), song)

    def test_it_builds_as_the_avalanche_comes_close_and_calms_again(self):
        g, play, w = self.play('5-6')
        self.assertEqual(play.heat(), 0)
        w.chase.going, w.chase.x = True, w.P.x - 60
        self.assertEqual(play.heat(), 1)
        w.chase.x = w.P.x - w.chase.FAR
        self.assertEqual(play.heat(), 0)

    def test_it_builds_when_a_giant_is_half_beaten(self):
        g, play, w = self.play('1-B')
        self.assertEqual(play.heat(), 0)
        w.boss.hp = w.boss.hp_max // 2
        self.assertEqual(play.heat(), 1)

    def test_it_fades_in_and_out_and_a_new_song_starts_calm(self):
        a = game().audio
        if not a.ok:
            self.skipTest('no sound here')
        a.music(None)
        a.music('ski')
        a.excite(1.0)
        self.assertTrue(0 < a.heat < 0.1)
        for _ in range(60):
            a.excite(1.0)
        self.assertEqual(a.heat, 1.0)
        for _ in range(120):
            a.excite(0.0)
        self.assertEqual(a.heat, 0.0)
        a.excite(1.0)
        a.music('cart')
        self.assertEqual(a.heat, 0.0)
        a.music('meadow')
        self.assertFalse(a.beat_ch.get_busy(), 'this song has no second layer')
