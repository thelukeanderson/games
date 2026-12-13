"""What is drawn: each thing really shows, where it is, and is gone when it is gone."""
import unittest

from tests.helpers import Body, T, critter, flat_level, game, pygame, stand, world
from game import looks
from game.assets import Assets
from game.bosses import Projectile
from game.consts import W
from game.moves import Chase
from game.render import Renderer, hero_pose
from game.world import STAR_TIME, SWITCH_TIME

SCALE = 3           # detailed enough for dust and the small things in the air
_r = None


def renderer():
    global _r
    game()              # opens the display
    if _r is None:
        _r = Renderer(Assets(SCALE, 'norway'))
    return _r


def shot(w):
    s = pygame.Surface((320 * SCALE, 240 * SCALE))
    renderer().draw_world(s, w)
    return s


def changed(a, b):
    """The part of the screen, in game units, where two pictures differ; None if they are alike."""
    one, two = a.copy(), b.copy()
    one.blit(b, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
    two.blit(a, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
    one.blit(two, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    one.set_colorkey((0, 0, 0))
    box = one.get_bounding_rect()
    return pygame.Rect(box.x // SCALE, box.y // SCALE, box.w // SCALE + 1, box.h // SCALE + 1) if box.w else None


class Shown(unittest.TestCase):
    def setUp(self):
        looks.use('norway')
        self.w = world()
        stand(self.w, 4)
        self.w.frame = 4            # a frame when things that blink are lit

    def shows(self, before, what, x=None, y=None, slack=40):
        box = changed(before, shot(self.w))
        self.assertIsNotNone(box, f'{what} does not show')
        if x is not None:
            self.assertTrue(box.inflate(8, 8).collidepoint(x, y), (what, box))
            self.assertLess(box.w, slack + 60, what)

    def test_enemies_in_every_state(self):
        w = self.w
        empty = shot(w)
        cases = [('lemming', 'walk'), ('lemming', 'flat'), ('lemming', 'flip'), ('snail', 'walk'), ('snail', 'shell'), ('snail', 'kicked'),
                 ('hedgehog', 'walk'), ('fox', 'up'), ('fox', 'flip'), ('fish', 'fly'), ('gull', 'fly'), ('urchin', 'walk'),
                 ('salmon', 'leap'), ('salmon', 'flip'), ('jelly', 'swim')]
        for kind, state in cases:
            e = critter(160, 100, kind)
            e.state, e.den, e.vy = state, 114, -1.0
            w.enemies = [e]
            self.shows(empty, f'{kind} {state}', 167, 107)

    def test_enemies_that_are_hiding_asleep_or_off_the_screen_do_not_show(self):
        w = self.w
        empty = shot(w)
        for kind, state, x, active in (('fox', 'hide', 160, True), ('salmon', 'wait', 160, True), ('lemming', 'walk', 500, True), ('lemming', 'walk', 160, False)):
            e = critter(x, 100, kind)
            e.state, e.active = state, active
            w.enemies = [e]
            self.assertIsNone(changed(empty, shot(w)), (kind, state))

    def test_wings_show_on_the_lemming_that_has_them(self):
        e = critter(160, 100)
        self.w.enemies = [e]
        plain = shot(self.w)
        e.wings = True
        self.shows(plain, 'wings', 167, 107)

    def test_a_waking_shell_twitches(self):
        e = critter(160, 100, 'snail')
        e.state, e.t = 'shell', 300
        self.w.enemies = [e]
        calm = shot(self.w)
        e.t = 50
        self.shows(calm, 'a twitch', 167, 107)

    def test_what_the_giants_throw(self):
        empty = shot(self.w)
        for kind in ('egg', 'shard', 'log', 'gear', 'snowball', 'wave', 'wave_snow'):
            if kind.startswith('wave') and not renderer().A.has_sprite(kind):
                continue
            self.w.hazards = [Projectile(kind, 160, 100, 12, 12, vx=1)]
            self.shows(empty, kind, 166, 106)

    def test_little_things_in_the_air(self):
        w = self.w
        empty = shot(w)
        extra = dict(txt=dict(text='200'), hit=dict(a=0.0), streak=dict(vx=3), firework=dict(col=1), debris=dict(vx=0), gem={}, puff={}, sparkle={}, dust={},
                     splash={}, ring={}, bubble={})
        for k, kw in extra.items():
            w.parts = [Body(160, 90, 0, 0, k=k, t={'firework': 30, 'hit': 7, 'ring': 9, 'streak': 8}.get(k, 10), **kw)]
            self.shows(empty, k)

    def test_items(self):
        empty = shot(self.w)
        for kind in ('gem', 'berry', 'crystal', 'star', 'life', 'cloak', 'horns', 'brew'):
            self.w.items = [Body(160, 90, 12, 12, type=kind, rise=0, life=0)]
            self.shows(empty, kind, 166, 96)

    def test_a_vine_grows_up_the_screen(self):
        w = self.w
        empty = shot(w)
        w.vines = [Body(165, 60, 6, 100, top=60, bottom=160, grow=True)]
        box = changed(empty, shot(w))
        self.assertTrue(box.h > 80 and box.w < 50, box)
        w.vines = [Body(165, 159, 6, 1, top=159, bottom=160, grow=True)]
        self.assertIsNone(changed(empty, shot(w)), 'not before there is anything to see')

    def test_a_chase_fills_the_screen_behind_it(self):
        w = self.w
        empty = shot(w)
        for kind in Chase.KINDS:
            w.chase = Chase(kind, 2, 0, 999)
            w.chase.going, w.chase.x = True, 120
            box = changed(empty, shot(w))
            self.assertTrue(box.left <= 1 and 110 < box.right < 200, (kind, box))
            w.chase.x = -200
            self.assertIsNone(changed(empty, shot(w)))

    def test_lightning_warns_before_it_strikes(self):
        w = self.w
        empty = shot(w)
        w.bolt_x, w.bolt_t = 160, 30
        self.shows(empty, 'the warning')
        w.bolt_t = 4
        self.assertGreater(changed(empty, shot(w)).h, 150)


class Dag(unittest.TestCase):
    def setUp(self):
        looks.use('norway')
        self.w = world()
        self.P = stand(self.w, 8, 1)
        self.w.frame = 4

    def differs(self, before, what):
        after = shot(self.w)
        self.assertIsNotNone(changed(before, after), what)
        return after

    def test_everything_he_can_wear_shows(self):
        w = self.w
        w.set_form('cloak')
        a = shot(w)
        self.P.form = ''
        self.differs(a, 'the cloak')
        self.P.form, self.P.glide = 'cloak', True
        self.differs(a, 'open wings')
        self.P.glide = False
        w.set_form('horns')
        b = shot(w)
        self.P.form = ''
        self.differs(b, 'the horns')
        w.set_form('mouse')
        c = shot(w)
        w.set_size(0)
        self.differs(c, 'the brew')

    def test_a_dying_mouse_and_a_dying_ram_still_draw(self):
        for form in ('mouse', 'horns', 'cloak'):
            self.w.set_form(form)
            self.w.state, self.P.freeze = 'dying', 0
            shot(self.w)

    def test_the_stars_glow_is_steady_then_flickers(self):
        w, P = self.w, self.P
        plain = shot(w)
        P.star = STAR_TIME
        self.differs(plain, 'the glow')
        P.star, w.frame = 60, 8
        off = shot(w)
        P.star = 0
        self.assertIsNone(changed(off, shot(w)))

    def test_his_poses(self):
        w, P = self.w, self.P
        self.assertEqual([hero_pose(w, k)[0] for k in (0, 50)], ['blink', 'stand'])
        P.skid = True
        self.assertEqual(hero_pose(w, 0)[0], 'skid')
        P.climb = True
        self.assertEqual(hero_pose(w, 0)[0], 'jump')
        shot(w)
        P.climb = False
        w.L.skis, P.skid = True, True
        self.assertEqual(hero_pose(w, 0)[0], 'skid')
        P.tuck, P.skid = True, False
        self.assertEqual(hero_pose(w, 0)[0], 'crouch')

    def test_he_turns_round_in_a_spin_and_leans_with_the_hill(self):
        w, P = self.w, self.P
        lean = renderer().lean
        self.assertEqual(lean(w, P), 0)
        P.spin, P.face = 13, 1
        self.assertEqual(lean(w, P), 180)
        P.spin, w.L.skis, P.slope = 0, True, -1
        self.assertEqual(lean(w, P), 38)
        P.on, P.vy = False, 50
        self.assertEqual(lean(w, P), 30)
        w.L.skis, w.L.cart = False, True
        self.assertEqual(lean(w, P), 0)

    def test_kept_pictures_never_pile_up(self):
        r = renderer()
        r._squashed = {n: None for n in range(250)}
        r._tilted = {n: None for n in range(250)}
        s = pygame.Surface((960, 720))
        r.squashed(s, 'hero_big_stand', 0, 100, 100, False, 0.2)
        r.tilted(s, 'hero_big_stand', 0, 100, 100, 21, False, 30)
        self.assertEqual((len(r._squashed), len(r._tilted)), (1, 1))


class Around(unittest.TestCase):
    def setUp(self):
        looks.use('norway')

    def test_the_lunchbox_and_the_switchs_spell_are_on_the_screen(self):
        w = world()
        stand(w, 4)
        w.frame = 4
        a = shot(w)
        for n in range(1, 6):
            w.run['reserve'] = n
            box = changed(a, shot(w))
            self.assertTrue(box and box.left > 280, n)
        w.run['reserve'] = 0
        w.switch_t = SWITCH_TIME
        full = changed(a, shot(w))
        w.switch_t = SWITCH_TIME // 2
        self.assertIsNotNone(changed(a, shot(w)))
        self.assertTrue(full.collidepoint(W // 2, 37))

    def test_a_dark_level_shows_what_is_lit(self):
        w = world(flat_level(dark='yes', rows={12: '.' * 14 + 't'}))
        stand(w, 3)
        lit = shot(w)
        w.switches = []
        self.assertIsNotNone(changed(lit, shot(w)))
        dark = shot(w)
        w.snowballs = [Body(200, 80, 6, 6, t=0, bounces=0)]
        box = changed(dark, shot(w))
        self.assertGreater(box.w, 20, 'a snowball glows')

    def test_a_giant_in_the_dark_has_a_light_of_its_own(self):
        w = world(flat_level(dark='yes', boss='moose', arena=40, rows={12: '.' * 12 + 'X'}))
        stand(w, 3)
        w.boss.x, w.boss.y, w.boss.shown = 200, 100, True
        w.boss.state = 'wait'
        dark = shot(w)
        w.boss.state = 'walk'
        box = changed(dark, shot(w))
        self.assertTrue(box and box.colliderect((200, 100, 40, 34)))

    def test_the_gate_out_of_a_sky_garden_shows(self):
        from tests.test_level_mistakes import sky_text
        from game import level as level_mod
        from game.world import World
        w = World(level_mod.parse(sky_text(), 'T-1'))
        w.swap_area()
        w.P.x, w.cam = 6 * T, 4 * T
        gate = shot(w)
        for y in (11, 12):
            w.rows[y][20] = ' '
        box = changed(gate, shot(w))
        self.assertTrue(box and box.collidepoint(16 * T + 8, 12 * T), box)

    def test_the_dark_look_dims_the_blocks_every_look_shares(self):
        r = Renderer(Assets(2, 'dark'))
        plain, dim = r.A.sprite('cracked').get(0)[0], r.shaded('cracked')[0]
        at = plain.get_width() // 2, plain.get_height() // 2
        self.assertLess(sum(dim.get_at(at)[:3]), sum(plain.get_at(at)[:3]))
        self.assertIs(r.shaded('cracked')[0], dim, 'made once')
        self.assertIs(r.shaded('cannon')[0], r.A.sprite('cannon').get(0)[0])
        self.assertIs(renderer().shaded('cracked')[0], renderer().A.sprite('cracked').get(0)[0])

    def test_there_is_no_picture_for_a_name_there_is_not(self):
        self.assertTrue(renderer().A.has_sprite('hero_big_stand'))
        self.assertFalse(renderer().A.has_sprite('dragon'))
