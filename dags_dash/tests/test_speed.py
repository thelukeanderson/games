"""The short cuts that keep drawing fast must not change what is seen."""
import unittest
from unittest import mock

from tests.helpers import game, pygame
from game import looks
from game.assets import Assets, outlined, quick
from game.consts import OUT
from game.render import Renderer, cut_strips


def canvas(size, col=(120, 200, 120)):
    s = pygame.Surface(size)
    s.fill(col)
    return s


def on_green(img, at=(0, 0), size=None):
    s = canvas(size or img.get_size())
    s.blit(img, at)
    return pygame.image.tostring(s, 'RGB')


def apart(a, b):
    return max(abs(x - y) for x, y in zip(a, b))


class Speed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        game()              # opens the display
        looks.use('norway')


class Packed(Speed):
    def art(self):
        """Clear, half clear and solid parts side by side."""
        img = pygame.Surface((90, 20), pygame.SRCALPHA)
        for x in range(90):
            pygame.draw.line(img, (200, x, 40, min(255, max(0, (x - 20) * 6))), (x, 0), (x, 20))
        return img

    def test_a_packed_picture_looks_the_same_wherever_it_is_drawn(self):
        plain = self.art()
        packed = quick(plain.copy(), canvas((9, 9)))
        for at in ((0, 0), (-35, -4), (60, 11), (200, 0)):
            self.assertLessEqual(apart(on_green(plain, at, (100, 24)), on_green(packed, at, (100, 24))), 1, at)

    def test_packing_can_wait_for_the_first_drawing(self):
        plain = self.art()
        self.assertLessEqual(apart(on_green(plain), on_green(quick(plain.copy()))), 1)

    def test_the_scenery_is_packed(self):
        for img, _, _, _ in Assets(1).background('meadow')['layers']:
            self.assertTrue(img.get_flags() & pygame.RLEACCEL)


class Outlines(Speed):
    def slow(self, fill, edge, r):
        """The outline as it is meant to be: a copy for every pixel of the disc."""
        img = pygame.Surface((fill.get_width() + 2 * r, fill.get_height() + 2 * r), pygame.SRCALPHA)
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r + 1:
                    img.blit(edge, (r + dx, r + dy))
        img.blit(fill, (r, r))
        return img

    def test_one_dot_becomes_exactly_the_disc(self):
        dot = pygame.Surface((1, 1), pygame.SRCALPHA)
        dot.fill((10, 20, 30, 255))
        for r in range(1, 20):
            got, want = outlined(dot, dot, r), self.slow(dot, dot, r)
            self.assertEqual(got.get_size(), want.get_size())
            self.assertEqual(on_green(got), on_green(want), r)

    def test_letters_look_as_they_did(self):
        A = Assets(2)
        for size in (6.5, 11, 20):
            f, r = A.font(size), max(1, round(size * 0.24))
            fill, edge = f.render('ÆØÅ 10!', True, (255, 255, 255)), f.render('ÆØÅ 10!', True, OUT)
            a, b = on_green(outlined(fill, edge, r)), on_green(self.slow(fill, edge, r))
            self.assertLess(apart(a, b), 48, 'only the soft rim may differ, and not by much')
            self.assertLess(sum(abs(x - y) > 8 for x, y in zip(a, b)) / len(a), 0.04)


class KeptText(Speed):
    def test_only_the_oldest_text_is_let_go_and_what_is_in_use_stays(self):
        A = Assets(1)
        with mock.patch.object(Assets, 'KEEP_TEXT', 5):
            score = A.text('SCORE')
            for n in range(40):             # a running clock
                A.text(str(n))
                self.assertIs(A.text('SCORE'), score, n)
            self.assertEqual(len(A._text), 5)
            newest = A._text[('39', (255, 255, 255), 8, True)]
            self.assertIs(A.text('39'), newest)

    def test_text_without_an_outline_is_kept_too(self):
        A = Assets(1)
        self.assertIs(A.text('HEI', outline=False), A.text('HEI', outline=False))
        self.assertIsNot(A.text('HEI', outline=False), A.text('HEI'))


class NorthernLights(Speed):
    def test_strips_put_side_by_side_are_the_whole_picture(self):
        img = pygame.Surface((95, 30), pygame.SRCALPHA)        # not a whole number of strips wide
        pygame.draw.circle(img, (90, 255, 170, 120), (30, 12), 9)
        pygame.draw.rect(img, (190, 110, 255, 60), (84, 20, 11, 10))
        strips = cut_strips(img, 20)
        self.assertEqual(len(strips), 2, 'empty ones are left out')
        back = pygame.Surface((95, 30), pygame.SRCALPHA)
        for x, y, strip in strips:
            back.blit(strip, (x, y))
        self.assertEqual(on_green(back), on_green(img))
        self.assertEqual(cut_strips(pygame.Surface((40, 8), pygame.SRCALPHA), 20), [])

    def test_they_have_no_seam_where_they_start_again(self):
        r = Renderer(Assets(1))
        strips, span = r.aurora[0]
        self.assertEqual(span, 640)
        self.assertLess(min(x for x, _, _ in strips), 20)
        self.assertGreater(max(x + s.get_width() for x, _, s in strips), span - 20)
        # the sky with and without them: light in every part of the screen, also while they wrap
        dark = Renderer(Assets(1))
        dark.aurora = []
        for k in (0, 1400, 2300, 2559):
            a, b = canvas((320, 240)), canvas((320, 240))
            r.background(a, 'night', 0, k, sky_only=True)
            dark.background(b, 'night', 0, k, sky_only=True)
            for x in range(0, 320, 40):
                box = (x, 0, 40, 110)
                self.assertNotEqual(pygame.image.tostring(a.subsurface(box), 'RGB'), pygame.image.tostring(b.subsurface(box), 'RGB'), (k, x))


class Dimming(Speed):
    def test_it_dims_by_as_much_as_asked_and_is_made_once(self):
        r = Renderer(Assets(1))
        light, dark = canvas((320, 240), (255, 255, 255)), canvas((320, 240), (255, 255, 255))
        r.shade(light, 110)
        r.shade(dark, 200)
        self.assertGreater(light.get_at((300, 200))[0], dark.get_at((300, 200))[0] + 40)
        with mock.patch('pygame.Surface', side_effect=AssertionError('made again')):
            r.shade(dark, 200)

    def test_it_takes_the_colours_of_a_new_look(self):
        self.addCleanup(looks.use, 'norway')
        r = Renderer(Assets(1))
        seen = []
        for look in ('norway', 'dark'):
            looks.use(look)
            r.restyle()
            s = canvas((320, 240))
            r.shade(s, 255)
            seen.append(tuple(s.get_at((5, 5))[:3]))
            self.assertLessEqual(max(abs(a - b) for a, b in zip(seen[-1], looks.UI.BG)), 1)
        self.assertNotEqual(*seen)
