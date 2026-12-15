"""Bestefar's Arcade: the six games' rules, the tables of best scores, paying for a game, today's
challenge, and the screens from the cabin to the table and back."""
import math
import os
import unittest

from tests.helpers import game
from tests.test_scenes import draws, press, wait
from game import arcade, cabin, saves
from game.arcadegames import BY_ID, FISH, GAMES, Cheese, Fish, Fort, Herd, Lights, Pad, Sled

DAY = '2026-12-14'


def frames(g, n, pad=None):
    for _ in range(n):
        g.step(pad or Pad())


# ---------------------------------------------------------------- players that know what they are doing
def lights_bot(g):
    if g.stuck:
        return Pad((), {'A'})
    x = g.balls[0][0]
    return Pad({'LEFT'} if x < g.px - 4 else {'RIGHT'} if x > g.px + 4 else ())


def sled_bot(g):
    ahead = [t for t in g.things if g.Y < t[2] < g.Y + 60]
    bad = lambda lane: any(t[1] == lane and t[0] in g.TALL for t in ahead)
    pr = set()
    if bad(g.lane):
        for lane in sorted(range(3), key=lambda l: abs(l - g.lane)):
            if not bad(lane):
                pr.add('LEFT' if lane < g.lane else 'RIGHT')
                break
    if any(t[1] == g.lane and t[0] in ('log', 'rock') and g.Y + 8 < t[2] < g.Y + 22 for t in g.things):
        pr.add('A')
    return Pad(pr, pr)


def cheese_bot(g):
    return Pad((), {'A'} if abs(g.x - g.stack[-1][0]) <= 2.2 else ())


def fort_bot(g):
    if any(s[1] > g.DAG_Y - 50 and abs(s[0] - g.x) < 16 for s in g.shots):
        return Pad({'DOWN'})
    ups = [i for i, u in g.up.items() if u[0] != 'bestemor']
    if not ups:
        return Pad()
    tx = g.WINDOWS[min(ups, key=lambda i: abs(g.WINDOWS[i] - g.x))]
    return Pad({'LEFT'} if tx < g.x - 2 else {'RIGHT'} if tx > g.x + 2 else (), {'A'} if abs(tx - g.x) <= 2 else ())


def fish_bot(g):
    if g.state == 'bite':
        return Pad({'A'}, {'A'})
    if g.state == 'reel':
        return Pad({'A'} if g.tension < 0.75 else ())
    near = [f for f in g.fish if abs(f['x'] - g.HOLE) < 60 and f['kind'] != 'boot']
    if not near:
        return Pad()
    f = max(near, key=lambda f: FISH[f['kind']][0])
    return Pad({'DOWN'} if f['y'] > g.hook + 2 else {'UP'} if f['y'] < g.hook - 2 else ())


def herd_bot(g):
    free = [d for d in g.deer if not d['in']]
    if not free:
        return Pad()
    gx, gy = g.PEN[0] + 10, sum(g.GATE) / 2
    d = max(free, key=lambda d: math.hypot(d['x'] - gx, d['y'] - gy))
    dx, dy = gx - d['x'], gy - d['y']
    n = math.hypot(dx, dy) or 1
    tx, ty = d['x'] - dx / n * 22, d['y'] - dy / n * 22
    held = {k for k, on in (('LEFT', tx < g.x - 2), ('RIGHT', tx > g.x + 2), ('UP', ty < g.y - 2), ('DOWN', ty > g.y + 2)) if on}
    return Pad(held)


BOTS = {'lights': lights_bot, 'sled': sled_bot, 'cheese': cheese_bot, 'fort': fort_bot, 'fish': fish_bot, 'herd': herd_bot}


def play(g, most=12000):
    bot = BOTS[g.id]
    for _ in range(most):
        g.step(bot(g))
        if g.over:
            break
    return g


