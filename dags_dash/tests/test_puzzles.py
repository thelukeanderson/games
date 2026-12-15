"""Steinar's curling puzzles: each can be done in its par, the goals, the stars, what opens next,
and the screens."""
import random
import unittest

from tests.helpers import game
from tests.test_scenes import draws, press, wait
from game import curling, puzzles, saves, village
from game.puzzles import BLUE, PUZZLES, RED, Puzzle
from game.puzzlescene import PuzzleListScene, PuzzleScene

# a way to do each one, found by trying every push on a grid (angle in steps of 0.005, push in
# steps of 0.02, no sweeping): (angle step, push step, curl) for each stone
WAYS = {0: [(-18, 13, 0)], 1: [(-5, 41, 0)], 2: [(-7, 15, 0)], 3: [(-18, 25, 0)], 4: [(-9, 15, 0)], 5: [(-2, 14, 0)],
        6: [(-12, 3, 0)], 7: [(-9, 30, 0)], 8: [(-3, 22, 0)], 9: [(-3, 15, 0)], 10: [(-5, 31, 0)], 11: [(-10, 21, 0)],
        12: [(-13, 19, 0), (-18, 14, 0)], 13: [(-14, 18, 0)], 14: [(-1, 22, 0)], 15: [(-3, 37, 0)], 16: [(-7, 41, 0)],
        17: [(-12, 3, 0)], 18: [(-16, 15, 0), (-1, 45, 0), (-17, 15, 0)], 19: [(-3, 30, 0)]}


def throw(m, a, p, spin=0):
    m.push(a * 0.005, p * 0.02, spin)
    while m.state == 'moving':
        m.step()


class Solvable(unittest.TestCase):
    def test_every_puzzle_can_be_done_in_its_par(self):
        self.assertEqual(set(WAYS), set(range(len(PUZZLES))))
        for n, way in WAYS.items():
            m = Puzzle(n, random.Random(1))
            for push in way:
                self.assertFalse(m.solved, n)
                throw(m, *push)
            self.assertTrue(m.solved, PUZZLES[n].name)
            self.assertEqual(m.state, 'done')
            self.assertLessEqual(len(way), PUZZLES[n].par, PUZZLES[n].name)
            self.assertEqual(m.stars, 3)

    def test_none_is_done_before_a_stone_is_pushed(self):
        for n in range(len(PUZZLES)):
            m = Puzzle(n)
            self.assertFalse(m.met(), PUZZLES[n].name)

    def test_every_puzzle_is_laid_out_on_the_ice_past_the_hog_line(self):
        for spec in PUZZLES:
            self.assertIn(spec.goal, puzzles.GOALS)
            self.assertLessEqual(spec.par, puzzles.STONES)
            for side, x, y in spec.stones:
                self.assertGreaterEqual(x, curling.HOG)
                self.assertLess(abs(y) + curling.R, curling.HALF)
            self.assertLessEqual(len(spec.line), 112, spec.name)


class Rules(unittest.TestCase):
    def test_only_dag_pushes_and_he_has_three_stones(self):
        m = Puzzle(0)
        self.assertEqual(m.turn, RED)
        self.assertEqual(m.left(RED), 3)
        self.assertEqual(m.left(BLUE), 0)
        throw(m, 0, 0)          # too soft: it stops short of the hog line and is taken off
        self.assertEqual((m.state, m.left(RED), m.stones), ('ready', 2, []))

    def test_out_of_stones_and_not_done(self):
        m = Puzzle(1)
        for _ in range(3):
            throw(m, 0, 0)
        self.assertEqual(m.state, 'done')
        self.assertFalse(m.solved)
        self.assertEqual(m.stars, 0)

    def test_stars_for_par_one_more_and_any_more(self):
        m = Puzzle(0)
        throw(m, 0, 0)
        throw(m, 0, 0)
        throw(m, *WAYS[0][0])
        self.assertTrue(m.solved)
        self.assertEqual(m.stars, 1)
        m = Puzzle(0)
        throw(m, 0, 0)
        throw(m, *WAYS[0][0])
        self.assertEqual(m.stars, 2)

    def test_the_goals(self):
        def lay(goal, *stones, mine=()):
            m = Puzzle(0)
            m.spec = m.spec._replace(goal=goal)
            m.stones = [curling.Stone(side, x, y) for side, x, y in stones]
            m.mine = [s for s in m.stones if (s.side, s.x, s.y) in mine]
            return m.met()
        T = curling.TEE
        self.assertTrue(lay('shot', (RED, T, 5), (BLUE, T, 20)))
        self.assertFalse(lay('shot', (RED, T, 25), (BLUE, T, 20)))
        self.assertTrue(lay('clear', (BLUE, T + 60, 0)))
        self.assertFalse(lay('both', (BLUE, T + 60, 0)), 'a red must be in the house too')
        self.assertTrue(lay('both', (RED, T + 30, 0), (BLUE, T + 60, 0)))
        self.assertTrue(lay('button', (RED, T + 3, 2)))
        self.assertFalse(lay('button', (RED, T + 12, 0)))
        self.assertTrue(lay('two', (RED, T, 5), (RED, T, -10), (BLUE, T, 20)))
        self.assertFalse(lay('three', (RED, T, 5), (RED, T, -10), (RED, T, 30), (BLUE, T, 20)))
        self.assertTrue(lay('guard', (RED, 470, 4), mine=((RED, 470, 4),)))
        self.assertFalse(lay('guard', (RED, 470, 4)), 'a red stone Steinar laid is no guard of yours')
        self.assertFalse(lay('guard', (RED, T - 30, 0), mine=((RED, T - 30, 0),)), 'in the house is no guard')

    def test_frost_bands_and_patches(self):
        band = puzzles.frost_of(('band', 160, 200))
        self.assertIn((20, 0), band)
        self.assertNotIn((30, 0), band)
        self.assertTrue(all(abs((j + 0.5) * curling.CELL) < curling.HALF for _, j in band))
        patch = puzzles.frost_of(('patches', ((300, 0, 20, 10),)))
        self.assertIn((37, 0), patch)
        self.assertNotIn((37, 3), patch)
        self.assertEqual(puzzles.frost_of(None), set())


