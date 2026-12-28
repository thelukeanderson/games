"""Sanity checks for level files, used by the tests and tools/check_levels.py.

The reachability check is rough on purpose: can Dag get from the start to the goal by
hopping between places he can stand? Jumps reach 4 tiles up and clear a 4-5 tile gap (more
when dropping); moving platforms count as standing room anywhere along their track, and
a springboard launches Dag up to 8 tiles. In water he can swim anywhere open: every water
tile is somewhere he can be, joined to the open tiles around it. A falling plank is
standing room where it hangs and a little below; a balance lift anywhere along its rope;
a vine (from a V box) anywhere up its column, climbing up and down it.
Where things fall more slowly (a level's gravity), jumps reach higher and further to match.
Slopes are somewhere to stand. Wall jumps, gliding and charging are never needed, so they don't count.
A door on the main map is joined to the one it leads to.
A troll switch Dag can reach adds everything he can get to while its spell lasts.
Ceilings are ignored, except that nothing gets past a column that is solid from top to bottom (a brick or a snowdrift in it will do: shells break bricks, and Dag digs through drifts). So it catches impossible gaps and walls, not every awkward ceiling.
"""
import copy
from collections import deque

from . import campaign
from .consts import ROWS, SOLID


def platform_cells(L):
    """Tiles Dag could stand in while riding each moving platform (they travel about 2.5 tiles each way)."""
    cells = set()
    for kind, x, y in L.ents:
        if kind == 'platform_h':
            for tx in range(x - 3, x + 6):
                cells.add((tx, y - 1))
        elif kind == 'platform_v':
            for ty in range(y - 3, y + 4):
                for tx in range(x, x + 3):
                    cells.add((tx, ty - 1))
        elif kind == 'platform_fall':
            for ty in range(y, y + 3):
                for tx in range(x, x + 3):
                    cells.add((tx, ty - 1))
        elif kind == 'platform_pair':
            top = y - y % ROWS          # its floor, in a tower
            for ty in range(top + 4, top + ROWS - 2):
                for tx in range(x, x + 3):
                    cells.add((tx, ty - 1))
    for x, way, a, b, _ in L.walls:
        if way == 'up':
            cells |= {(tx, ty - 1) for tx in (x, x + 1) for ty in range(min(a, b), max(a, b) + 1)}
    return cells


def vine_cells(L):
    """Where Dag can be on a vine grown from each V box: its column, from the box up."""
    return {(x, yy) for y, row in enumerate(L.rows) for x, c in enumerate(row) if c == 'V' for yy in range(y)}


def hidden_box_cells(L):
    """Where Dag stands on top of a hidden box once he has found it (by jumping into it)."""
    return {(x, y - 1) for y, row in enumerate(L.rows) for x, c in enumerate(row) if c == 'H'}


def spring_cells(L):
    """Where Dag stands on top of each springboard."""
    return {(x, y - 1) for kind, x, y in L.ents if kind == 'spring'}


def wet(L, x, y):
    return L.water is not None and y >= L.water and (not L.shore or x < L.shore)


def standable(L):
    rows = L.rows
    ROWS = len(rows)        # a tower is many screens tall
    extra = platform_cells(L) | spring_cells(L) | vine_cells(L) | hidden_box_cells(L)

    def solid(x, y):
        if y < 0 or y >= ROWS:
            return False
        if x < 0 or x >= L.len:
            return True
        return rows[y][x] in SOLID

    def stand(x, y):
        if not (0 <= x < L.len and 0 <= y < ROWS - 1) or solid(x, y):
            return False
        return solid(x, y + 1) or rows[y][x] in '/\\' or (x, y) in extra or wet(L, x, y)
    return stand


def switched(L):
    """The same map under a troll switch's spell: bricks are gems and gems are bricks."""
    S = copy.copy(L)
    S.rows = [[{'B': 'C', 'C': 'B'}.get(c, c) for c in row] for row in L.rows]
    return S


def reachable(L, start=None):
    """Every tile Dag can stand in, starting from the level's start."""
    seen = spread(L, (L.start if start is None else start, len(L.rows) - 3))
    for kind, x, y in L.ents:
        if kind == 'switch' and any((x2, y) in seen for x2 in (x - 1, x, x + 1)):
            seen |= spread(switched(L), (x, y))
    return seen


def jump_height(L):
    """How many tiles up a jump reaches."""
    return int(4 / L.gravity)