class EveryGame(unittest.TestCase):
    def test_the_buttons_read_as_held_and_pressed(self):
        p = Pad({'LEFT', 'A'}, {'A'})
        self.assertTrue(p.left and p.a and p.a_now)
        self.assertFalse(p.right or p.b or p.left_now)
        with self.assertRaises(AttributeError):
            p.jump

    def test_one_seed_plays_the_same_game_twice(self):
        for G in GAMES:
            a, b = play(G(7), 3000), play(G(7), 3000)
            self.assertEqual((a.score, a.t, a.over), (b.score, b.t, b.over), G.id)

    def test_each_one_ends_and_its_score_is_never_below_nothing(self):
        for G in GAMES:
            g = G(3)
            for i in range(40000):
                g.step(Pad({'A', 'B', 'DOWN'} if i % 7 < 3 else {'LEFT'}, {'A'} if i % 5 == 0 else ()))
                self.assertGreaterEqual(g.score, 0, G.id)
                if g.over:
                    break
            self.assertTrue(g.over, G.id)
            score = g.score
            for _ in range(30):
                g.step(Pad({'A', 'RIGHT'}, {'A'}))
            self.assertEqual(g.score, score, f'{G.id}: nothing scores once it is over')

    def test_someone_who_plays_well_scores_well(self):
        for G, at_least in ((Lights, 3000), (Sled, 3000), (Cheese, 800), (Fort, 3000), (Fish, 40), (Herd, 1500)):
            self.assertGreaterEqual(play(G(1)).score, at_least, G.id)

    def test_every_game_has_a_title_help_and_song(self):
        self.assertEqual(len({g.id for g in GAMES}), 6)
        for G in GAMES:
            self.assertTrue(G.title and G.song and len(G.help) == 2, G.id)
            for line in G.help:
                self.assertLessEqual(len(line), 70, line)


class NorthernLights(unittest.TestCase):
    def test_the_ball_waits_on_the_sled_for_a(self):
        g = Lights(1)
        frames(g, 100, Pad({'RIGHT'}))
        self.assertTrue(g.stuck)
        self.assertEqual(g.balls, [])
        self.assertGreater(g.px, 160, 'the sled moves meanwhile')
        g.step(Pad((), {'A'}))
        self.assertFalse(g.stuck)
        self.assertLess(g.balls[0][3], 0, 'it goes up')

    def test_the_sled_sends_the_ball_back_up_and_never_straight_up(self):
        g = Lights(1)
        g.stuck = False
        g.balls = [[g.px, g.PADDLE_Y - 6, 0.0, 2.0]]
        frames(g, 4)
        x, y, vx, vy = g.balls[0]
        self.assertLess(vy, 0)
        self.assertGreater(abs(vx), 0.3)

    def test_a_brick_takes_its_hits_then_breaks_and_may_drop_a_prize(self):
        g = Lights(1)
        b = g.bricks[0]
        b.hits, b.prize = 2, 'W'
        g.hit(b)
        self.assertIn(b, g.bricks)
        g.hit(b)
        self.assertNotIn(b, g.bricks)
        self.assertEqual(g.prizes[0][0], 'W')
        g.catch('W')
        g.step(Pad())
        self.assertEqual(g.pw, 64)

    def test_more_balls_and_a_life(self):
        g = Lights(1)
        g.launch()
        g.catch('M')
        self.assertEqual(len(g.balls), 3)
        g.catch('L')
        self.assertEqual(g.lives, 4)

    def test_a_lost_ball_costs_a_life_and_the_last_ends_it(self):
        g = Lights(1)
        g.launch()
        for lives in (2, 1):
            g.balls = [[100, H_ + 10, 0, 3]]
            g.step(Pad())
            self.assertEqual(g.lives, lives)
            self.assertTrue(g.stuck)
            g.launch()
        g.balls = [[100, H_ + 10, 0, 3]]
        g.step(Pad())
        self.assertTrue(g.over)

    def test_clearing_the_bricks_brings_the_next_wave(self):
        g = Lights(1)
        g.launch()
        g.bricks = []
        g.step(Pad())
        self.assertEqual(g.wave, 2)
        self.assertTrue(g.bricks)
        self.assertGreaterEqual(g.score, 500)

    def test_every_wave_is_a_mirror_image_inside_the_walls(self):
        g = Lights(4)
        for wave in range(1, 7):
            spots = {(round(b.x - g.X0), b.y) for b in g.layout(wave)}
            self.assertTrue(spots)
            self.assertEqual(spots, {(round((g.COLS - 1) * g.BW - x), y) for x, y in spots})
            self.assertTrue(all(10 <= b.x and b.x + g.BW <= 310 for b in g.layout(wave)))


H_ = 240


