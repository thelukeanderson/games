"""Keyboard and gamepad input, turned into actions."""
import unittest

import pygame

from tests import helpers  # noqa: F401
from game.controls import PAUSE_HOLD, REPEAT_DELAY, REPEAT_EVERY, Controls

PAD = {'A': 1, 'B': 2, 'START': 9, 'SELECT': 8}


def key(k, down=True):
    return pygame.event.Event(pygame.KEYDOWN if down else pygame.KEYUP, key=k, mod=0)


def button(b, down=True):
    return pygame.event.Event(pygame.JOYBUTTONDOWN if down else pygame.JOYBUTTONUP, button=b, joy=0, instance_id=0)


def frame(c, *events):
    for e in events:
        c.handle(e)
    c.begin_frame()
    pressed = set(c.pressed)
    c.end_frame()
    return pressed


class Keyboard(unittest.TestCase):
    def test_keys_map_to_actions(self):
        c = Controls(dict(PAD))
        for k, action in ((pygame.K_LEFT, 'LEFT'), (pygame.K_d, 'RIGHT'), (pygame.K_z, 'A'), (pygame.K_SPACE, 'A'),
                          (pygame.K_x, 'B'), (pygame.K_RETURN, 'START'), (pygame.K_ESCAPE, 'BACK')):
            self.assertEqual(frame(c, key(k)), {action})
            self.assertTrue(c.held(action))
            frame(c, key(k, False))
            self.assertFalse(c.held(action))

    def test_a_press_counts_once_while_held(self):
        c = Controls(dict(PAD))
        self.assertEqual(frame(c, key(pygame.K_z)), {'A'})
        self.assertEqual(frame(c), set())
        self.assertTrue(c.held('A'))

    def test_two_keys_for_one_action_release_together(self):
        c = Controls(dict(PAD))
        frame(c, key(pygame.K_z), key(pygame.K_SPACE))
        frame(c, key(pygame.K_z, False))
        self.assertTrue(c.held('A'), 'Space is still down')

    def test_menus_repeat_a_held_direction(self):
        c = Controls(dict(PAD))
        frame(c, key(pygame.K_DOWN))
        hits = 0
        for _ in range(REPEAT_DELAY + REPEAT_EVERY * 3):
            c.begin_frame()
            hits += c.nav('DOWN')
            c.end_frame()
        self.assertEqual(hits, 3)

    def test_losing_focus_releases_everything(self):
        c = Controls(dict(PAD))
        frame(c, key(pygame.K_RIGHT), button(1))
        c.release_all()
        self.assertFalse(c.held('RIGHT') or c.held('A'))


