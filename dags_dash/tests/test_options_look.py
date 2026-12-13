"""The Options screen shows what is set. (Its bars and arrows used to be letters the font doesn't
have, so every volume looked the same: ten empty boxes.)"""
import os
import re
import unittest

import pygame

from tests.helpers import game
from tests.test_scenes import draws, highlight, press
from game import scenes
from game.assets import FONT


class OptionsPicture(unittest.TestCase):
    def setUp(self):
        self.g = g = game()
        self.kept = dict(g.settings)
        g.push(scenes.OptionsScene(g))

    def tearDown(self):
        self.g.settings.update(self.kept)

    def picture(self):
        draws(self.g)
        return pygame.image.tostring(self.g.screen, 'RGB')

    def test_every_volume_looks_different(self):
        for k in ('music', 'sfx'):
            seen = set()
            for self.g.settings[k] in range(11):
                seen.add(self.picture())
            self.assertEqual(len(seen), 11, k)

    def test_lessons_can_be_turned_off_either_way(self):
        g = self.g
        highlight(g, "BESTEFAR'S LESSONS")
        for button, want in (('A', False), ('RIGHT', True), ('LEFT', False)):
            press(g, button)
            self.assertEqual(g.settings['tips'], want)

    def test_the_font_has_every_letter_the_game_writes(self):
        pygame.font.init()
        font = pygame.font.Font(FONT, 20)
        box = pygame.image.tostring(font.render('￿', True, (255, 255, 255)), 'RGBA')
        folder = os.path.dirname(scenes.__file__)
        letters = set()
        for name in os.listdir(folder):
            if name.endswith('.py'):
                with open(os.path.join(folder, name), encoding='utf-8') as f:
                    letters |= set(re.findall(r'[^\x00-\x7f]', f.read()))
        missing = [c for c in sorted(letters) if pygame.image.tostring(font.render(c, True, (255, 255, 255)), 'RGBA') == box]
        self.assertEqual(missing, [])
