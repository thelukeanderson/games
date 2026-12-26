"""The ways through the screens that nobody takes in the other tests: backing out, the second round,
the last pages, closing the game at the wrong moment, and a pad being set up."""
import random
import unittest
from unittest import mock

from tests.helpers import T, flat_level, game, pygame
from tests.test_scenes import draws, highlight, press, wait
from game import biathlon, campaign, curling, jumping, level as level_mod, saves, scenes, settings, trialrun, trials, village, wintergames, worldmap


class Base(unittest.TestCase):
    def setUp(self):
        for i in range(saves.SLOTS):
            saves.delete(i)
        self.g = game()
        self.g.slot = saves.new_slot()
        self.addCleanup(self.tidy)

    def tidy(self):
        g = self.g
        g.controls.joysticks.clear()
        g.controls.capture, g.running = False, True
        g.scenes = []

    def words(self, f=None):
        """Everything written on the screen when it is drawn."""
        said = []
        r = self.g.renderer
        real = r.text

        def text(surf, s, *a, **kw):
            said.append(s)
            return real(surf, s, *a, **kw)
        with mock.patch.object(r, 'text', text):
            (f or (lambda: draws(self.g)))()
        return ' | '.join(said)


class Slots(Base):
    def test_an_old_game_is_played_on(self):
        g = self.g
        s = saves.new_slot()
        s.update(lives=7, won=True, round=2, cleared=['1-1'], easy=True)
        saves.save(0, s)
        g.push(scenes.SlotScene(g))
        said = self.words()
        for w in ('ROUND 2', 'RELAXED', 'LIVES 7'):
            self.assertIn(w, said)
        press(g, 'A')
        self.assertIn('DELETE', self.words())
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene)
        self.assertEqual((g.slot_i, g.slot['lives']), (0, 7))

    def test_b_backs_out_a_step_at_a_time(self):
        g = self.g
        g.push(scenes.TitleScene(g))
        g.push(scenes.SlotScene(g))
        press(g, 'A')
        press(g, 'B')
        self.assertEqual(g.scene.mode, 'pick')
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.TitleScene)

    def test_deleting_asks_first_and_can_be_thought_better_of(self):
        g = self.g
        saves.save(0, saves.new_slot())
        g.push(scenes.SlotScene(g))
        press(g, 'A')
        press(g, 'RIGHT')
        press(g, 'A')
        self.assertIn('KEEP IT', self.words())
        press(g, 'A')
        self.assertIsNotNone(saves.load(0))
        press(g, 'A')
        press(g, 'RIGHT')
        press(g, 'A')
        press(g, 'RIGHT')
        press(g, 'A')
        self.assertIsNone(saves.load(0))


class Storehouse(Base):
    def open(self):
        g = self.g
        g.push(scenes.StabburScene(g, next(iter(campaign.HOUSES)), random.Random(4)))
        return g.scene

    def test_the_barrels_slide_past_each_other_and_the_prize_follows_its_barrel(self):
        g, s = self.g, self.open()
        while s.mode == 'look':
            wait(g)
        moved = set()
        while s.mode == 'shuffle':
            wait(g)
            draws(g)
            moved |= {round(s.barrel_pos(i)[0]) for i in range(3)}
        self.assertGreater(len(moved), 20)
        self.assertEqual(sorted(s.spots), [0, 1, 2])
        self.assertEqual([s.barrel_pos(i)[0] for i in range(3)], [s.XS[p] for p in s.spots])
        self.assertIn('Which one?', self.words())
        press(g, 'LEFT')
        press(g, 'LEFT')
        self.assertEqual(s.sel, 0)
        want = s.prizes[s.spots.index(0)]
        press(g, 'A')
        self.assertEqual(s.got, want)
        self.assertIn(s.NAMES[want], self.words())
        wait(g, 51)
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene)
        self.assertIn(s.house, g.slot['houses'])

    def test_every_prize_can_be_won_and_named(self):
        g = self.g
        for prize in saves.PRIZES:
            g.slot = saves.new_slot()
            s = self.open()
            s.prizes = [prize] * 3
            draws(g)
            s.mode, s.moving = 'pick', None
            press(g, 'A')
            self.assertIn(s.NAMES[prize], self.words())

    def test_leaving_before_picking_takes_nothing(self):
        g, s = self.g, self.open()
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.MapScene)
        self.assertEqual(g.slot['houses'], [])


