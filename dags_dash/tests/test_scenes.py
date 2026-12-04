"""The game's screens, driven through the real game loop on a hidden display."""
import unittest

from tests.helpers import T, game
from game import campaign, level as level_mod, saves, scenes


def press(g, *actions, frames=1):
    """Press actions for one frame (held for `frames`), then let go."""
    c = g.controls
    for a in actions:
        if not c.held(a):
            c.pressed.add(a)
        c.sources['keys'].add(a)
    for _ in range(frames):
        g.step()
    for a in actions:
        c.sources['keys'].discard(a)


def wait(g, n=1):
    for _ in range(n):
        g.step()


def draws(g):
    g.scene.draw(g.screen)


class Flow(unittest.TestCase):
    def setUp(self):
        for i in range(saves.SLOTS):
            saves.delete(i)
        self.g = game()

    def start_new(self):
        g = self.g
        g.push(scenes.TitleScene(g))
        press(g, 'A')                      # PLAY
        self.assertIsInstance(g.scene, scenes.SlotScene)
        press(g, 'A')                      # empty slot 1: new game
        self.assertIsInstance(g.scene, scenes.MapScene)
        return g

    def test_play_on_the_title_leads_to_a_new_game_on_the_map(self):
        g = self.start_new()
        self.assertEqual(g.slot_i, 0)
        self.assertEqual(g.slot['at'], '1-1')
        self.assertIsNotNone(saves.load(0), 'a new game is saved straight away')

    def test_quit_on_the_title_stops_the_game(self):
        g = self.g
        g.push(scenes.TitleScene(g))
        press(g, 'UP')
        press(g, 'A')
        self.assertFalse(g.running)
        g.running = True

    def test_a_on_the_map_shows_the_card_then_plays_the_level(self):
        g = self.start_new()
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.CardScene)
        draws(g)
        wait(g, 131)
        self.assertIsInstance(g.scene, scenes.PlayScene)
        self.assertEqual(g.scene.L.id, '1-1')

    def test_dag_cannot_walk_to_a_locked_level(self):
        g = self.start_new()
        press(g, 'RIGHT', frames=60)
        self.assertEqual(g.scene.at, '1-1')

    def test_dag_walks_to_an_open_level_and_back(self):
        g = self.start_new()
        g.slot['cleared'] = ['1-1']
        press(g, 'RIGHT', frames=80)
        self.assertEqual(g.scene.at, '1-2')
        press(g, 'LEFT', frames=80)
        self.assertEqual(g.scene.at, '1-1')

    def test_b_on_the_map_saves_and_returns_to_the_title(self):
        g = self.start_new()
        g.slot['lives'] = 7
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.TitleScene)
        self.assertEqual(saves.load(0)['lives'], 7)

    def play(self, lid):
        g = self.g
        if g.slot is None:
            g.slot_i, g.slot = 0, saves.new_slot()
        g.replace(scenes.PlayScene(g, level_mod.load(lid)))
        return g.scene

    def test_dying_costs_a_life_and_restarts_from_the_checkpoint(self):
        play = self.play('1-1')
        g = self.g
        w = play.world
        w.P.x = w.L.checkpoint * T + 40
        g.step()
        self.assertTrue(w.checkpoint)
        w.hurt()
        wait(g, 200)
        self.assertEqual(g.slot['lives'], 2)
        self.assertIsInstance(g.scene, scenes.CardScene)
        self.assertTrue(g.scene.from_checkpoint)
        self.assertEqual(saves.load(0)['lives'], 2)

    def test_mittens_found_before_dying_are_kept_for_the_retry(self):
        play = self.play('1-1')
        g = self.g
        play.world.mittens_found.add(1)
        play.world.hurt()
        wait(g, 200)
        wait(g, 120)
        self.assertIn(1, g.scene.world.mittens_found)

    def test_losing_the_last_life_is_game_over_but_progress_stays(self):
        self.g.slot_i, self.g.slot = 0, saves.new_slot()
        self.g.slot['cleared'] = ['1-1']
        self.g.slot['lives'] = 1
        play = self.play('1-2')
        g = self.g
        play.world.hurt()
        wait(g, 200)
        self.assertIsInstance(g.scene, scenes.GameOverScene)
        draws(g)
        wait(g, 41)
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene)
        self.assertEqual(g.slot['lives'], 3)
        self.assertEqual(g.slot['cleared'], ['1-1'])

    def test_clearing_a_level_saves_it_and_opens_the_next(self):
        play = self.play('1-1')
        g = self.g
        play.world.mittens_found.update({0, 2})
        play.world.level_score = 4321
        play.world.result = 'cleared'
        g.step()
        self.assertIsInstance(g.scene, scenes.MapScene)
        s = saves.load(0)
        self.assertEqual(s['cleared'], ['1-1'])
        self.assertEqual(s['mittens'], {'1-1': [0, 2]})
        self.assertEqual(s['best'], {'1-1': 4321})
        self.assertEqual(g.scene.target, '1-2', 'Dag walks on to the level that just opened')

    def test_beating_the_last_boss_shows_the_ending(self):
        self.g.slot_i, self.g.slot = 0, saves.new_slot()
        self.g.slot['cleared'] = campaign.ORDER[:-1]
        play = self.play('5-B')
        play.world.result = 'cleared'
        self.g.step()
        self.assertIsInstance(self.g.scene, scenes.EndingScene)
        draws(self.g)

    def test_pausing_and_going_back_to_the_map(self):
        play = self.play('1-1')
        g = self.g
        press(g, 'START')
        self.assertIsInstance(g.scene, scenes.PauseScene)
        draws(g)
        frame = play.world.frame
        wait(g, 10)
        self.assertEqual(play.world.frame, frame, 'the level is frozen while paused')
        press(g, 'DOWN')
        press(g, 'DOWN')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene)

    def test_start_resumes_from_pause(self):
        self.play('1-1')
        g = self.g
        press(g, 'START')
        press(g, 'START')
        self.assertIsInstance(g.scene, scenes.PlayScene)

    def test_a_used_slot_can_be_deleted_after_confirming(self):
        s = saves.new_slot()
        saves.save(1, s)
        g = self.g
        g.push(scenes.SlotScene(g))
        press(g, 'DOWN')
        press(g, 'A')
        press(g, 'RIGHT')
        press(g, 'A')                      # DELETE
        draws(g)
        press(g, 'A')                      # "keep it" is the default
        self.assertIsNotNone(saves.load(1))
        press(g, 'A')
        press(g, 'RIGHT')
        press(g, 'A')
        press(g, 'RIGHT')
        press(g, 'A')                      # yes, delete
        self.assertIsNone(saves.load(1))


