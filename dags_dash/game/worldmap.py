"""The world map: ten realms joined by a web of roads. Dag walks from stop to stop; A plays the
one he stands on, and B holds up the whole map, where he can jump to any realm he has found."""
import math

import pygame

from . import campaign, outfits, saves, trials, trolls
from .consts import H, W
from .looks import UI
from .ui import INK, Scene

WALK = 3.0              # how fast Dag walks the roads, in units a frame
STEP = 7                # the gap between a road's stones
PAVE_WAIT, PAVE = 16, 54      # frames before a new road's first stone is laid, and until its last
HINT = (120, 230, 140)         # the colour of advice: where to go next
REALM_AT = {cell: num for num, cell in campaign.CELLS.items()}
REALMS = {w.num: w for w in campaign.ALL_WORLDS}
BOSS_ART = {'1-B': 'moose_walk', '2-B': 'mole_idle', '3-B': 'eagle_fly', '4-B': 'troll_walk', '5-B': 'king_walk',
            '7-B': 'kraken_swim', '8-B': 'draug_fly', '9-B': 'wolf_run', '10-B': 'iron_walk'}


def road(a, b):
    """The stones of the road from a to b, as map positions: a gentle bend, the same either way."""
    if campaign.LINKS and (b, a) in campaign.LINKS:
        return road(b, a)[::-1]
    (ax, ay), (bx, by) = campaign.node_pos(a), campaign.node_pos(b)
    dist = math.hypot(bx - ax, by - ay)
    bend = min(26, dist * 0.14) * (1 if campaign.LINKS.index((a, b)) % 2 else -1)
    mx = (ax + bx) / 2 - (by - ay) / dist * bend
    my = (ay + by) / 2 + (bx - ax) / dist * bend
    n = max(2, round(dist / STEP))
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * ax + 2 * u * t * mx + t * t * bx, u * u * ay + 2 * u * t * my + t * t * by))
    return out


ROAD = {(a, b): road(a, b) for a, b in campaign.LINKS}


def found_realms(slot):
    """The realms that show on the map: those with a stop Dag can get to."""
    out = set()
    for stop in campaign.SPOTS:
        num = campaign.world_of(stop).num
        if num not in out and campaign.is_open(slot, stop):
            out.add(num)
    return out