class Cards(Base):
    def card(self, lid, **kw):
        self.g.replace(scenes.CardScene(self.g, lid, **kw))
        with mock.patch.object(scenes, 'mitten_row') as row:
            return self.words(), row.called

    def test_a_run_shows_no_mittens_since_it_has_none(self):
        self.assertEqual([self.card(lid)[1] for lid in ('1-1', '5-5', '2-5')], [True, False, False])

    def test_the_second_round_and_the_checkpoint_are_told(self):
        self.g.slot['round'] = 2
        said, _ = self.card('1-2', from_checkpoint=True)
        self.assertIn('ROUND 2', said)
        self.assertIn('FROM THE CHECKPOINT', said)
        self.assertIn('BOSS', self.card('1-B')[0])


class Playing(Base):
    def play(self, lid='1-1', **kw):
        g = self.g
        g.slot_i = None
        g.replace(scenes.PlayScene(g, level_mod.load(lid), **kw))
        return g.scene, g.scene.world

    def test_closing_the_game_counts_what_is_already_done(self):
        for result, check in (('cleared', lambda s: '1-1' in s['cleared']), ('warp', lambda s: '2-1' in s['opened'] or s['at'] != '1-1'),
                              (None, lambda s: s['gems'] == 0)):
            self.g.slot = saves.new_slot()
            lid = next(iter(campaign.TUNNELS)) if result == 'warp' else '1-1'
            play, w = self.play(lid)
            w.run['gems'] = 33
            w.result = result
            play.quitting()
            self.assertTrue(check(self.g.slot), (result, self.g.slot['opened'], self.g.slot['gems']))

    def test_closing_after_the_kings_fall_is_a_win(self):
        play, w = self.play(campaign.KING)
        w.result = 'cleared'
        play.quitting()
        self.assertTrue(self.g.slot['won'])

    def test_closing_at_a_secret_flag_opens_its_level(self):
        lid, sec = next(iter(campaign.SECRETS.items()))
        play, w = self.play(sec.parent)
        w.result = 'secret'
        play.quitting()
        self.assertTrue(campaign.is_open(self.g.slot, lid))

    def test_losing_the_window_pauses_only_a_level_under_way(self):
        play, w = self.play()
        play.focus_lost()
        self.assertIsInstance(self.g.scene, scenes.PauseScene)
        self.g.pop()
        w.state = 'dying'
        play.focus_lost()
        self.assertIs(self.g.scene, play)

    def test_the_song_follows_the_moment(self):
        play, w = self.play()
        self.assertEqual(play.song(), 'meadow')
        w.hurry = True
        self.assertEqual(play.song(), 'meadow_fast')
        w.switch_t = 9
        self.assertEqual(play.song(), 'switch')
        w.P.star = 9
        self.assertEqual(play.song(), 'star')

    def test_a_beaten_giant_is_cheered(self):
        play, w = self.play('1-B')
        w.state, w.won_t = 'won', 200
        self.assertNotIn('DEFEATED', self.words())
        w.won_t = 100
        self.assertIn('BOSS DEFEATED!', self.words())

    def test_the_pause_menu_speaks_of_the_second_round_and_the_pad(self):
        g = self.g
        g.slot['round'] = 2
        play, w = self.play()
        press(g, 'START')
        said = self.words()
        self.assertIn('ROUND 2', said)
        self.assertIn('ARROWS MOVE', said)
        pad = mock.Mock()
        pad.get_name.return_value = 'USB GAMEPAD'
        g.controls.joysticks[1] = pad
        self.assertIn('D-PAD MOVE', self.words())

    def test_an_empty_lunchbox_stays_paused(self):
        g = self.g
        self.play()
        press(g, 'START')
        highlight(g, 'OPEN LUNCHBOX')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.PauseScene)