class SledRun(unittest.TestCase):
    def test_left_and_right_change_lane_but_not_off_the_hill(self):
        g = Sled(1)
        for _ in range(3):
            g.step(Pad({'LEFT'}, {'LEFT'}))
            g.step(Pad())
        self.assertEqual(g.lane, 0)
        frames(g, 30)
        self.assertAlmostEqual(g.x, g.LANES[0], delta=1)

    def test_a_tree_slows_him_and_lets_the_avalanche_gain(self):
        g = Sled(1)
        g.things = [['tree', 1, g.Y + 4]]
        gap = g.gap
        g.step(Pad())
        self.assertLess(g.gap, gap - 20)
        self.assertTrue(g.ouch)
        before = g.gap
        g.things = [['rock', 1, g.Y + 4]]
        g.step(Pad())
        self.assertAlmostEqual(g.gap, before, delta=1, msg='no second knock while still dazed')

    def test_logs_and_rocks_are_jumped_but_trees_are_not(self):
        for kind, hurt in (('log', False), ('rock', False), ('tree', True)):
            g = Sled(1)
            g.step(Pad((), {'A'}))
            g.things = [[kind, 1, g.Y + 4]]
            g.step(Pad())
            self.assertEqual(bool(g.ouch), hurt, kind)

    def test_gems_and_ramps(self):
        g = Sled(1)
        g.things = [['gem', 1, g.Y + 4]]
        g.step(Pad())
        self.assertEqual(g.gems, 1)
        g.things = [['ramp', 1, g.Y + 4]]
        g.step(Pad())
        self.assertGreater(g.air, g.AIR)

    def test_no_row_is_three_trees(self):
        g = Sled(2)
        for i in range(3000):
            g.dist = i * 20
            row = g.row()
            self.assertFalse(len(row) == 3 and all(k in g.TALL for k, _ in row))

    def test_the_avalanche_catches_a_sled_that_keeps_crashing(self):
        g = Sled(1)
        for _ in range(5):
            g.ouch = 0
            g.crash(['tree', 1, 0])
        g.step(Pad())
        self.assertTrue(g.over)

    def test_tucking_is_faster(self):
        a, b = Sled(1), Sled(1)
        a.step(Pad())
        b.step(Pad({'B'}))
        self.assertGreater(b.dist, a.dist)


class BrownCheese(unittest.TestCase):
    def over_top(self, g, off):
        g.x = g.stack[-1][0] + off
        g.drop()

    def test_a_perfect_drop_keeps_it_whole_and_three_grow_it(self):
        g = Cheese(1)
        self.over_top(g, 20)
        self.assertEqual(g.stack[-1][1], 80)
        for i in range(2):
            self.over_top(g, 1)
            self.assertEqual(g.stack[-1][1], 80)
        self.over_top(g, -1)
        self.assertEqual(g.stack[-1][1], 86, 'the third perfect one in a row')
        self.assertEqual(g.streak, 3)

    def test_what_hangs_over_is_cut_off_and_falls(self):
        g = Cheese(1)
        self.over_top(g, -30)
        self.assertEqual(g.stack[-1], (g.stack[-2][0], 70))
        self.assertEqual(len(g.chips), 1)
        frames(g, 200)
        self.assertEqual(g.chips, [])

    def test_a_slice_that_misses_ends_the_tower(self):
        g = Cheese(1)
        self.over_top(g, 120)
        self.assertTrue(g.over)
        self.assertEqual(g.height, 0)

    def test_it_speeds_up_and_bounces_off_the_sides(self):
        g = Cheese(1)
        slow = g.speed
        g.stack += [(110, 100)] * 30
        self.assertGreater(g.speed, slow)
        for _ in range(400):
            g.step(Pad())
            self.assertTrue(10 <= g.x and g.x + g.w <= 310)

    def test_bestefar_holds_it_still_three_times(self):
        g = Cheese(1)
        for i in range(4):
            x = g.x
            g.step(Pad((), {'B'}))
            frames(g, 10)
            self.assertEqual(g.x == x, i < 3, i)
            frames(g, 60)
        self.assertEqual(g.hands, 0)


