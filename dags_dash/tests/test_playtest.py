"""The playtest diary and the report made from it."""
import os
import sys
import tempfile
import unittest
from unittest import mock

from tests.helpers import T, game
from tests.test_scenes import press, wait
from game import level as level_mod, playlog, saves, scenes, settings

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
import playtest_report as rep  # noqa: E402


def ev(t, what, **more):
    return dict({'t': t, 'what': what}, **more)


class Diary(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='dagsdash-diary-')

    def test_every_line_is_on_disk_at_once(self):
        now = [100.0]
        path = os.path.join(self.dir, 'kari', 'log-1.jsonl')
        log = playlog.PlayLog(path, lambda: now[0])
        now[0] = 102.5
        log.note('died', level='1-1', col=40)
        self.assertEqual(rep.read(path), [ev(2.5, 'died', level='1-1', col=40)])
        log.close()
        log.note('late')        # after closing: nothing, and no crash

    def test_a_full_disk_does_not_stop_the_game(self):
        log = playlog.PlayLog(os.path.join(self.dir, 'log-2.jsonl'))
        log.file.close()
        log.file = mock.Mock(write=mock.Mock(side_effect=OSError))
        log.note('died')
        log.note('died')
        self.assertIsNone(log.file)

    def test_names_make_safe_folders(self):
        self.assertEqual([playlog.safe_name(n) for n in ('Kari', '../../etc', 'Ola N.', '', '///')],
                         ['kari', 'etc', 'ola-n', 'player', 'player'])

    def test_a_playtest_has_saves_of_its_own_and_the_same_controller(self):
        with mock.patch.dict(os.environ, {'DAGSDASH_DATA': self.dir}):
            mine = dict(settings.load(), scale=2)
            settings.save(mine)
            saves.save(0, saves.new_slot())
            log = playlog.begin('Kari', 'now')
            log.close()
            self.assertIsNone(saves.load(0), 'a fresh start')
            self.assertEqual(settings.load()['scale'], 2)
            self.assertEqual(log.path, os.path.join(self.dir, 'playtests', 'kari', 'log-now.jsonl'))
        with mock.patch.dict(os.environ, {'DAGSDASH_DATA': self.dir}):
            self.assertIsNotNone(saves.load(0), 'my own save is untouched')
            self.assertEqual(list(rep.find([])), ['kari'])
            self.assertEqual(list(rep.find(['Ola'])), [])
            self.assertEqual(list(rep.find([log.path])), ['kari'])


class InTheGame(unittest.TestCase):
    def setUp(self):
        self.g = g = game()
        self.notes = []
        g.log = mock.Mock(note=lambda what, **more: self.notes.append(dict(more, what=what)))
        self.addCleanup(setattr, g, 'log', playlog.Off())
        g.slot_i, g.slot = None, saves.new_slot()

    def named(self, what):
        return [n for n in self.notes if n['what'] == what]

    def play(self):
        self.g.replace(scenes.PlayScene(self.g, level_mod.load('1-1')))
        wait(self.g, 3)
        return self.g.scene

    def test_a_death_says_where_and_how(self):
        p = self.play()
        p.world.P.x = 30 * T
        p.world.kill(False)
        wait(self.g, 2)
        p = self.play()
        p.world.P.x, p.world.P.y = 86 * T, 400
        wait(self.g, 2)
        p = self.play()
        p.world.time = 0
        p.world.kill(False)
        wait(self.g, 2)
        self.assertEqual([(d['level'], d['why']) for d in self.named('died')], [('1-1', 'hit'), ('1-1', 'fell'), ('1-1', 'out of time')])
        self.assertEqual(self.named('died')[0]['col'], 30)
        self.assertEqual(len(self.named('level')), 3)

    def test_clearing_giving_up_and_quitting(self):
        p = self.play()
        p.world.result = 'cleared'
        wait(self.g, 2)
        self.assertEqual([c['how'] for c in self.named('cleared')], ['cleared'])
        self.play()
        press(self.g, 'START')
        self.g.scene.menu.sel = 3
        press(self.g, 'A')
        self.assertEqual([c['how'] for c in self.named('gave_up')], ['map'])
        self.play()
        self.g.save_on_exit()
        self.assertEqual((self.named('quit')[0]['screen'], self.named('quit')[0]['at']), ('Play', '1-1'))

    def test_without_a_playtest_nothing_is_written(self):
        self.assertFalse(playlog.Off().on)
        self.assertIsNone(playlog.Off().note('died', level='1-1'))


