"""The app builder: what it asks for. (Building takes a minute, so that is done by hand.)"""
import os
import sys
import unittest

from tests.helpers import pygame  # noqa: F401  (headless)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
import build_app  # noqa: E402


class Build(unittest.TestCase):
    def test_everything_the_game_reads_is_packed_with_it(self):
        cmd = build_app.command('/work', None)
        packed = [cmd[i + 1].split(os.pathsep) for i, c in enumerate(cmd) if c == '--add-data']
        self.assertEqual([b for _, b in packed], ['assets', 'levels'])
        self.assertTrue(all(os.path.isdir(a) for a, _ in packed))
        self.assertTrue(os.path.isfile(cmd[-1]))
        self.assertNotIn('--icon', cmd)

    def test_the_icon_is_a_picture_with_clear_corners(self):
        pic = build_app.icon_picture(64)
        self.assertEqual(pic.get_size(), (64, 64))
        self.assertEqual(pic.get_at((0, 0))[3], 0)
        self.assertEqual(pic.get_at((32, 32))[3], 255)