class SnowballFort(unittest.TestCase):
    def test_a_snowball_up_a_window_knocks_the_troll_out(self):
        g = Fort(1)
        g.up = {2: ['troll', 200, True]}
        g.x = g.WINDOWS[2]
        g.wait = 999
        g.step(Pad((), {'A'}))
        frames(g, 40)
        self.assertEqual(g.up, {})
        self.assertEqual(g.score, 100)

    def test_quick_hits_count_more_and_gold_trolls_three_times(self):
        g = Fort(1)
        g.up[0] = ['troll', 9, True]
        g.knock(0, g.up[0])
        g.up[1] = ['gold', 9, True]
        g.knock(1, g.up[1])
        self.assertEqual(g.score, 100 + 300 * 2)

    def test_never_hit_bestemor(self):
        g = Fort(1)
        g.score = 500
        g.up[3] = ['bestemor', 9, True]
        g.knock(3, g.up[3])
        self.assertEqual(g.score, 300)

    def test_a_lob_lands_on_dag_unless_he_ducks(self):
        for duck in (False, True):
            g = Fort(1)
            g.wait = 999
            g.throw_at(g.WINDOWS[0])
            g.shots[0][2] = (g.x - g.WINDOWS[0]) / 60
            frames(g, 90, Pad({'DOWN'} if duck else ()))
            self.assertEqual(g.lives, 3 if duck else 2, duck)

    def test_three_hits_and_it_is_over(self):
        g = Fort(1)
        for _ in range(3):
            g.ouch = 0
            g.shots = [[g.x, g.DAG_Y - 10, 0, 0]]
            g.wait = 999
            g.step(Pad())
        self.assertTrue(g.over)


class IceFishing(unittest.TestCase):
    def biting(self, kind='trout'):
        g = Fish(1)
        g.fish = [{'kind': kind, 'x': g.HOLE, 'y': 150.0, 'dir': 1, 'speed': 0.0, 'shy': 0}]
        g.hook = 150.0
        g.rand.random = lambda: 0.0
        g.step(Pad())
        self.assertEqual(g.state, 'bite')
        return g

    def test_up_and_down_move_the_line_within_the_water(self):
        g = Fish(1)
        frames(g, 300, Pad({'DOWN'}))
        self.assertEqual(g.hook, 228)
        frames(g, 300, Pad({'UP'}))
        self.assertEqual(g.hook, g.ICE + 6)

    def test_too_slow_on_a_bite_and_it_gets_away(self):
        g = self.biting()
        frames(g, 50)
        self.assertEqual(g.state, 'line')
        self.assertGreater(g.fish[0]['shy'], 0)

    def test_strike_and_reel_it_in(self):
        g = self.biting()
        g.step(Pad({'A'}, {'A'}))
        self.assertEqual(g.state, 'reel')
        for _ in range(600):
            g.step(Pad({'A'}) if g.tension < 0.7 else Pad())
            if g.state != 'reel':
                break
        self.assertEqual(g.caught, ['trout'])
        self.assertEqual(g.score, FISH['trout'][0])

    def test_hold_on_too_long_and_the_line_snaps(self):
        g = self.biting('salmon')
        g.step(Pad({'A'}, {'A'}))
        frames(g, 200, Pad({'A'}))
        self.assertEqual(g.state, 'line')
        self.assertEqual(g.caught, [])
        self.assertEqual(g.tension, 0)

    def test_the_clock_ends_it(self):
        g = Fish(1)
        frames(g, g.TIME + 5)
        self.assertTrue(g.over)
        self.assertEqual(g.left, 0)


class RoundUp(unittest.TestCase):
    def test_they_run_from_dag(self):
        g = Herd(1)
        d = g.deer[0]
        g.deer = [d]
        d.update(x=150.0, y=130.0, vx=0.0, vy=0.0)
        g.x, g.y = 130.0, 130.0
        frames(g, 20)
        self.assertGreater(d['x'], 155)

    def test_the_fence_lets_them_in_only_at_the_gate(self):
        for y in (Herd.PEN[1] + 6, sum(Herd.GATE) / 2, Herd.PEN[3] - 6):
            g = Herd(1)
            d = g.deer[0]
            g.deer = [d]
            d.update(x=g.PEN[0] - 30.0, y=float(y), vx=0.0, vy=0.0)
            crossed = None
            for _ in range(400):
                g.x, g.y = d['x'] - 20, d['y']          # Dag right behind it, driving it at the fence
                was = d['x'], d['y']
                g.step(Pad())
                if crossed is None and was[0] <= g.PEN[0] < d['x']:
                    crossed = was[1]
            if crossed is not None:
                self.assertTrue(g.GATE[0] <= crossed <= g.GATE[1], (y, crossed))
            if y == sum(Herd.GATE) / 2:
                self.assertTrue(d['in'])

    def test_left_alone_they_do_not_wander_home(self):
        g = Herd(1)
        g.x, g.y = 20.0, 40.0
        frames(g, g.TIME - 10)
        self.assertLess(sum(d['in'] for d in g.deer), len(g.deer))

    def test_penned_they_stay_penned_and_count(self):
        g = Herd(1)
        l, t, rt, b = g.PEN
        for d in g.deer[1:]:
            d.update(x=(l + rt) / 2, y=(t + b) / 2)
        g.x, g.y = 20.0, 40.0
        g.deer[0].update(x=60.0, y=200.0)
        frames(g, 300)
        self.assertEqual(sum(d['in'] for d in g.deer), len(g.deer) - 1)
        self.assertTrue(all(g.penned(d) for d in g.deer[1:]))

    def test_all_home_is_a_bonus_and_a_bigger_herd(self):
        g = Herd(1)
        l, t, rt, b = g.PEN
        for d in g.deer:
            d.update(x=(l + rt) / 2, y=(t + b) / 2)
        g.step(Pad())
        self.assertEqual(g.round, 2)
        self.assertEqual(len(g.deer), 7)
        self.assertGreater(g.score, 500)
        self.assertLess(g.left, Herd.TIME, 'less time in the second round')

    def test_the_clock_ends_it(self):
        g = Herd(1)
        g.x, g.y = 20.0, 40.0
        frames(g, g.TIME + 1)
        self.assertTrue(g.over)