class Options(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.g.push(scenes.TitleScene(self.g))
        press(self.g, 'DOWN')
        press(self.g, 'A')

    def test_options_change_the_volume_and_are_saved(self):
        g = self.g
        self.assertIsInstance(g.scene, scenes.OptionsScene)
        before = g.settings['music']
        press(g, 'LEFT')
        self.assertEqual(g.settings['music'], before - 1)
        press(g, 'B')
        from game import settings
        self.assertEqual(settings.load()['music'], before - 1)
        self.assertIsInstance(g.scene, scenes.TitleScene)

    def test_controller_setup_learns_a_b_and_no_start(self):
        g = self.g
        g.controls.joysticks[99] = type('Pad', (), {'get_name': lambda self: 'Test Pad'})()
        try:
            for _ in range(4):
                press(g, 'DOWN')
            press(g, 'A')
            self.assertIsInstance(g.scene, scenes.PadScene)
            draws(g)
            for b in (3, 4, 3):            # A, B, then A again for "no Start button"
                g.controls.captured = b
                g.step()
            self.assertEqual(g.settings['pad'], {'A': 3, 'B': 4, 'START': None, 'SELECT': None})
            self.assertFalse(g.controls.capture)
        finally:
            del g.controls.joysticks[99]
            g.settings['pad'] = {'A': 1, 'B': 2, 'START': 9, 'SELECT': 8}


class Drawing(unittest.TestCase):
    def test_every_level_draws_while_playing(self):
        g = game()
        g.slot_i, g.slot = None, saves.new_slot()
        for lid in campaign.ORDER:
            g.replace(scenes.PlayScene(g, level_mod.load(lid)))
            w = g.scene.world
            for x in range(0, w.L.len * T, 160):
                w.P.x = x
                w.cam = min(max(0, x - 130), w.max_cam())
                w.step(g.controls.for_world())
                draws(g)

    def test_every_boss_draws_in_every_state(self):
        g = game()
        g.slot_i, g.slot = None, saves.new_slot()
        for w_ in campaign.WORLDS:
            g.replace(scenes.PlayScene(g, level_mod.load(w_.boss)))
            w = g.scene.world
            w.cam = w.L.arena * T
            b = w.boss
            for state in ('wait', 'intro', 'walk', 'windup', 'charge', 'dazed', 'under', 'rumble', 'up', 'throw', 'rest',
                          'sink', 'hover', 'aim', 'swoop', 'landed', 'rise', 'raise', 'air', 'pound', 'defeated'):
                b.state = state
                draws(g)

    def test_every_screen_draws(self):
        g = game()
        g.slot_i, g.slot = None, saves.new_slot()
        for make in (scenes.TitleScene, scenes.SlotScene, scenes.MapScene, scenes.OptionsScene, scenes.PadScene,
                     scenes.GameOverScene, scenes.EndingScene, lambda g: scenes.CardScene(g, '3-B')):
            g.replace(make(g))
            wait(g, 3)
            draws(g)

    def test_the_map_draws_with_everything_open(self):
        g = game()
        g.slot_i, g.slot = None, saves.new_slot()
        g.slot['cleared'] = list(campaign.ORDER)
        g.replace(scenes.MapScene(g))
        for lid in campaign.ORDER:
            g.scene.at = lid
            g.scene.x, g.scene.y = scenes.node_pos(lid)
            g.scene.cam = g.scene.cam_for(g.scene.x)
            draws(g)


if __name__ == '__main__':
    unittest.main()
