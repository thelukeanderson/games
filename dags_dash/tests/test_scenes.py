"""The game's screens, driven through the real game loop on a hidden display."""
import unittest

import pygame

from tests.helpers import T, game, past_results
from game import campaign, level as level_mod, looks, saves, scenes, story, worldmap
from game.consts import MAX_SCALE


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


def highlight(g, label):
    """Move down the open menu to the item called `label`."""
    menu = g.scene.menu
    for _ in menu.items:
        if menu.label(menu.sel).startswith(label):
            return
        press(g, 'DOWN')
    raise AssertionError(f'no {label} in this menu')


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
        press(g, 'A')                      # the normal way
        self.assertIsInstance(g.scene, story.StoryScene)
        press(g, 'B')                      # skip the story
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
        press(g, 'DOWN', frames=5)
        wait(g, 60)
        self.assertEqual(g.scene.at, '1-2')
        press(g, 'LEFT', frames=5)
        wait(g, 60)
        self.assertEqual(g.scene.at, '1-1')

    def test_b_twice_on_the_map_saves_and_returns_to_the_title(self):
        g = self.start_new()
        g.slot['lives'] = 7
        press(g, 'B')
        self.assertIsInstance(g.scene, worldmap.WholeMapScene)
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
        w.kill(False)
        wait(g, 200)
        self.assertEqual(g.slot['lives'], 2)
        self.assertIsInstance(g.scene, scenes.CardScene)
        self.assertTrue(g.scene.from_checkpoint)
        self.assertEqual(saves.load(0)['lives'], 2)

    def test_after_dying_past_the_checkpoint_dag_starts_there_big(self):
        play = self.play('1-1')
        g = self.g
        w = play.world
        w.P.x = w.L.checkpoint * T + 40
        g.step()
        w.kill(False)                        # dying leaves him small
        wait(g, 200)
        wait(g, 200)
        self.assertIsInstance(g.scene, scenes.PlayScene)
        P = g.scene.world.P
        self.assertEqual(P.size, 1)
        self.assertEqual(P.h, 21)
        self.assertEqual(g.slot['size'], 1)

    def test_dag_keeps_a_better_power_up_at_the_checkpoint_and_starts_small_without_one(self):
        from game.world import World
        L = level_mod.load('1-1')
        self.assertEqual(World(L, dict(saves.carried(saves.new_slot()), size=2), True).P.size, 2)
        self.assertEqual(World(L, saves.carried(saves.new_slot())).P.size, 0, 'from the start: small')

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
        self.assertEqual(saves.load(0)['cleared'], ['1-1'], 'saved before the card is even read')
        past_results(g)
        self.assertIsInstance(g.scene, scenes.MapScene)
        s = saves.load(0)
        self.assertEqual(s['cleared'], ['1-1'])
        self.assertEqual(s['mittens'], {'1-1': [0, 2]})
        self.assertEqual(s['best'], {'1-1': 4321})
        self.assertEqual(g.scene.popped, ['1-2', '1-3'], 'both ways on have opened')
        self.assertIsNone(g.scene.target, 'and the choice is the player\'s')
        wait(g, 2)
        draws(g)

    def test_beating_the_last_boss_shows_the_ending(self):
        self.g.slot_i, self.g.slot = 0, saves.new_slot()
        self.g.slot['cleared'] = campaign.ORDER[:-1]
        play = self.play('5-B')
        play.world.result = 'cleared'
        self.g.step()
        self.assertIsInstance(self.g.scene, story.StoryScene)
        for _ in range(60):
            if isinstance(self.g.scene, scenes.EndingScene):
                break
            draws(self.g)
            press(self.g, 'A')
            wait(self.g)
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
        highlight(g, 'BACK TO MAP')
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


    # ---- giving up on a level, and keeping progress safe
    def gain_in_level(self, play):
        w = play.world
        for _ in range(100):
            w.add_gem()                    # 100 gems: an extra life
        w.add_score(5000)
        w.set_size(2)

    def test_restarting_a_level_keeps_nothing_picked_up_in_it(self):
        play = self.play('1-1')
        g = self.g
        before = saves.carried(g.slot)
        self.gain_in_level(play)
        press(g, 'START')
        highlight(g, 'RESTART')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.CardScene)
        self.assertEqual(saves.carried(g.slot), before)

    def test_going_back_to_the_map_keeps_nothing_picked_up_in_the_level(self):
        play = self.play('1-1')
        g = self.g
        before = saves.carried(g.slot)
        self.gain_in_level(play)
        press(g, 'START')
        highlight(g, 'BACK TO MAP')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene)
        self.assertEqual(saves.carried(saves.load(0)), before)

    def test_closing_the_game_mid_level_saves_what_dag_came_in_with(self):
        play = self.play('1-1')
        g = self.g
        before = saves.carried(g.slot)
        self.gain_in_level(play)
        g.save_on_exit()
        self.assertEqual(saves.carried(saves.load(0)), before)

    def test_closing_the_game_from_options_over_the_pause_menu_too(self):
        play = self.play('1-1')
        g = self.g
        before = saves.carried(g.slot)
        self.gain_in_level(play)
        press(g, 'START')
        highlight(g, 'OPTIONS')
        press(g, 'A')                      # on top of the pause menu and the level
        self.assertIsInstance(g.scene, scenes.OptionsScene)
        g.save_on_exit()
        self.assertEqual(saves.carried(saves.load(0)), before)

    def test_closing_the_game_on_the_map_keeps_everything(self):
        g = self.start_new()
        g.slot['lives'] = 9
        g.save_on_exit()
        self.assertEqual(saves.load(0)['lives'], 9)

    def test_what_dag_gains_in_a_cleared_level_is_kept(self):
        play = self.play('1-1')
        g = self.g
        self.gain_in_level(play)
        play.world.result = 'cleared'
        g.step()
        s = saves.load(0)
        self.assertEqual((s['lives'], s['size']), (4, 2))
        self.assertGreaterEqual(s['score'], 5000)

    def test_a_failed_save_warns_instead_of_crashing(self):
        self.play('1-1')
        g = self.g
        real = saves.save

        def full_disk(i, slot):
            raise OSError(28, 'No space left on device')
        saves.save = full_disk
        try:
            g.save_slot()
        finally:
            saves.save = real
        self.assertGreater(g.save_failed, 0)
        g.draw()

    def test_losing_window_focus_pauses_the_level(self):
        import pygame
        self.play('1-1')
        g = self.g
        pygame.event.clear()
        pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        g.handle_events()
        self.assertIsInstance(g.scene, scenes.PauseScene)

    def test_options_from_the_pause_menu_come_back_to_it(self):
        self.play('1-1')
        g = self.g
        press(g, 'START')
        highlight(g, 'OPTIONS')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.OptionsScene)
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.PauseScene)

    def test_a_skips_the_level_card(self):
        g = self.start_new()
        press(g, 'A')
        wait(g, 21)
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.PlayScene)

    def test_the_first_ending_starts_the_second_round(self):
        g = self.g
        g.slot_i, g.slot = 0, saves.new_slot()
        g.slot['cleared'] = list(campaign.ORDER)
        g.slot['mittens'] = {'1-1': [0, 2]}
        g.slot['best'] = {'1-1': 900}
        g.slot['opened'] = ['3-1']
        g.slot['at'] = campaign.ORDER[-1]
        saves.record_win(g.slot)
        g.replace(scenes.EndingScene(g))
        wait(g, 121)
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene)
        s = saves.load(0)
        self.assertEqual((s['round'], s['won'], s['cleared'], s['opened'], s['at']), (2, 1, [], [], '1-1'))
        self.assertEqual(s['mittens'], {'1-1': [0, 2]}, 'mittens found stay found')
        self.assertEqual(s['best'], {'1-1': 900})

    def test_the_second_ending_goes_back_to_the_title(self):
        g = self.g
        g.slot_i, g.slot = 0, dict(saves.new_slot(), round=2)
        saves.record_win(g.slot)
        self.assertEqual(g.slot['won'], 2)
        g.replace(scenes.EndingScene(g))
        wait(g, 121)
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.TitleScene)
        self.assertEqual(g.slot['round'], 2, 'no third round')

    # ---- checkpoints are remembered in the save
    def reach_checkpoint(self, lid='1-1'):
        play = self.play(lid)
        g = self.g
        w = play.world
        w.mittens_found.add(0)
        w.add_gem()                        # picked up on the way: not saved until the level is cleared
        w.P.x = w.L.checkpoint * T + 4
        g.step()
        self.assertTrue(w.checkpoint)
        return play

    def test_reaching_the_checkpoint_saves_it_straight_away(self):
        self.reach_checkpoint()
        s = saves.load(0)
        self.assertEqual(s['checkpoints'], {'1-1': [0]})
        self.assertEqual(s['gems'], 0, 'what was picked up is not saved yet')
        self.assertGreater(self.g.saved_t, 0, 'and the game says it saved')

    def test_after_quitting_the_level_starts_again_from_its_checkpoint(self):
        self.reach_checkpoint()
        g = self.g
        g.save_on_exit()
        g.slot = saves.load(0)             # as if the game was started again
        g.replace(scenes.MapScene(g))
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.CardScene)
        self.assertTrue(g.scene.from_checkpoint)
        draws(g)
        wait(g, 131)
        w = g.scene.world
        self.assertGreater(w.P.x, w.L.checkpoint * T - T)
        self.assertIn(0, w.mittens_found, 'the mitten found before the checkpoint is still found')

    def test_restarting_the_level_forgets_its_checkpoint(self):
        self.reach_checkpoint()
        g = self.g
        press(g, 'START')
        highlight(g, 'RESTART')
        press(g, 'A')
        self.assertFalse(g.scene.from_checkpoint)
        self.assertNotIn('1-1', g.slot['checkpoints'])

    def test_clearing_the_level_forgets_its_checkpoint(self):
        play = self.reach_checkpoint()
        play.world.result = 'cleared'
        self.g.step()
        self.assertEqual(saves.load(0)['checkpoints'], {})

    def test_boss_stages_have_no_checkpoint_to_remember(self):
        self.g.slot_i, self.g.slot = 0, saves.new_slot()
        play = self.play('1-B')
        play.reached_checkpoint()
        self.assertEqual(self.g.slot['checkpoints'], {})

    # ---- music for the moment, and drawing the extras
    def test_the_music_follows_the_star_and_the_clock(self):
        play = self.play('1-2')
        g = self.g
        w = play.world
        self.assertEqual(play.song(), 'meadow')
        w.time = 101
        wait(g, 30)
        self.assertEqual(play.song(), 'meadow_fast')
        w.P.star = 100
        self.assertEqual(play.song(), 'star')
        w.P.star = 0
        self.assertEqual(play.song(), 'meadow_fast')

    def test_springs_salmon_stars_and_hats_can_all_be_drawn(self):
        play = self.play('1-2')
        g = self.g
        w = play.world
        w.P.star = 50
        s = w.springs[0]
        s.t = 7
        w.P.x = s.x - 40
        for e in w.enemies:
            if e.type == 'salmon':
                e.active, e.state, e.y, e.vy = True, 'leap', 8 * T, -2
        from game.world import Body
        w.items += [Body(w.P.x + 20, 10 * T, 14, 14, type=t, rise=0) for t in ('star', 'life')]
        for _ in range(3):
            w.cam = max(0, w.P.x - 100)
            draws(g)
            for e in w.enemies:
                e.vy = 2

    # ---- closing the game during the finish still counts the level
    def test_closing_the_game_at_the_flag_still_clears_the_level(self):
        play = self.play('1-1')
        g = self.g
        w = play.world
        w.add_gem()
        gems = g.slot['gems']
        w.P.x = w.L.flag * T + 8 - w.P.w
        w.P.y = 8 * T
        g.step()
        self.assertEqual(w.state, 'flag')
        g.save_on_exit()
        s = saves.load(0)
        self.assertIn('1-1', s['cleared'])
        self.assertEqual(s['gems'], gems)

    def test_changing_the_theme_redraws_the_little_dag_in_the_hud(self):
        g = self.g
        g.renderer.life_icon = ('old',)
        g.set_look('colorful')
        self.assertIsNone(g.renderer.life_icon)
        g.set_look('norway')

    # ---- the pause menu: Start (Enter) picks the highlighted option, as A does
    def pause_and_pick(self, label):
        self.play('1-1')
        g = self.g
        press(g, 'START')
        self.assertIsInstance(g.scene, scenes.PauseScene)
        highlight(g, label)
        press(g, 'START')
        return g

    def test_start_on_resume_resumes(self):
        self.assertIsInstance(self.pause_and_pick('RESUME').scene, scenes.PlayScene)

    def test_start_on_restart_restarts(self):
        self.assertIsInstance(self.pause_and_pick('RESTART').scene, scenes.CardScene)

    def test_start_on_back_to_map_goes_to_the_map(self):
        self.assertIsInstance(self.pause_and_pick('BACK TO MAP').scene, scenes.MapScene)

    def test_start_on_options_opens_the_options(self):
        self.assertIsInstance(self.pause_and_pick('OPTIONS').scene, scenes.OptionsScene)

    def test_quit_game_in_the_pause_menu_asks_once_more_then_closes(self):
        g = self.g
        try:
            self.play('1-1')
            g.slot['lives'] = 3
            press(g, 'START')
            pause = g.scene
            highlight(g, 'QUIT GAME')
            at = pause.menu.sel
            press(g, 'A')
            self.assertTrue(g.running, 'the first press only asks')
            self.assertTrue(pause.menu.label(at).startswith('REALLY QUIT?'))
            press(g, 'UP')
            press(g, 'DOWN')
            self.assertEqual(pause.menu.label(at), 'QUIT GAME', 'moving away takes the question back')
            press(g, 'A')
            press(g, 'A')
            self.assertFalse(g.running, 'the second press closes the game')
        finally:
            g.running = True

    def test_options_from_the_pause_menu_play_the_levels_music_to_set_it_by(self):
        g = self.pause_and_pick('OPTIONS')
        self.assertIsInstance(g.scene, scenes.OptionsScene)
        play = g.scenes[-3]
        self.assertEqual(g.audio.song, play.song(), 'there is music to hear while turning it up or down')
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.PauseScene)
        self.assertIsNone(g.audio.song, 'quiet again back in the pause menu')

    def test_options_from_the_title_keep_the_titles_music(self):
        g = self.g
        g.replace(scenes.TitleScene(g))
        g.step()
        song = g.audio.song
        g.push(scenes.OptionsScene(g))
        self.assertEqual(g.audio.song, song)
        press(g, 'B')
        self.assertEqual(g.audio.song, song)

    def test_changing_a_volume_turns_mute_off(self):
        g = self.g
        g.replace(scenes.TitleScene(g))
        g.push(scenes.OptionsScene(g))
        g.audio.toggle_mute()
        self.assertTrue(g.audio.muted)
        music = g.settings['music']
        try:
            press(g, 'LEFT' if music else 'RIGHT')
            self.assertFalse(g.audio.muted)
            self.assertAlmostEqual(g.audio.music_ch.get_volume(), g.settings['music'] / 10, delta=0.01)
        finally:
            g.audio.muted = False
            g.settings['music'] = music
            g.audio.apply_volume()

    def test_b_still_resumes_from_anywhere_in_the_pause_menu(self):
        self.play('1-1')
        g = self.g
        press(g, 'START')
        press(g, 'DOWN')
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.PlayScene)