# ---------------------------------------------------------------- tables, tokens and the day
class Tables(unittest.TestCase):
    def setUp(self):
        try:
            os.remove(arcade.path())
        except OSError:
            pass

    def test_a_new_cabinet_has_the_familys_scores_to_beat(self):
        data = arcade.load()
        self.assertEqual(set(data['tables']), set(BY_ID))
        for gid, rows in data['tables'].items():
            self.assertEqual(len(rows), arcade.BOARD)
            self.assertEqual(rows, sorted(rows, key=lambda r: -r[1]))

    def test_a_score_goes_in_its_place_and_pushes_the_last_off(self):
        data = arcade.load()
        rows = data['tables']['fish']
        self.assertIsNone(arcade.place(data, 'fish', rows[-1][1]))
        self.assertEqual(arcade.place(data, 'fish', rows[0][1] + 1), 0)
        last, second = rows[-1], rows[1][1]
        self.assertEqual(arcade.enter(data, 'fish', 'ABC', second + 1), 1)
        self.assertEqual(data['tables']['fish'][1], ['ABC', second + 1])
        self.assertNotIn(last, data['tables']['fish'])
        self.assertEqual(len(data['tables']['fish']), arcade.BOARD)
        self.assertEqual(data['name'], 'ABC')
        arcade.save(data)
        self.assertEqual(arcade.load()['tables']['fish'][1][0], 'ABC')

    def test_a_damaged_file_is_put_right(self):
        for raw in (None, [], {'tables': 5}, {'tables': {'fish': [['abc', 5], ['TOOLONG', 3], ['XYZ', -1], ['OK!', 3]]}},
                    {'tables': {'fish': [1, 2]}, 'daily': {'day': 3}, 'name': 'lowercase'}):
            data = arcade.tidy(raw)
            self.assertEqual(data['tables']['fish'], arcade.HOUSE['fish'])
            self.assertEqual(data['name'], 'DAG')
        data = arcade.tidy({'tables': {'fish': [['ZED', 5], ['ABE', 50]]}, 'name': 'ZED'})
        self.assertEqual(data['tables']['fish'], [['ABE', 50], ['ZED', 5]])
        self.assertEqual(arcade.place(data, 'fish', 1), 2, 'a short table has room')

    def test_each_day_has_its_own_game_in_turn_and_its_own_seed(self):
        days = ['2026-12-%02d' % d for d in range(10, 16)]
        games = [arcade.daily_game(d)[0] for d in days]
        self.assertEqual(sorted(games), sorted(BY_ID))
        self.assertEqual(arcade.daily_game(DAY), arcade.daily_game(DAY))
        gid, seed = arcade.daily_game(DAY)
        self.assertEqual(play(BY_ID[gid](seed), 2000).score, play(BY_ID[gid](seed), 2000).score)

    def test_todays_challenge_is_free_once_and_the_rest_cost_gems(self):
        data = arcade.load()
        slot = dict(saves.new_slot(), gems=15)
        self.assertTrue(arcade.pay(slot, data, DAY, daily=True))
        self.assertEqual(slot['gems'], 15)
        data['daily']['played'] = True
        self.assertTrue(arcade.pay(slot, data, DAY, daily=True))
        self.assertEqual(slot['gems'], 5)
        self.assertFalse(arcade.pay(slot, data, DAY, daily=False))
        self.assertEqual(slot['gems'], 5)
        self.assertTrue(arcade.pay(slot, data, '2026-12-15', daily=True), 'a new day, a new free game')
        self.assertFalse(arcade.pay(None, data, DAY, daily=False))