class Progress(unittest.TestCase):
    def test_each_solved_opens_the_next_and_the_best_stars_are_kept(self):
        s = saves.new_slot()
        self.assertEqual(puzzles.opened(s), 1)
        self.assertTrue(puzzles.record(s, 0, 1))
        self.assertEqual(puzzles.opened(s), 2)
        self.assertTrue(puzzles.record(s, 0, 3))
        self.assertFalse(puzzles.record(s, 0, 2))
        self.assertEqual(s['puzzles'], {'0': 3})
        self.assertEqual(puzzles.opened(None), 1)
        for i in range(len(PUZZLES)):
            puzzles.record(s, i, 1)
        self.assertEqual(puzzles.opened(s), len(PUZZLES))

    def test_the_save_keeps_stars_and_the_hill_and_drops_nonsense(self):
        s = saves.tidy(dict(saves.new_slot(), puzzles={'0': 3, '1': 9, 'x': 2, '99': 1, '4': True}, hill=101.5))
        self.assertEqual(s['puzzles'], {'0': 3})
        self.assertEqual(s['hill'], 101.5)
        for bad in (-3, 'far', True, 1e9):
            self.assertEqual(saves.tidy(dict(saves.new_slot(), hill=bad))['hill'], 0.0)


class Screens(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.g.slot = dict(saves.new_slot(), cleared=['1-1'], medals={'1-V': 1})
        self.g.slot_i = None

    def test_the_village_offers_the_puzzles(self):
        g = self.g
        g.replace(village.VillageScene(g, '1-V'))
        g.scene.pages = []
        wait(g)
        labels = [g.scene.menu.label(i) for i in range(len(g.scene.menu.items))]
        self.assertIn("STEINAR'S PUZZLES", labels)
        g.scene.menu.sel = labels.index("STEINAR'S PUZZLES")
        press(g, 'A')
        self.assertIsInstance(g.scene, PuzzleListScene)
        draws(g)
        press(g, 'B')
        self.assertIsInstance(g.scene, village.VillageScene)
        g.replace(village.VillageScene(g, '3-V'))
        self.assertNotIn("STEINAR'S PUZZLES", [g.scene.menu.label(i) for i in range(len(g.scene.menu.items))])

    def test_a_locked_puzzle_will_not_open(self):
        g = self.g
        g.replace(PuzzleListScene(g))
        press(g, 'RIGHT')
        press(g, 'A')
        self.assertIsInstance(g.scene, PuzzleListScene)
        press(g, 'LEFT')
        press(g, 'A')
        self.assertIsInstance(g.scene, PuzzleScene)
        self.assertEqual(g.scene.number, 0)

    def test_solving_one_keeps_its_stars_and_a_goes_on_to_the_next(self):
        g = self.g
        g.replace(PuzzleScene(g, 0))
        wait(g)
        draws(g)
        sc = g.scene
        sc.match.push(*(v * k for v, k in zip(WAYS[0][0][:2], (0.005, 0.02))), 0)
        for _ in range(2000):
            wait(g)
            if sc.match.state == 'done':
                break
        self.assertTrue(sc.match.solved)
        self.assertEqual(g.slot['puzzles'], {'0': 3})
        draws(g)
        wait(g, 40)
        press(g, 'A')
        self.assertIsInstance(g.scene, PuzzleScene)
        self.assertEqual(g.scene.number, 1)
        press(g, 'B')               # in aim: asks to give up
        self.assertTrue(g.scene.stopped)
        g.scene.ask.sel = 1
        press(g, 'A')
        self.assertIsInstance(g.scene, PuzzleListScene)

    def test_failing_one_tries_it_again_and_b_goes_to_the_board(self):
        g = self.g
        g.replace(PuzzleScene(g, 1))
        sc = g.scene
        for _ in range(3):
            throw(sc.match, 0, 0)
        sc.finish()
        sc.t = 0
        wait(g, 40)
        draws(g)
        press(g, 'A')
        self.assertEqual(g.scene.number, 1)
        sc = g.scene
        for _ in range(3):
            throw(sc.match, 0, 0)
        wait(g, 40)
        press(g, 'B')
        self.assertIsInstance(g.scene, PuzzleListScene)
        self.assertEqual(g.scene.sel, 1)
