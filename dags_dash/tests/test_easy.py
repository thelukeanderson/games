"""The relaxed way to play: choosing it, what it changes, the helping hand, and going past a level."""
import unittest

from tests.helpers import flat_level, game, inp, run, world
from tests.test_bosses import enter_arena
from tests.test_scenes import draws, highlight, press, wait
from game import campaign, level as level_mod, saves, scenes, story, trialrun
from game.world import World


class Rules(unittest.TestCase):
    def test_there_is_no_clock(self):
        w = world(easy=True)
        run(w, 24 * 8)
        self.assertEqual(w.time, 300)
        w = world(flat_level(time=5), easy=True)
        run(w, 24 * 8)
        self.assertEqual(w.state, 'play')
        w = world(flat_level(time=5))
        run(w, 24 * 8)
        self.assertEqual(w.state, 'dying', 'the normal way there is one')

    def test_so_it_pays_nothing_at_the_flag(self):
        for easy in (False, True):
            w = world(easy=easy)
            w.P.y = 100             # up the pole, not inside the stone it stands on
            w.start_flag()
            at_flag = w.run['score']
            for _ in range(2000):
                w.step(inp())
                if w.result:
                    break
            self.assertEqual(w.result, 'cleared')
            self.assertEqual(w.run['score'] > at_flag, not easy)

    def test_giants_are_a_quarter_slower(self):
        def walked(easy):
            w = enter_arena('4-B')
            w.easy = easy
            for _ in range(160):
                w.P.inv = 999
                w.step(inp())
            return w.boss.anim, w.boss.t, w.boss.state
        self.assertNotEqual(walked(True)[1:], walked(False)[1:])
        w = World(level_mod.load('4-B'), easy=True)
        slow = 0
        for w.frame in range(400):
            slow += w.slow
        self.assertEqual(slow, 100)

    def test_a_save_remembers_it_and_old_saves_are_normal(self):
        s = saves.tidy(saves.new_slot(easy=True))
        self.assertEqual((s['easy'], s['lives']), (True, 5))
        old = saves.new_slot()
        for k in ('easy', 'falls', 'skipped', 'journey', 'told', 'outfit', 'wardrobe'):
            del old[k]
        s = saves.tidy(old)
        self.assertEqual((s['easy'], s['falls'], s['skipped'], s['journey'], s['told'], s['outfit'], s['wardrobe']),
                         (False, {}, [], [], [], '', 1))
        odd = saves.tidy(dict(old, easy='yes', falls={'1-1': 2, 'x': 3, '1-2': -1, '1-3': 'a'}, skipped=['1-1', 3],
                              journey=[1, '9-9', None], told='1-B', outfit='crown', wardrobe=99))
        self.assertEqual((odd['easy'], odd['falls'], odd['skipped'], odd['journey'], odd['told'], odd['outfit'], odd['wardrobe']),
                         (False, {'1-1': 2}, [], [], [], '', 7))

    def test_a_game_over_gives_five_lives_back(self):
        for easy, lives in ((False, 3), (True, 5)):
            s = saves.new_slot(easy)
            s['lives'] = 0
            saves.game_over(s)
            self.assertEqual(s['lives'], lives)


class Skipping(unittest.TestCase):
    def slot(self, **kw):
        return dict(saves.new_slot(easy=True), **kw)

    def test_it_opens_the_road_and_wins_nothing(self):
        s = self.slot(falls={'1-1': 5}, checkpoints={'1-1': []})
        self.assertTrue(saves.skip(s, '1-1'))
        self.assertTrue(campaign.is_open(s, '1-2'))
        self.assertEqual((s['mittens'], s['best'], s['journey'], s['falls'], s['checkpoints']), ({}, {}, [], {}, {}))
        self.assertEqual(saves.tidy(s)['skipped'], ['1-1'])
        self.assertFalse(trialrun.can_race(s, '1-1'))
        self.assertNotEqual(campaign.suggest(s, '1-1')[0], '1-1')

    def test_beating_it_later_makes_it_whole(self):
        s = self.slot()
        saves.skip(s, '1-1')
        self.assertTrue(saves.record_clear(s, '1-1', 100, [0]), 'it counts as a first time')
        self.assertEqual((s['skipped'], s['cleared'], s['journey']), ([], ['1-1'], ['1-1']))
        self.assertTrue(trialrun.can_race(s, '1-1'))

    def test_not_the_king_not_twice_and_not_the_normal_way(self):
        s = self.slot()
        self.assertFalse(saves.skip(s, campaign.KING))
        self.assertTrue(saves.skip(s, '1-1'))
        self.assertFalse(saves.skip(s, '1-1'))
        self.assertEqual(s['skipped'], ['1-1'])
        self.assertFalse(saves.skip(saves.new_slot(), '1-1'))

    def test_skipping_the_golden_castle_gives_no_gift(self):
        s = self.slot()
        saves.skip(s, '6-3')
        self.assertFalse(s['blessed'])

    def test_a_hidden_level_still_leads_on(self):
        s = self.slot()
        saves.skip(s, '1-S')
        self.assertTrue(campaign.is_open(s, campaign.SECRETS['1-S'].opens))

    def test_round_two_starts_clean(self):
        s = self.slot(falls={'2-1': 3})
        saves.skip(s, '1-1')
        saves.start_round_two(s)
        self.assertEqual((s['skipped'], s['falls'], s['journey'], s['easy']), ([], {}, [], True))