class Gamepad(unittest.TestCase):
    def test_buttons_follow_the_pad_settings(self):
        c = Controls(dict(PAD))
        self.assertEqual(frame(c, button(1)), {'A'})
        self.assertEqual(frame(c, button(2)), {'B'})
        self.assertEqual(frame(c, button(9)), {'START'})
        self.assertEqual(frame(c, button(5)), set())

    def test_select_also_pauses(self):
        c = Controls(dict(PAD))
        self.assertEqual(frame(c, button(8)), {'START'})

    def test_the_d_pad_works_as_a_hat(self):
        c = Controls(dict(PAD))
        self.assertEqual(frame(c, pygame.event.Event(pygame.JOYHATMOTION, hat=0, value=(1, 1), joy=0, instance_id=0)), {'RIGHT', 'UP'})
        frame(c, pygame.event.Event(pygame.JOYHATMOTION, hat=0, value=(0, 0), joy=0, instance_id=0))
        self.assertFalse(c.held('RIGHT'))

    def test_the_d_pad_works_as_axes(self):
        c = Controls(dict(PAD))
        self.assertEqual(frame(c, pygame.event.Event(pygame.JOYAXISMOTION, axis=0, value=-1.0, joy=0, instance_id=0)), {'LEFT'})
        self.assertEqual(frame(c, pygame.event.Event(pygame.JOYAXISMOTION, axis=1, value=0.99, joy=0, instance_id=0)), {'DOWN'})
        frame(c, pygame.event.Event(pygame.JOYAXISMOTION, axis=0, value=0.0, joy=0, instance_id=0))
        self.assertFalse(c.held('LEFT'))
        self.assertTrue(c.held('DOWN'))

    def test_holding_down_a_and_b_pauses_on_a_pad_without_start(self):
        c = Controls({'A': 1, 'B': 2, 'START': None, 'SELECT': None})
        frame(c, pygame.event.Event(pygame.JOYHATMOTION, hat=0, value=(0, -1), joy=0, instance_id=0), button(1))
        pauses = [frame(c, button(2))] + [frame(c) for _ in range(PAUSE_HOLD + 30)]
        self.assertEqual(sum('START' in p for p in pauses), 1, 'once, after a moment')
        self.assertNotIn('START', pauses[0])

    def test_a_running_crouch_jump_does_not_pause(self):
        c = Controls({'A': 1, 'B': 2, 'START': None, 'SELECT': None})
        frame(c, button(2))                                  # running
        frame(c, pygame.event.Event(pygame.JOYHATMOTION, hat=0, value=(0, -1), joy=0, instance_id=0))   # crouch
        presses = [frame(c, button(1))] + [frame(c) for _ in range(25)] + [frame(c, button(1, False))]  # a full jump
        self.assertFalse(any('START' in p for p in presses))

    def test_a_long_crouch_jump_held_past_landing_does_not_pause(self):
        c = Controls({'A': 1, 'B': 2, 'START': None, 'SELECT': None})
        frame(c, button(2), pygame.event.Event(pygame.JOYHATMOTION, hat=0, value=(0, -1), joy=0, instance_id=0))
        presses = [frame(c, button(1))] + [frame(c) for _ in range(60)]   # 42 in the air, then some
        self.assertFalse(any('START' in p for p in presses))

    def test_the_hold_never_pauses_on_a_keyboard_or_a_pad_with_start(self):
        c = Controls(dict(PAD))
        frame(c, pygame.event.Event(pygame.JOYHATMOTION, hat=0, value=(0, -1), joy=0, instance_id=0), button(1), button(2))
        self.assertFalse(any('START' in frame(c) for _ in range(PAUSE_HOLD * 2)), 'this pad has a Start button')
        k = Controls(dict(PAD))
        frame(k, key(pygame.K_DOWN), key(pygame.K_z), key(pygame.K_x))
        self.assertFalse(any('START' in frame(k) for _ in range(PAUSE_HOLD * 2)), 'a keyboard has Enter')

    def test_buttons_still_held_from_the_pause_hold_do_not_move_the_menu(self):
        c = Controls({'A': 1, 'B': 2, 'START': None, 'SELECT': None})
        hat = lambda v: pygame.event.Event(pygame.JOYHATMOTION, hat=0, value=v, joy=0, instance_id=0)
        frame(c, hat((0, -1)), button(1), button(2))
        while 'START' not in frame(c):
            pass
        for _ in range(40):                  # slow to let go: no repeats of Down, no A
            c.begin_frame()
            self.assertFalse(c.nav('DOWN') or c.confirm())
            c.end_frame()
        frame(c, hat((0, 0)), button(1, False), button(2, False))
        self.assertIn('DOWN', frame(c, hat((0, -1))), 'once let go, the buttons work again')
        self.assertIn('A', frame(c, button(1)))

    def test_unplugging_the_pad_lets_go_of_its_buttons(self):
        c = Controls(dict(PAD))
        frame(c, button(1), pygame.event.Event(pygame.JOYHATMOTION, hat=0, value=(1, 0), joy=0, instance_id=0))
        self.assertTrue(c.held('A') and c.held('RIGHT'))
        frame(c, pygame.event.Event(pygame.JOYDEVICEREMOVED, instance_id=0))
        self.assertFalse(c.held('A') or c.held('RIGHT'))

    def test_the_controller_screen_can_capture_a_raw_button(self):
        c = Controls(dict(PAD))
        c.capture = True
        self.assertEqual(frame(c, button(7)), set())
        self.assertEqual(c.captured, 7)

    def test_world_input_comes_from_actions(self):
        c = Controls(dict(PAD))
        c.handle(key(pygame.K_RIGHT))
        c.handle(button(1))
        c.handle(key(pygame.K_x))
        c.begin_frame()
        i = c.for_world()
        self.assertTrue(i.right and i.jump and i.jump_pressed and i.run and i.run_pressed)
        self.assertFalse(i.left)


    def test_up_jumps_too_while_playing(self):
        for k in (pygame.K_UP, pygame.K_w):
            c = Controls(dict(PAD))
            c.handle(key(k))
            c.begin_frame()
            i = c.for_world()
            self.assertTrue(i.jump and i.jump_pressed, pygame.key.name(k))
            c.end_frame()
            c.begin_frame()
            i = c.for_world()
            self.assertTrue(i.jump, 'held')
            self.assertFalse(i.jump_pressed, 'a press counts once')

    def test_the_d_pad_up_jumps_too(self):
        c = Controls(dict(PAD))
        c.handle(pygame.event.Event(pygame.JOYHATMOTION, hat=0, value=(0, 1), joy=0, instance_id=0))
        c.begin_frame()
        self.assertTrue(c.for_world().jump_pressed)

    def test_space_still_jumps_and_up_does_not_confirm_in_menus(self):
        c = Controls(dict(PAD))
        c.handle(key(pygame.K_SPACE))
        c.begin_frame()
        self.assertTrue(c.for_world().jump_pressed)
        c = Controls(dict(PAD))
        c.handle(key(pygame.K_UP))
        c.begin_frame()
        self.assertFalse(c.confirm())


if __name__ == '__main__':
    unittest.main()
