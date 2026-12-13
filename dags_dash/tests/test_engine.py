"""The window, the main loop, saving on the way out, and the command line."""
import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

from tests.helpers import game, pygame
import main as launcher
from game import audio, engine, paths, saves, scenes, settings, storage
from game.ui import Scene


class Counter(Scene):
    """A screen that counts what happens to it, and can stop the game."""
    def __init__(self, g, stop=0, boom=None):
        super().__init__(g)
        self.n, self.stop, self.boom = 0, stop, boom
        self.lost = self.quits = self.resumed = self.drawn = 0

    def enter(self):
        pass

    def update(self):
        self.n += 1
        if self.boom and self.n == self.boom:
            raise RuntimeError('boom')
        if self.n == self.stop:
            self.game.running = False

    def draw(self, surf):
        self.drawn += 1

    def resume(self):
        self.resumed += 1

    def focus_lost(self):
        self.lost += 1

    def quitting(self):
        self.quits += 1


class Engine(unittest.TestCase):
    def setUp(self):
        self.g = game()
        pygame.event.clear()
        self.addCleanup(self.tidy)

    def tidy(self):
        g = self.g
        g.running, g.show_fps, g.save_failed, g.saved_t, g.audio.muted = True, False, 0, 0, False
        g.scenes, g.slot, g.slot_i = [], None, None
        g.settings['fullscreen'] = False
        pygame.event.clear()


class Events(Engine):
    def send(self, kind, **kw):
        self.g.push(Counter(self.g))
        pygame.event.post(pygame.event.Event(kind, **kw))
        self.g.handle_events()

    def test_closing_the_window_and_command_q_stop_the_game(self):
        self.send(pygame.QUIT)
        self.assertFalse(self.g.running)
        self.g.running = True
        self.send(pygame.KEYDOWN, key=pygame.K_q, mod=pygame.KMOD_LMETA)
        self.assertFalse(self.g.running)

    def test_q_on_its_own_does_not(self):
        self.send(pygame.KEYDOWN, key=pygame.K_q, mod=0)
        self.assertTrue(self.g.running)

    def test_m_mutes_f3_shows_the_frame_rate_and_f_fills_the_screen(self):
        g = self.g
        self.send(pygame.KEYDOWN, key=pygame.K_m, mod=0)
        self.assertTrue(g.audio.muted)
        self.send(pygame.KEYDOWN, key=pygame.K_F3, mod=0)
        self.assertTrue(g.show_fps)
        g.draw()
        with mock.patch.object(g, 'toggle_fullscreen') as full:
            self.send(pygame.KEYDOWN, key=pygame.K_f, mod=0)
        full.assert_called_once_with()

    def test_losing_the_window_lets_go_of_the_keys_and_tells_the_screen(self):
        g = self.g
        g.controls.sources['keys'].add('A')
        self.send(pygame.WINDOWFOCUSLOST)
        self.assertFalse(g.controls.held('A'))
        self.assertEqual(g.scene.lost, 1)

    def test_other_events_go_to_the_controls(self):
        self.send(pygame.KEYDOWN, key=pygame.K_z, mod=0)
        self.assertTrue(self.g.controls.held('A'))
        self.g.controls.release_all()


class Window(Engine):
    def test_fullscreen_is_switched_and_remembered(self):
        with mock.patch('pygame.display.toggle_fullscreen') as t:
            self.g.toggle_fullscreen()
        t.assert_called_once_with()
        self.assertTrue(settings.load()['fullscreen'])

    def test_where_that_cannot_be_done_the_window_is_opened_again(self):
        with mock.patch('pygame.display.toggle_fullscreen', side_effect=pygame.error('no')), \
                mock.patch.object(self.g, '_open_window', return_value=self.g.screen) as opened:
            self.g.toggle_fullscreen()
        opened.assert_called_once_with()

    def test_a_screen_without_vsync_still_gets_a_window(self):
        calls = []

        def mode(size, flags, **kw):
            calls.append(kw)
            if kw:
                raise pygame.error('no vsync')
            return 'window'
        with mock.patch('pygame.display.set_mode', mode):
            self.assertEqual(self.g._open_window(), 'window')
        self.assertEqual(calls, [{'vsync': 1}, {}])


