"""Turns keys and gamepad buttons into game actions.

The game only ever asks about actions: LEFT RIGHT UP DOWN, A (jump / confirm), B (run /
throw / back), START (pause) and BACK (Esc on a keyboard). Everything can be played with a
D-pad and two buttons; a pad with no Start button pauses with DOWN + A + B together.

Keyboard: arrows or WASD move, Z / Space / K is A, X / Shift / J is B, Enter or P is START.
While playing, Up (arrow, W or D-pad) jumps too.
A joystick's D-pad may report as a hat or as its first two axes; both work. Its buttons are
numbered differently on every cheap pad, so which number is A, B and START is a setting,
which the Controller screen in Options can set by asking you to press each one.
"""
import pygame

ACTIONS = ('LEFT', 'RIGHT', 'UP', 'DOWN', 'A', 'B', 'START', 'BACK')
DIRS = ('LEFT', 'RIGHT', 'UP', 'DOWN')

KEYS = {
    pygame.K_LEFT: 'LEFT', pygame.K_a: 'LEFT', pygame.K_RIGHT: 'RIGHT', pygame.K_d: 'RIGHT',
    pygame.K_UP: 'UP', pygame.K_w: 'UP', pygame.K_DOWN: 'DOWN', pygame.K_s: 'DOWN',
    pygame.K_z: 'A', pygame.K_SPACE: 'A', pygame.K_k: 'A',
    pygame.K_x: 'B', pygame.K_LSHIFT: 'B', pygame.K_RSHIFT: 'B', pygame.K_j: 'B',
    pygame.K_RETURN: 'START', pygame.K_KP_ENTER: 'START', pygame.K_p: 'START',
    pygame.K_ESCAPE: 'BACK',
}
REPEAT_DELAY = 18   # frames a direction is held before menus start repeating it
PAUSE_HOLD = 90     # frames Down + A + B must be held to pause (only on pads with no Start)
REPEAT_EVERY = 6