def spread(L, first):
    stand = standable(L)
    springs = spring_cells(L)
    vines = vine_cells(L)
    high = jump_height(L)
    ROWS = len(L.rows)
    walls = [x for x in range(L.len) if all(L.rows[y][x] in SOLID and L.rows[y][x] not in 'B%' for y in range(ROWS - 1))]
    seen = {first}
    q = deque([first])
    sill = lambda c: max(y for y in range(ROWS) if L.rows[y][c] == 'D')
    doors = {(a, sill(a)): (b, sill(b)) for a, b in L.doors.items()}
    while q:
        x, y = q.popleft()
        for y2 in range(0, ROWS - 1):
            rise = y - y2
            boost = 4 if (x, y) in springs else 0
            if rise > high + boost:
                continue
            reach = 4 if rise >= high - 1 + boost else 5 if rise > 0 else 5 + min(2, -rise // 2)
            reach += 3 if L.skis else 1 if L.cart else 0       # he is always going fast
            reach = int(reach / L.gravity)        # he hangs in the air for longer
            left = max([x - reach] + [c + 1 for c in walls if c < x])
            right = min([x + reach] + [c - 1 for c in walls if c > x])
            for x2 in range(left, right + 1):
                if (x2, y2) not in seen and stand(x2, y2):
                    seen.add((x2, y2))
                    q.append((x2, y2))
        if (x, y) in doors and doors[x, y] not in seen:
            seen.add(doors[x, y])
            q.append(doors[x, y])
        if (x, y) in vines:
            # climbing: up and down the vine
            for y2 in (y - 1, y + 1):
                if (x, y2) not in seen and (x, y2) in vines:
                    seen.add((x, y2))
                    q.append((x, y2))
        if wet(L, x, y):
            # swimming: up, down and sideways through open water, as far as he likes
            for x2, y2 in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if (x2, y2) not in seen and wet(L, x2, y2) and stand(x2, y2):
                    seen.add((x2, y2))
                    q.append((x2, y2))
    return seen


def goal_column(L):
    return L.arena + 6 if L.boss else L.flag


def reaches_goal(L):
    """Can Dag get to the flag (or the arena)? Past it in the way the level runs, and in a tower
    on the top floor, where the flag is."""
    goal = goal_column(L)
    if L.backwards:
        return any(x <= goal for x, y in reachable(L) if y < ROWS)
    return any(x >= goal for x, y in reachable(L) if y < ROWS)


def mitten_reachable(L, mx, my, seen=None):
    seen = reachable(L) if seen is None else seen
    return any(abs(sx - mx) <= 2 and sy - jump_height(L) <= my <= sy + 3 for sx, sy in seen)


QUIET = 5           # columns either side of Bestefar with nothing to fear in them
HARMLESS = ('mitten', 'calf', 'spring', 'switch', 'platform_h', 'platform_v', 'platform_fall', 'platform_pair', 'ring', 'rowan', 'goat')
RING_REACH = 18     # columns from a rowan ring to the furthest of its berries, so there is time for them all


def ring_problems(L, seen):
    """A rowan ring has eight berries, near it, and Dag can get to all of them."""
    from .classics import BERRIES
    rings = [(x, y) for k, x, y in L.ents if k == 'ring']
    berries = [(x, y) for k, x, y in L.ents if k == 'rowan']
    if not rings and not berries:
        return []
    if len(rings) != 1 or len(berries) != BERRIES:
        return [f'a rowan ring goes with {BERRIES} berries: there are {len(rings)} rings and {len(berries)} berries']
    out = [f'the rowan {what} at column {x}, row {y} looks out of reach'
           for what, spots in (('ring', rings), ('berry', berries)) for x, y in spots if not mitten_reachable(L, x, y, seen)]
    return out + [f'the rowan berry at column {x}, row {y} is too far from its ring'
                  for x, y in berries if abs(x - rings[0][0]) > RING_REACH]


def wall_problems(L, sol):
    """A wall that moves has to open wide enough, and leave room at its sides and over its top."""
    out = []
    for x, way, a, b, _ in L.walls:
        at = f'the wall at column {x} '
        near = range(x - 2, x + 4)
        if any(not sol(c, 13) or sol(c, 12) or sol(c, 11) for c in near):
            out.append(at + 'needs flat, open floor two columns to each side')
        if any(x != x2 and abs(x - x2) < 3 for x2, *_ in L.walls):
            out.append(at + 'stands too close to another')
        if way == 'up':
            if max(a, b) < 10:
                out.append(at + 'never sinks low enough to jump on')
            if any(sol(c, y) for c in (x, x + 1) for y in range(min(a, b) - 3, 13)):
                out.append(at + 'has something in its way, or no room above it')
        elif min(a, b) > 10:
            out.append(at + 'never rises high enough to pass under')
        elif any(sol(c, max(a, b) - 1 - i) for c in (x, x + 1) for i in range(max(a, b) - min(a, b))):
            out.append(at + 'has something in its way')
    return out


def lesson_problems(L, x, name, sol):
    """A lesson is for trying things out: no enemies and no pits close by."""
    out = []
    if not sol(x, 13) and not any(sol(x, y) for y in range(8, 13)):
        out.append(f'Bestefar ({name}) at column {x} has nothing to stand on')
    near = range(max(0, x - QUIET), min(L.len, x + QUIET + 1))
    for k, ex, _ in L.ents:
        if ex in near and k not in HARMLESS:
            out.append(f'a {k} is too near Bestefar ({name}) at column {x}')
    if L.water is None and any(not sol(c, 13) for c in near):
        out.append(f'a pit is too near Bestefar ({name}) at column {x}')
    return out


def open_ground(x, sol, rows):
    """Can the checkpoint stand here? On low ground, or on a hill that is level around it, with room
    above it for big Dag."""
    if not sol(x, ROWS - 2):
        return False
    y = ROWS - 2
    while y > 0 and sol(x, y - 1):
        y -= 1
    if y == ROWS - 2:
        return True
    return (y > 2 and all(sol(c, y) and not sol(c, y - 1) for c in (x - 1, x + 1))
            and not sol(x, y - 2) and rows[y - 1][x] not in '/\\')


def problems(L):
    """Everything wrong with a level, as readable strings (empty if it is fine)."""
    out = []
    rows = L.rows
    ROWS = len(rows)
    sol = lambda x, y: 0 <= y < ROWS and (x < 0 or x >= L.len or rows[y][x] in SOLID)
    if not (sol(L.start, ROWS - 2) and not sol(L.start, ROWS - 3)):
        out.append('the start is not on open ground')
    if L.fight:
        out += [f'the arena floor has a hole at column {x}' for x in range(L.len) if not sol(x, 13)]
    elif L.boss:
        if L.arena + 20 != L.len:
            out.append('a boss arena should be the last 20 columns (arena = length - 20)')
        if not any(k == 'boss' for k, _, _ in L.ents):
            out.append('there is no X to mark where the boss starts')
        for k, x, _ in L.ents:
            if k == 'boss' and not L.arena <= x < L.len:
                out.append('the boss starts outside its arena')
        if any(not sol(x, 13) for x in range(L.arena, L.len)):
            out.append('the arena floor has holes')
    else:
        if rows[12][L.flag] != 'S':
            out.append('the flag needs a stone (S) under it on row 12')
        if L.backwards:
            if not 0 < L.hut < L.flag - 4:
                out.append('the hut does not fit before the flag')
        elif not (L.hut > L.flag and L.hut + 4 < L.len):
            out.append('the hut does not fit after the flag')
        if L.floors > 1:
            pass                    # a tower has no checkpoint
        elif not (min(L.start, L.flag) < L.checkpoint < max(L.start, L.flag)):
            out.append('the checkpoint is not between the start and the flag')
        elif not open_ground(L.checkpoint, sol, rows):
            out.append('the checkpoint is not on open ground')
        n = sum(1 for k, _, _ in L.ents if k == 'mitten')
        if L.room:
            n += sum(1 for k, _, _ in L.room.ents if k == 'mitten')
        want = 0 if L.skis or L.cart or L.chase or L.id in campaign.RUNS else 3
        if n != want:
            out.append(f'there are {n} mittens, not {want}')
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == 'D' and not (sol(x, y + 1) or rows[y + 1][x] == 'D'):
                out.append(f'the door at column {x}, row {y} hangs over nothing')
    out += wall_problems(L, sol)
    for x, name in L.lessons:
        out += lesson_problems(L, x, name, sol)
    for k, x, y in L.ents:
        if k in ('lemming', 'snail', 'hedgehog', 'spring', 'fox', 'winglemming', 'switch', 'eel', 'crab', 'sheep', 'hare', 'clock', 'kettle', 'garm', 'keg', 'goat', 'thrower') and not sol(x, y + 1):
            out.append(f'the {k} at column {x}, row {y} starts over nothing')
        if k == 'platform_pair' and not 4 <= y % 15 <= 11:
            out.append(f'the balance lift at column {x}, row {y} needs to hang between rows 4 and 11')
        if k == 'press':
            floor = next((yy for yy in range(y + 1, ROWS) if sol(x, yy) or sol(x + 1, yy)), None)
            if floor is None or floor - y < 4:
                out.append(f'the press at column {x}, row {y} needs a floor at least four tiles below it')
        if k == 'salmon' and any(sol(x, yy) for yy in range(ROWS)):
            out.append(f'the salmon at column {x} has no open water to leap from')
    mids = [rows[y][x - 1] in '?BMN' and rows[y][x + 1] in '?BMN' for y, row in enumerate(rows) for x, c in enumerate(row)
            if c == 'P' and 0 < x < L.len - 1]
    if len(mids) >= 2 and all(mids):
        out.append('every power-up box is in the middle of its row: players learn that fast, so hide one another way')
    if L.backwards and L.surprise:
        from .surprises import SURPRISES
        if SURPRISES[L.surprise[1]].kind in ('ride', 'catch', 'launch'):
            out.append('a backwards level\'s surprise cannot carry Dag or run away: they all go right')
    if not L.fight and not reaches_goal(L):
        out.append('no route from the start to the ' + ('arena' if L.boss else 'flag'))
    seen = reachable(L)
    if L.fight:
        out += [f'the thrower at column {x}, row {y} looks out of reach' for k, x, y in L.ents if k == 'thrower' and (x, y) not in seen]
    for i, (x, y) in enumerate(L.mittens()):
        if not mitten_reachable(L, x, y, seen):
            out.append(f'mitten {i + 1} at column {x}, row {y} looks out of reach')
    out += ring_problems(L, seen)
    if L.room:
        out += ring_problems(L.room, reachable(L.room))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == 'V':
                if any(sol(x, yy) for yy in range(y)):
                    out.append(f'the vine box at column {x}, row {y} has no open sky above it to grow into')
                if not any(sx == x and 1 <= sy - y <= 4 for sx, sy in seen):
                    out.append(f'the vine box at column {x}, row {y} cannot be bumped from below')
            elif c == 'Z' and (x, y - 1) not in seen:
                out.append(f'the troll tunnel at column {x}, row {y} cannot be reached')
    if L.room and L.room.sky:
        out += sky_problems(L)
    elif L.room:
        out += room_problems(L, seen)
    if L.secret:
        out += secret_problems(L.room)
    return out


def secret_problems(R):
    """The secret exit's flag and hut, inside the room or sky garden."""
    out = []
    if R.rows[12][R.flag] != 'S':
        out.append('the secret flag needs a stone (S) under it on row 12')
    if R.hut + 4 >= R.len:
        out.append('the secret hut does not fit after its flag')
    if not any(x >= R.flag for x, _ in reachable(R)):
        out.append('the secret flag cannot be reached')
    return out


def sky_problems(L):
    """The sky garden: a start on a cloud, a reachable gate and mittens, and somewhere to land
    back in the main map."""
    out = []
    R = L.room
    rs = lambda x, y: 0 <= y < ROWS and (x < 0 or x >= R.len or R.rows[y][x] in SOLID)
    if not (rs(R.start, 13) and not rs(R.start, 12)):
        out.append('the sky start is not on a cloud')
        return out
    inside = reachable(R)
    gates = [(x, y) for y, row in enumerate(R.rows) for x, c in enumerate(row) if c == 'D']
    if not any(abs(sx - x) <= 1 and abs(sy - y) <= 1 for x, y in gates for sx, sy in inside):
        out.append('the sky gate cannot be reached')
    first = len(L.mittens())
    for i, (x, y) in enumerate(R.mittens()):
        if not mitten_reachable(R, x, y, inside):
            out.append(f'mitten {first + i + 1} at column {x}, row {y} of the sky looks out of reach')
    col = [L.rows[y][L.sky_exit] in SOLID for y in range(ROWS)]
    if not any(col):
        out.append('there is no ground to land on at sky_exit')
    elif col.index(True) < 2:
        out.append('sky_exit needs open sky to drop through')
    return out


def room_problems(L, seen):
    """The bonus room: a hatch Dag can get to, a start on open ground, a reachable door and
    mittens, and room to climb out of the exit hatch."""
    out = []
    R = L.room
    hatches = [(x, y) for y, row in enumerate(L.rows) for x, c in enumerate(row) if c == 'K' and x != L.exit]
    if not any((x, y - 1) in seen for x, y in hatches):
        out.append('no hatch into the room can be reached')
    ex = [y for y in range(2, ROWS) if L.rows[y][L.exit] == 'K' and L.rows[y - 1][L.exit] not in SOLID
          and L.rows[y - 2][L.exit] not in SOLID]
    if not ex:
        out.append('the exit hatch needs two open tiles above it to climb out into')
    rs = lambda x, y: 0 <= y < ROWS and (x < 0 or x >= R.len or R.rows[y][x] in SOLID)
    if not (rs(R.start, 13) and not rs(R.start, 12)):
        out.append('the room start is not on open ground')
        return out
    inside = reachable(R)
    doors = [(x, y) for y, row in enumerate(R.rows) for x, c in enumerate(row) if c == 'D']
    if not any(abs(sx - x) <= 1 and abs(sy - y) <= 1 for x, y in doors for sx, sy in inside):
        out.append('the room door cannot be reached')
    first = len(L.mittens())
    for i, (x, y) in enumerate(R.mittens()):
        if not mitten_reachable(R, x, y, inside):
            out.append(f'mitten {first + i + 1} at column {x}, row {y} of the room looks out of reach')
    return out
