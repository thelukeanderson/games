"""Turns keys and gamepad buttons into game actions.

The game only ever asks about actions: LEFT RIGHT UP DOWN, A (jump / confirm), B (run /
throw / back), START (pause) and BACK (Esc on a keyboard). Everything can be played with a
D-pad and two buttons; a pad with no Start button pauses with DOWN + A + B together.

Keyboard: arrows or WASD move, Z / Space / K is A, X / Shift / J is B, Enter or P is START.
While playing, Up (arrow, W or D-pad) jumps too.
A joystick's D-pad may report as a hat or as its first two axes; both work. Its buttons are
numbered differently on every cheap pad, so which number is A, B and START is a setting,
which the Controller screen in Options can set by asking you to press each one.

A friend can play along as Dagny (together.py) on a controller of their own, or on the left half
of the keyboard. Menus go on listening to everybody; only for_world tells the two apart.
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
# the friend's half of a shared keyboard (Dag keeps the arrows, Z, X, K, J and right Shift)
FRIEND_KEYS = {pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d, pygame.K_SPACE, pygame.K_LSHIFT}
DAG, FRIEND = 0, 1
REPEAT_DELAY = 18   # frames a direction is held before menus start repeating it
PAUSE_HOLD = 90     # frames Down + A + B must be held to pause (only on pads with no Start)
REPEAT_EVERY = 6


def pad_id(ev):
    """Which pad an event came from."""
    return getattr(ev, 'instance_id', getattr(ev, 'joy', 0))


class Side:
    """What one of the two players is holding and has just pressed."""

    def __init__(self):
        self.sources = {'keys': set(), 'buttons': set(), 'hat': set(), 'axes': set()}
        self.pressed = set()

    def held(self, action):
        return any(action in s for s in self.sources.values())

    def set(self, source, action, down):
        if down:
            if not self.held(action):
                self.pressed.add(action)
            self.sources[source].add(action)
        else:
            self.sources[source].discard(action)

    def clear(self):
        for s in self.sources.values():
            s.clear()
        self.pressed.clear()


class Controls:
    def __init__(self, pad_map):
        self.pad_map = pad_map          # {'A': button number, ...}
        self.sources = {'keys': set(), 'buttons': set(), 'hat': set(), 'axes': set()}
        self.pressed = set()
        self.friend = None              # what the friend plays on: a pad's id, 'keys', or nobody there
        self.dags_pad = None            # the pad Dag is played on, once one has been used
        self.last_pad = None
        self.asked = None               # the device A was pressed on this frame, if somebody could join with it
        self.sides = [Side(), Side()]
        self.side = DAG                 # whose the event being handled is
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

    # ---------- a friend ----------
    def join(self, device):
        """The friend plays on this from now on."""
        self.friend = device
        if self.dags_pad == device:
            self.dags_pad = None        # (Dag has the keyboard, then)
        self.release_all()

    def claim(self):
        """A level begins: the pad that was used to choose it is Dag's."""
        if self.friend is None and self.last_device == 'pad' and self.last_pad is not None:
            self.dags_pad = self.last_pad

    def part(self):
        self.friend = None
        self.release_all()

    def whose(self, ev):
        if self.friend is None:
            return DAG
        if ev.type in (pygame.KEYDOWN, pygame.KEYUP):
            return FRIEND if self.friend == 'keys' and ev.key in FRIEND_KEYS else DAG
        return FRIEND if pad_id(ev) == self.friend else DAG

    def knock(self):
        """A pad that is nobody's had its A pressed: its id, or None."""
        ask = self.asked
        return ask if self.friend is None and ask not in (None, 'keys', self.dags_pad) and self.dags_pad is not None else None

    # ---------- feeding it ----------
    def _set(self, source, action, down):
        s = self.sources[source]
        self.sides[self.side].set(source, action, down)
        if down:
            if not self.held(action):
                self.pressed.add(action)
            s.add(action)
        elif not any(action in side.sources[source] for side in self.sides):
            s.discard(action)

    def handle(self, ev):
        t = ev.type
        self.side = self.whose(ev)
        if t == pygame.JOYBUTTONDOWN or t == pygame.JOYHATMOTION and any(ev.value):
            self.last_pad = pad_id(ev)
            if self.dags_pad is None and pad_id(ev) != self.friend:
                self.dags_pad = pad_id(ev)
        if t == pygame.JOYBUTTONDOWN and ev.button == self.pad_map.get('A'):
            self.asked = pad_id(ev)
        elif t == pygame.KEYDOWN and ev.key == pygame.K_SPACE:
            self.asked = 'keys'
        if t == pygame.KEYDOWN and ev.key in KEYS:
            self.keys_down.add(ev.key)
            self._set('keys', KEYS[ev.key], True)
            self.last_device = 'keys'
        elif t == pygame.KEYUP and ev.key in KEYS:
            self.keys_down.discard(ev.key)
            action = KEYS[ev.key]
            # another key for the same action (Z and Space are both A) may still be down
            if not any(KEYS[k] == action and (self.friend != 'keys' or (k in FRIEND_KEYS) == (ev.key in FRIEND_KEYS)) for k in self.keys_down):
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
            if self.friend == ev.instance_id:
                self.friend = None      # pulled out, or its battery is flat: the friend is gone
            if self.dags_pad == ev.instance_id:
                self.dags_pad = None
            if self.last_pad == ev.instance_id:
                self.last_pad = None
            for s in ('buttons', 'hat', 'axes'):
                self.sources[s].clear()
                for side in self.sides:
                    side.sources[s].clear()

    def release_all(self):
        """Forget held keys, e.g. when the window loses focus and key-ups would be missed."""
        for s in self.sources.values():
            s.clear()
        for side in self.sides:
            side.clear()
        self.keys_down.clear()

    def begin_frame(self):
        """Call after feeding the frame's events and before the game reads them."""
        # Down + A + B pauses on a pad with no Start (or Select) button. It has to be held for
        # a second and a half, longer than any crouch-jump (which presses all three too). A
        # keyboard has Enter, so it never needs this.
        trio = ('DOWN', 'A', 'B')
        no_start = self.pad_map.get('START') is None and self.pad_map.get('SELECT') is None
        if any(all(side.held(a) for a in trio) for side in self.sides) and no_start and self.last_device == 'pad':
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
        self.asked = None
        for side in self.sides:
            side.pressed.clear()

    def for_world(self, who=None):
        """The controls in the shape the World wants: everybody's together, or DAG's or the FRIEND's."""
        from .world import Input
        held, pressed = (self.held, self.pressed) if who is None else (self.sides[who].held, self.sides[who].pressed)
        i = Input()
        i.left, i.right = held('LEFT'), held('RIGHT')
        i.up, i.down = held('UP'), held('DOWN')
        # Up jumps as well as A, on the keyboard and the D-pad
        i.jump = held('A') or held('UP')
        i.run = held('B')
        i.jump_pressed = 'A' in pressed or 'UP' in pressed
        i.run_pressed = 'B' in pressed
        i.a_pressed = 'A' in pressed
        return i

    def rumble(self, strength, ms, who=DAG):
        """Shake the pad, if it can (cheap ones can't, and pygame before 2.0.2 doesn't know how).
        strength is 0 to 1. Only while the pad is what's being played on, and not the other one's."""
        if self.last_device != 'pad' and who == DAG:
            return
        for n, j in self.joysticks.items():
            if self.friend is not None and (n == self.friend) != (who == FRIEND):
                continue
            try:
                j.rumble(strength * 0.6, strength, ms)
            except (AttributeError, pygame.error):
                pass

    def pad_name(self):
        for j in self.joysticks.values():
            return j.get_name()
        return None
