"""The classic platformer extras: the checkpoint's power-up, the Selbu star, extra lives,
hidden boxes, springboards, leaping salmon, the hurry-up clock and chains worth a life."""
import unittest

from tests.helpers import Body, T, critter, flat_level, inp, run, stand, world
from game import level as level_mod, levelcheck
from game.consts import H
from game.world import HURRY, SHELL_POINTS, STAR_TIME, STOMP_POINTS


def hit_from_below(w, tx, ty=9):
    """Jump straight up into the tile at column tx."""
    P = stand(w, tx)
    P.x = tx * T + 2
    w.step(inp(jump=True, jump_pressed=True))
    for _ in range(40):
        w.step(inp(jump=True))
        if w.rows[ty][tx] == 'U':
            break
    return P


def collect(w, kind):
    """Wait for the item to come out of its box, then hand it to Dag."""
    for _ in range(60):
        w.step(inp())
        it = next((i for i in w.items if i.type == kind and i.rise <= 0), None)
        if it:
            w.P.x, w.P.y = it.x, it.y
            w.step(inp())
            return
    raise AssertionError(f'no {kind} came out')


class Checkpoint(unittest.TestCase):
    def pass_checkpoint(self, size):
        w = world()
        stand(w, w.L.checkpoint - 1, size)
        run(w, 30, right=True)
        self.assertTrue(w.checkpoint)
        return w

    def test_small_dag_grows_when_he_passes_the_checkpoint(self):
        w = self.pass_checkpoint(0)
        self.assertEqual(w.P.size, 1)
        self.assertEqual(w.run['size'], 1)
        self.assertIn(('sfx', 'power'), w.events)

    def test_bigger_dag_keeps_what_he_has(self):
        self.assertEqual(self.pass_checkpoint(1).P.size, 1)
        self.assertEqual(self.pass_checkpoint(2).P.size, 2)

    def test_it_happens_only_once(self):
        w = self.pass_checkpoint(0)
        w.hurt()
        w.P.inv = 0
        run(w, 30, left=True)
        run(w, 60, right=True)
        self.assertEqual(w.P.size, 0)


class Star(unittest.TestCase):
    def starry(self):
        w = world(flat_level(rows={9: '.' * 10 + 'N'}))
        hit_from_below(w, 10)
        collect(w, 'star')
        self.assertGreater(w.P.star, STAR_TIME - 5)
        return w

    def test_a_star_brick_looks_like_a_brick_but_gives_a_star(self):
        w = world(flat_level(rows={9: '.' * 10 + 'N'}))
        self.assertTrue(w.solid_at(10, 9))
        hit_from_below(w, 10)
        self.assertEqual(w.rows[9][10], 'U')
        self.assertEqual([i.type for i in w.items], ['star'])

    def test_the_star_bounces_along(self):
        w = world(flat_level(rows={9: '.' * 10 + 'N'}))
        hit_from_below(w, 10)
        w.P.x = 2 * T
        run(w, 40)
        s = w.items[0]
        ys = []
        for _ in range(60):
            w.step(inp())
            ys.append(s.y)
        self.assertGreater(max(ys) - min(ys), 16, 'it bounces')
        self.assertGreater(s.vx, 0)

    def test_with_a_star_enemies_are_knocked_out_by_touch_and_nothing_hurts(self):
        w = self.starry()
        P = w.P
        for kind in ('hedgehog', 'lemming', 'snail'):
            e = critter(P.x + 4, P.y + P.h - 14, kind)
            w.enemies.append(e)
            w.step(inp())
            self.assertEqual(e.state, 'flip', kind)
        self.assertEqual((P.size, w.state), (0, 'play'))
        w.hurt()
        self.assertEqual(w.state, 'play')

    def test_the_star_wears_off(self):
        w = self.starry()
        run(w, STAR_TIME)
        self.assertEqual(w.P.star, 0)
        w.hurt()
        self.assertEqual(w.state, 'dying')

    def test_a_pit_still_takes_a_starry_dag(self):
        w = self.starry()
        w.P.y = H + 20
        w.step(inp())
        self.assertEqual(w.state, 'dying')
        self.assertEqual(w.P.star, 0)