class OnScreen(unittest.TestCase):
    def setUp(self):
        for i in range(saves.SLOTS):
            saves.delete(i)
        self.g = game()

    def die(self):
        p = scenes.PlayScene(self.g, level_mod.load('1-2'))
        self.g.replace(p)
        p.world.result = 'died'
        wait(self.g, 1)

    def on(self, **kw):
        self.g.slot = dict(saves.new_slot(), cleared=['1-1'], at='1-2', **kw)

    def test_a_new_game_asks_which_way_to_play(self):
        g = self.g
        g.push(scenes.SlotScene(g))
        press(g, 'A')
        draws(g)
        press(g, 'RIGHT')
        draws(g)
        press(g, 'A')
        self.assertIsInstance(g.scene, story.StoryScene)
        self.assertTrue(saves.load(0)['easy'])
        g.replace(scenes.SlotScene(g))
        draws(g)
        press(g, 'DOWN')
        press(g, 'A')
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.SlotScene, 'B goes back without starting anything')
        self.assertIsNone(saves.load(1))

    def test_after_five_falls_it_offers_the_relaxed_way(self):
        g = self.g
        self.on(lives=9)
        for n in range(5):
            self.assertNotIsInstance(g.scenes and g.scene, scenes.HelpScene)
            self.die()
        self.assertIsInstance(g.scene, scenes.HelpScene)
        draws(g)
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.HelpScene, 'a button still being hammered chooses nothing')
        wait(g, 25)
        highlight(g, 'PLAY RELAXED')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.CardScene)
        self.assertEqual((g.slot['easy'], g.slot['lives']), (True, 5))

    def test_keep_trying_changes_nothing_and_asks_again_much_later(self):
        g = self.g
        self.on(lives=20)
        for _ in range(5):
            self.die()
        wait(g, 25)
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.CardScene)
        self.assertFalse(g.slot['easy'])
        for _ in range(4):
            self.die()
            self.assertIsInstance(g.scene, scenes.CardScene)
        self.die()
        self.assertIsInstance(g.scene, scenes.HelpScene)

    def test_the_relaxed_way_offers_a_road_past_it(self):
        g = self.g
        self.on(lives=9, easy=True, falls={'1-2': 4})
        self.die()
        wait(g, 25)
        draws(g)
        highlight(g, 'GO PAST IT')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene)
        self.assertEqual(g.slot['skipped'], ['1-2'])
        draws(g)

    def test_the_offer_also_comes_after_a_game_over(self):
        g = self.g
        self.on(lives=1, falls={'1-2': 4})
        self.die()
        self.assertIsInstance(g.scene, scenes.GameOverScene)
        wait(g, 45)
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.HelpScene)
        wait(g, 25)
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.MapScene)

    def test_nobody_is_offered_a_way_past_the_king(self):
        s = dict(saves.new_slot(easy=True), falls={campaign.KING: 4})
        self.assertFalse(saves.fell(s, campaign.KING))

    def test_options_changes_it_from_the_pause_menu_only(self):
        g = self.g
        self.on()
        g.replace(scenes.OptionsScene(g))
        self.assertEqual(len(g.scene.menu.items), 8, 'no save is being played here')
        g.replace(scenes.PlayScene(g, level_mod.load('1-2')))
        wait(g, 3)
        press(g, 'START')
        highlight(g, 'OPTIONS')
        press(g, 'A')
        highlight(g, 'DIFFICULTY')
        press(g, 'RIGHT')
        self.assertTrue(g.slot['easy'])
        self.assertIn('next try', g.scene.menu.label(6))
        draws(g)
        press(g, 'A')
        self.assertFalse(g.slot['easy'])
        self.assertEqual(g.slot['lives'], 3, 'switching to and fro earns no lives')
        highlight(g, 'SET UP CONTROLLER')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.PadScene)
        g.pop()
        highlight(g, 'BACK')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.PauseScene)

    def test_a_time_trial_is_the_same_for_everybody(self):
        g = self.g
        self.on(easy=True)
        g.replace(trialrun.TrialScene(g, level_mod.load('1-1')))
        self.assertFalse(g.scene.world.easy)
