"""The tools the game is made with: checking levels, laying out the runs, art and sound."""
import array
import contextlib
import http.server
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import wave
from unittest import mock

from tests.helpers import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build_app  # noqa: E402
import check_levels  # noqa: E402
import export_art  # noqa: E402
import make_audio  # noqa: E402
import make_runs  # noqa: E402
import playtest_report  # noqa: E402
from game import campaign, level as level_mod, levelcheck  # noqa: E402


def quietly(f, *args):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        got = f(*args)
    return got, out.getvalue()


class CheckLevels(unittest.TestCase):
    def test_good_levels_pass(self):
        code, out = quietly(check_levels.main, ['1-1', '2-5'])
        self.assertEqual((code, out), (0, '1-1: ok\n2-5: ok\n'))

    def test_with_no_names_it_checks_them_all(self):
        with mock.patch.object(levelcheck, 'problems', return_value=[]):
            code, out = quietly(check_levels.main, [])
        self.assertEqual((code, out.count(': ok')), (0, len(campaign.LEVELS) + 4))

    def test_a_missing_level_and_a_bad_one_are_told_and_the_rest_still_checked(self):
        with mock.patch.object(levelcheck, 'problems', side_effect=[['a pit too wide', 'no flag'], []]):
            code, out = quietly(check_levels.main, ['no-such', '1-1', '1-2'])
        self.assertEqual(code, 1)
        self.assertIn('no-such: ', out)
        self.assertIn('1-1: a pit too wide; no flag', out)
        self.assertIn('1-2: ok', out)


class MakeRuns(unittest.TestCase):
    def rows(self, recipe, **kw):
        cols, row = make_runs.build(recipe, 10, **kw)
        return [''.join(c.get(y, '.') for c in cols) for y in range(15)], row

    def test_flat_and_hills(self):
        rows, row = self.rows('f2 u2 f1 d2')
        self.assertEqual(row, 10)
        self.assertEqual(rows[8], '.../G\\.')
        self.assertEqual(rows[9], '../GGG\\')

    def test_gaps_and_steps(self):
        rows, row = self.rows('f2 g3 f1 r2 f1 l3 f1')
        self.assertEqual(row, 11)
        self.assertEqual(rows[14], 'GG...GGG')
        self.assertEqual(rows[8], '......G.')

    def test_gems_go_over_whatever_is_starred(self):
        for word in ('f4*', 'd2*', 'u2*', 'g5*'):
            rows, _ = self.rows('f1 ' + word)
            self.assertIn('C', ''.join(rows), word)
        self.assertNotIn('C', ''.join(self.rows('f4 d2 u2 g5')[0]))

    def test_things_are_set_on_the_ground_the_roof_or_the_gap(self):
        rows, _ = self.rows('f8:l.P f4:_ f4:y g5:_', roof=2)
        self.assertEqual((rows[9].count('l'), rows[6].count('P'), rows[2].count('y')), (1, 1, 1))
        self.assertEqual(rows[10].count('_'), 3)
        self.assertEqual(rows[0], 'S' * 21)

    def test_mistakes_in_a_recipe_are_told(self):
        for bad in ('x4', 'f', 'f2 u9', 'd9'):
            with self.assertRaises(ValueError):
                make_runs.build(bad, 10)

    def test_the_levels_are_what_the_recipes_make(self):
        with tempfile.TemporaryDirectory() as d:
            os.mkdir(os.path.join(d, 'levels'))
            with mock.patch.object(make_runs, 'ROOT', d):
                make_runs.main()
            made = sorted(f[:-4] for f in os.listdir(os.path.join(d, 'levels')))
            self.assertEqual(made, sorted(set(campaign.RUNS) - {'8-4', '8-5', '10-5'}))    # these three are laid out by hand
            for lid in made:
                with open(os.path.join(d, 'levels', lid + '.txt')) as a, open(os.path.join(ROOT, 'levels', lid + '.txt')) as b:
                    self.assertEqual(a.read(), b.read(), lid + ' was edited by hand, or make_runs.py was not run')


