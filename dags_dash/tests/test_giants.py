"""The four giants of the outer realms: each is only beaten by using its realm's own trick."""
import unittest

from tests.helpers import T, game, inp, world
from tests.test_bosses import drop_on_boss, enter_arena
from tests.test_scenes import draws, wait
from game import bosses, campaign, level as level_mod, levelcheck, saves, scenes
from game.world import BOLT_LAST, World

NEW = ('7-B', '8-B', '9-B', '10-B')


def until(w, test, frames=4000, **held):
    """Step with a Dag who can't be hurt until test(w) is true."""
    for _ in range(frames):
        w.P.inv = 999
        w.step(inp(**held))
        if test(w):
            return
    raise AssertionError('it never happened')


class Arenas(unittest.TestCase):
    def test_every_outer_realm_ends_with_a_giant_beyond_its_last_level(self):
        for realm in campaign.REALMS:
            self.assertEqual(levelcheck.problems(level_mod.load(realm.boss)), [])
            self.assertEqual(campaign.linked(realm.boss), [realm.levels[-1]])
        self.assertEqual(len(campaign.GIANTS), 9)

    def test_they_count_as_giants_for_the_king(self):
        by = [s for s in campaign.linked(campaign.KING)]
        self.assertFalse(campaign.unlocked(by + ['7-B'], campaign.KING))
        self.assertTrue(campaign.unlocked(by + ['7-B', '10-B'], campaign.KING))

    def test_meeting_one_before_the_fight_starts_is_harmless(self):
        for lid in NEW:
            w = enter_arena(lid)
            w.step(inp())
            self.assertEqual(w.boss.state, 'intro')
            w.P.inv, size = 0, w.P.size
            w.P.x, w.P.y = w.boss.x + 5, w.boss.y + 10
            w.step(inp())
            self.assertEqual((w.state, w.P.size), ('play', size), lid)

    def test_a_stomp_never_costs_dag_a_hit(self):
        """A hit must not be punished by what the giant does next, wherever he bounces."""
        for lid in NEW:
            for held in ({}, {'left': True}, {'right': True}):
                w = enter_arena(lid)
                w.step(inp())
                b = w.boss
                w.hazards = [h for h in w.hazards if h.kind == 'press']
                b.x = w.L.arena * T + 150
                b.y = 13 * T - b.h
                b.state, b.t = b.STOMP[0], 100
                if lid == '7-B':
                    w.drain = b.DRY
                w.set_size(1)
                w.P.inv = 0
                drop_on_boss(w)
                w.step(inp())
                self.assertEqual(b.hp, b.hp_max - 2, lid)
                for _ in range(45):
                    w.step(inp(**held))
                self.assertEqual((w.P.size, w.P.inv), (1, 0), (lid, held))


class TheKraken(unittest.TestCase):
    def test_the_arm_bubbles_first_and_then_hurts(self):
        w = enter_arena('7-B')
        until(w, lambda w: any(h.kind == 'tentacle' for h in w.hazards))
        arm = next(h for h in w.hazards if h.kind == 'tentacle')
        w.P.inv = 0
        for _ in range(arm.WARN - 4):
            w.P.x, w.P.y = arm.x, 180
            w.step(inp())
        self.assertEqual((w.state, arm.h), ('play', 0))
        for _ in range(20):
            w.step(inp())
        self.assertEqual(w.state, 'dying')

    def test_there_is_never_more_than_one_wave_of_arms_up(self):
        for hp in (6, 2):
            w = enter_arena('7-B')
            w.boss.hp = hp
            waves = 0
            for _ in range(1200):
                w.P.inv = 999
                w.step(inp())
                up = {h.t for h in w.hazards if h.kind == 'tentacle' and h.out > 0}
                self.assertLessEqual(len(up), 1)
                waves = max(waves, len(up))
            self.assertEqual(waves, 1)

    def test_it_drinks_the_fjord_dry_and_gives_it_back(self):
        w = enter_arena('7-B')
        full = w.surface()
        until(w, lambda w: w.boss.state == 'full')
        self.assertGreaterEqual(w.surface(), 13 * T)
        self.assertFalse(w.in_water(w.P))
        self.assertEqual(w.pull, 0)
        self.assertTrue(w.boss.stompable())
        until(w, lambda w: w.boss.state == 'lurk')
        self.assertEqual(w.surface(), full)

    def test_it_pulls_dag_towards_its_mouth_while_it_drinks(self):
        w = enter_arena('7-B')
        until(w, lambda w: w.boss.state == 'drink')
        before = abs(w.P.x - w.boss.x)
        until(w, lambda w: w.boss.t < 60)
        self.assertLess(abs(w.P.x - w.boss.x), before)

    def test_beaten_it_stops_pulling(self):
        w = enter_arena('7-B')
        w.pull = 0.4
        w.boss.hit(w, 99)
        self.assertEqual((w.state, w.pull), ('won', 0.0))