class ExtraLives(unittest.TestCase):
    def test_a_life_box_gives_dags_hat_and_a_life(self):
        w = world(flat_level(rows={9: '.' * 10 + 'L'}))
        hit_from_below(w, 10)
        lives = w.run['lives']
        collect(w, 'life')
        self.assertEqual(w.run['lives'], lives + 1)
        self.assertIn(('sfx', 'oneup'), w.events)

    def test_a_hidden_box_cannot_be_seen_or_stood_on(self):
        w = world(flat_level(rows={9: '.' * 10 + 'H'}))
        self.assertFalse(w.solid_at(10, 9))
        P = stand(w, 10)
        P.y = 6 * T
        P.on = False
        run(w, 40)
        self.assertEqual(P.y + P.h, 13 * T, 'he fell straight through it')
        self.assertEqual(w.rows[9][10], 'H')

    def test_a_hidden_box_is_found_by_jumping_into_it(self):
        w = world(flat_level(rows={9: '.' * 10 + 'H'}))
        P = hit_from_below(w, 10)
        self.assertEqual(w.rows[9][10], 'U')
        self.assertTrue(w.solid_at(10, 9))
        self.assertEqual([i.type for i in w.items], ['life'])
        self.assertGreaterEqual(P.y, 10 * T - 0.01, 'and he bumped his head on it')

    def test_long_stomp_chains_end_in_extra_lives(self):
        w = world()
        lives = w.run['lives']
        for _ in range(len(STOMP_POINTS)):
            w.bounce(inp())
        self.assertEqual(w.run['lives'], lives)
        w.bounce(inp())
        w.bounce(inp())
        self.assertEqual(w.run['lives'], lives + 2)

    def test_a_shell_that_knocks_out_enough_enemies_earns_lives(self):
        w = world()
        P = stand(w, 2)
        shell = critter(5 * T, 13 * T - 14, 'snail')
        shell.state, shell.vx, shell.grace = 'kicked', 3.6, 99
        w.enemies = [shell] + [critter((8 + i * 2) * T, 13 * T - 14) for i in range(len(SHELL_POINTS) + 1)]
        lives = w.run['lives']
        run(w, 120)
        self.assertEqual(w.run['lives'], lives + 1)


class Springboard(unittest.TestCase):
    def jump_on(self, hold):
        w = world(flat_level(rows={12: '.' * 10 + 'j'}))
        P = stand(w, 10)
        P.y = 9 * T
        P.on = False
        top = P.y
        for _ in range(80):
            w.step(inp(jump=hold))
            top = min(top, P.y)
        return w, top

    def test_landing_on_a_springboard_launches_dag(self):
        w, top = self.jump_on(False)
        self.assertIn(('sfx', 'spring'), w.events)
        on_spring = w.springs[0].y - w.P.h
        self.assertLess(top, on_spring - 2 * T)

    def test_holding_jump_goes_much_higher(self):
        _, low = self.jump_on(False)
        _, high = self.jump_on(True)
        self.assertLess(high, low - 3 * T)

    def test_it_is_an_obstacle_from_the_side(self):
        w = world(flat_level(rows={12: '.' * 10 + 'j'}))
        P = stand(w, 7)
        run(w, 60, right=True)
        self.assertLessEqual(P.x + P.w, w.springs[0].x + 0.01)

    def test_the_level_checker_knows_a_spring_reaches_high(self):
        rows = {y: ('.' * 14 + 'G' * 46) for y in range(5, 13)}
        L = flat_level(rows=rows)
        self.assertFalse(levelcheck.reaches_goal(L))
        rows[12] = '.' * 11 + 'j' + '..' + 'G' * 46
        self.assertTrue(levelcheck.reaches_goal(flat_level(rows=rows)))