class MakeAudio(unittest.TestCase):
    def test_the_voices(self):
        self.assertEqual([make_audio.osc('square', p) for p in (0.1, 0.6)], [1.0, -1.0])
        self.assertEqual([make_audio.osc('triangle', p) for p in (0, 0.25, 0.5, 0.75)], [-1, 0, 1, 0])
        self.assertEqual([make_audio.osc('sawtooth', p) for p in (0, 0.5)], [-1, 0])
        self.assertAlmostEqual(make_audio.osc('sine', 0.25), 1)

    def test_a_tone_stops_at_the_end_of_its_track_or_wraps_round_a_loop(self):
        t = make_audio.Track(0.1)
        n = len(t.buf)
        t.tone(440, 440, 0.2, delay=0.05)
        self.assertEqual(len(t.buf), n)
        self.assertFalse(any(t.buf[:100]))
        t = make_audio.Track(0.1, loop=True)
        t.tone(440, 440, 0.2, delay=0.05)
        self.assertTrue(any(t.buf[:100]))

    def test_every_song_is_a_whole_number_of_bars(self):
        for name, song in make_audio.SONGS.items():
            notes, chords, n = make_audio.score(song)
            self.assertEqual(len(chords) % n, 0, name)
            self.assertTrue(all(0 <= i < len(chords) and long > 0 for _, i, long in notes), name)

    def test_everything_is_written_and_like_what_is_in_the_game(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(make_audio, 'ROOT', d), \
                mock.patch.object(make_audio, 'SFX', {k: make_audio.SFX[k] for k in ('coin', 'jump')}), \
                mock.patch.object(make_audio, 'SONGS', {k: make_audio.SONGS[k] for k in ('star',)}), \
                mock.patch.object(make_audio, 'HURRY_SONGS', ('star',)), mock.patch.object(make_audio, 'BEAT_SONGS', ('star',)):
            _, out = quietly(make_audio.main)
            self.assertIn('2 sound effects and 2 songs, 1 of them', out)

            def samples(root, *where):
                with wave.open(os.path.join(root, 'assets', *where)) as w:
                    return array.array('h', w.readframes(w.getnframes()))
            for where in (('sfx', 'coin.wav'), ('sfx', 'jump.wav'), ('music', 'star.wav')):
                a, b = samples(d, *where), samples(ROOT, *where)
                self.assertEqual(len(a), len(b), where)
                self.assertTrue(all(abs(x - y) <= 2 for x, y in zip(a, b)), where)
            song, fast, beat = (samples(d, 'music', f) for f in ('star.wav', 'star_fast.wav', 'star_beat.wav'))
            self.assertEqual(len(song), len(beat))
            self.assertAlmostEqual(len(fast) / len(song), 0.78, delta=0.01)


class ExportArt(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.out = os.path.join(d.name, 'gfx')
        p = mock.patch.object(export_art, 'OUT', self.out)
        p.start()
        self.addCleanup(p.stop)
        export_art.Handler.done.clear()
        export_art.Handler.result, export_art.Handler.written = None, 0

    def test_a_browser_is_found_where_it_is_said_to_be_or_where_they_usually_are(self):
        with mock.patch.dict(os.environ, {'DAGSDASH_BROWSER': '/my/chrome'}):
            self.assertEqual(export_art.find_browser(), '/my/chrome')
        with mock.patch.dict(os.environ):
            os.environ.pop('DAGSDASH_BROWSER', None)
            with mock.patch('os.path.isfile', lambda p: p == export_art.BROWSERS[1]):
                self.assertEqual(export_art.find_browser(), export_art.BROWSERS[1])
            with mock.patch('os.path.isfile', return_value=False):
                with mock.patch('shutil.which', lambda n: '/usr/bin/chromium' if n == 'chromium' else None):
                    self.assertEqual(export_art.find_browser(), '/usr/bin/chromium')
                with mock.patch('shutil.which', return_value=None):
                    self.assertIsNone(export_art.find_browser())

    def old_art(self):
        os.makedirs(self.out)
        with open(os.path.join(self.out, 'old.png'), 'w') as f:
            f.write('old')

    def export(self, posts, timeout=5):
        """Run the export with a stand-in for the browser, which posts what it is given."""
        def browser(cmd, **kw):
            base = cmd[-1].rsplit('/', 1)[0]

            def go():
                for path, body in posts:
                    try:
                        urllib.request.urlopen(urllib.request.Request(base + path, json.dumps(body).encode()), timeout=5).close()
                    except urllib.error.HTTPError as e:
                        self.codes.append(e.code)
                        e.close()
            self.codes = []
            self.thread = threading.Thread(target=go)
            self.thread.start()
            return mock.Mock()
        with mock.patch.object(export_art, 'find_browser', return_value='chrome'), mock.patch('subprocess.Popen', browser), \
                mock.patch.object(export_art, 'TIMEOUT', timeout):
            got = quietly(export_art.main)
        self.thread.join()
        return got

    PNG = {'file': 'sprites/dag.png', 'data': 'data:image/png;base64,aGVp'}

    def test_the_art_is_written_with_its_manifest_in_place_of_the_old(self):
        self.old_art()
        code, out = self.export([('/save', self.PNG), ('/done', {'sprites': {}})])
        self.assertEqual(code, 0)
        self.assertIn('Wrote 1 images', out)
        with open(os.path.join(self.out, 'sprites', 'dag.png')) as f:
            self.assertEqual(f.read(), 'hei')
        with open(os.path.join(self.out, 'manifest.json')) as f:
            self.assertEqual(json.load(f), {'sprites': {}})
        self.assertFalse(os.path.exists(os.path.join(self.out, 'old.png')))

    def test_nothing_is_written_outside_the_art_folder(self):
        self.export([('/save', dict(self.PNG, file='../../evil.png')), ('/done', {})])
        self.assertEqual(self.codes, [400])
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(os.path.dirname(self.out)), 'evil.png')))

    def test_when_it_goes_wrong_the_old_art_is_still_there(self):
        self.old_art()
        for posts, word in (([('/save', self.PNG), ('/done', {'error': 'drawDag is not defined'})], 'drawDag'), ([], 'Timed out')):
            export_art.Handler.done.clear()
            code, out = self.export(posts, timeout=5 if posts else 0.1)
            self.assertEqual(code, 1)
            self.assertIn(word, out)
            self.assertEqual(os.listdir(self.out), ['old.png'])
            self.assertEqual(os.listdir(os.path.dirname(self.out)), ['gfx'], 'and nothing half done is left lying about')

    def test_without_a_browser_nothing_is_touched(self):
        self.old_art()
        with mock.patch.object(export_art, 'find_browser', return_value=None):
            code, out = quietly(export_art.main)
        self.assertEqual(code, 2)
        self.assertEqual(os.listdir(self.out), ['old.png'])