class TheDraug(unittest.TestCase):
    def call(self, dx):
        """He calls the lightning with Dag dx away from right under him."""
        w = enter_arena('8-B')
        until(w, lambda w: w.boss.state == 'drift')
        w.boss.t = 2
        b = w.boss
        b.x = w.L.arena * T + 140
        w.P.x = b.x + b.w / 2 - w.P.w / 2 + dx
        until(w, lambda w: b.state == 'call')
        until(w, lambda w: b.state != 'call')
        return w

    def test_the_lightning_meant_for_dag_hits_him_if_he_is_in_the_way(self):
        w = self.call(0)
        self.assertEqual(w.boss.state, 'drop')
        until(w, lambda w: w.boss.state == 'dazed')
        self.assertTrue(w.boss.stompable())

    def test_it_misses_him_otherwise(self):
        self.assertEqual(self.call(90).boss.state, 'drift')

    def test_he_tires_by_himself_in_the_end(self):
        w = enter_arena('8-B')
        calls = 0
        for _ in range(3000):
            w.P.inv = 999
            before = w.boss.state
            w.P.x = w.L.arena * T + (20 if w.boss.x > w.L.arena * T + 140 else 290)
            w.step(inp())
            calls += before == 'drift' and w.boss.state == 'call'
            if w.boss.state == 'drop':
                break
        self.assertEqual((w.boss.state, calls), ('drop', w.boss.PATIENCE))

    def test_the_bolt_warns_before_it_strikes(self):
        w = enter_arena('8-B')
        until(w, lambda w: w.boss.state == 'call')
        w.P.inv = 0
        for _ in range(40):
            w.step(inp())
        self.assertEqual(w.state, 'play')
        self.assertGreater(w.bolt_t, BOLT_LAST)

    def test_other_levels_have_no_lightning_of_their_own_accord(self):
        self.assertFalse(level_mod.load('8-B').storm)
        w = world()
        for _ in range(700):
            w.P.inv = 999
            w.step(inp())
            self.assertEqual(w.bolt_t, 0)


class TheWolf(unittest.TestCase):
    def test_three_leaps_then_a_howl_then_it_pants(self):
        w = enter_arena('9-B')
        seen = []
        for _ in range(1500):
            w.P.inv = 999
            w.step(inp())
            if not seen or seen[-1] != w.boss.state:
                seen.append(w.boss.state)
            if w.boss.state == 'pant':
                break
        self.assertEqual(seen.count('leap'), 3)
        self.assertEqual(seen[-2:], ['howl', 'pant'])

    def test_it_leaps_high_enough_to_run_under(self):
        w = enter_arena('9-B')
        until(w, lambda w: w.boss.state == 'leap')
        low = []
        until(w, lambda w: low.append(w.boss.y + w.boss.h) or w.boss.state != 'leap')
        clear = sum(y < 13 * T - 30 for y in low)
        self.assertGreater(clear, 60, 'a second to get under it, even when big')

    def test_every_moon_stone_is_down_before_it_rests(self):
        for hp in (6, 2):
            w = enter_arena('9-B')
            w.boss.hp = hp
            until(w, lambda w: any(h.kind == 'moonrock' for h in w.hazards))
            until(w, lambda w: w.boss.state == 'pant')
            self.assertEqual([h for h in w.hazards if h.kind == 'moonrock' and h.y < 12 * T], [])