class Controls:
    def __init__(self, pad_map):
        self.pad_map = pad_map          # {'A': button number, ...}
        self.sources = {'keys': set(), 'buttons': set(), 'hat': set(), 'axes': set()}
        self.pressed = set()
        self.keys_down = set()
        self.held_for = {a: 0 for a in ACTIONS}
        self.trio_t = 0
        self.trio_lock = False   # the hold just paused: ignore those buttons until let go
        self.joysticks = {}
        self.capture = False            # the controller screen wants the next raw button
        self.captured = None
        self.last_device = 'keys'

    # ---------- state ----------
    def held(self, action):
        return any(action in s for s in self.sources.values())

    def was_pressed(self, action):
        return action in self.pressed

    def nav(self, action):
        """Pressed now, or held long enough to repeat (for moving through menus)."""
        n = self.held_for[action]
        return action in self.pressed or (n > REPEAT_DELAY and n % REPEAT_EVERY == 0)

    def any_pressed(self):
        return bool(self.pressed)

    def confirm(self):
        return self.was_pressed('A') or self.was_pressed('START')

    def back(self):
        return self.was_pressed('B') or self.was_pressed('BACK')

    # ---------- feeding it ----------
    def _set(self, source, action, down):
        s = self.sources[source]
        if down:
            if not self.held(action):
                self.pressed.add(action)
            s.add(action)
        else:
            s.discard(action)

    def handle(self, ev):
        t = ev.type
        if t == pygame.KEYDOWN and ev.key in KEYS:
            self.keys_down.add(ev.key)
            self._set('keys', KEYS[ev.key], True)
            self.last_device = 'keys'
        elif t == pygame.KEYUP and ev.key in KEYS:
            self.keys_down.discard(ev.key)
            action = KEYS[ev.key]
            # another key for the same action (Z and Space are both A) may still be down
            if not any(KEYS[k] == action for k in self.keys_down):
                self._set('keys', action, False)
        elif t == pygame.JOYBUTTONDOWN:
            self.last_device = 'pad'
            if self.capture:
                self.captured = ev.button
                return
            for action, b in self.pad_map.items():
                if b == ev.button:
                    self._set('buttons', 'START' if action == 'SELECT' else action, True)
        elif t == pygame.JOYBUTTONUP:
            for action, b in self.pad_map.items():
                if b == ev.button:
                    self._set('buttons', 'START' if action == 'SELECT' else action, False)
        elif t == pygame.JOYHATMOTION and ev.hat == 0:
            x, y = ev.value
            self.last_device = 'pad'
            for action, on in (('LEFT', x < 0), ('RIGHT', x > 0), ('UP', y > 0), ('DOWN', y < 0)):
                self._set('hat', action, on)
        elif t == pygame.JOYAXISMOTION and ev.axis in (0, 1):
            neg, pos = ('LEFT', 'RIGHT') if ev.axis == 0 else ('UP', 'DOWN')
            if abs(ev.value) > 0.5:
                self.last_device = 'pad'
            self._set('axes', neg, ev.value < -0.5)
            self._set('axes', pos, ev.value > 0.5)
        elif t == pygame.JOYDEVICEADDED:
            try:
                j = pygame.joystick.Joystick(ev.device_index)
                j.init()
                self.joysticks[j.get_instance_id()] = j
            except pygame.error:
                pass
        elif t == pygame.JOYDEVICEREMOVED:
            self.joysticks.pop(ev.instance_id, None)
            for s in ('buttons', 'hat', 'axes'):
                self.sources[s].clear()

    def release_all(self):
        """Forget held keys, e.g. when the window loses focus and key-ups would be missed."""
        for s in self.sources.values():
            s.clear()
        self.keys_down.clear()

    def begin_frame(self):
        """Call after feeding the frame's events and before the game reads them."""
        # Down + A + B pauses on a pad with no Start (or Select) button. It has to be held for
        # a second and a half, longer than any crouch-jump (which presses all three too). A
        # keyboard has Enter, so it never needs this.
        trio = ('DOWN', 'A', 'B')
        no_start = self.pad_map.get('START') is None and self.pad_map.get('SELECT') is None
        if all(self.held(a) for a in trio) and no_start and self.last_device == 'pad':
            self.trio_t += 1
            if self.trio_t == PAUSE_HOLD:
                self.pressed.add('START')
                self.trio_lock = True
        else:
            self.trio_t = 0
        for a in ACTIONS:
            self.held_for[a] = self.held_for[a] + 1 if self.held(a) else 0
        if self.trio_lock:
            # the buttons still down from the pause hold must not drive the pause menu
            if any(self.held(a) for a in trio):
                for a in trio:
                    self.held_for[a] = 0
                    self.pressed.discard(a)
            else:
                self.trio_lock = False

    def end_frame(self):
        self.pressed.clear()

    def for_world(self):
        """The player's controls in the shape the World wants."""
        from .world import Input
        i = Input()
        i.left, i.right = self.held('LEFT'), self.held('RIGHT')
        i.up, i.down = self.held('UP'), self.held('DOWN')
        # Up jumps as well as A, on the keyboard and the D-pad
        i.jump = self.held('A') or self.held('UP')
        i.run = self.held('B')
        i.jump_pressed = self.was_pressed('A') or self.was_pressed('UP')
        i.run_pressed = self.was_pressed('B')
        i.a_pressed = self.was_pressed('A')
        return i

    def rumble(self, strength, ms):
        """Shake the pad, if it can (cheap ones can't, and pygame before 2.0.2 doesn't know how).
        strength is 0 to 1. Only while the pad is what's being played on."""
        if self.last_device != 'pad':
            return
        for j in self.joysticks.values():
            try:
                j.rumble(strength * 0.6, strength, ms)
            except (AttributeError, pygame.error):
                pass

    def pad_name(self):
        for j in self.joysticks.values():
            return j.get_name()
        return None