class Salmon(unittest.TestCase):
    def pond(self):
        gap = 'G' * 20 + '.' * 4 + 'G' * 36
        return world(flat_level(rows={13: gap, 14: gap[:21] + 'f' + gap[22:]}))

    def test_a_salmon_waits_under_the_water_until_dag_is_near(self):
        w = self.pond()
        stand(w, 3)
        run(w, 200)
        s = w.enemies[0]
        self.assertEqual(s.state, 'wait')
        self.assertGreater(s.y, H)

    def test_it_leaps_up_in_an_arc_and_falls_back(self):
        w = self.pond()
        P = stand(w, 15)
        P.inv = 9999
        s = w.enemies[0]
        top, states = H, set()
        for _ in range(300):
            w.step(inp())
            top = min(top, s.y)
            states.add(s.state)
        self.assertLess(top, 10 * T, 'it jumps well above the ground')
        self.assertEqual(states, {'wait', 'leap'})

    def test_touching_it_hurts_and_stomping_it_knocks_it_out(self):
        w = self.pond()
        P = stand(w, 19, size=1)
        P.x = 20 * T - P.w + 4            # at the water's edge
        s = w.enemies[0]
        s.active, s.state, s.x, s.y, s.vy = True, 'leap', s.lo, P.y + 2, -1
        w.step(inp())
        self.assertEqual(P.size, 0)
        w = self.pond()
        P = stand(w, 15)
        s = w.enemies[0]
        P.x, P.y, P.vy, P.on = s.lo, 8 * T, 3, False
        s.active, s.state, s.x, s.y, s.vy = True, 'leap', s.lo, P.y + P.h - 2, 0
        w.step(inp())
        self.assertEqual(s.state, 'flip')
        self.assertLess(P.vy, 0)

    def test_it_always_comes_down_in_its_own_water(self):
        w = self.pond()
        P = stand(w, 30)                  # far to the right: it leaps that way
        P.inv = 9999
        s = w.enemies[0]
        s.active = True
        for _ in range(400):
            w.step(inp())
            if s.state == 'leap':
                self.assertTrue(20 * T <= s.x and s.x + s.w <= 24 * T, s.x)

    def test_a_waiting_salmon_cannot_be_hit(self):
        w = self.pond()
        s = w.enemies[0]
        s.active = True
        shell = critter(s.x, s.y, 'snail')
        shell.state, shell.vx = 'kicked', 0.1
        w.snowballs = [Body(s.x, s.y, 6, 6, t=0, bounces=0)]
        w.enemies.append(shell)
        w.update_snowballs()
        w.update_enemies(inp())
        self.assertEqual(s.state, 'wait')

    def test_the_checker_wants_open_water_under_a_salmon(self):
        L = flat_level(rows={14: '.' * 10 + 'f' + 'G' * 49})
        self.assertIn('the salmon at column 10 has no open water to leap from', levelcheck.problems(L))


class Hurry(unittest.TestCase):
    def test_the_clock_says_hurry_once_at_a_hundred_seconds(self):
        w = world()
        stand(w, 3)
        w.time = HURRY + 1
        run(w, 24 * 3)
        self.assertTrue(w.hurry)
        self.assertEqual(w.events.count(('banner', 'HURRY!')), 1)
        self.assertEqual(w.events.count(('sfx', 'hurry')), 1)

    def test_a_short_level_never_says_hurry(self):
        w = world(flat_level(time=90))
        stand(w, 3)
        run(w, 24 * 3)
        self.assertNotIn(('banner', 'HURRY!'), w.events)


class Levels(unittest.TestCase):
    def test_the_campaign_uses_every_new_thing(self):
        found = set()
        for lid in ('1-1', '1-2', '1-3', '2-3', '3-2', '4-2', '5-2'):
            L = level_mod.load(lid)
            found |= {k for k, _, _ in L.ents} & {'spring', 'salmon'}
            found |= {c for row in L.rows for c in row} & set('NLH')
        self.assertEqual(found, {'spring', 'salmon', 'N', 'L', 'H'})


if __name__ == '__main__':
    unittest.main()
