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

    def test_the_same_crash_is_one_comment_and_another_one_there_is_not(self):
        from playbot.checks import Mishap
        s = sweep.Sweep([])
        s.mishaps = [Mishap('crash', 'KeyError', c, 'main', '1-1', {}, [[2, 5]], sig=sig) for c, sig in ((10, 'a'), (12, 'a'), (60, 'a'), (11, 'b'))]
        got = sweep.chaotic_say(s)
        self.assertEqual([(f['column'], f['times']) for f in got], [(10, 2), (60, 1), (11, 1)])


class Honest(unittest.TestCase):
    def run_of(self, **more):
        return dict({'ok': True, 'end': 'cleared', 'spans': [[2, 9]], 'to_the_end': [[2, 9]], 'frames': 9, 'log': [('flag', 9, True)], 'best': 1, 'start': {}, 'mishaps': []}, **more)

    def sweep(self, *levels, **change):
        s = sweep.Sweep(list(levels))
        for lid in levels:
            s.solved.update({(lid, 'flag', k): self.run_of() for k in sweep.KITS})
        for (key, got) in change.pop('runs', ()):
            s.solved[key] = self.run_of(**got)
        return s

    def test_every_run_has_to_end_the_right_way(self):
        self.assertEqual(sweep.expert_says(self.sweep('1-1')), [])
        got = sweep.expert_says(self.sweep('1-1', runs=[(('1-1', 'flag', 'goat'), {'end': None})]))
        self.assertEqual([f['kind'] for f in got], ['no-end'])
        self.assertIn('goat', got[0]['what'])
        got = sweep.expert_says(self.sweep('1-3', runs=[(('1-3', 'secret', 'small'), {'end': 'cleared'})]))
        self.assertEqual([f['kind'] for f in got], ['no-end'])

    def test_mittens_behind_a_blocked_door_are_missed_out_loud(self):
        log = [('mitten 1', 5, True), ('down the hatch', 5, False), ('mitten 2', 5, False), ('mitten 3', 5, False)]
        got = sweep.expert_says(self.sweep('1-1', runs=[(('1-1', 'mittens', k), {'log': log, 'ok': False}) for k in ('small', 'big')]))
        self.assertEqual(sorted(f['kind'] for f in got), ['mitten-none', 'mitten-none', 'no-way-in'])

    def test_only_neighbours_are_compared_and_only_when_both_were_finished(self):
        from playbot.fuzz import Place
        calm, wild = ([Place('main', 5, 0, 10, {(6, 'hit'): n}, {(6, 'hit'): [[2, 5]]})] for n in (1, 9))
        for a, b, change, want in (('1-1', '1-2', {}, 1), ('1-1', '1-4', {}, 0), ('1-1', '1-2', {'runs': [(('1-1', 'flag', 'small'), {'ok': False})]}, 0)):
            s = self.sweep(a, b, **change)
            s.danger = {a: calm, b: wild}
            self.assertEqual(sum(f['kind'] == 'curve' for f in sweep.careless_say(s)), want, (a, b))


class Ours(unittest.TestCase):
    def test_a_decision_goes_with_the_nearest_place(self):
        text = F.write(F.merge([], [finding(column=40), finding(column=46)], 'aaa', everything), 'head')
        cs = F.read(text)
        cs[1].decision = 'leave as is'
        got = {c.column: c.decision for c in F.merge(cs, [finding(column=46), finding(column=40)], 'bbb', everything)}
        self.assertEqual(got, {40: '', 46: 'leave as is'})

    def test_another_crash_on_the_same_screen_is_another_comment(self):
        def crash(sig):
            return finding('menu-crash', 'SlotScene', 0, sig=sig)
        text = F.write(F.merge([], [crash('KeyError@a.py:f')], 'aaa', everything), 'head').replace(F.ASK, F.ASK + " won't fix")
        cs = F.read(again(text, [crash('ZeroDivisionError@b.py:g')]))
        self.assertEqual(sorted((c.sig, c.settled) for c in cs), [('KeyError@a.py:f', True), ('ZeroDivisionError@b.py:g', False)])

    def test_only_a_decision_that_begins_with_it_is_settled(self):
        for words, settled in (('leave as is', True), ('*Leave it as it is*, it is fine', True), ("Won't fix", True),
                               ('do it, we should not leave it as is', False), ('not now', False), ('', False)):
            self.assertEqual(F.Comment('x', 'k', '1-1', 0, 1, '', words).settled, settled, words)

    def test_headings_of_our_own_are_kept_wherever_they_are(self):
        text = FIRST.replace(F.ASK + '\n', F.ASK + ' do it\n\n### Ideas for this spot\na bridge\n', 1).replace('## Settled', '## Plans\nthe bridge first\n\n## Settled')
        once = again(text, [finding()])
        self.assertEqual(again(once, [finding()]), once)
        for ours in ('### Ideas for this spot\na bridge', '## Plans\nthe bridge first'):
            self.assertEqual(once.count(ours), 1)
        self.assertIn('a bridge', next(c for c in F.read(once) if c.kind == 'hot').decision)


if __name__ == '__main__':
    unittest.main()
