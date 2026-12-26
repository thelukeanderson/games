"""The restless walls of a haunted house: carved panels, two tiles wide, that will not stand still.
Mixed into World.

`wall = <column> up <row> <row>` stands on the floor, its top going between the two rows: it lifts whoever
is on it. `wall = <column> down <row> <row>` hangs from the ceiling, its foot going between them, and hurts
whoever it comes down on. Both rest at each end, and shake before they move. An optional last number says
how far into its round a wall starts. Nobody is ever shut in: a wall pushes Dag out at its side.
"""
from .body import Body
from .consts import ROWS, SOLID, T, W

REST, MOVE = 100, 56            # frames at each end, and from one to the other
ROUND = 2 * (REST + MOVE)
SHAKE = 24                      # frames of warning
FLOOR = 13                      # the row walls stand on, or come down to
STEP = 5                        # a wall's top this little above his feet is a step, not a wall
SHOVE = 5                       # how fast a wall pushes him out


def edge(wall, t):
    """Where a wall's moving edge is, in units, t frames into its round."""
    a, b = wall.a * T, wall.b * T
    t %= ROUND
    if t < REST:
        return a
    if t < REST + MOVE:
        k = (t - REST) / MOVE
    elif t < 2 * REST + MOVE:
        return b
    else:
        k = 1 - (t - 2 * REST - MOVE) / MOVE
    return a + (b - a) * k * k * (3 - 2 * k)


class Walls:
    def place_walls(self, level):
        """The panels of a map. The top of one that stands is a platform as well."""
        self.walls = []
        for x, way, a, b, t in level.walls:
            up = way == 'up'
            top = 0 if up else next(y for y in range(ROWS) if self.rows[y][x] not in SOLID) * T
            wall = Body(x * T, top, 2 * T, 0, up=up, a=a, b=b, t=t, dy=0.0, axis='wall', dx=0.0, state='wall')
            self.set_wall(wall, edge(wall, t))
            self.walls.append(wall)
            if up:
                self.platforms.append(wall)

    @staticmethod
    def set_wall(wall, at):
        if wall.up:
            wall.y, wall.h = at, FLOOR * T - at
        else:
            wall.h = at - wall.y

    @staticmethod
    def shaking(wall):
        left = REST - wall.t % (REST + MOVE)
        return 0 < left <= SHAKE

    def update_walls(self):
        for wall in self.walls:
            was = edge(wall, wall.t)
            wall.t = (wall.t + 1) % ROUND
            now = edge(wall, wall.t)
            wall.dy = now - was
            self.set_wall(wall, now)
            if self.cam - 32 < wall.x < self.cam + W:
                if wall.t % (REST + MOVE) == REST - SHAKE:
                    self.sfx('creak')
                elif not wall.up and wall.t % (REST + MOVE) == 0 and now >= FLOOR * T:
                    self.sfx('thud')
                    self.shake = max(self.shake, 5)
            if not wall.up and wall.dy > 0:
                for e in self.enemies:
                    if self.hittable(e) and e.on and e.overlaps(wall):
                        self.flip_kill(e)

    def wall_beside(self, e):
        """Stops something that walked into the side of a wall, as collide_x does for tiles."""
        for wall in self.walls:
            if not e.overlaps(wall) or (e.y + e.h - wall.y <= STEP if wall.up else wall.y + wall.h - e.y <= STEP):
                continue
            ahead = wall.x + wall.w / 2 - e.x - e.w / 2
            if e.vx * ahead > 0:
                deep = e.x + e.w - wall.x if ahead > 0 else wall.x + wall.w - e.x
                if deep <= abs(e.vx) + 1:
                    e.x = wall.x - e.w if ahead > 0 else wall.x + wall.w
                    return 1 if ahead > 0 else -1
        return 0

    def meet_walls(self, p):
        """Whatever a wall did to Dag this frame: a step up, a knock on the head, a shove or a squeeze."""
        for wall in self.walls:
            if not p.overlaps(wall):
                continue
            if wall.up:
                if p.y + p.h - wall.y <= STEP and p.vy >= 0:
                    p.y, p.vy, p.on = wall.y - p.h, 0, True
                    self.P.riding = wall
                    continue
            else:
                foot = wall.y + wall.h
                if not p.on and foot - p.y <= STEP + 4:
                    p.y = foot
                    p.vy = max(p.vy, 0, wall.dy)
                    continue
                if wall.dy > 0 and p.on:
                    self.hurt()
                    if self.state != 'play':
                        return
            right = p.x + p.w / 2 >= wall.x + wall.w / 2
            out = wall.x + wall.w - p.x if right else p.x + p.w - wall.x
            p.x += min(out, SHOVE) * (1 if right else -1)
            p.vx = 0