class TheIronTroll(unittest.TestCase):
    def ready(self):
        w = enter_arena('10-B')
        until(w, lambda w: w.boss.state == 'walk')
        return w

    def test_only_a_press_gets_through_its_plates(self):
        w = self.ready()
        b = w.boss
        self.assertFalse(b.stompable())
        self.assertFalse(b.vulnerable())
        press = next(h for h in w.hazards if h.kind == 'press')
        b.x = press.x - 3
        press.state, press.vy, press.y = 'fall', 3, b.y - 24
        until(w, lambda w: b.state == 'flat', 40)
        self.assertTrue(b.stompable())
        self.assertEqual(press.state, 'rise', 'the press goes back up, out of the way')
        self.assertEqual(b.hp, b.hp_max, 'the stomp is left to Dag')

    def test_it_throws_nothing_at_point_blank(self):
        w = self.ready()
        w.boss.t = 1
        for _ in range(120):
            w.P.inv = 999
            w.P.x = w.boss.x + 60
            w.step(inp())
            self.assertNotEqual(w.boss.state, 'throw')

    def test_the_relaxed_way_it_lies_longer_and_stands_dazed_after_a_stomp(self):
        long = {}
        for easy in (False, True):
            w = self.ready()
            w.easy = easy
            b = w.boss
            press = next(h for h in w.hazards if h.kind == 'press')
            b.x = press.x - 3
            press.state, press.vy, press.y = 'fall', 3, b.y - 24
            until(w, lambda w: b.state == 'flat', 40)
            long[easy] = b.t
            b.hit(w, 1)
            w.P.inv = 999
            x = b.x
            for _ in range(40):
                w.step(inp())
            self.assertEqual(b.x == x, easy)
        self.assertGreater(long[True], long[False] + 60)

    def test_the_presses_still_hang_there_when_it_is_beaten(self):
        w = self.ready()
        w.boss.hit(w, 99)
        self.assertEqual(sum(h.kind == 'press' for h in w.hazards), 3)


class Drawing(unittest.TestCase):
    def test_every_state_of_every_new_giant_draws(self):
        g = game()
        g.slot = saves.new_slot()
        for lid in NEW:
            g.replace(scenes.PlayScene(g, level_mod.load(lid)))
            w = g.scene.world
            w.P.x, w.cam = w.L.arena * T + 160, w.L.arena * T - 1
            seen = set()
            for n in range(1500):
                w.P.inv = 999
                if lid == '10-B':
                    w.P.x = w.L.arena * T + (30 if n // 400 % 2 else 280)
                wait(g)
                if w.boss.state not in seen or any(h.t % 30 == 20 for h in w.hazards):
                    seen.add(w.boss.state)
                    draws(g)
            self.assertTrue(set(w.boss.STOMP) <= seen, (lid, seen))
            w.boss.hit(w, 99)
            wait(g, 20)
            draws(g)


class Round2(unittest.TestCase):
    def test_both_ways_to_play_change_every_giants_strength(self):
        for lid in campaign.GIANTS:
            hp = [World(level_mod.load(lid), **kw).boss.hp for kw in ({}, {'hard': True}, {'easy': True})]
            self.assertEqual(hp, [hp[0], hp[0] + 2, hp[0] - 2], lid)
            self.assertIsInstance(World(level_mod.load(lid)).boss, bosses.Boss)