class Options(Base):
    def test_fullscreen_is_switched_from_the_menu(self):
        g = self.g
        g.replace(scenes.TitleScene(g))
        g.push(scenes.OptionsScene(g))
        highlight(g, 'FULLSCREEN')
        with mock.patch.object(g, 'toggle_fullscreen') as full:
            press(g, 'A')
            wait(g, 2)
            press(g, 'RIGHT')
        self.assertEqual(full.call_count, 2)

    def pad(self):
        g = self.g
        old = dict(g.settings['pad'])
        self.addCleanup(g.settings['pad'].update, old)
        g.replace(scenes.TitleScene(g))
        pad = mock.Mock()
        pad.get_name.return_value = 'USB GAMEPAD'
        g.controls.joysticks[1] = pad
        g.push(scenes.PadScene(g))
        return g

    def button(self, b):
        pygame.event.clear()
        self.g.controls.handle(pygame.event.Event(pygame.JOYBUTTONDOWN, button=b, instance_id=1))
        wait(self.g)

    def test_a_pad_is_learnt_button_by_button(self):
        g = self.pad()
        with mock.patch.object(settings, 'save'):
            self.assertIn('PRESS  A', self.words())
            self.button(5)
            self.button(5)                      # the same one again is not B
            self.assertIn('PRESS  B', self.words())
            self.button(6)
            self.assertIn('No Start button?', self.words())
            self.button(7)
        self.assertIsInstance(g.scene, scenes.TitleScene)
        self.assertEqual([g.settings['pad'][k] for k in ('A', 'B', 'START', 'SELECT')], [5, 6, 7, None])
        self.assertFalse(g.controls.capture)

    def test_a_pad_without_start_says_a_again(self):
        g = self.pad()
        with mock.patch.object(settings, 'save'):
            for b in (5, 6, 5):
                self.button(b)
        self.assertIsNone(g.settings['pad']['START'])

    def test_escape_leaves_the_pad_as_it_was(self):
        g = self.pad()
        was = dict(g.settings['pad'])
        self.button(5)
        press(g, 'BACK')
        self.assertIsInstance(g.scene, scenes.TitleScene)
        self.assertEqual(g.settings['pad'], was)

    def test_with_no_pad_there_is_only_the_way_back(self):
        g = self.g
        g.replace(scenes.TitleScene(g))
        g.push(scenes.PadScene(g))
        self.assertIn('No controller found', self.words())
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.TitleScene)


class LastPages(Base):
    def at(self, scene, t):
        self.g.replace(scene)
        self.g.frame, scene.t = 60, t
        return self.words()

    def test_soria_moria_waits_a_moment_then_goes_back_to_the_map(self):
        g = self.g
        s = scenes.SoriaScene(g)
        self.assertNotIn('PRESS A', self.at(s, 10))
        press(g, 'A')
        self.assertIs(g.scene, s)
        self.assertIn('PRESS A', self.at(s, 100))
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene)

    def test_after_the_first_round_comes_the_second_and_after_that_the_title(self):
        g = self.g
        self.assertIn('A HARDER ROUND', self.at(scenes.EndingScene(g), 130))
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.MapScene)
        self.assertEqual(g.slot['round'], 2)
        self.assertIn('BOTH ROUNDS DONE', self.at(scenes.EndingScene(g), 130))
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.TitleScene)


class Map(Base):
    def test_what_it_says_about_each_kind_of_place(self):
        g = self.g
        house = next(iter(campaign.HOUSES))
        g.slot.update(cleared=list(campaign.LEVELS), times={'1-1': 1871}, round=2, skipped=['1-2'])
        for at, words in (('1-1', ('0:31.18', 'ROUND 2')), (house, ('PICK A BARREL',)), ('1-2', ('SKIPPED',)), ('1-V', ('STOLEN',)), (campaign.CABIN, ("TODAY'S THREE",))):
            g.slot['at'] = at
            g.replace(scenes.MapScene(g))
            said = self.words()
            for w in words:
                self.assertIn(w, said, at)
        g.slot.update(at=house, houses=[house], medals={'1-V': 2})
        g.replace(scenes.MapScene(g))
        self.assertIn('ALREADY VISITED', self.words())

    def test_a_village_in_need_is_mentioned_beside_its_giant(self):
        g = self.g
        g.slot.update(cleared=['1-1', '1-2', '1-3', '1-4', '1-B'], at='1-B')
        g.replace(scenes.MapScene(g))
        self.assertEqual(g.scene.note(), 'A VILLAGE NEARBY NEEDS HELP')
        g.slot['medals']['1-V'] = 1
        self.assertNotEqual(g.scene.note(), 'A VILLAGE NEARBY NEEDS HELP')

    def test_every_place_has_a_name_and_no_road_is_listed_twice(self):
        for s in campaign.SPOTS:
            self.assertTrue(campaign.title(s), s)
        self.assertEqual(campaign.title(next(iter(campaign.HOUSES))), 'STABBUR')
        roads = [frozenset(r) for r in worldmap.ROAD]
        self.assertEqual(len(roads), len(set(roads)))