class Options(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.g.push(scenes.TitleScene(self.g))
        highlight(self.g, 'OPTIONS')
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

    def test_the_theme_changes_straight_away_and_is_saved(self):
        from game import settings
        from game.looks import UI
        g = self.g
        for _ in range(3):
            press(g, 'DOWN')
        self.assertTrue(g.scene.menu.label(3).startswith('THEME'))
        hero = g.assets.sprite('hero_small_stand')
        press(g, 'RIGHT')
        self.assertEqual(g.settings['theme'], 'colorful')
        self.assertEqual((UI.name, g.assets.look), ('colorful', 'colorful'))
        self.assertIsNot(g.assets.sprite('hero_small_stand'), hero, "Dag's art was swapped")
        draws(g)
        press(g, 'A')
        self.assertEqual(g.settings['theme'], 'dark')
        draws(g)
        press(g, 'LEFT')
        press(g, 'LEFT')
        self.assertEqual(g.settings['theme'], 'norway')
        press(g, 'LEFT')
        press(g, 'B')
        self.assertEqual(settings.load()['theme'], 'dark')

    def test_every_theme_can_draw_every_world(self):
        g = self.g
        for look in looks.LOOKS:
            g.set_look(look)
            for lid in ('1-1', '2-1', '3-1', '4-1', '5-B'):
                g.slot_i, g.slot = 0, saves.new_slot()
                g.replace(scenes.PlayScene(g, level_mod.load(lid)))
                g.scene.world.checkpoint = True
                g.scene.draw(g.screen)
        g.set_look('norway')

    def test_a_turns_volumes_and_detail_up_and_wraps_round(self):
        g = self.g
        s = g.settings
        s['music'], s['sfx'], s['scale'] = 9, 3, MAX_SCALE
        press(g, 'A')
        self.assertEqual(s['music'], 10)
        press(g, 'START')                    # Enter works the same as A
        self.assertEqual(s['music'], 0, 'from full it wraps round to silent')
        press(g, 'DOWN')
        press(g, 'A')
        self.assertEqual(s['sfx'], 4)
        for _ in range(3):
            press(g, 'DOWN')
        self.assertTrue(g.scene.menu.label(4).startswith('DETAIL'))
        press(g, 'A')
        self.assertEqual(s['scale'], 1, 'detail wraps from the highest to 1')
        press(g, 'A')
        self.assertEqual(s['scale'], 2)
        s['music'], s['sfx'], s['scale'] = 7, 8, 3

    def test_controller_setup_learns_a_b_and_no_start(self):
        g = self.g
        g.controls.joysticks[99] = type('Pad', (), {'get_name': lambda self: 'Test Pad'})()
        try:
            highlight(g, 'SET UP CONTROLLER')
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
    def test_a_sprite_drawn_faded_keeps_its_see_through_edges_afterwards(self):
        # the HUD draws mitten frame 0 faded; the mitten in the level must not then show a box
        g = game()
        r = g.renderer
        img, ax, ay = g.assets.sprite('mitten').get(0)
        corner = img.get_at((0, 0))
        self.assertEqual(corner.a, 0, 'the art has a see-through corner')
        surf = pygame.Surface(g.screen.get_size())
        for alpha in (140, None):
            surf.fill((10, 200, 30))
            r.sprite(surf, 'mitten', 0, 40, 40, alpha=alpha)
        x, y = round(40 * r.R - ax), round(40 * r.R - ay)
        self.assertEqual(tuple(surf.get_at((x, y)))[:3], (10, 200, 30))

    def test_every_level_draws_while_playing(self):
        g = game()
        g.slot_i, g.slot = None, saves.new_slot()
        for lid in campaign.LEVELS:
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
        for lid in campaign.GIANTS:
            g.replace(scenes.PlayScene(g, level_mod.load(lid)))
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
                     scenes.GameOverScene, scenes.EndingScene, scenes.SoriaScene,
                     lambda g: scenes.StabburScene(g, '1-H'), lambda g: scenes.CardScene(g, '3-B')):
            g.replace(make(g))
            wait(g, 3)
            draws(g)

    def test_the_map_draws_with_everything_open(self):
        g = game()
        g.slot_i, g.slot = None, saves.new_slot()
        g.slot['cleared'] = list(campaign.LEVELS)
        g.slot['opened'] = list(campaign.SECRETS)
        g.slot['mittens'] = {lid: [0, 1, 2] for lid in campaign.LEVELS}
        g.replace(scenes.MapScene(g))
        for lid in campaign.LEVELS:
            g.scene.place(lid)
            draws(g)


    def test_everything_that_can_be_on_screen_draws(self):
        """Every enemy state, item, snowball, effect and size of Dag, so a misspelt sprite
        name fails here rather than in the middle of a game."""
        from game.world import Body
        g = game()
        g.slot_i, g.slot = None, saves.new_slot()
        for lid in ('1-1', '2-1'):          # 2-1 is dark
            g.replace(scenes.PlayScene(g, level_mod.load(lid)))
            w = g.scene.world
            w.cam = 0
            y = 13 * T - 14
            w.enemies = []
            for i, (kind, state) in enumerate((('lemming', 'walk'), ('lemming', 'flat'), ('lemming', 'flip'),
                                               ('snail', 'walk'), ('snail', 'shell'), ('snail', 'kicked'),
                                               ('hedgehog', 'walk'), ('hedgehog', 'flip'))):
                w.enemies.append(Body(20 + i * 30, y, 14, 14, type=kind, state=state, vx=-0.5, active=True, t=50,
                                      grace=0, chain=0))
            w.items = [Body(40, 100, 14, 14, type='berry', rise=0), Body(80, 100, 14, 14, type='crystal', rise=0),
                       Body(120, 100, 14, 14, type='berry', rise=8)]
            w.snowballs = [Body(60, 150, 6, 6, t=3, bounces=0, vx=3.4), Body(90, 150, 6, 6, t=3, bounces=0, vx=-3.4)]
            w.parts = [Body(100, 80, 0, 0, k=k, t=10, vx=1, vy=0, text='200') for k in ('debris', 'gem', 'puff', 'sparkle', 'txt')]
            w.shake = 10
            for size in (0, 1, 2):
                w.set_size(size)
                for state in ('play', 'dying', 'flag'):
                    w.state = state
                    w.P.on = state == 'play'
                    w.P.vx = 1 if size else 0
                    draws(g)

if __name__ == '__main__':
    unittest.main()