class Report(unittest.TestCase):
    def test_it_says_where_to_look(self):
        def session(col):
            return [ev(0, 'screen', name='Map'), ev(45, 'screen', name='Card'), ev(46, 'level', level='1-2'),
                    ev(60, 'died', level='1-2', col=col, why='fell'), ev(70, 'level', level='1-2'),
                    ev(90, 'died', level='1-2', col=col + 1, why='fell'), ev(95, 'quit', screen='Play', at='1-2')]
        text = '\n'.join(rep.report({'kari': [session(40)], 'ola': [session(42)]}))
        self.assertIn('kari: 1 session, 1m35s. 0 cleared, 2 deaths', text)
        self.assertIn('stopped at 1-2', text)
        self.assertIn('lost on the map? 1 stays', text)
        self.assertIn('1-2: nobody has cleared it (4 tries)', text)
        self.assertIn('4 deaths by 2 players, mostly "fell"', text)

    def test_spots_gather_deaths_close_together(self):
        self.assertEqual(rep.spots([10, 12, 15, 60]), [(12, 3), (60, 1)])
        self.assertEqual(rep.spots([]), [])

    def test_an_easy_level_is_not_complained_about(self):
        s = [ev(1, 'level', level='1-1'), ev(50, 'cleared', level='1-1', secs=49), ev(60, 'quit', screen='Map', at='1-1')]
        text = '\n'.join(rep.report({'kari': [s]}))
        self.assertIn('Nothing stands out', text)

    def test_no_playtests_a_crash_and_a_broken_line(self):
        self.assertIn('No playtests yet', rep.report({})[0])
        self.assertIn('did the game crash?', '\n'.join(rep.report({'kari': [[ev(5, 'level', level='1-1')]]})))
        rep.report({'kari': [[]]})
        path = os.path.join(tempfile.mkdtemp(), 'log-x.jsonl')
        with open(path, 'w') as f:
            f.write('{"t": 1, "what": "walk"}\n[1]\n{"t": "x", "what": "y"}\n{"t": 2, "wh')
        self.assertEqual(rep.read(path), [ev(1, 'walk')])


class ReportCorners(unittest.TestCase):
    def test_being_lost_gives_up_hurts_and_lessons_are_all_told(self):
        s = [ev(0, 'screen', name='Map'), ev(50, 'screen', name='Play'), ev(50, 'level', level='1-1'), ev(51, 'lesson', name='run'),
             ev(55, 'hurt', level='1-1', col=9), ev(60, 'gave_up', level='1-1'), ev(61, 'level', level='1-1'), ev(70, 'gave_up', level='1-1'),
             ev(71, 'died', level='somewhere else')]
        out = '\n'.join(rep.report({'kari': [s, []]}))
        for words in ('lost on the map? 1 stays', 'lessons seen: run', 'gave up 2 times', '1-1: given up 2 times', 'nobody has cleared it (2 tries)'):
            self.assertIn(words, out)

    def test_many_deaths_for_few_clears_and_deaths_down_in_the_cellar(self):
        s = [ev(0, 'level', level='1-2')] + [ev(n, 'died', level='1-2', col=20 + n % 2, why='hit', room=True) for n in range(1, 5)] + \
            [ev(9, 'cleared', level='1-2', secs=40)]
        out = '\n'.join(rep.report({'ola': [s]}))
        self.assertIn('1-2: 4 deaths for 1 clears', out)
        self.assertIn('of the cellar or sky: 4 deaths by 1 player, mostly "hit"', out)