class Trials(Base):
    def start(self):
        g = self.g
        g.slot_i, g.slot['cleared'] = None, ['1-1']
        g.replace(trialrun.TrialScene(g, level_mod.load('1-1')))
        return g.scene

    def test_however_a_try_ends_the_save_is_left_alone(self):
        g = self.g
        for how in ('died', 'warped'):
            s = self.start()
            was = dict(g.slot)
            getattr(s, how)()
            self.assertIsInstance(g.scene, trialrun.TrialScene)
            self.assertIsNot(g.scene, s, 'straight back to the start')
            self.assertEqual(g.slot, was)
        s = self.start()
        s.cleared()
        self.assertEqual(s.after, s.LINGER)
        s.quitting()
        self.assertEqual(g.slot['cleared'], ['1-1'])

    def test_losing_the_window_pauses_a_race_but_not_its_result(self):
        s = self.start()
        s.focus_lost()
        self.assertIsInstance(self.g.scene, scenes.PauseScene)
        self.g.pop()
        s.time = 900
        s.focus_lost()
        self.assertIs(self.g.scene, s)

    def test_b_leaves_the_result(self):
        s = self.start()
        s.ready, s.time, s.after = 0, 900, s.LINGER
        press(self.g, 'B')
        self.assertIsInstance(self.g.scene, scenes.MapScene)

    def test_the_question_before_it_can_be_backed_out_of(self):
        g = self.g
        g.slot['cleared'] = ['1-1']
        g.replace(scenes.MapScene(g))
        below = g.scene
        g.push(trialrun.LevelScene(g, '1-1'))
        highlight(g, 'BACK')
        press(g, 'A')
        self.assertIs(g.scene, below)

    def test_without_a_slot_a_ghost_lives_as_long_as_the_game(self):
        g = trials.Ghost([trials.Moment(1, 2, 'walk', 0, False, 0, False)], 50)
        trials.save(None, 'T-9', g)
        self.assertIs(trials.load(None, 'T-9'), g)
        self.assertEqual(trials.mark('no-such'), 0)

    def test_a_ghost_that_cannot_be_deleted_is_no_disaster(self):
        trials.save(1, '1-1', trials.Ghost([trials.Moment(1, 2, 'walk', 0, False, 0, False)], 50))
        with mock.patch('os.remove', side_effect=OSError):
            trials.forget(1)
        trials.forget(1)
        self.assertIsNone(trials.load(1, '1-1'))
        with mock.patch('os.listdir', side_effect=OSError):
            trials.forget(1)


class Sports(Base):
    def village(self, pages=False):
        g = self.g
        g.slot['cleared'] = list(campaign.LEVELS)
        g.slot['medals']['1-V'] = 1
        g.replace(village.VillageScene(g, '1-V'))
        g.scene.pages = list(g.scene.pages) if pages else []
        return g.scene

    def test_the_villages_menu(self):
        g = self.g
        for label, kind in (('PLAY', village.CurlingScene), ('HOW', None), ('BACK', scenes.MapScene)):
            s = self.village()
            self.words()
            items = [s.menu.label(i) for i in range(len(s.menu.items))]
            at = next(i for i, it in enumerate(items) if it.startswith(label))
            self.assertEqual(items, ['PLAY STEINAR', 'PLAY A FRIEND', "STEINAR'S PUZZLES", 'HOW TO PLAY', 'BACK TO THE MAP'])
            s.menu.sel = at
            press(g, 'A')
            if kind:
                self.assertIsInstance(g.scene, kind)
            else:
                self.assertTrue(s.pages)
                n = len(s.pages)
                press(g, 'A')
                self.assertEqual(len(s.pages), n - 1)
                press(g, 'B')
                self.assertEqual(s.pages, [])
        s = self.village()
        s.menu.sel = 1
        press(g, 'A')
        self.assertTrue(g.scene.friend)

    def curling(self, **kw):
        g = self.g
        g.slot['cleared'] = list(campaign.LEVELS)
        g.replace(village.CurlingScene(g, '1-V', rand=random.Random(2), **kw))
        return g.scene

    def test_a_push_can_be_called_off(self):
        s = self.curling(friend=True)
        press(self.g, 'A')
        self.assertEqual(s.mode, 'push')
        wait(self.g, 30)
        self.assertGreater(s.power, 0)
        draws(self.g)
        press(self.g, 'B')
        self.assertEqual((s.mode, s.match.state), ('aim', 'ready'))

    def test_the_ring_shows_where_a_sliding_stone_will_stop(self):
        s = self.curling(friend=True)
        s.match.push(0.0, 0.6, 0)
        wait(self.g, 3)
        self.assertIsNotNone(s.ghost)
        draws(self.g)
        while s.match.state == 'moving':
            wait(self.g)
        draws(self.g)

    def test_a_whole_match_between_friends_ends(self):
        s = self.curling(friend=True)
        g, m = self.g, s.match
        for _ in range(40000):
            if m.state == 'ready':
                m.push(*m.troll_push())
            elif m.state in ('scored', 'done'):
                if m.state == 'done':
                    break
                s.t = 31
                press(g, 'A')
            wait(g)
        self.assertEqual(m.state, 'done')
        self.assertIn(s.winner, (0, 1))
        draws(g)

    def test_losing_the_window_stops_the_match_and_it_can_go_on_or_be_left(self):
        s = self.curling(friend=True)
        s.focus_lost()
        self.assertTrue(s.stopped)
        draws(self.g)
        s.ask.sel = 0
        press(self.g, 'A')
        self.assertFalse(s.stopped)
        self.assertIs(self.g.scene, s)

    def test_nothing_moves_when_there_is_nothing_to_move(self):
        m = curling.Curling(random.Random(1))
        m.step()
        self.assertEqual(m.state, 'ready')
        r = biathlon.Racer(random.Random(1))
        r.step()
        self.assertEqual((r.t, r.x, r.target), (0, 0.0, None))
        r.state, r.hits = biathlon.AIM, [[True, False]]
        self.assertEqual(r.target, 2)

    def test_the_ski_jump_tells_the_last_jumper_what_is_needed_and_shows_the_medal(self):
        g = self.g
        g.slot['cleared'] = list(campaign.LEVELS)
        s = jumping.JumpScene(g, '3-V')
        g.replace(s)
        con = s.contest
        con.points = [[100.0], [60.0, 60.5]]         # his last jump, with 20.5 to make up
        self.assertEqual((con.round, con.turn), (jumping.sj.ROUNDS, 0))
        self.assertIn('NEEDS MORE THAN 20.5', self.words())
        con.points = [[130.0], [60.0, 60.5]]
        self.assertNotIn('NEEDS MORE', self.words())
        con.points, s.medal = [[130.0, 40.0], [60.0, 60.5]], 3
        s.ended = True
        self.assertIn('DAG WINS BY 49.5!', self.words())

    def test_a_cup_of_one_event_has_no_score_table(self):
        g = self.g
        for events, shown in ((wintergames.EVENTS, True), (['1-V'], False)):
            g.replace(wintergames.CupScene(g, wintergames.Cup(events, True)))
            self.assertEqual('EVENT 1 OF' in self.words(), shown)
        g.replace(wintergames.GamesScene(g))
        highlight(g, 'BACK')
        press(g, 'A')
        self.assertIsInstance(g.scene, scenes.TitleScene)


