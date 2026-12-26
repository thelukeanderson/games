"""The feedback file: our decisions are ours, and a run never says the same thing twice."""
import unittest

from playbot import feedback as F, sweep


def finding(kind='hot', level='1-1', column=40, **more):
    return dict({'kind': kind, 'type': 'observation', 'level': level, 'column': column, 'weight': 50, 'title': 'A spot', 'what': 'Ouch.', 'suggestion': 'Look.', 'who': 'the bot'}, **more)


def everything(c):
    return True


def again(text, findings, commit='bbb', covered=everything):
    return F.write(F.merge(F.read(text), findings, commit, covered), 'head', F.notes_of(text))


FIRST = F.write(F.merge([], [finding(), finding('quiet', column=90, weight=20)], 'aaa', everything), 'head')


class Rerun(unittest.TestCase):
    def test_a_decision_stays_and_the_rest_is_brought_up_to_date(self):
        text = FIRST.replace(F.ASK + '\n', F.ASK + ' do it: widen the ledge\nand add a gem\n', 2).replace('widen', 'widen', 1)
        out = again(text, [finding(column=43, what='Ouch, twice.')])
        c = next(c for c in F.read(out) if c.kind == 'hot')
        self.assertEqual(c.decision, 'do it: widen the ledge\nand add a gem')
        self.assertEqual((c.column, c.id), (43, F.read(FIRST)[0].id))
        self.assertIn('Ouch, twice.', c.body)
        self.assertIn('bbb', c.body)

    def test_running_twice_changes_nothing(self):
        found = [finding(), finding('quiet', column=90, weight=20)]
        self.assertEqual(again(FIRST, found, 'aaa'), again(again(FIRST, found, 'aaa'), found, 'aaa'))
        self.assertEqual(len(F.read(again(FIRST, found))), 2)

    def test_what_is_no_longer_seen_says_so_once_and_comes_back_when_it_is(self):
        gone = again(again(FIRST, [finding()]), [finding()], 'ccc')
        self.assertEqual(gone.count(F.GONE), 1)
        self.assertLess(gone.index('## Not seen any more'), gone.index(F.GONE))
        self.assertNotIn(F.GONE, again(gone, [finding(), finding('quiet', column=90)]))

    def test_levels_that_were_not_played_are_left_alone(self):
        self.assertNotIn(F.GONE, again(FIRST, [], covered=lambda c: c.level != '1-1'))

    def test_leave_as_is_is_not_raised_again(self):
        text = FIRST.replace(F.ASK + '\n', F.ASK + ' Leave as is, it is meant to be hard\n', 1)
        out = again(text.replace('A spot', 'A HARD spot', 1), [finding(what='Worse than ever.')])
        self.assertNotIn('Worse than ever.', out)
        self.assertGreater(out.index('A HARD spot'), out.index('## Settled'))
        self.assertIn('meant to be hard', out)

    def test_our_notes_are_kept(self):
        out = again(FIRST + '\nPlay 1-3 with Kari.\n### a heading of ours\nmore\n', [finding()])
        self.assertIn('Play 1-3 with Kari.\n### a heading of ours\nmore', out)
        self.assertEqual(out.count('Play 1-3'), 1)

    def test_two_places_are_two_comments_with_numbers_of_their_own(self):
        cs = F.merge([], [finding(), finding(column=80)], 'aaa', everything)
        self.assertEqual(len({c.id for c in cs}), 2)


class Meaning(unittest.TestCase):
    def test_a_box_behind_the_score_bar_is_seen(self):
        self.assertIn(('1-4', 123), [(f['level'], f['column']) for f in sweep.map_says(['1-1', '1-4'])])

    def test_the_same_crash_is_one_comment(self):
        from playbot.fuzz import Mishap
        s = sweep.Sweep([])
        s.mishaps = [Mishap('crash', 'KeyError', c, 'main', '1-1', {}, [[2, 5]]) for c in (10, 12, 60)]
        got = sweep.chaotic_say(s)
        self.assertEqual([(f['column'], f['times']) for f in got], [(10, 2), (60, 1)])


if __name__ == '__main__':
    unittest.main()