class Saving(Engine):
    def test_a_saved_note_shows_and_fades(self):
        g = self.g
        g.slot, g.slot_i = saves.new_slot(), 0
        self.addCleanup(saves.delete, 0)
        g.push(Counter(g))
        g.save_slot()
        self.assertGreater(g.saved_t, 0)
        for _ in range(g.saved_t):
            g.draw()
        self.assertEqual(g.saved_t, 0)

    def test_a_full_disk_shows_a_warning_and_the_game_goes_on(self):
        g = self.g
        g.slot, g.slot_i = saves.new_slot(), 0
        g.push(Counter(g))
        with mock.patch.object(saves, 'save', side_effect=OSError('full')):
            g.save_slot()
        self.assertGreater(g.save_failed, 0)
        g.draw()
        g.save_failed = 0
        with mock.patch.object(settings, 'save', side_effect=OSError('full')):
            g.save_settings()
        self.assertGreater(g.save_failed, 0)

    def test_without_a_slot_nothing_is_written(self):
        self.g.slot = saves.new_slot()
        with mock.patch.object(saves, 'save') as save:
            self.g.save_slot()
        save.assert_not_called()


class Loop(Engine):
    def run_it(self, scene):
        with mock.patch('pygame.quit') as quit_:
            try:
                self.g.run(scene)
            finally:
                self.quit_calls = quit_.call_count

    def test_it_steps_draws_and_says_goodbye(self):
        s = Counter(self.g, stop=40)
        self.run_it(s)
        self.assertEqual(s.n, 40, 'not one step after it was told to stop')
        self.assertGreater(s.drawn, 1)
        self.assertEqual((s.quits, self.quit_calls), (1, 1))
        self.assertGreater(self.g.fps, 0)

    def test_nothing_is_drawn_twice_however_fast_the_screen_is(self):
        s = Counter(self.g, stop=40)
        self.run_it(s)
        self.assertLessEqual(s.drawn, s.n)

    def test_it_ends_when_the_last_screen_closes(self):
        g = self.g
        s = Counter(g)
        g.step = lambda: g.scenes.clear()
        self.addCleanup(lambda: g.__dict__.pop('step', None))
        self.run_it(s)
        self.assertTrue(g.running)

    def test_a_crash_still_saves_and_is_not_hidden(self):
        g = self.g
        g.slot, g.slot_i = saves.new_slot(), 1
        g.slot['gems'] = 42
        self.addCleanup(saves.delete, 1)
        with self.assertRaisesRegex(RuntimeError, 'boom'):
            self.run_it(Counter(g, boom=3))
        self.assertEqual(saves.load(1)['gems'], 42)
        self.assertEqual(self.quit_calls, 1)

    def test_trouble_while_saving_does_not_hide_the_crash(self):
        with mock.patch.object(self.g, 'save_on_exit', side_effect=ValueError('worse')), \
                contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaisesRegex(RuntimeError, 'boom'):
            self.run_it(Counter(self.g, boom=1))
        self.assertIn('worse', err.getvalue())
        self.assertEqual(self.quit_calls, 1)

    def test_popping_goes_back_to_the_screen_below_if_there_is_one(self):
        g = self.g
        a, b = Counter(g), Counter(g)
        g.push(a)
        g.push(b)
        g.pop()
        self.assertEqual(a.resumed, 1)
        g.pop()
        self.assertEqual(g.scenes, [])
        g.save_on_exit()            # nothing open: nothing to say goodbye to


class Starting(unittest.TestCase):
    def test_a_pad_already_plugged_in_is_found(self):
        pad = mock.Mock()
        pad.get_instance_id.return_value = 7
        g = engine.Game.__new__(engine.Game)
        with mock.patch('pygame.joystick.get_count', return_value=1), mock.patch('pygame.joystick.Joystick', return_value=pad), \
                mock.patch('pygame.init'), mock.patch.object(engine.Game, '_open_window'), mock.patch.object(engine.Game, 'load_art'), \
                mock.patch.object(engine, 'Audio'), mock.patch('pygame.mouse.set_visible'), mock.patch('pygame.display.set_caption'), \
                mock.patch.object(engine.looks, 'use'):
            g.__init__(dict(settings.load(), fullscreen=True))
        self.assertEqual(g.controls.joysticks, {7: pad})
        self.assertTrue(g.settings['fullscreen'], 'not told otherwise, it keeps the setting')

    def test_headless_never_overrides_a_real_choice(self):
        with mock.patch.dict(os.environ, {'SDL_VIDEODRIVER': 'x11'}):
            os.environ.pop('SDL_AUDIODRIVER', None)
            engine.headless()
            self.assertEqual((os.environ['SDL_VIDEODRIVER'], os.environ['SDL_AUDIODRIVER']), ('x11', 'dummy'))