# ---------------------------------------------------------------- the screens
class Screens(unittest.TestCase):
    def setUp(self):
        try:
            os.remove(arcade.path())
        except OSError:
            pass
        self.g = game()
        self.g.slot = dict(saves.new_slot(), cleared=['1-1'], gems=25)
        self.g.slot_i = None

    def cabinet(self, sel=1):
        self.g.replace(arcade.ArcadeScene(self.g, DAY, sel))
        wait(self.g)
        return self.g.scene

    def test_up_in_the_cabin_opens_the_arcade_and_b_goes_back(self):
        g = self.g
        g.replace(cabin.CabinScene(g))
        wait(g)
        draws(g)
        press(g, 'UP')
        self.assertIsInstance(g.scene, arcade.ArcadeScene)
        draws(g)
        press(g, 'B')
        self.assertIsInstance(g.scene, cabin.CabinScene)

    def test_a_game_costs_gems_and_without_them_it_will_not_start(self):
        g = self.g
        self.cabinet(1)
        press(g, 'A')
        self.assertIsInstance(g.scene, arcade.PlayScene)
        self.assertEqual(g.slot['gems'], 15)
        self.assertEqual(g.scene.gid, 'lights')
        g.slot['gems'] = 5
        self.cabinet(2)
        press(g, 'A')
        self.assertIsInstance(g.scene, arcade.ArcadeScene)
        self.assertEqual(g.slot['gems'], 5)
        draws(g)

    def test_todays_challenge_is_free_and_seeded_by_the_day(self):
        g = self.g
        self.cabinet(0)
        press(g, 'A')
        self.assertEqual(g.slot['gems'], 25)
        self.assertTrue(g.scene.daily)
        gid, seed = arcade.daily_game(DAY)
        self.assertEqual(g.scene.gid, gid)
        self.assertTrue(arcade.load()['daily']['played'])

    def test_a_game_over_with_a_good_score_asks_for_letters_and_keeps_them(self):
        g = self.g
        self.cabinet(5)          # ice fishing
        press(g, 'A')
        play_scene = g.scene
        play_scene.g.score = 999
        play_scene.g.over = True
        wait(g, 120)
        self.assertIsInstance(g.scene, arcade.ResultScene)
        self.assertTrue(g.scene.naming)
        draws(g)
        press(g, 'UP')                  # D A G -> E A G
        press(g, 'A')
        press(g, 'DOWN')                # A -> Z
        press(g, 'A')
        press(g, 'A')
        self.assertFalse(g.scene.naming)
        self.assertEqual(g.scene.row, 0)
        draws(g)
        self.assertEqual(arcade.load()['tables']['fish'][0], ['EZG', 999])
        wait(g, 40)
        press(g, 'A')
        self.assertIsInstance(g.scene, arcade.ArcadeScene)
        self.assertEqual(g.scene.sel, 5, 'back where it was')

    def test_a_poor_score_goes_straight_to_the_table(self):
        g = self.g
        g.replace(arcade.ResultScene(g, 'fish', 1))
        wait(g)
        self.assertFalse(g.scene.naming)
        draws(g)

    def test_start_pauses_and_b_then_stops_the_game_with_its_score(self):
        g = self.g
        self.cabinet(4)
        press(g, 'A')
        wait(g, 30)
        press(g, 'START')
        self.assertTrue(g.scene.paused)
        t = g.scene.g.t
        wait(g, 10)
        self.assertEqual(g.scene.g.t, t)
        draws(g)
        press(g, 'B')
        self.assertTrue(g.scene.g.over)

    def test_every_game_draws_at_its_start_and_through_its_play(self):
        g = self.g
        for G in GAMES:
            s = arcade.PlayScene(g, G.id, seed=2)
            g.replace(s)
            bot = BOTS[G.id]
            for i in range(600):
                s.g.step(bot(s.g))
                if i % 150 == 0:
                    draws(g)
            s.g.over = True
            draws(g)

    def test_the_daily_best_is_kept_for_the_day(self):
        g = self.g
        gid, _ = arcade.daily_game(DAY)
        g.replace(arcade.ResultScene(g, gid, 5, daily=True, day=DAY))
        g.replace(arcade.ResultScene(g, gid, 3, daily=True, day=DAY))
        self.assertEqual(arcade.load()['daily']['best'], 5)
        draws(g)
