"""Doors on the main map, as in a haunted house. Mixed into World.

Up in front of a door goes through it, and out of the one `door = <from> <to>` says it leads to. A
door that no such line mentions is a false one: it goes up in smoke, and a gjenganger comes out.
"""
from .body import Body
from .consts import ROWS, T

SMOKE = 14              # puffs a false door leaves


class Doors:
    def door_here(self, p):
        """The (column, lower row) of the door Dag is standing in front of, or None."""
        if self.area != 'main' or not p.on or p.climb:
            return None
        tx, ty = int((p.x + p.w / 2) // T), int(round(p.y + p.h) // T) - 1
        if 0 <= ty < ROWS and 0 <= tx < self.L.len and self.rows[ty][tx] == 'D':
            return tx, ty
        return None

    def door_row(self, col):
        """The row a door's sill is on."""
        return max(y for y in range(ROWS) if self.rows[y][col] == 'D')

    def try_door(self, p, inp):
        """A fresh press of Up by a door. True if Dag is on his way through one."""
        pressed, self.P.up_was = inp.up and not self.P.up_was, inp.up
        at = self.door_here(p) if pressed else None
        if not at:
            return False
        p.vx = 0
        if at[0] not in self.L.doors:
            self.false_door(p, *at)
            return True
        self.door_to = self.L.doors[at[0]]
        self.trans, self.trans_t = 'dark', 0
        self.sfx('door')
        return True

    def false_door(self, p, tx, ty):
        for y in (ty - 1, ty):
            if self.rows[y][tx] == 'D':
                self.rows[y][tx] = ' '
        for i in range(SMOKE):
            self.parts.append(Body(tx * T + 2 + i * 5 % 13, (ty + 1) * T - i * 2.2, 0, 0, k='dust', vx=(i % 5 - 2) * 0.3, vy=-0.4, t=26))
        # behind his back, and far enough off that he can turn round in time
        side = max(1, min(self.L.len - 2, int((p.x + p.w / 2 - p.face * 3 * T) // T)))
        ghost = self.place_shade(side, max(1, ty - 2))
        ghost.active = True
        self.enemies.append(ghost)
        self.P.jump_buffer = 0
        self.sfx('crackle')
        self.sfx('swoop')
        self.events.append(('banner', 'NOBODY HOME!'))

    def out_of_door(self, p):
        """Set Dag down in front of the door he has come out of."""
        col, self.door_to = self.door_to, None
        p.x = col * T + (T - p.w) / 2
        p.y = (self.door_row(col) + 1) * T - p.h
        p.vy = 0
        p.on = True
        p.inv = max(p.inv, 45)          # a moment to see where he is
        self.P.riding = None
        self.P.coyote = self.P.jump_buffer = 0