class Silence(unittest.TestCase):
    def setUp(self):
        self.s = dict(settings.load())

    def test_without_a_sound_card_everything_is_quiet_but_works(self):
        with mock.patch('pygame.mixer.get_init', return_value=None), mock.patch('pygame.mixer.init', side_effect=pygame.error('none')):
            a = audio.Audio(self.s)
        self.assertFalse(a.ok)
        a.play('jump')
        a.music('map')
        a.excite(1.0)
        a.apply_volume()
        a.toggle_mute()
        self.assertEqual((a.song, a.heat), (None, 0.0))

    def test_a_missing_song_or_sound_is_only_silence(self):
        a = game().audio
        a.play('no such sound')
        a.music('no such song')
        self.assertEqual(a.song, 'no such song')
        self.assertIsNone(a.load('no such song'))
        a.music(None)


class Folders(unittest.TestCase):
    def where(self, platform, name, **env):
        with mock.patch.dict(os.environ, env, clear=True), mock.patch('sys.platform', platform), \
                mock.patch.object(paths.os, 'name', name), mock.patch('os.makedirs'):
            os.environ.setdefault('HOME', '/home/dag')
            return paths.data_dir()

    def test_each_kind_of_computer_keeps_saves_in_its_own_place(self):
        self.assertEqual(self.where('linux', 'posix', DAGSDASH_DATA='/tmp/x'), '/tmp/x')
        self.assertTrue(self.where('darwin', 'posix').endswith('Library/Application Support/DagsDash'))
        self.assertEqual(self.where('linux', 'posix'), '/home/dag/.local/share/dagsdash')
        self.assertEqual(self.where('linux', 'posix', XDG_DATA_HOME='/data'), '/data/dagsdash')
        self.assertIn('DagsDash', self.where('win32', 'nt', APPDATA='C:/Users/dag'))

    def test_a_failed_write_is_reported_even_if_its_leftovers_cannot_be_removed(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'a.json')
            storage.write_json(path, {'n': 1})
            with mock.patch('os.remove', side_effect=OSError), self.assertRaises(TypeError):
                storage.write_json(path, {'n': object()})
            self.assertEqual(storage.read_json(path), {'n': 1})


class CommandLine(unittest.TestCase):
    def start(self, *argv):
        g = game()
        with mock.patch('game.engine.Game', return_value=g) as made, mock.patch.object(g, 'run') as run, \
                contextlib.redirect_stdout(io.StringIO()) as out:
            code = launcher.main(list(argv))
        self.made, self.out = made, out.getvalue()
        self.first = run.call_args[0][0] if run.called else None
        self.g = g
        return code

    def test_plain_start_opens_the_title(self):
        self.assertEqual(self.start(), 0)
        self.assertIsInstance(self.first, scenes.TitleScene)
        self.assertEqual(self.made.call_args[0][1:], (None, None))

    def test_window_options_are_passed_on(self):
        self.start('--fullscreen', '--scale', '2')
        self.assertEqual(self.made.call_args[0][1:], (2, True))
        self.start('--windowed')
        self.assertEqual(self.made.call_args[0][1:], (None, False))

    def test_a_level_to_try_uses_a_save_that_is_never_written(self):
        self.assertEqual(self.start('--level', '2-3'), 0)
        self.assertIsInstance(self.first, scenes.CardScene)
        self.assertEqual(self.g.slot['at'], '2-3')
        self.assertIsNone(self.g.slot_i)

    def test_a_village_to_try_comes_with_its_giant_beaten(self):
        self.start('--level', '3-V')
        self.assertIn('3-B', self.g.slot['cleared'])
        self.assertEqual(type(self.first).__name__, 'VillageScene')

    def test_a_level_there_is_not_is_refused(self):
        self.assertEqual(self.start('--level', '99-9'), 2)
        self.assertIn('No such level', self.out)
        self.assertIsNone(self.first)

    def test_nonsense_options_are_refused(self):
        for bad in (['--scale', '9'], ['--scale', 'big'], ['--jump']):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                launcher.main(bad)

    def test_a_playtest_keeps_a_diary_in_a_folder_of_its_own(self):
        old = os.environ['DAGSDASH_DATA']
        g = game()
        log = g.log
        try:
            self.start('--playtest', 'Kari')
            self.assertIn('kari', os.environ['DAGSDASH_DATA'])
            self.assertIn('Playtest diary', self.out)
            self.g.log.close()
            self.g.log.close()          # twice does no harm
        finally:
            g.log = log
            os.environ['DAGSDASH_DATA'] = old
