"""The plain box everything in a level is made of."""


def sign(v):
    return (v > 0) - (v < 0)


class Body:
    """Anything with a box: x, y is the top-left corner, in game units."""
    slope = 0       # which way the slope under it goes: 1 up to the right, -1 down, 0 flat

    def __init__(self, x, y, w, h, **kw):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.vx = self.vy = 0.0
        self.on = False
        self.dead = False
        self.__dict__.update(kw)

    def overlaps(self, o):
        return self.x < o.x + o.w and self.x + self.w > o.x and self.y < o.y + o.h and self.y + self.h > o.y