class BuildApp(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = d.name

    def test_a_mac_gets_an_icon_in_every_size(self):
        with mock.patch('sys.platform', 'darwin'), mock.patch('subprocess.run') as run, \
                mock.patch.object(build_app, 'icon_picture', lambda n: pygame.Surface((n, n))):
            icon = build_app.make_icon(self.dir)
        self.assertTrue(icon.endswith('dag.icns'))
        self.assertEqual(run.call_args[0][0][0], 'iconutil')
        names = os.listdir(os.path.join(self.dir, 'dag.iconset'))
        self.assertEqual(len(names), 12)
        self.assertIn('icon_512x512@2x.png', names)

    def test_windows_gets_an_ico_holding_a_png(self):
        with mock.patch('sys.platform', 'win32'), mock.patch.object(build_app.os, 'name', 'nt'):
            icon = build_app.make_icon(self.dir)
        with open(icon, 'rb') as f:
            data = f.read()
        self.assertEqual(data[:6], b'\0\0\1\0\1\0')
        self.assertEqual(data[22:30], b'\x89PNG\r\n\x1a\n')

    def test_linux_programs_have_none(self):
        with mock.patch('sys.platform', 'linux'):
            self.assertIsNone(build_app.make_icon(self.dir))

    def test_the_zip_is_named_for_the_computer(self):
        with mock.patch('subprocess.run') as run, mock.patch('platform.machine', return_value='ARM64'):
            with mock.patch('sys.platform', 'darwin'):
                self.assertTrue(build_app.package().endswith('Dags-Dash-mac-arm64.zip'))
                self.assertEqual(run.call_args[0][0][0], 'ditto')
            with mock.patch('sys.platform', 'linux'), mock.patch('shutil.make_archive', return_value='x') as zipped:
                build_app.package()
        self.assertTrue(zipped.call_args[0][0].endswith('Dags-Dash-linux-arm64'))

    def test_a_failed_build_clears_up_after_itself(self):
        work = os.path.join(self.dir, 'work')
        os.mkdir(work)
        with mock.patch('tempfile.mkdtemp', return_value=work), mock.patch.object(build_app, 'make_icon', return_value=None), \
                mock.patch('subprocess.run', side_effect=subprocess.CalledProcessError(1, 'pyinstaller')), \
                self.assertRaises(subprocess.CalledProcessError):
            build_app.main()
        self.assertFalse(os.path.exists(work))

    def test_a_good_build_says_where_it_is(self):
        done = os.path.join(self.dir, 'done.zip')
        with open(done, 'w') as f:
            f.write('x')
        with mock.patch.object(build_app, 'make_icon', return_value=None), mock.patch('subprocess.run'), \
                mock.patch.object(build_app, 'package', return_value=done):
            _, out = quietly(build_app.main)
        self.assertIn('Built ' + done, out)


class Source(unittest.TestCase):
    def test_nothing_in_it_makes_python_complain(self):
        import glob
        import warnings
        for path in glob.glob(os.path.join(ROOT, 'game', '*.py')) + glob.glob(os.path.join(ROOT, 'tools', '*.py')) + [os.path.join(ROOT, 'main.py')]:
            with open(path, encoding='utf-8') as f, warnings.catch_warnings():
                warnings.simplefilter('error')
                compile(f.read(), path, 'exec')
