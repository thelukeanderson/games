"""Bosses: they wait for Dag, shut him in, cycle through their patterns, and can be beaten."""
import unittest

from tests.helpers import Body, T, inp, run, world
from game import bosses, campaign, level as level_mod
from game.world import World

BOSS_LEVELS = campaign.GIANTS


def enter_arena(lid):
    w = world(level_mod.load(lid))
    P = w.P
    P.x = w.L.arena * T + 160
    P.y = 13 * T - P.h
    w.cam = w.L.arena * T - 1        # Dag was put here, so bring the camera along too
    w.step(inp())
    return w


def lead(w, n):
    """The Iron Troll only gets under a press if somebody leads it there: run to and fro."""
    if w.L.boss == 'iron' and w.state == 'play':
        w.P.x = w.L.arena * T + (30 if n // 400 % 2 else 280)


def drop_on_boss(w):
    b, P = w.boss, w.P
    P.x = b.x + b.w / 2 - P.w / 2
    P.y = b.y - P.h - 1
    P.vy = 3
    P.on = False


def fight(lid, frames=30000):
    """Play the fight with an invincible Dag who stomps the boss whenever it is open to it."""
    w = enter_arena(lid)
    for n in range(frames):
        w.P.inv = 999
        if w.boss.stompable() and w.state == 'play':
            drop_on_boss(w)
        else:
            lead(w, n)
        w.step(inp())
        if w.result:
            return w, n
    return w, frames


class Bosses(unittest.TestCase):
    def test_every_world_ends_with_its_boss(self):
        kinds = [level_mod.load(lid).boss for lid in BOSS_LEVELS]
        self.assertEqual(kinds, ['moose', 'mole', 'eagle', 'troll', 'king', 'kraken', 'draug', 'wolf', 'iron'])
        for lid in BOSS_LEVELS:
            w = world(level_mod.load(lid))
            self.assertIsInstance(w.boss, bosses.Boss, lid)

    def test_a_boss_waits_until_the_camera_stops_at_its_arena(self):
        for lid in BOSS_LEVELS:
            w = world(level_mod.load(lid))
            run(w, 30)
            self.assertEqual(w.boss.state, 'wait', lid)
            w = enter_arena(lid)
            w.step(inp())
            self.assertTrue(w.arena_locked(), lid)
            self.assertEqual(w.boss.state, 'intro', lid)

    def test_walking_into_the_arena_shuts_the_gate(self):
        for lid in BOSS_LEVELS:
            w = world(level_mod.load(lid))
            w.P.x = (w.L.arena - 4) * T      # just past the pillar before the arena
            w.cam = max(0, w.P.x - 100)
            for n in range(400):
                w.P.inv = 999
                # hopping now and then, over the troll's pipe at the arena's mouth
                w.step(inp(right=True, jump=n % 40 < 20, jump_pressed=n % 40 == 0))
                if w.gate:
                    break
            self.assertTrue(w.gate, lid)
            self.assertGreater(w.P.x, w.L.arena * T, lid)

    def test_entering_the_arena_shuts_the_gate_and_names_the_boss(self):
        w = enter_arena('1-B')
        w.step(inp())
        self.assertTrue(all(w.rows[y][w.L.arena - 1] == 'S' for y in range(13)))
        self.assertIn(('banner', 'THE GREAT MOOSE'), w.events)

    def test_the_camera_stops_at_the_arena(self):
        w = enter_arena('2-B')
        w.P.x = (w.L.len - 3) * T
        run(w, 5)
        self.assertEqual(w.cam, w.L.arena * T)

    def test_once_the_gate_closes_dag_cannot_walk_back_out_of_the_arena(self):
        w = enter_arena('2-B')
        w.step(inp())
        self.assertTrue(w.gate)
        w.P.x = w.L.arena * T + 4
        run(w, 60, left=True)
        self.assertEqual(w.cam, w.L.arena * T)
        self.assertGreaterEqual(w.P.x, w.cam)

    def test_every_boss_pattern_opens_up_for_a_stomp(self):
        for lid in BOSS_LEVELS:
            w = enter_arena(lid)
            seen = False
            for n in range(1500):
                w.P.inv = 999
                lead(w, n)
                w.step(inp())
                if w.boss.stompable():
                    seen = True
                    break
            self.assertTrue(seen, f'{lid}: the boss never became stompable')

    def test_a_stomp_does_two_damage_and_the_boss_shrugs_off_hits_for_a_moment(self):
        w = enter_arena('1-B')
        b = w.boss
        b.state, b.t = 'dazed', 100
        drop_on_boss(w)
        w.step(inp())
        self.assertEqual(b.hp, b.hp_max - 2)
        self.assertGreater(b.inv, 0)
        self.assertLess(w.P.vy, 0, 'Dag bounces off')
        self.assertFalse(b.stompable())

    def test_a_snowball_does_one_damage(self):
        w = enter_arena('4-B')
        b = w.boss
        b.state, b.t = 'dazed', 200
        w.set_size(2)
        w.P.x = b.x - 40
        w.P.face = 1
        w.step(inp(run=True, run_pressed=True))
        for _ in range(60):
            w.P.inv = 999
            w.step(inp())
            if b.hp < b.hp_max:
                break
        self.assertEqual(b.hp, b.hp_max - 1)

    def test_bumping_into_a_boss_that_is_not_dazed_hurts(self):
        w = enter_arena('4-B')
        b = w.boss
        b.state, b.t = 'walk', 100
        w.set_size(1)
        P = w.P
        P.x, P.y = b.x - 4, 13 * T - P.h
        w.step(inp(right=True))
        self.assertEqual(P.size, 0)

    # the state each boss is in when it can be stomped
    OPEN = {'1-B': 'dazed', '2-B': 'rest', '3-B': 'landed', '4-B': 'dazed', '5-B': 'dazed'}

    def test_a_stomp_never_costs_dag_a_hit_whichever_way_he_goes_next(self):
        # Dag can be hurt here: after the stomp he comes back down onto a boss that is
        # getting up, and that must not count against him
        for lid, state in self.OPEN.items():
            for hold in ({}, {'left': True}, {'right': True}, {'jump': True}):
                w = enter_arena(lid)
                b = w.boss
                w.set_size(1)
                b.state, b.t = state, 100
                drop_on_boss(w)
                w.step(inp())
                self.assertEqual(b.hp, b.hp_max - 2, lid)
                for _ in range(45):
                    w.step(inp(**hold))
                self.assertEqual((w.P.size, w.state), (1, 'play'), f'{lid} holding {hold or "nothing"}')

    def test_a_boss_that_was_just_hit_pushes_dag_aside_instead_of_hurting_him(self):
        w = enter_arena('4-B')
        b = w.boss
        b.state, b.t, b.inv, b.stomped = 'walk', 100, 30, 30
        w.set_size(1)
        P = w.P
        P.x, P.y = b.x - 4, 13 * T - P.h
        w.step(inp(right=True))
        self.assertEqual(P.size, 1)
        self.assertLessEqual(P.x + P.w, b.x + 0.01)

    def test_a_boss_hit_by_a_snowball_is_still_dangerous_to_bump(self):
        w = enter_arena('4-B')
        b = w.boss
        b.state, b.t = 'dazed', 200
        w.snowballs = [Body(b.x + 4, b.y + 10, 6, 6, t=0, bounces=0)]
        w.update_snowballs()
        self.assertGreater(b.inv, 0, 'the snowball hit it')
        b.state, b.t = 'walk', 100
        w.set_size(1)
        P = w.P
        P.x, P.y = b.x - 4, 13 * T - P.h
        w.step(inp(right=True))
        self.assertEqual(P.size, 0)

    def test_a_stomp_on_a_boss_leaves_no_ground_jump_behind(self):
        w = enter_arena('1-B')
        b = w.boss
        b.state, b.t = 'dazed', 100
        drop_on_boss(w)
        w.P.coyote = 5                      # he had only just left the ground
        w.step(inp())
        self.assertEqual(w.P.coyote, 0)

    def test_dag_shoved_against_the_end_wall_stays_on_the_map_and_can_jump(self):
        # a crash seen in play: pushed past the arena's end, his head hit the wall beyond the map
        w = enter_arena('1-B')
        P = w.P
        P.x = w.L.len * T                    # where a boss shove left him
        w.step(inp(jump=True, jump_pressed=True))
        run(w, 30, jump=True)
        self.assertLessEqual(P.x + P.w, w.L.len * T)
        w.bump_tile(w.L.len, 5)              # and bumping off the map does nothing

    def test_a_giant_by_the_wall_never_shoves_dag_out_even_in_mid_pound(self):
        # found by random play in 3-B: hanging in a ground pound, he stayed outside the map
        for side in ('right', 'left'):
            w = enter_arena('3-B')
            run(w, 2)
            P, b = w.P, w.boss
            self.assertTrue(w.gate)
            edge = w.L.len * T if side == 'right' else w.cam
            b.x = edge - b.w if side == 'right' else edge
            P.x = edge - P.w if side == 'right' else edge
            P.y, P.pound, P.on = b.y + b.h / 2, 5, False
            P.vy, b.state, b.stomped, b.inv = 0.0, 'walk', 9, 0
            b.touch(w)
            self.assertGreaterEqual(P.x, w.cam, side)
            self.assertLessEqual(P.x + P.w, w.L.len * T, side)

    def test_a_kicked_shell_hurts_a_boss_that_is_open_to_it(self):
        w = enter_arena('4-B')
        b = w.boss
        b.state, b.t = 'dazed', 200
        s = Body(b.x - 16, b.y + b.h - 14, 14, 14, type='snail', vx=3.6, state='kicked', active=True, t=0, grace=0, chain=0)
        w.enemies = [s]
        for _ in range(10):
            w.P.inv = 99
            w.step(inp())
        self.assertEqual(b.hp, b.hp_max - 1)
        self.assertEqual(w.enemies, [], 'the shell is used up')

    def test_a_snowball_passes_a_boss_that_is_not_open_to_it(self):
        w = enter_arena('1-B')
        b = w.boss
        b.state, b.t = 'charge', 200
        w.snowballs = [Body(b.x + 4, b.y + 10, 6, 6, t=0, bounces=0)]
        w.update_snowballs()
        self.assertEqual(b.hp, b.hp_max)

    def test_the_mole_bursting_up_under_dag_hurts_him(self):
        w = enter_arena('2-B')
        b = w.boss
        w.set_size(1)
        b.state, b.t = 'rumble', 1
        w.P.x, w.P.y = b.x + 4, 13 * T - w.P.h
        w.step(inp())
        self.assertEqual(w.P.size, 0)

    def test_the_furious_king_leaps_twice_in_a_row(self):
        w = enter_arena('5-B')
        b = w.boss
        b.hp = b.hp_max // 2
        b.state, b.t = 'walk', 1
        leaps, was_air = 0, False
        for _ in range(400):
            w.P.inv = 999
            w.step(inp())
            if b.state == 'air' and not was_air:
                leaps += 1
            was_air = b.state == 'air'
            if b.state == 'dazed':
                break
        self.assertEqual(leaps, 2)

    def test_every_boss_can_be_beaten(self):
        for lid in BOSS_LEVELS:
            w, n = fight(lid)
            self.assertEqual(w.result, 'cleared', f'{lid}: not beaten after {n} frames (hp {w.boss.hp})')
            self.assertEqual(w.boss.state, 'defeated')

    def test_beating_a_boss_is_worth_a_bonus(self):
        w, _ = fight('3-B')
        self.assertGreaterEqual(w.level_score, 5000)

    def test_the_mole_cannot_be_touched_while_underground(self):
        w = enter_arena('2-B')
        b = w.boss
        b.state, b.t, b.shown = 'under', 100, False
        w.set_size(1)
        w.P.x, w.P.y = b.x, b.y + b.h - w.P.h
        w.step(inp())
        self.assertEqual(w.P.size, 1)

    def test_a_hurt_moose_shakes_snails_down_when_it_hits_the_wall(self):
        w = enter_arena('1-B')
        b = w.boss
        b.hp = 4
        b.state, b.face, b.vx = 'charge', 1, 3
        before = len(w.enemies)
        for _ in range(200):
            w.P.inv = 999
            w.step(inp())
            if b.state == 'dazed':
                break
        self.assertEqual(b.state, 'dazed')
        self.assertEqual(len(w.enemies), before + 1)

    def test_the_forest_troll_is_a_little_gentler(self):
        w = enter_arena('4-B')
        b = w.boss
        # it stays dazed for 3 seconds after a slam
        b.state, b.t = 'pound', 1
        w.step(inp())
        self.assertEqual(b.state, 'dazed')
        dazed = 0
        while b.state == 'dazed':
            w.P.inv = 999
            w.step(inp())
            dazed += 1
        self.assertGreaterEqual(dazed, 179)
        # its logs and shockwaves are slower
        w.hazards.clear()
        b.throw(w)
        b.slam(w)
        log, *waves = w.hazards
        self.assertLessEqual(abs(log.vx), 1.7)
        self.assertEqual(sorted(round(h.vx, 2) for h in waves), [-2.2, 2.2])
        # and it speeds up less as it is hurt
        b.hp, b.state, b.t = 1, 'walk', 30
        w.step(inp())
        self.assertLessEqual(abs(b.vx), 0.45 + 7 * 0.035 + 1e-9)

    def test_the_last_two_arenas_have_a_power_up_box_the_boss_can_walk_under(self):
        for lid in ('4-B', '5-B'):
            with self.subTest(lid):
                self.arena_box(lid)

    def arena_box(self, lid):
        w = enter_arena(lid)
        L, b, P = w.L, w.boss, w.P
        boxes = [(x, y) for y in range(15) for x in range(L.arena, L.len) if w.rows[y][x] == 'P']
        self.assertEqual(len(boxes), 1)
        bx, by = boxes[0]
        # Dag, hurt down to small, can still bump it for a power-up
        w.set_size(0)
        b.state, b.t = 'dazed', 999
        P.x, P.y, P.vy, P.on = bx * T + T / 2 - P.w / 2, 13 * T - P.h, 0, True
        w.step(inp(jump=True, jump_pressed=True))
        for _ in range(40):
            w.P.inv = 999
            w.step(inp(jump=True))
        self.assertNotEqual(w.rows[by][bx], 'P', lid)
        self.assertTrue(any(it.type == 'berry' for it in w.items))
        # the boss walks right under it (as far as the pipe Dag is standing on) without being stopped
        P.x, P.y, P.vy = L.arena * T + T - P.w / 2, 11 * T - P.h, 0
        b.x, b.state, b.t, b.count = (bx + 4) * T, 'walk', 999, 0
        for _ in range(400):
            w.P.inv = 999
            w.step(inp())
        self.assertLess(b.x, bx * T, 'it got under the box')
        self.assertAlmostEqual(b.x, (L.arena + 2) * T, msg='and on to the pipe')

    def test_the_mountain_king_is_a_little_gentler(self):
        w = enter_arena('5-B')
        b = w.boss
        self.assertEqual(b.hp_max, 10)
        self.assertEqual(World(level_mod.load('5-B'), hard=True).boss.hp_max, 12, 'round 2 adds its two')
        w.hazards.clear()
        b.throw(w)
        self.assertEqual(len(w.hazards), 2, 'two snowballs a throw')
        for angry, n in ((False, 2), (True, 3)):
            w.hazards.clear()
            b.angry, b.leaps = angry, 5
            b.slam(w)
            self.assertEqual(sum(h.kind == 'icicle' for h in w.hazards), n)
        b.angry = False
        # he shares the Forest Troll's longer daze
        b.state, b.t = 'pound', 1
        w.step(inp())
        self.assertEqual((b.state, b.t), ('dazed', bosses.ForestTroll.DAZE))

    def test_the_troll_king_gets_furious_at_half_health(self):
        w = enter_arena('5-B')
        b = w.boss
        b.state, b.t = 'walk', 5
        b.hp = b.hp_max // 2
        w.step(inp())
        self.assertTrue(b.angry)
        self.assertIn(('banner', 'THE KING IS FURIOUS!'), w.events)

    def test_boss_projectiles_hurt_dag(self):
        w = enter_arena('3-B')
        w.set_size(1)
        P = w.P
        egg = bosses.Projectile('egg', P.x, P.y - 12, 8, 10, grav=0.2)
        w.hazards.append(egg)
        run(w, 20)
        self.assertEqual(P.size, 0)


if __name__ == '__main__':
    unittest.main()