class Scenery:
    """The painted realms and the mist between them, built as they are needed."""
    KEEP = 5

    def __init__(self, game):
        self.game = game
        self.panels = {}        # (cell, shown) -> surface, the most recent last
        self.thumbs = {}
        self.key = None

    def fresh(self):
        """Start again if the look or the detail has changed."""
        key = (UI.name, self.game.renderer.R, self.game.assets)
        if key != self.key:
            self.key = key
            self.panels, self.thumbs = {}, {}
            self.make_mist()

    def make_mist(self):
        R = self.game.renderer.R
        dark = UI.name == 'dark'
        col = (58, 66, 98) if dark else (226, 234, 246)
        n = 22 * R
        puff = pygame.Surface((2 * n, 2 * n), pygame.SRCALPHA)
        for i in range(16):
            k = i / 16
            pygame.draw.circle(puff, col + (round(235 * k * k),), (n, n), round(n * (1 - k)) or 1)
        self.across = pygame.Surface((W * R, 60 * R), pygame.SRCALPHA)
        self.down = pygame.Surface((60 * R, H * R), pygame.SRCALPHA)
        for surf, long, wide in ((self.across, W, True), (self.down, H, False)):
            for i in range(long // 5 + 6):
                a, b = i * 5 - 12, 30 + math.sin(i * 2.4) * 7
                x, y = (a, b) if wide else (b, a)
                surf.blit(puff, (round(x * R) - n, round(y * R) - n))
        self.fog = pygame.Surface((W * R, H * R))
        self.fog.fill(tuple(round(c * 0.86) for c in col))
        for i in range(46):
            x, y = (i * 79) % (W + 30) - 15, (i * 53) % (H + 30) - 15
            self.fog.blit(puff, (x * R - n, y * R - n))

    def panel(self, cell, shown):
        num = REALM_AT.get(cell)
        if num is None or not shown:
            return self.fog
        s = self.panels.pop(cell, None)
        if s is None:
            s = self.paint(num)
        self.panels[cell] = s
        while len(self.panels) > self.KEEP:
            del self.panels[next(iter(self.panels))]
        return s

    def paint(self, num):
        R = self.game.renderer.R
        s = pygame.Surface((W * R, H * R))
        b = self.game.assets.background(REALMS[num].theme)
        s.blit(b['sky'], (0, 0))
        for img, _, y0, period in b['layers']:
            x = 0
            while x < W:
                s.blit(img, (round(x * R), round(y0 * R)))
                x += period
        return s

    def thumb(self, num, size):
        t = self.thumbs.get(num)
        if t is None:
            t = self.thumbs[num] = pygame.transform.smoothscale(self.paint(num), size)
        return t


def scenery(game):
    s = getattr(game, '_scenery', None)
    if s is None:
        s = game._scenery = Scenery(game)
    s.fresh()
    return s


class MapScene(Scene):
    """Walk Dag between levels; A starts the one he stands on."""

    def __init__(self, game, just_cleared=None, first_clear=False, found=None, news=None, onward=None):
        super().__init__(game)
        slot = game.slot
        self.place(slot['at'])
        self.face = 1
        self.anim = 0.0
        self.popped = []        # levels that have just opened: they pop up on the map
        self.pop_t = 0
        self.news, self.news_t = news, 300 if news else 0
        self._icons = {}
        self.paving = {}        # new roads being laid: (a, b) as in ROAD -> does it start at a?
        self.pave_t = 0
        self.unlit = set()      # the stops they lead to, which wait for the last stone
        if onward:              # the troll is out of the way: on he goes
            self.walk_to(onward)
        if just_cleared and first_clear:
            self.popped = [found] if found else campaign.newly_open(slot, just_cleared)
            for to in campaign.new_roads(slot, just_cleared, found):
                forward = (just_cleared, to) in ROAD
                self.paving[(just_cleared, to) if forward else (to, just_cleared)] = forward
                self.unlit.add(to)
            if not self.paving:
                self.roads_open()

    def roads_open(self):
        """The last stone is down: the levels pop up, and with only one way on Dag sets off by himself."""
        self.paving = {}
        self.unlit = set()
        if self.popped:
            self.pop_t = 50
            self.sfx('unlock')
            self.news_t = 240
            names = '  ·  '.join(campaign.title(lid) for lid in self.popped[:3])
            self.news = ('A NEW ROAD: ' if len(self.popped) == 1 else 'NEW ROADS: ') + names
        slot = self.game.slot
        if len(self.popped) == 1 and self.popped[0] in campaign.neighbours(slot, self.at).values() \
                and not trolls.in_the_way(slot, self.at, self.popped[0]):
            self.walk_to(self.popped[0])

    @property
    def paved(self):
        """How much of the new roads is laid, 0 to 1."""
        return max(0.0, min(1.0, (self.pave_t - PAVE_WAIT) / PAVE)) if self.paving else 1.0

    def pave(self):
        """One more frame of laying roads. Any fresh press skips to the end, and does nothing else."""
        self.pave_t += 1
        if self.pave_t > PAVE_WAIT and (self.pave_t - PAVE_WAIT) % 7 == 0:
            self.sfx('tick')
        if self.paved >= 1 or any(self.c.was_pressed(b) for b in (*campaign.DIRS, 'A', 'B', 'START', 'BACK')):
            self.roads_open()

    def place(self, stop):
        """Stand Dag at a stop, with the camera on him."""
        self.at = stop
        self.x, self.y = campaign.node_pos(stop)
        self.target = None
        self.way = []
        self.realms = found_realms(self.game.slot)
        self.cam, self.cam_y = self.cam_for(self.x, self.y)
        self.advise()

    def advise(self):
        self.tip = campaign.suggest(self.game.slot, self.at)

    @staticmethod
    def cam_for(x, y):
        return (max(0, min((campaign.MAP_COLS - 1) * W, x - W / 2)),
                max(0, min((campaign.MAP_ROWS - 1) * H, y - H / 2 - 8)))

    def enter(self):
        self.game.audio.music('map')

    def resume(self):
        self.enter()
        if self.game.slot['at'] != self.at:     # he chose another realm on the whole map
            self.place(self.game.slot['at'])

    def walk_to(self, lid):
        self.target = lid
        self.way = list(ROAD[(self.at, lid)] if (self.at, lid) in ROAD else ROAD[(lid, self.at)][::-1])
        self.face = 1 if campaign.node_pos(lid)[0] > self.x else -1
        self.foe = trolls.in_the_way(self.game.slot, self.at, lid)
        self.meet_at = len(self.way) // 2 + 2       # stones still to go when he bumps into it

    def update(self):
        super().update()
        c = self.c
        slot = self.game.slot
        self.pop_t = max(0, self.pop_t - 1)
        self.news_t = max(0, self.news_t - 1)
        if self.paving:
            self.pave()
        elif self.target:
            self.walk()
        else:
            ways = campaign.neighbours(slot, self.at)
            way = next((d for d in ('RIGHT', 'LEFT', 'UP', 'DOWN') if c.held(d) and d in ways), None)
            if way:
                self.walk_to(ways[way])
            elif c.confirm():
                self.go_in()
            elif c.back():
                self.sfx('menu_ok')
                self.game.push(WholeMapScene(self.game))
        x, y = self.cam_for(self.x, self.y)
        self.cam += (x - self.cam) * 0.12
        self.cam_y += (y - self.cam_y) * 0.12

    def walk(self):
        left = WALK
        while self.way and left > 0:
            tx, ty = self.way[0]
            d = math.hypot(tx - self.x, ty - self.y)
            if d <= left:
                self.x, self.y = tx, ty
                self.way.pop(0)
            else:
                self.x += (tx - self.x) / d * left
                self.y += (ty - self.y) / d * left
            left -= d
        self.anim += 0.25
        if self.foe and len(self.way) <= self.meet_at:
            self.fight()
            return
        if not self.way:
            self.at = self.game.slot['at'] = self.target
            self.target = None
            self.advise()
            self.game.log.note('walk', to=self.at)

    def fight(self):
        """A troll in the road: Dag has to get past it."""
        from .scenes import FightScene
        self.sfx('squawk')
        self.game.save_slot()
        self.game.replace(FightScene(self.game, self.foe, self.at, self.target))

    def go_in(self):
        """Play, or visit, the stop Dag stands at."""
        from .scenes import StabburScene
        from .trialrun import LevelScene, can_race
        slot, at = self.game.slot, self.at
        if not campaign.is_open(slot, at) or at in slot['houses']:
            self.sfx('bump')
        elif at in campaign.HOUSES:
            self.sfx('door')
            self.game.replace(StabburScene(self.game, at))
        elif at == campaign.CABIN:
            from .cabin import CabinScene
            self.sfx('door')
            self.game.replace(CabinScene(self.game))
        elif at in campaign.VILLAGES:
            from .village import VillageScene
            self.sfx('door')
            self.game.replace(VillageScene(self.game, at))
        elif can_race(slot, at):
            self.sfx('menu_ok')
            self.game.push(LevelScene(self.game, at))
        else:
            self.sfx('menu_ok')
            self.play(at)

    def play(self, level_id):
        from .scenes import CardScene
        self.game.save_slot()
        cp = self.game.slot['checkpoints'].get(level_id)
        self.game.replace(CardScene(self.game, level_id, cp is not None, cp or ()))

    # ---------- drawing ----------
    def draw(self, surf):
        r = self.r
        R = r.R
        cam, cam_y = round(self.cam * R) / R, round(self.cam_y * R) / R
        self.land(surf, cam, cam_y)
        self.roads(surf, cam, cam_y)
        self.stops(surf, cam, cam_y)
        for _, link in trolls.shown(self.game.slot):
            pts = ROAD[link if link in ROAD else link[::-1]]
            tx, ty = pts[len(pts) // 2]
            step = math.sin(self.game.frame * 0.03 + tx) * 5
            r.sprite(surf, 'thrower_walk', int(self.game.frame / 6) % 6, tx + step - cam, ty + 2 - cam_y, math.cos(self.game.frame * 0.03 + tx) < 0)
        x, y = self.x - cam, self.y - cam_y
        moving = self.target is not None
        if not moving and not self.paving:
            self.signposts(surf, x, y)
        base = 'hero_small_walk' if moving else 'hero_small_stand'
        r.sprite(surf, base, int(self.anim * 2) if moving else int(self.game.frame / 3.14), x, y - 3, self.face < 0)
        self.info(surf)

    def land(self, surf, cam, cam_y):
        R = self.r.R
        sc = scenery(self.game)
        c0, r0 = int(cam // W), int(cam_y // H)
        for cy in (r0, r0 + 1):
            for cx in (c0, c0 + 1):
                if 0 <= cx < campaign.MAP_COLS and 0 <= cy < campaign.MAP_ROWS and cx * W < cam + W and cy * H < cam_y + H:
                    img = sc.panel((cx, cy), REALM_AT.get((cx, cy)) in self.realms)
                    surf.blit(img, (round((cx * W - cam) * R), round((cy * H - cam_y) * R)))
        # mist along the borders, drifting
        sway = math.sin(self.game.frame * 0.01) * 4
        for cx in (c0, c0 + 1):
            x = cx * W - cam
            if 0 < cx < campaign.MAP_COLS and -30 < x < W + 30:
                for cy in (r0, r0 + 1):
                    surf.blit(sc.down, (round((x - 30 + sway) * R), round((cy * H - cam_y) * R)))
        for cy in (r0, r0 + 1):
            y = cy * H - cam_y
            if 0 < cy < campaign.MAP_ROWS and -30 < y < H + 30:
                for cx in (c0, c0 + 1):
                    surf.blit(sc.across, (round((cx * W - cam) * R), round((y - 30 + sway * 0.5) * R)))
        for num in self.realms:
            cx, cy = campaign.CELLS[num]
            x, y = cx * W - cam, cy * H - cam_y
            if num == campaign.world_of(self.at).num:
                x, y = -14, 0           # the realm Dag is in keeps its name in view
            if -W < x < W and -4 < y < H:
                w = REALMS[num]
                self.r.text(surf, w.name.upper(), x + 24, y + 36, UI.GOLD, size=11)
                self.r.text(surf, w.norsk, x + 24, y + 49, (255, 255, 255), size=7)
                peaks(self.r, surf, x + 28, y + 65, campaign.DANGER[num])

    def roads(self, surf, cam, cam_y):
        slot = self.game.slot
        for (a, b), pts in ROAD.items():
            if not campaign.known(slot, a, b):
                continue
            ends = [campaign.is_open(slot, s) and s not in self.unlit for s in (a, b)]
            if not any(ends):
                continue
            laid = self.paved * len(pts) if (a, b) in self.paving else 0
            tunnel = campaign.TUNNELS.get(a) == b
            col = (190, 130, 255) if tunnel else (244, 239, 226) if all(ends) else (120, 112, 140)
            n = len(pts) - 1
            for i, (x, y) in enumerate(pts[1:-1], 1):
                x, y = x - cam, y - cam_y
                if not (-4 < x < W + 4 and -4 < y < H + 4) or (tunnel and i % 2):
                    continue
                alpha = 255
                step = i if self.paving.get((a, b), True) else n - i
                if step < laid:         # a new stone: it drops into place, and glints
                    fresh = max(0.0, 1 - (laid - step) / 5)
                    self.r.dot(surf, x, y + 0.6, 1.9 + fresh, INK + (204,))
                    self.r.dot(surf, x, y - fresh * 5, 1.5 + fresh * 1.5, ((255, 226, 110) if fresh else (190, 130, 255) if tunnel else (244, 239, 226)) + (255,))
                    continue
                if not all(ends):       # a road not open yet runs off into the distance
                    far = i / n if ends[0] else 1 - i / n
                    alpha = round(230 * max(0.0, 1 - far * 1.5))
                    if alpha <= 0:
                        continue
                self.r.dot(surf, x, y + 0.6, 1.9, INK + (round(alpha * 0.8),))
                self.r.dot(surf, x, y, 1.5, col + (alpha,))

    def stops(self, surf, cam, cam_y):
        r = self.r
        slot = self.game.slot
        k = self.game.frame
        mittens = saves.mitten_count(slot)
        for stop in campaign.SPOTS:
            x, y = campaign.node_pos(stop)
            x, y = x - cam, y - cam_y
            if not (-30 < x < W + 30 and -30 < y < H + 30) or campaign.world_of(stop).num not in self.realms:
                continue
            open_ = campaign.is_open(slot, stop)
            if stop in self.unlit:
                open_ = False
            if stop in campaign.SECRETS and not open_:
                continue
            if stop in campaign.HOUSES:
                r.sprite(surf, 'stabbur', 0, x, y + 8, alpha=None if open_ and stop not in slot['houses'] else 120)
                continue
            if stop == campaign.CABIN:
                r.sprite(surf, 'cabin', 0, x, y + 8, alpha=None if open_ else 120)
                if open_ and outfits.news(slot):
                    r.text(surf, '!', x + 15, y - 24 - (k // 20) % 2 * 1.5, UI.GOLD, 'center', 12)
                continue
            if stop in campaign.VILLAGES:
                medal = slot['medals'].get(stop, 0)
                if medal:       # its winter light shines again
                    r.sprite(surf, 'glow_gold', 0, x, y - 2, alpha=round(150 + 60 * math.sin(k * 0.05)))
                r.sprite(surf, 'village', 1 if medal else 0, x, y + 8, alpha=None if open_ else 120)
                if medal:
                    r.sprite(surf, f'medal_{medal}', 0, x + 22, y)
                continue
            boss = campaign.is_boss(stop)
            done = stop in slot['cleared']
            rad = 9 if boss else 6.5
            if stop in self.popped and self.pop_t:
                rad *= 1 + math.sin(self.pop_t / 50 * math.pi) * 0.6
            col = SHUT if stop in self.unlit else stop_colour(slot, stop)
            r.dot(surf, x, y + 1.2, rad + 1.4, INK + (255,))
            r.dot(surf, x, y, rad + 1, INK + (255,))
            r.dot(surf, x, y, rad, col + (255,))
            r.dot(surf, x - rad * 0.3, y - rad * 0.3, rad * 0.35, (255, 255, 255, 140))
            if self.tip and stop == self.tip[0] and stop != self.at and not self.paving:
                flag(r, surf, x + rad + 1, y - rad * 0.4, k)
            if boss:
                if not done:
                    self.boss_icon(surf, stop, x, y - 8 + math.sin(k * 0.05) * 1.5, open_)
                continue
            gated = mittens < campaign.GATES.get(stop, 0) and not open_
            r.text(surf, f'{campaign.GATES[stop]} MITTENS' if gated else stop, x, y + rad + 2,
                   (255, 255, 255) if open_ else UI.GREY, 'center', 6.5)
            if done and campaign.has_mittens(stop):
                found = slot['mittens'].get(stop, [])
                for j in range(3):
                    r.dot(surf, x - 5 + j * 5, y - rad - 4, 1.5, (216, 50, 60, 255) if j in found else (60, 50, 80, 200))

    def boss_icon(self, surf, stop, x, y, open_):
        r = self.r
        key = (stop, r.R)
        small = self._icons.get(key)
        if small is None:
            img, ax, ay = self.game.assets.sprite(BOSS_ART[stop]).get(0, True)
            small = self._icons[key] = (pygame.transform.smoothscale(img, (round(img.get_width() / 2), round(img.get_height() / 2))), ax / 2, ay / 2)
        im, sx, sy = small
        if not open_:
            im = im.copy()
            im.fill((70, 64, 90, 255), special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(im, (r.px(x + 2) - sx, r.px(y) - sy))

    def signposts(self, surf, x, y):
        """Little arrows round Dag: which ways he can go from here."""
        R = self.r.R
        bob = 1.2 * math.sin(self.game.frame * 0.12)
        step = self.tip[1][0] if self.tip and self.tip[1] else None
        for d, to in campaign.neighbours(self.game.slot, self.at).items():
            dx, dy = campaign.DIRS[d]
            cx, cy = x + dx * (17 + bob), y - 4 + dy * (19 + bob)
            size = 4.6 if to == step else 3.2
            for size, col in ((size + 1.4, INK), (size, HINT if to == step else UI.GOLD)):
                pts = [(cx + dx * size, cy + dy * size), (cx - dx * size * 0.6 - dy * size, cy - dy * size * 0.6 - dx * size),
                       (cx - dx * size * 0.6 + dy * size, cy - dy * size * 0.6 + dx * size)]
                pygame.draw.polygon(surf, col, [(round(a * R), round(b * R)) for a, b in pts])

    def note(self):
        """A line of advice for where Dag is standing, or None."""
        slot = self.game.slot
        near = campaign.linked(self.at)
        if campaign.KING in near and not campaign.is_open(slot, campaign.KING) and self.at in slot['cleared']:
            beaten = sum(b in slot['cleared'] for b in campaign.GIANTS)
            return f'THE KING FIGHTS ONLY GIANT-BEATERS: {campaign.BOSSES_NEEDED - beaten} MORE TO BEAT'
        if outfits.news(slot) and campaign.is_open(slot, campaign.CABIN):
            return "A NEW OUTFIT IS WAITING IN BESTEFAR'S CABIN"
        if any(self.at in link for _, link in trolls.shown(slot)):
            return 'A TROLL IN THE ROAD: IT WANTS A FIGHT'
        village = next((v for v, b in campaign.VILLAGES.items() if b == self.at and v not in slot['medals'] and campaign.is_open(slot, v)), None)
        if village:
            return 'A VILLAGE NEARBY NEEDS HELP'
        gate = next((s for s in near if s in campaign.GATES and not campaign.is_open(slot, s)), None)
        if gate and saves.mitten_count(slot) < campaign.GATES[gate]:
            return f'A MITTEN GATE: {campaign.GATES[gate]} MITTENS OPEN IT'
        return None

    def advice(self):
        """Where the green arrow points, in words."""
        if not self.tip:
            return None
        to, way = self.tip
        if not way:
            return 'A GOOD PLACE TO GO NEXT: PRESS A'
        realm = campaign.world_of(to)
        where = f' IN {realm.name.upper()}' if realm != campaign.world_of(self.at) else ''
        return f'TRY {campaign.title(to)}{where} NEXT: FOLLOW THE GREEN ARROW'

    def info(self, surf):
        from . import daily         # (here, as it needs the scenes, and they need the map)
        r = self.r
        R = r.R
        slot = self.game.slot
        lid = self.at
        box = pygame.Rect(r.px(4), r.px(4), r.px(W - 8), r.px(27))
        panel = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.rect(panel, UI.PANEL + (170,), panel.get_rect(), border_radius=7 * R)
        surf.blit(panel, box.topleft)
        r.text(surf, campaign.title(lid) if not self.target else '…', 12, 8, UI.GOLD, size=11)
        if lid in campaign.VILLAGES:
            line = 'THE WINTER LIGHT SHINES AGAIN' if lid in slot['medals'] else 'THE WINTER LIGHT HAS BEEN STOLEN'
        elif lid == campaign.CABIN:
            day = daily.today()
            line = 'YOUR MITTENS, AND WHAT THEY HAVE EARNED' if daily.best(slot, day) else f"TODAY'S THREE: {daily.twist_of(day).name}"
        elif lid in slot['skipped']:
            line = 'SKIPPED: IT IS STILL THERE TO BEAT'
        elif lid in campaign.HOUSES:
            line = 'ALREADY VISITED' if lid in slot['houses'] else 'A STOREHOUSE: GO IN AND PICK A BARREL'
        elif lid in slot['cleared']:
            line = 'BEST ' + str(slot['best'].get(lid, 0)).rjust(6, '0')
            if lid in slot['times']:
                line += '    TIME ' + trials.clock(slot['times'][lid])
        else:
            line = 'BOSS' if campaign.is_boss(lid) else 'NOT CLEARED YET'
        r.text(surf, line, 12, 21, UI.SOFT, size=6.5)
        if slot['round'] == 2 and lid in campaign.LEVELS:
            r.text(surf, 'ROUND 2', 130, 21, UI.GOLD, size=6.5)
        r.text(surf, f'LIVES {slot["lives"]}', 196, 9, (255, 255, 255), size=8)
        r.sprite(surf, 'mitten', 0, 254, 14)
        r.text(surf, f'{saves.mitten_count(slot)}/{campaign.TOTAL_MITTENS}', 262, 9, (255, 255, 255), size=8)
        r.text(surf, 'A PLAY    B WHOLE MAP', 196, 21, UI.GREY, size=6.5)
        if self.news_t:
            r.text(surf, self.news, W / 2, 226, UI.GOLD, 'center', 7.5)
        elif not self.target and not self.paving:
            note, advice = self.note(), self.advice()
            if note:
                r.text(surf, note, W / 2, 215 if advice else 226, UI.GOLD, 'center', 7)
            if advice:
                r.text(surf, advice, W / 2, 226, HINT, 'center', 7)


def peaks(r, surf, x, y, n, gap=10):
    """How hard a realm is, as mountains to climb: n of five filled in."""
    for i in range(5):
        px = x + i * gap
        for grow, col in ((1.2, INK), (0, (255, 120, 96) if i < n else (104, 98, 124))):
            pygame.draw.polygon(surf, col, [(r.px(a), r.px(b)) for a, b in
                                            ((px - 4 - grow, y + 3 + grow * 0.7), (px, y - 4 - grow), (px + 4 + grow, y + 3 + grow * 0.7))])


def flag(r, surf, x, y, k, size=1.0):
    """A little green flag, waving: go here next."""
    pygame.draw.line(surf, INK, (r.px(x), r.px(y)), (r.px(x), r.px(y - 15 * size)), max(2, r.px(2 * size)))
    wave = math.sin(k * 0.12) * 1.2
    for grow, col in ((1, INK), (0, HINT)):
        pygame.draw.polygon(surf, col, [(r.px(a), r.px(b)) for a, b in (
            (x - grow, y - (15 + grow) * size), (x + (10 + grow * 2) * size, y - (11 + wave * 0.6) * size), (x - grow, y - (7 - grow) * size))])


SHUT = (110, 104, 130)          # a stop that is not open yet


def stop_colour(slot, stop):
    if stop in slot['skipped']:
        return (240, 150, 60)
    if stop in slot['cleared']:
        return (255, 204, 42)
    if stop in campaign.SECRETS:
        return (190, 130, 255)
    if not campaign.is_open(slot, stop):
        return SHUT
    return (255, 90, 90) if campaign.is_boss(stop) else (255, 255, 255)


class WholeMapScene(Scene):
    """The whole web on one screen. The D-pad picks a realm, A goes there (or back to Dag), and B
    saves and leaves for the title."""
    SCALE = 0.2
    X0, Y0 = 32, 40

    def __init__(self, game):
        super().__init__(game)
        self.realms = found_realms(game.slot)
        self.here = self.sel = campaign.world_of(game.slot['at']).num
        self.tip = campaign.suggest(game.slot, game.slot['at'])
        img = game.assets.sprite('thrower_walk').get(0)[0]
        self.troll = pygame.transform.smoothscale(img, (round(img.get_width() * 0.4), round(img.get_height() * 0.4)))

    def move(self, d):
        """The nearest found realm in a direction, or None."""
        dx, dy = campaign.DIRS[d]
        cx, cy = campaign.CELLS[self.sel]
        best = None
        for num in self.realms:
            ox, oy = campaign.CELLS[num][0] - cx, campaign.CELLS[num][1] - cy
            along, side = ox * dx + oy * dy, abs(ox * dy) + abs(oy * dx)
            if along > 0 and (best is None or along + side * 2 < best[0]):
                best = (along + side * 2, num)
        return best and best[1]

    def door(self, num):
        """Where Dag arrives in a realm: its first open stop."""
        slot = self.game.slot
        return next(s for s in campaign.SPOTS if campaign.world_of(s).num == num and campaign.is_open(slot, s))

    def update(self):
        super().update()
        c = self.c
        for d in campaign.DIRS:
            if c.nav(d):
                to = self.move(d)
                if to:
                    self.sel = to
                    self.sfx('menu_move')
                return
        if c.confirm():
            self.sfx('menu_ok')
            if self.sel != self.here:
                self.game.slot['at'] = self.door(self.sel)
            self.game.pop()
        elif c.back():
            from .scenes import TitleScene
            self.sfx('menu_back')
            self.game.save_slot()
            self.game.replace(TitleScene(self.game))

    def spot(self, x, y):
        return self.X0 + x * self.SCALE, self.Y0 + y * self.SCALE

    def draw(self, surf):
        self.backdrop(surf)
        r = self.r
        R = r.R
        slot = self.game.slot
        sc = scenery(self.game)
        w, h = round(W * self.SCALE * R), round(H * self.SCALE * R)
        r.text(surf, 'THE WHOLE MAP', W / 2, 14, UI.GOLD, 'center', 14)
        for cell, num in REALM_AT.items():
            x, y = self.spot(cell[0] * W, cell[1] * H)
            box = pygame.Rect(r.px(x), r.px(y), w, h)
            if num in self.realms:
                surf.blit(sc.thumb(num, (w, h)), box)
            else:
                pygame.draw.rect(surf, tuple((a + b) // 2 for a, b in zip(UI.BG, UI.GLOW)), box)
                r.text(surf, '?', x + W * self.SCALE / 2, y + 16, UI.GREY, 'center', 14)
            pygame.draw.rect(surf, INK, box, width=max(1, R // 2))
        for (a, b), pts in ROAD.items():
            if campaign.known(slot, a, b) and campaign.is_open(slot, a) and campaign.is_open(slot, b):
                line = [(r.px(x), r.px(y)) for x, y in (self.spot(*p) for p in pts[::3] + [pts[-1]])]
                pygame.draw.lines(surf, INK, False, line, max(2, R + 1))
                pygame.draw.lines(surf, (190, 130, 255) if campaign.TUNNELS.get(a) == b else (244, 239, 226), False, line, max(1, R // 2))
        for stop in campaign.SPOTS:
            if stop in campaign.HOUSES or stop == campaign.CABIN or not campaign.is_open(slot, stop):
                continue
            x, y = self.spot(*campaign.node_pos(stop))
            rad = 2.6 if campaign.is_boss(stop) else 1.8
            r.dot(surf, x, y, rad + 0.9, INK + (255,))
            r.dot(surf, x, y, rad, ((120, 200, 255) if stop in campaign.VILLAGES else stop_colour(slot, stop)) + (255,))
        for _, link in trolls.shown(slot):      # and the trolls in the road
            pts = ROAD[link if link in ROAD else link[::-1]]
            surf.blit(self.troll, self.troll.get_rect(midbottom=[r.px(v) for v in self.spot(*pts[len(pts) // 2])]))
        cell = campaign.CELLS[self.sel]
        x, y = self.spot(cell[0] * W, cell[1] * H)
        if self.game.frame % 40 < 30:
            pygame.draw.rect(surf, UI.GOLD, (r.px(x) - R, r.px(y) - R, w + 2 * R, h + 2 * R), width=max(1, round(1.5 * R)), border_radius=2 * R)
        if self.tip:
            x, y = self.spot(*campaign.node_pos(self.tip[0]))
            flag(r, surf, x, y - 1, self.game.frame, 0.75)
        x, y = self.spot(*campaign.node_pos(slot['at']))
        r.sprite(surf, 'hero_small_stand', int(self.game.frame / 3.14), x, y)
        realm = REALMS[self.sel]
        levels = [lid for lid in campaign.LEVELS if campaign.world_of(lid).num == self.sel and (lid not in campaign.SECRETS or campaign.is_open(slot, lid))]
        done = sum(lid in slot['cleared'] for lid in levels)
        most = campaign.MITTENS_PER_LEVEL * sum(campaign.has_mittens(lid) for lid in levels)
        got = sum(len(slot['mittens'].get(lid, [])) for lid in levels)
        r.text(surf, realm.name.upper(), W / 2, 186, UI.GOLD, 'center', 11)
        r.text(surf, 'DANGER', W / 2 - 4, 201, UI.SOFT, 'right', 6.5)
        peaks(r, surf, W / 2 + 8, 205, campaign.DANGER[self.sel])
        r.text(surf, f'{done} / {len(levels)} CLEARED     {got} / {most} MITTENS', W / 2, 212, (255, 255, 255), 'center', 7)
        if self.tip:
            r.text(surf, f'THE GREEN FLAG: A GOOD PLACE TO GO NEXT ({campaign.title(self.tip[0])})', W / 2, 30, HINT, 'center', 6.5)
        go = 'A BACK' if self.sel == self.here else 'A GO THERE'
        r.text(surf, f'{go}    B SAVE & QUIT', W / 2, 225, UI.GREY, 'center', 7)