class Small(Base):
    def test_lessons_off_means_no_bestefar_in_the_cellar_either(self):
        g = self.g
        g.settings['tips'] = False
        try:
            lid = next(x for x in campaign.LEVELS if level_mod.load(x).room)
            g.replace(scenes.PlayScene(g, level_mod.load(lid)))
            w = g.scene.world
            self.assertEqual((w.teachers, w.other['teachers']), ([], []))
        finally:
            g.settings['tips'] = True

    def test_a_pad_plugged_in_while_playing_is_used_and_a_broken_one_ignored(self):
        c = self.g.controls
        pad = mock.Mock()
        pad.get_instance_id.return_value = 3
        ev = pygame.event.Event(pygame.JOYDEVICEADDED, device_index=0)
        with mock.patch('pygame.joystick.Joystick', return_value=pad):
            c.handle(ev)
        self.assertIs(c.joysticks[3], pad)
        with mock.patch('pygame.joystick.Joystick', side_effect=pygame.error('gone')):
            c.handle(ev)
        self.assertEqual(len(c.joysticks), 1)
        self.assertFalse(c.any_pressed())
        c.pressed.add('A')
        self.assertTrue(c.any_pressed())

    def test_odd_saves_lose_only_what_is_odd(self):
        for junk in ({'cleared': 5, 'mittens': 'x', 'best': [], 'lives': 'many', 'gems': None}, {'mittens': {'1-1': [9, 'a']}, 'lives': -4, 'gems': 900}):
            s = saves.tidy(junk)
            self.assertEqual((s['cleared'], s['mittens']), ([], {}))
        self.assertEqual((s['lives'], s['gems']), (1, 99))
        self.assertIsNone(saves.tidy([1, 2]))

    def test_a_prize_is_taken_once_and_relaxed_can_be_turned_off(self):
        s = saves.new_slot()
        house = next(iter(campaign.HOUSES))
        saves.take_prize(s, house, 'life')
        saves.take_prize(s, house, 'life')
        self.assertEqual(s['houses'], [house])
        saves.set_easy(s, True)
        lives = s['lives']
        saves.set_easy(s, False)
        self.assertEqual((s['easy'], s['lives']), (False, lives))
