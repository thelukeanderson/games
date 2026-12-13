"""Bestefar's cabin: the mitten wall and the wardrobe."""
import unittest

from tests.helpers import game
from tests.test_scenes import draws, press
from game import cabin, campaign, outfits, saves, scenes


def having(n, **kw):
    """A save with n mittens."""
    s = dict(saves.new_slot(), cleared=['1-1'], **kw)
    for i, lid in enumerate(cabin.LEVELS):
        got = list(range(min(3, n - 3 * i)))
        if got:
            s['mittens'][lid] = got
    return s


class Wardrobe(unittest.TestCase):
    def test_mittens_unlock_outfits_one_by_one_up_to_the_very_last(self):
        self.assertEqual(outfits.unlocked(having(0)), 1)
        for i, o in enumerate(outfits.OUTFITS[1:], 1):
            self.assertEqual(outfits.unlocked(having(o.mittens - 1)), i, o.name)
            self.assertEqual(outfits.unlocked(having(o.mittens)), i + 1, o.name)
        self.assertEqual(outfits.OUTFITS[-1].mittens, campaign.TOTAL_MITTENS)

    def test_he_can_only_wear_what_is_his(self):
        s = having(10)
        self.assertFalse(outfits.wear(s, 2))
        self.assertEqual(outfits.wearing(s), '')
        self.assertTrue(outfits.wear(s, 1))
        self.assertEqual(outfits.wearing(saves.tidy(s)), 'forest')
        self.assertEqual(outfits.wearing(dict(s, mittens={})), '', 'a save edited by hand gets his own clothes')
        self.assertEqual(outfits.wearing(None), '')

    def test_every_outfit_has_every_pose(self):
        A = game().assets
        for o in outfits.OUTFITS[1:]:
            for name in A.style['sprites']:
                if name.startswith(('hero_small_', 'hero_big_', 'hero_card_')):
                    mine, own = A.sprite(f'{o.id}_{name}'), A.sprite(name)
                    self.assertEqual((mine.n, mine.ax, mine.ay), (own.n, own.ax, own.ay), (o.id, name))

    def test_the_renderer_dresses_dag_but_not_the_frost_crystals_clothes(self):
        r = game().renderer
        self.addCleanup(r.dress, '')
        r.dress('golden')
        self.assertEqual(r.dressed('hero_big_walk'), 'golden_hero_big_walk')
        self.assertEqual(r.dressed('hero_frost_walk'), 'hero_frost_walk')
        self.assertEqual(r.dressed('moose_walk'), 'moose_walk')
        r.dress('')
        self.assertEqual(r.dressed('hero_big_walk'), 'hero_big_walk')


class Cabin(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.addCleanup(self.g.renderer.dress, '')

    def test_there_is_a_peg_for_every_mitten_and_no_two_share_one(self):
        pegs = {cabin.peg(i, j) for i in range(len(cabin.LEVELS)) for j in range(3)}
        self.assertEqual(len(pegs), campaign.TOTAL_MITTENS)
        self.assertTrue(all(8 < x < 210 and 40 < y < 176 for x, y in pegs))

    def test_it_stands_on_the_map_once_the_first_level_is_cleared(self):
        g = self.g
        g.slot = having(0)
        g.slot['cleared'] = []
        self.assertFalse(campaign.is_open(g.slot, campaign.CABIN))
        g.slot = having(0, at=campaign.CABIN)
        self.assertTrue(campaign.is_open(g.slot, campaign.CABIN))
        self.assertEqual(saves.tidy(g.slot)['at'], campaign.CABIN)
        g.replace(scenes.MapScene(g))
        draws(g)
        press(g, 'A')
        self.assertIsInstance(g.scene, cabin.CabinScene)
        press(g, 'B')
        self.assertIsInstance(g.scene, scenes.MapScene)
        self.assertEqual(g.scene.at, campaign.CABIN)

    def test_trying_things_on(self):
        g = self.g
        g.slot = having(26)
        g.replace(cabin.CabinScene(g))
        for want in ('forest', 'fisher', 'fisher'):     # the last is not his yet
            press(g, 'RIGHT')
            draws(g)
            press(g, 'A')
            self.assertEqual(g.slot['outfit'], want)
        g.draw()
        self.assertEqual(g.renderer.outfit, 'fisher')

    def test_the_map_says_so_when_there_is_something_new(self):
        g = self.g
        g.slot = having(9, at='1-3')
        g.replace(scenes.MapScene(g))
        self.assertNotIn('OUTFIT', g.scene.note() or '')
        g.slot = having(10, at='1-3')
        g.replace(scenes.MapScene(g))
        self.assertIn('OUTFIT', g.scene.note())
        draws(g)
        g.replace(cabin.CabinScene(g))
        g.replace(scenes.MapScene(g))
        self.assertNotIn('OUTFIT', g.scene.note() or '', 'he has seen it')

    def test_the_wall_draws_empty_and_full(self):
        for n in (0, campaign.TOTAL_MITTENS):
            self.g.slot = having(n)
            self.g.replace(cabin.CabinScene(self.g))
            for self.g.scene.sel in range(len(outfits.OUTFITS)):
                draws(self.g)
