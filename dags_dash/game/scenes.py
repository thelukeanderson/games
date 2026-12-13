"""Every screen of the game: title, save slots, world map, level cards, play, pause,
options, controller setup, game over and the ending.

Each scene has update() (one 60th of a second) and draw(surface). Menus are driven only
by the D-pad, A (choose) and B (back), so a two-button pad reaches everything.
"""
import math
import random

import pygame

from . import campaign, level as level_mod, looks, saves
from .looks import UI
from .consts import H, MAX_SCALE, T, W
from .render import frame_of
from .world import World

TAU = math.pi * 2


class Scene:
    def __init__(self, game):
        self.game = game
        self.t = 0

    @property
    def c(self):
        return self.game.controls

    @property
    def r(self):
        return self.game.renderer

    def sfx(self, name):
        self.game.audio.play(name)

    def enter(self):
        pass

    def resume(self):
        pass

    def focus_lost(self):
        pass

    def quitting(self):
        """The game is closing with this scene on top."""
        pass

    def update(self):
        self.t += 1

    def draw(self, surf):
        pass

    # shared drawing
    def backdrop(self, surf):
        """The starry purple card behind menus and level cards."""
        bg = getattr(self.game, '_backdrop', None)
        R = self.r.R
        if bg is None or bg[0] != (UI.name, R):
            img = pygame.Surface((W * R, H * R))
            img.fill(UI.BG)
            steps = 40
            for i in range(steps):
                k = i / steps
                col = [round(a + (b - a) * k) for a, b in zip(UI.BG, UI.GLOW)]
                pygame.draw.circle(img, col, (W * R // 2, H * R // 2), round(220 * R * (1 - k)))
            bg = self.game._backdrop = ((UI.name, R), img)
        surf.blit(bg[1], (0, 0))
        k = self.game.frame
        for i in range(30 if UI.STARS else 0):
            a = 0.15 + 0.3 * abs(math.sin(k / 50 + i))
            self.r.dot(surf, (i * 97) % W, (i * 57) % H, 0.6, (255, 255, 255, round(a * 255)))

    def shade(self, surf, alpha=180):
        s = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        s.fill(UI.BG + (alpha,))
        surf.blit(s, (0, 0))


class Menu:
    """A vertical list of choices. Items are labels, or functions returning a label."""

    def __init__(self, scene, items, sel=0):
        self.scene = scene
        self.items = items
        self.sel = sel

    def label(self, i):
        it = self.items[i]
        return it() if callable(it) else it

    def update(self):
        c = self.scene.c
        if c.nav('UP'):
            self.sel = (self.sel - 1) % len(self.items)
            self.scene.sfx('menu_move')
        elif c.nav('DOWN'):
            self.sel = (self.sel + 1) % len(self.items)
            self.scene.sfx('menu_move')
        elif c.confirm():
            self.scene.sfx('menu_ok')
            return True
        return False

    def draw(self, surf, y, gap=16, size=10):
        r = self.scene.r
        blink = self.scene.game.frame % 60 < 44
        for i in range(len(self.items)):
            s = self.label(i)
            on = i == self.sel
            r.text(surf, ('›  ' + s + '  ‹') if on and blink else s, W / 2, y + i * gap, UI.GOLD if on else UI.GREY, 'center', size)


def mitten_row(surf, r, found, cx, y, bright=None):
    """The level's three mittens, centred on cx: found ones solid, others faint. `bright`, if
    given, is the ones found this time (the rest of `found` were found before)."""
    for i in range(3):
        on = i in found
        alpha = 255 if on and (bright is None or i in bright) else 150 if on else 45
        r.sprite(surf, 'mitten', 0, cx - 14 + i * 14, y, alpha=alpha)


# ---------------------------------------------------------------- title
class TitleScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.world = World(level_mod.load('1-1'))
        self.menu = Menu(self, ['PLAY', 'OPTIONS', 'QUIT'])

    def enter(self):
        self.game.audio.music('meadow')

    def resume(self):
        self.enter()

    def update(self):
        super().update()
        w = self.world
        w.frame += 1
        w.cam = (self.t * 0.35) % (w.L.len * T - W - 40)
        if self.menu.update():
            choice = self.menu.sel
            if choice == 0:
                self.game.push(SlotScene(self.game))
            elif choice == 1:
                self.game.push(OptionsScene(self.game))
            else:
                self.game.running = False

    def draw(self, surf):
        w = self.world
        self.r.draw_world(surf, w, hud=False)
        self.shade(surf, 150)
        r = self.r
        r.text(surf, "DAG'S", W / 2, 24, UI.GOLD, 'center', 18)
        r.text(surf, 'DASH', W / 2, 40, UI.ORANGE, 'center', 42)
        r.text(surf, 'A little Norwegian man, five worlds, one long run home to his hytte.', W / 2, 94, (255, 255, 255), 'center', 8.5)
        self.menu.draw(surf, 122, 17, 11)
        pad = self.c.pad_name()
        hint = 'D-PAD MOVE    UP / A JUMP    B RUN / SNOWBALLS' if pad else 'ARROWS MOVE    UP / Z JUMP    X RUN / SNOWBALLS    ENTER PAUSE'
        r.text(surf, hint, W / 2, 196, UI.SOFT, 'center', 7)
        r.text(surf, 'F FULLSCREEN    M MUTE' if not pad else 'CONTROLLER: ' + pad[:28].upper(), W / 2, 210, UI.GREY, 'center', 6.5)


# ---------------------------------------------------------------- save slots
class SlotScene(Scene):
    """Pick one of three save slots. An empty one starts a new game; a used one can be
    played or deleted."""

    def __init__(self, game):
        super().__init__(game)
        self.slots = [saves.load(i) for i in range(saves.SLOTS)]
        self.sel = 0
        self.mode = 'pick'      # pick | slot (play / delete) | confirm
        self.opt = 0

    def update(self):
        super().update()
        c = self.c
        if self.mode == 'pick':
            if c.nav('UP') or c.nav('DOWN'):
                self.sel = (self.sel + (-1 if c.nav('UP') else 1)) % saves.SLOTS
                self.sfx('menu_move')
            elif c.confirm():
                self.sfx('menu_ok')
                if self.slots[self.sel] is None:
                    self.start(saves.new_slot())
                else:
                    self.mode, self.opt = 'slot', 0
            elif c.back():
                self.sfx('menu_back')
                self.game.pop()
        else:
            if c.nav('LEFT') or c.nav('RIGHT'):
                self.opt ^= 1
                self.sfx('menu_move')
            elif c.back():
                self.sfx('menu_back')
                self.mode = 'pick'
            elif c.confirm():
                if self.mode == 'slot':
                    if self.opt == 0:
                        self.sfx('menu_ok')
                        self.start(self.slots[self.sel])
                    else:
                        self.mode, self.opt = 'confirm', 0
                        self.sfx('menu_move')
                else:
                    if self.opt == 1:
                        saves.delete(self.sel)
                        self.slots[self.sel] = None
                        self.sfx('break')
                    self.mode = 'pick'

    def start(self, slot):
        g = self.game
        g.slot_i = self.sel
        g.slot = slot
        g.save_slot()
        g.replace(MapScene(g))

    def draw(self, surf):
        self.backdrop(surf)
        r = self.r
        R = r.R
        r.text(surf, 'CHOOSE A SAVE', W / 2, 16, UI.GOLD, 'center', 14)
        for i, s in enumerate(self.slots):
            y = 46 + i * 54
            on = i == self.sel
            box = pygame.Rect(r.px(40), r.px(y), r.px(240), r.px(46))
            dim = tuple((a + b) // 2 for a, b in zip(UI.BG, UI.GLOW))     # the look's colours
            pygame.draw.rect(surf, UI.GLOW if on else dim, box, border_radius=6 * R)
            pygame.draw.rect(surf, UI.GOLD if on else UI.GREY, box, width=max(1, R), border_radius=6 * R)
            r.text(surf, f'SAVE {i + 1}', 50, y + 6, UI.GOLD if on else UI.SOFT, size=9)
            if s is None:
                r.text(surf, 'NEW GAME', 50, y + 22, (255, 255, 255), size=11)
            else:
                w = campaign.world_of(s['at'])
                done = sum(lid in campaign.ORDER for lid in s['cleared'])
                r.text(surf, f'WORLD {w.num}  {w.name.upper()}', 50, y + 20, (255, 255, 255), size=9)
                rnd = '    ROUND 2' if s['round'] == 2 else ''
                r.text(surf, f'{done}/{len(campaign.ORDER)} CLEARED    LIVES {s["lives"]}{rnd}', 50, y + 32, UI.DIM, size=7)
                if s['won']:
                    r.sprite(surf, 'star', frame_of(self.game.frame * 0.15, 8), 218, y + 30)
                r.sprite(surf, 'mitten', 0, 238, y + 26)
                r.text(surf, f'{saves.mitten_count(s)}', 248, y + 20, (255, 255, 255), size=10)
            if on and self.mode != 'pick':
                opts = ('PLAY', 'DELETE') if self.mode == 'slot' else ('KEEP IT', 'YES, DELETE')
                for j, o in enumerate(opts):
                    sel = j == self.opt
                    col = (UI.RED if j == 1 else UI.GOLD) if sel else UI.GREY
                    r.text(surf, ('› ' + o) if sel else o, 182 if j == 0 else 236, y + 6, col, 'center', 7.5)
        r.text(surf, 'A CHOOSE    B BACK', W / 2, 214, UI.GREY, 'center', 7)


# ---------------------------------------------------------------- world map
def node_pos(level_id):
    w = campaign.world_of(level_id)
    x0 = (w.num - 1) * W
    if level_id in campaign.HOUSES:
        return x0 + 104, 208
    if level_id in campaign.VILLAGES:
        return x0 + 284, 208
    if level_id in campaign.SECRETS:
        x, y = {'1-S': (226, 106), '2-S': (172, 106), '3-S': (118, 106), '4-S': (118, 106)}[level_id]
        return x0 + x, y
    if w is campaign.SORIA:
        i = w.levels.index(level_id)
        return x0 + (56, 156, 262)[i], (176, 160, 142)[i]
    i = (w.levels + [w.boss]).index(level_id)
    return x0 + (44, 104, 164, 222, 284)[i], (170, 148, 174, 150, 160)[i]


class MapScene(Scene):
    """Walk Dag between levels; A starts the one he stands on."""

    def __init__(self, game, just_cleared=None, first_clear=False, found=None):
        super().__init__(game)
        slot = game.slot
        self.at = slot['at']
        self.x, self.y = node_pos(self.at)
        self.target = None
        self.cam = self.cam_for(self.x)
        self.face = 1
        self.anim = 0.0
        self.popped = None
        self.pop_t = 0
        if just_cleared and first_clear:
            nxt = found or campaign.next_level(just_cleared)
            if nxt and campaign.is_open(slot, nxt):
                self.popped, self.pop_t = nxt, 50
                self.sfx('unlock')
                self.walk_to(nxt)

    def cam_for(self, x):
        # the secret world stays off the map until its gate opens
        worlds = 6 if self.soria_open() else 5
        return max(0, min((worlds - 1) * W, x - W / 2))

    def soria_open(self):
        return campaign.is_open(self.game.slot, campaign.SORIA.levels[0])

    def enter(self):
        self.game.audio.music('map')

    def resume(self):
        self.enter()

    def walk_to(self, lid):
        self.target = lid
        self.face = 1 if node_pos(lid)[0] > self.x else -1

    def update(self):
        super().update()
        c = self.c
        slot = self.game.slot
        if self.pop_t:
            self.pop_t -= 1
        if self.target:
            tx, ty = node_pos(self.target)
            dx, dy = tx - self.x, ty - self.y
            d = math.hypot(dx, dy)
            sp = 2.2
            if d <= sp:
                self.x, self.y = tx, ty
                self.at = self.target
                slot['at'] = self.at
                self.target = None
            else:
                self.x += dx / d * sp
                self.y += dy / d * sp
                self.anim += 0.25
        else:
            # Dag can walk past locked levels if a shortcut skipped them, but not start them
            ways = campaign.neighbours(slot, self.at)
            way = next((d for d in ('RIGHT', 'LEFT', 'UP', 'DOWN') if c.held(d) and d in ways), None)
            if way:
                self.walk_to(ways[way])
            elif c.confirm() and (not campaign.is_open(slot, self.at) or self.at in slot['houses']):
                self.sfx('bump')
            elif c.confirm() and self.at in campaign.HOUSES:
                self.sfx('door')
                self.game.replace(StabburScene(self.game, self.at))
            elif c.confirm() and self.at in campaign.VILLAGES:
                from .village import VillageScene
                self.sfx('door')
                self.game.replace(VillageScene(self.game, self.at))
            elif c.confirm():
                self.sfx('menu_ok')
                self.game.save_slot()
                cp = slot['checkpoints'].get(self.at)
                self.game.replace(CardScene(self.game, self.at, cp is not None, cp or ()))
            elif c.back():
                self.sfx('menu_back')
                self.game.save_slot()
                self.game.replace(TitleScene(self.game))
        want = self.cam_for(self.x)
        self.cam += (want - self.cam) * 0.12

    def draw(self, surf):
        r = self.r
        R = r.R
        cam = round(self.cam * R) / R
        k = self.game.frame
        slot = self.game.slot
        # one panel of scenery per world
        for w in campaign.ALL_WORLDS:
            x0 = (w.num - 1) * W - cam
            if x0 >= W or x0 + W <= 0:
                continue
            clip = pygame.Rect(max(0, r.px(x0)), 0, r.px(W), H * R)
            surf.set_clip(clip)
            b = self.game.assets.background(w.theme)
            surf.blit(b['sky'], (r.px(x0), 0))
            for img, f, y0, period in b['layers']:
                o = ((cam - (w.num - 1) * W) * f) % period
                x = x0 - o - period
                while x < x0 + W:
                    surf.blit(img, (r.px(x), r.px(y0)))
                    x += period
            surf.set_clip(None)
            r.text(surf, f'WORLD {w.num}', x0 + 10, 40, (255, 255, 255), size=8)
            r.text(surf, w.name.upper(), x0 + 10, 50, UI.GOLD, size=10)
            r.text(surf, w.norsk, x0 + 10, 62, (255, 255, 255), size=7)
        # the path
        order = [lid for lid in campaign.TRAIL if lid not in campaign.GATES or self.soria_open()]
        roads = [(a, b, campaign.is_open(slot, b)) for a, b in zip(order, order[1:])]
        hidden = [lid for lid in campaign.SECRETS if campaign.is_open(slot, lid)]
        for lid in hidden:
            s = campaign.SECRETS[lid]
            roads += [(s.parent, lid, True), (lid, s.opens, lid in slot['cleared'])]
        roads += [(parent, h, campaign.is_open(slot, h)) for h, parent in {**campaign.HOUSES, **campaign.VILLAGES}.items()]
        for a, b, open_ in roads:
            (ax, ay), (bx, by) = node_pos(a), node_pos(b)
            n = int(math.hypot(bx - ax, by - ay) / 7)
            for j in range(1, n):
                x, y = ax + (bx - ax) * j / n - cam, ay + (by - ay) * j / n
                if -4 < x < W + 4:
                    r.dot(surf, x, y + 0.6, 1.8, (28, 16, 48, 200))
                    r.dot(surf, x, y, 1.4, (244, 239, 226, 255) if open_ else (120, 112, 140, 200))
        # the stops
        for h in campaign.HOUSES:
            x, y = node_pos(h)
            if -20 < x - cam < W + 20:
                ready = campaign.is_open(slot, h) and h not in slot['houses']
                r.sprite(surf, 'stabbur', 0, x - cam, y + 8, alpha=None if ready else 120)
        for v in campaign.VILLAGES:
            x, y = node_pos(v)
            if -30 < x - cam < W + 30:
                medal = slot['medals'].get(v, 0)
                if medal:       # its winter light shines again
                    r.sprite(surf, 'glow_gold', 0, x - cam, y - 2, alpha=round(150 + 60 * math.sin(k * 0.05)))
                r.sprite(surf, 'village', 1 if medal else 0, x - cam, y + 8, alpha=None if campaign.is_open(slot, v) else 120)
                if medal:
                    r.sprite(surf, f'medal_{medal}', 0, x - cam + 22, y)
        for lid in order + hidden:
            x, y = node_pos(lid)
            x -= cam
            if not -20 < x < W + 20:
                continue
            boss = campaign.is_boss(lid)
            done = lid in slot['cleared']
            open_ = campaign.is_open(slot, lid)
            rad = 9 if boss else 6.5
            if lid == self.popped and self.pop_t:
                rad *= 1 + math.sin(self.pop_t / 50 * math.pi) * 0.6
            col = (255, 204, 42) if done else (190, 130, 255) if lid in hidden else (255, 90, 90) if boss and open_ else (255, 255, 255) if open_ else (110, 104, 130)
            r.dot(surf, x, y + 1.2, rad + 1.4, (28, 16, 48, 255))
            r.dot(surf, x, y, rad + 1, (28, 16, 48, 255))
            r.dot(surf, x, y, rad, col + (255,))
            r.dot(surf, x - rad * 0.3, y - rad * 0.3, rad * 0.35, (255, 255, 255, 140))
            if boss and not done:
                w = campaign.world_of(lid)
                art = {'1': 'moose_walk', '2': 'mole_idle', '3': 'eagle_fly', '4': 'troll_walk', '5': 'king_walk'}[lid[0]]
                img, ax, ay = self.game.assets.sprite(art).get(0, True)
                small = getattr(self, '_icons', {}).get((art, r.R))
                if small is None:
                    s = 0.5
                    small = (pygame.transform.smoothscale(img, (round(img.get_width() * s), round(img.get_height() * s))), ax * s, ay * s)
                    self.__dict__.setdefault('_icons', {})[(art, r.R)] = small
                im, sx, sy = small
                if not open_:
                    im = im.copy()
                    im.fill((70, 64, 90, 255), special_flags=pygame.BLEND_RGBA_MULT)
                surf.blit(im, (r.px(x + 2) - sx, r.px(y - 8 + math.sin(k * 0.05) * 1.5) - sy))
            elif not boss:
                r.text(surf, lid if open_ or lid not in campaign.GATES else f'{campaign.GATES[lid]} MITTENS', x, y + rad + 2, (255, 255, 255) if open_ else UI.GREY, 'center', 6.5)
            if not boss and done:
                found = slot['mittens'].get(lid, [])
                for j in range(3):
                    r.dot(surf, x - 5 + j * 5, y - rad - 4, 1.5, (216, 50, 60, 255) if j in found else (60, 50, 80, 200))
        # Dag
        moving = self.target is not None
        base = 'hero_small_walk' if moving else 'hero_small_stand'
        r.sprite(surf, base, int(self.anim * 2) if moving else int(k / 3.14), self.x - cam, self.y - 3, self.face < 0)
        # info box
        lid = self.at
        R2 = pygame.Rect(r.px(4), r.px(4), r.px(W - 8), r.px(27))
        panel = pygame.Surface(R2.size, pygame.SRCALPHA)
        pygame.draw.rect(panel, UI.PANEL + (150,), panel.get_rect(), border_radius=7 * R)
        surf.blit(panel, R2.topleft)
        r.text(surf, campaign.title(lid) if not self.target else '…', 12, 8, UI.GOLD, size=11)
        call = next((v for v, b in campaign.VILLAGES.items() if campaign.is_open(slot, v) and v not in slot['medals']
                     and lid in (b, campaign.next_level(b))), None)
        if call and not self.target:
            r.text(surf, 'A VILLAGE NEEDS HELP: GO DOWN FROM ' + campaign.title(campaign.VILLAGES[call]), W / 2, 227, UI.GOLD, 'center', 7)
        if lid in campaign.VILLAGES:
            r.text(surf, 'THE WINTER LIGHT SHINES AGAIN' if lid in slot['medals'] else 'THE WINTER LIGHT HAS BEEN STOLEN', 12, 21, UI.SOFT, size=6.5)
        elif lid in campaign.HOUSES:
            r.text(surf, 'ALREADY VISITED' if lid in slot['houses'] else 'A STOREHOUSE: GO IN AND PICK A BARREL', 12, 21, UI.SOFT, size=6.5)
        elif lid in slot['cleared']:
            r.text(surf, 'BEST ' + str(slot['best'].get(lid, 0)).rjust(6, '0'), 12, 21, UI.SOFT, size=6.5)
        elif not campaign.is_open(slot, lid):
            r.text(surf, f'NEEDS {campaign.GATES[lid]} MITTENS' if lid in campaign.GATES else 'LOCKED', 12, 21, UI.SOFT, size=6.5)
        else:
            r.text(surf, 'BOSS' if campaign.is_boss(lid) else 'NOT CLEARED YET', 12, 21, UI.SOFT, size=6.5)
        if slot['round'] == 2 and lid not in campaign.HOUSES and lid not in campaign.VILLAGES:
            r.text(surf, 'ROUND 2', 150, 21, UI.GOLD, size=6.5)
        r.text(surf, f'LIVES {slot["lives"]}', 196, 9, (255, 255, 255), size=8)
        r.sprite(surf, 'mitten', 0, 258, 14)
        r.text(surf, f'{saves.mitten_count(slot)}/{campaign.TOTAL_MITTENS}', 266, 9, (255, 255, 255), size=8)
        gate = next((n for n in campaign.GATES.values() if saves.mitten_count(slot) < n), None)
        if gate and lid not in campaign.HOUSES and lid not in campaign.VILLAGES:
            r.text(surf, f'A GATE OPENS AT {gate} MITTENS', W - 10, 34, UI.SOFT, 'right', 6.5)
        r.text(surf, 'A PLAY    B SAVE & QUIT', 196, 21, UI.GREY, size=6.5)


# ---------------------------------------------------------------- the storehouse
class StabburScene(Scene):
    """Three barrels: their prizes are shown, the lids go on, the barrels are shuffled, and Dag
    picks one. Follow the one you want!"""
    XS = (84, 160, 236)
    FLOOR = 176
    LOOK = 110          # frames the prizes are shown

    def __init__(self, game, house, rand=None):
        super().__init__(game)
        self.house = house
        self.rand = rand or random.Random()
        self.prizes = self.rand.sample(saves.PRIZES, 3)     # what is in each barrel
        self.spots = [0, 1, 2]                              # where each barrel stands
        num = campaign.world_of(house).num
        self.swaps = 3 + num                                # more and faster in later worlds
        self.pace = 30 - 3 * num                            # frames for one swap
        self.mode = 'look'                                  # look | shuffle | pick | won
        self.moving = None
        self.sel = 1
        self.got = None

    def enter(self):
        self.game.audio.music('map')

    def update(self):
        super().update()
        c = self.c
        if c.back() and self.mode != 'won':
            self.sfx('menu_back')
            self.leave()                    # nothing taken: he can come back
        elif self.mode == 'look':
            if self.t >= self.LOOK:
                self.mode, self.t = 'shuffle', 0
                self.sfx('door')
        elif self.mode == 'shuffle':
            if self.t == 25:
                a, b = self.rand.sample(range(3), 2)
                self.moving = (a, b)
                self.sfx('throw')
            elif self.t >= 25 + self.pace:
                a, b = self.moving
                self.spots[a], self.spots[b] = self.spots[b], self.spots[a]
                self.moving = None
                self.swaps -= 1
                self.t = 24                 # straight on to the next
                if self.swaps <= 0:
                    self.mode = 'pick'
        elif self.mode == 'pick':
            for key, d in (('LEFT', -1), ('RIGHT', 1)):
                if c.nav(key):
                    self.sel = max(0, min(2, self.sel + d))
                    self.sfx('menu_move')
            if c.confirm():
                prize = self.prizes[self.spots.index(self.sel)]
                self.got = saves.take_prize(self.game.slot, self.house, prize)
                self.game.save_slot()
                self.mode, self.t = 'won', 0
                self.sfx('oneup' if self.got == 'life' else 'power')
        elif self.t > 50 and (c.confirm() or c.back()):
            self.leave()

    def leave(self):
        self.game.slot['at'] = self.house
        self.game.replace(MapScene(self.game))

    def barrel_pos(self, i):
        x, y = self.XS[self.spots[i]], self.FLOOR
        if self.moving and i in self.moving:
            other = self.moving[1 - self.moving.index(i)]
            k = (1 - math.cos(math.pi * min(1, (self.t - 25) / self.pace))) / 2
            x += (self.XS[self.spots[other]] - x) * k
            y += math.sin(k * math.pi) * (14 if i == self.moving[0] else -10)
        return x, y

    def prize(self, surf, name, x, y):
        r = self.r
        if name == 'gems':
            for dx in (-9, 0, 9):
                r.sprite(surf, 'gem', frame_of(self.game.frame * 0.06, 12), x + dx, y - 8)
        else:
            r.sprite(surf, name, 0, x, y)

    NAMES = {'berry': 'A WAFFLE HEART FOR THE LUNCHBOX', 'crystal': 'A FROST CRYSTAL FOR THE LUNCHBOX',
             'star': 'A SELBU STAR FOR THE LUNCHBOX', 'life': 'AN EXTRA LIFE', 'gems': f'{saves.PRIZE_GEMS} GEMS'}

    def draw(self, surf):
        self.backdrop(surf)
        r = self.r
        R = r.R
        pygame.draw.rect(surf, (86, 52, 28), (0, r.px(self.FLOOR - 8), W * R, H * R))
        for i in range(1, 5):
            pygame.draw.line(surf, (58, 34, 18), (0, r.px(self.FLOOR - 8 + i * 15)), (W * R, r.px(self.FLOOR - 8 + i * 15)), max(1, R // 2))
        r.text(surf, 'STABBUR', W / 2, 20, UI.GOLD, 'center', 18)
        line = {'look': 'Watch the barrels...', 'shuffle': 'Keep your eye on the one you want!', 'pick': 'Which one?'}.get(self.mode)
        r.text(surf, line or self.NAMES[self.got] + '!', W / 2, 48, (255, 255, 255), 'center', 9)
        order = sorted(range(3), key=lambda i: self.barrel_pos(i)[1])
        chosen = self.spots.index(self.sel)
        for i in order:
            x, y = self.barrel_pos(i)
            shown = self.mode in ('look', 'won')
            r.sprite(surf, 'barrel', 1 if shown else 0, x, y)
            if shown:
                lift = 4 * math.sin(self.game.frame * 0.08) if self.mode == 'look' or i == chosen else 0
                self.prize(surf, self.prizes[i], x, y - 38 + lift)
        if self.mode in ('pick', 'won'):
            hop = abs(math.sin(self.game.frame * 0.1)) * 4 if self.mode == 'won' else 0
            r.sprite(surf, 'hero_card_stand', self.game.frame // 6, self.XS[self.sel], self.FLOOR + 44 - hop)
        hint = {'pick': 'LEFT / RIGHT MOVE    A OPEN', 'won': 'A BACK TO THE MAP'}.get(self.mode, 'B LEAVE')
        r.text(surf, hint, W / 2, 228, UI.GREY, 'center', 7)


# ---------------------------------------------------------------- level card
class CardScene(Scene):
    def __init__(self, game, level_id, from_checkpoint=False, taken=(), length=130):
        super().__init__(game)
        self.level_id = level_id
        self.from_checkpoint = from_checkpoint
        self.taken = taken
        self.length = length
        self.L = level_mod.load(level_id)

    def enter(self):
        self.game.audio.music(None)

    def update(self):
        super().update()
        if self.t >= self.length or (self.t > 20 and self.c.confirm()):
            self.game.replace(PlayScene(self.game, self.L, self.from_checkpoint, self.taken))

    def draw(self, surf):
        self.backdrop(surf)
        r = self.r
        boss = campaign.is_boss(self.level_id)
        w = campaign.world_of(self.level_id)
        if boss:
            r.text(surf, 'BOSS', W / 2, 62, UI.RED, 'center', 12)
            r.text(surf, w.boss_name.upper(), W / 2, 80, (255, 255, 255), 'center', 20)
        else:
            r.text(surf, campaign.title(self.level_id), W / 2, 74, (255, 255, 255), 'center', 22)
        r.text(surf, w.name.upper() + '  ·  ' + w.norsk, W / 2, 108, UI.DIM, 'center', 10)
        if self.game.slot['round'] == 2:
            r.text(surf, 'ROUND 2', W / 2, 40, UI.GOLD, 'center', 10)
        if not boss:
            found = set(self.game.slot['mittens'].get(self.level_id, [])) | set(self.taken)
            mitten_row(surf, r, found, W / 2, 124)
            if self.from_checkpoint:
                r.text(surf, 'FROM THE CHECKPOINT', W / 2, 200, UI.GOLD, 'center', 8)
        r.sprite(surf, 'hero_card_walk', int(self.game.frame * 0.15 / TAU * 8 * 2), W / 2 - 14, 165)
        r.text(surf, '× ' + str(self.game.slot['lives']), W / 2 + 4, 141, UI.ORANGE, 'left', 13)


# ---------------------------------------------------------------- playing a level
class PlayScene(Scene):
    def __init__(self, game, L, from_checkpoint=False, taken=()):
        super().__init__(game)
        slot = game.slot
        self.L = L
        # the level plays on the save itself (lives, gems, score, power-up), so remember what
        # Dag came in with: quitting or restarting the level puts it back, so nothing is gained
        # from an attempt that was given up
        self.carried = saves.carried(slot)
        if slot['blessed'] and slot['size'] == 0:
            slot['size'] = 1        # Soria Moria's gift: he starts every level big
        self.world = World(L, slot, from_checkpoint, slot['mittens'].get(L.id, []), taken, hard=slot['round'] == 2)
        self.banner = None
        self.banner_t = 0

    def song(self):
        """The music that fits the moment: the level's song (faster once the clock says
        hurry), or the Selbu star's while Dag has one."""
        w = self.world
        if w.P.star > 0:
            return 'star'
        if w.switch_t:
            return 'switch'
        cw = campaign.world_of(self.L.id) if self.L.id else None
        if self.L.boss:
            name = 'final' if self.L.boss == 'king' else 'boss'
        elif self.L.water is not None and self.L.water <= 3:
            name = 'underwater'
        else:
            name = cw.theme if cw else self.L.theme
        return name + '_fast' if w.hurry and w.start_time > 100 else name

    def enter(self):
        self.game.audio.music(self.song())

    def resume(self):
        self.enter()

    def focus_lost(self):
        if self.world.state == 'play':
            self.game.push(PauseScene(self.game, self))

    def reached_checkpoint(self):
        """Remember the checkpoint in the save, so it is still there after quitting. What Dag
        picked up so far is not saved yet: that only counts once the level is cleared."""
        slot = self.game.slot
        if not self.L.id or campaign.is_boss(self.L.id):
            return
        slot['checkpoints'][self.L.id] = sorted(self.world.mittens_found)
        self.game.save_slot(dict(slot, **self.carried))

    def restart(self):
        """Start the level again from the very beginning."""
        self.abandon()
        self.game.slot['checkpoints'].pop(self.L.id, None)
        self.game.replace(CardScene(self.game, self.L.id, length=60))

    def abandon(self):
        """Leave the level unfinished: Dag keeps nothing he picked up in it."""
        if self.world.result is None:
            self.game.slot.update(self.carried)

    def quitting(self):
        """The game is closing. A level Dag has already finished (he is at the flag, or the
        boss is beaten) still counts; anything else is given back."""
        w = self.world
        if w.result is None and w.state in ('flag', 'won'):
            from .world import Input
            for _ in range(5000):
                if w.result:
                    break
                w.step(Input())
        if w.result == 'cleared':
            slot = self.game.slot
            saves.record_clear(slot, self.L.id, w.level_score, sorted(w.mittens_found))
            slot['at'] = self.L.id
            if self.L.id == campaign.ORDER[-1]:
                saves.record_win(slot)
        elif w.result == 'secret':
            saves.record_secret(self.game.slot, self.L.id, w.level_score, sorted(w.mittens_found), self.L.secret)
        elif w.result == 'warp':
            saves.record_warp(self.game.slot, self.L.id, w.level_score, sorted(w.mittens_found), self.L.warp)
        else:
            self.abandon()

    def update(self):
        super().update()
        c = self.c
        w = self.world
        if (c.was_pressed('START') or c.was_pressed('BACK')) and w.state == 'play':
            self.sfx('pause')
            self.game.push(PauseScene(self.game, self))
            return
        w.step(c.for_world())
        for ev in w.take_events():
            if ev[0] == 'sfx':
                self.sfx(ev[1])
                if ev[1] == 'die':
                    self.game.audio.music(None)
                elif ev[1] == 'flag':
                    self.game.audio.music(None)
            elif ev[0] == 'banner':
                self.banner, self.banner_t = ev[1], 150
            elif ev[0] == 'checkpoint':
                self.reached_checkpoint()
        if w.state == 'play':
            self.game.audio.music(self.song())
        if w.state == 'won' and self.game.audio.song is not None:
            self.game.audio.music(None)
            self.sfx('clear')
        if self.banner_t:
            self.banner_t -= 1
        self.game.slot['frames'] += 1
        if w.result == 'died':
            self.died()
        elif w.result == 'cleared':
            self.cleared()
        elif w.result == 'secret':
            self.found_secret()
        elif w.result == 'warp':
            self.warped()

    def died(self):
        g = self.game
        slot = g.slot
        slot['lives'] -= 1
        if slot['lives'] <= 0:
            saves.game_over(slot)
            g.save_slot()
            g.replace(GameOverScene(g))
        else:
            g.save_slot()
            g.replace(CardScene(g, self.L.id, self.world.checkpoint, sorted(self.world.mittens_found), 110))

    def cleared(self):
        g = self.game
        slot = g.slot
        lid = self.L.id
        first = saves.record_clear(slot, lid, self.world.level_score, sorted(self.world.mittens_found))
        slot['at'] = lid
        g.save_slot()
        if lid == campaign.ORDER[-1]:
            saves.record_win(slot)
            g.save_slot()
            g.replace(EndingScene(g))
        elif lid == campaign.SORIA.levels[-1] and first:
            g.replace(SoriaScene(g))
        else:
            g.replace(MapScene(g, lid, first))

    def found_secret(self):
        """Out by the secret exit: the level is cleared, and a hidden level appears on the map."""
        g = self.game
        new = saves.record_secret(g.slot, self.L.id, self.world.level_score, sorted(self.world.mittens_found), self.L.secret)
        g.save_slot()
        g.replace(MapScene(g, self.L.id, new, self.L.secret))

    def warped(self):
        """Down a troll tunnel: this level counts as cleared, and the tunnel's world opens."""
        g = self.game
        saves.record_warp(g.slot, self.L.id, self.world.level_score, sorted(self.world.mittens_found), self.L.warp)
        g.save_slot()
        g.replace(CardScene(g, self.L.warp))

    def draw(self, surf):
        self.r.draw_world(surf, self.world)
        if self.banner_t:
            k = min(1, (150 - self.banner_t) / 15, self.banner_t / 15)
            r = self.r
            band = pygame.Surface((W * r.R, r.px(34)), pygame.SRCALPHA)
            band.fill(UI.BG + (round(170 * k),))
            surf.blit(band, (0, r.px(92)))
            r.text(surf, self.banner, W / 2 + (1 - k) * 120, 100, UI.GOLD, 'center', 16)
        if self.world.state == 'won' and self.world.won_t < 170:
            self.r.text(surf, 'BOSS DEFEATED!', W / 2, 96, UI.GOLD, 'center', 18)


class PauseScene(Scene):
    def __init__(self, game, play):
        super().__init__(game)
        self.play = play
        self.menu = Menu(self, ['RESUME', 'OPEN LUNCHBOX', 'RESTART LEVEL', 'BACK TO MAP', 'OPTIONS',
                                lambda: 'REALLY QUIT?   A YES' if self.sure else 'QUIT GAME'])
        self.sure = False       # QUIT GAME asks once more before closing the game

    def enter(self):
        self.game.audio.music(None)

    def resume(self):
        pass

    def update(self):
        super().update()
        c = self.c
        # B / Esc resumes. Start (Enter on a keyboard) chooses the highlighted option, like A:
        # RESUME is highlighted when the pause opens, so pressing Start again still resumes.
        if c.back():
            self.sfx('pause')
            self.game.pop()
            return
        chose = self.menu.update()
        if self.menu.sel != 5:
            self.sure = False
        if chose:
            g = self.game
            s = self.menu.sel
            if s == 5:
                if self.sure:
                    g.running = False   # closing saves: the level is given back, as at the map
                self.sure = True
            elif s == 0:
                g.pop()
            elif s == 2:
                self.play.restart()
            elif s == 3:
                self.play.abandon()
                g.save_slot()
                g.replace(MapScene(g))
            elif s == 1:
                if self.play.world.use_reserve():
                    g.pop()
                else:
                    self.sfx('bump')        # empty, or no use to him now
            else:
                g.push(OptionsScene(g))

    def draw(self, surf):
        self.play.draw(surf)
        self.shade(surf, 180)
        r = self.r
        w = self.play.world
        r.text(surf, 'PAUSED', W / 2, 50, (255, 255, 255), 'center', 22)
        if w.hard:
            r.text(surf, 'ROUND 2', W / 2, 30, UI.GOLD, 'center', 8)
        if w.mitten_count:
            mitten_row(surf, r, w.mittens_found | w.mittens_known, W / 2, 84, w.mittens_found)
        self.menu.draw(surf, 98, 15, 11)
        r.lunchbox(surf, 236, 98 + 15 + 5, w.run.get('reserve', 0))
        r.text(surf, 'DOWN IN THE AIR: POUND     HOLD RUN BY A SHELL: CARRY IT', W / 2, 216, UI.SOFT, 'center', 6.5)
        if self.c.pad_name():
            hint = 'D-PAD MOVE    UP / A JUMP    B RUN, THROW SNOWBALLS    DOWN+A+B PAUSE'
        else:
            hint = 'ARROWS MOVE    UP / Z / SPACE JUMP    X / SHIFT RUN, THROW SNOWBALLS'
        r.text(surf, hint, W / 2, 206, UI.SOFT, 'center', 6.5)
        r.text(surf, 'A / START CHOOSE    B RESUME', W / 2, 226, UI.GREY, 'center', 7)


# ---------------------------------------------------------------- options
class OptionsScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        s = game.settings
        self.scale_was = s['scale']     # detail only changes (on leaving) if it was changed here
        self.menu = Menu(self, [lambda: f'MUSIC   {"▮" * s["music"]}{"▯" * (10 - s["music"])}',
                                lambda: f'SOUNDS   {"▮" * s["sfx"]}{"▯" * (10 - s["sfx"])}',
                                lambda: 'FULLSCREEN   ' + ('ON' if s['fullscreen'] else 'OFF'),
                                lambda: 'THEME   ◂ ' + looks.NAMES[s['theme']] + ' ▸',
                                lambda: f'DETAIL   ◂ {s["scale"]}× ▸   {W * s["scale"]}×{H * s["scale"]}'
                                + ('  (on leaving)' if s['scale'] != game.scale else ''),
                                'SET UP CONTROLLER', 'BACK'])

    def enter(self):
        # music to hear the MUSIC level by: the pause menu stops the level's song, so play it
        # again while Options is open (or the map's tune), and put things back on leaving
        audio = self.game.audio
        self.song_was = audio.song
        if audio.song is None:
            below = self.game.scenes[-2] if len(self.game.scenes) > 1 else None
            audio.music(below.play.song() if isinstance(below, PauseScene) else 'map')

    def set_volume(self, k, v):
        """Change the music or sound volume, and hear it: a volume change also unmutes (M)."""
        s = self.game.settings
        s[k] = v
        self.game.audio.muted = False
        self.game.audio.apply_volume()
        self.sfx('coin' if k == 'sfx' else 'menu_move')

    def update(self):
        super().update()
        c = self.c
        s = self.game.settings
        sel = self.menu.sel
        d = 1 if c.nav('RIGHT') else -1 if c.nav('LEFT') else 0
        if d and sel in (0, 1):
            k = ('music', 'sfx')[sel]
            self.set_volume(k, max(0, min(10, s[k] + d)))
        elif d and sel == 3:
            self.game.set_look(looks.next_look(s['theme'], d))
            self.sfx('menu_move')
        elif d and sel == 4:
            s['scale'] = max(1, min(MAX_SCALE, s['scale'] + d))
            self.sfx('menu_move')
        if c.back():
            self.leave()
            return
        if self.menu.update() or (d and sel == 2):
            if sel == 2:
                self.game.toggle_fullscreen()
            elif sel in (0, 1) and not d:
                # A / Enter turns a volume up a step, wrapping round from full to silent
                k = ('music', 'sfx')[sel]
                self.set_volume(k, (s[k] + 1) % 11)
            elif sel == 3 and not d:
                self.game.set_look(looks.next_look(s['theme']))
            elif sel == 4 and not d:
                s['scale'] = s['scale'] % MAX_SCALE + 1
            elif sel == 5:
                self.game.push(PadScene(self.game))
            elif sel == 6:
                self.leave()

    def leave(self):
        self.sfx('menu_back')
        if self.game.settings['scale'] != self.scale_was:
            self.game.set_scale(self.game.settings['scale'])    # a new detail applies now, once
        self.game.save_settings()
        self.game.audio.music(self.song_was)
        self.game.pop()

    def draw(self, surf):
        self.backdrop(surf)
        self.r.text(surf, 'OPTIONS', W / 2, 24, UI.GOLD, 'center', 16)
        self.menu.draw(surf, 58, 19, 10)
        self.r.text(surf, 'UP / DOWN CHOOSE    LEFT / RIGHT CHANGE    B BACK', W / 2, 210, UI.GREY, 'center', 6.5)


class PadScene(Scene):
    """Learns which joystick buttons are A, B and START by asking for each in turn."""
    STEPS = ('A', 'B', 'START')

    def __init__(self, game):
        super().__init__(game)
        self.step = 0
        self.got = {}

    def enter(self):
        self.c.capture = True
        self.c.captured = None

    def finish(self, save):
        self.c.capture = False
        if save:
            pad = self.game.settings['pad']
            pad.update({'A': self.got.get('A'), 'B': self.got.get('B'), 'START': self.got.get('START'), 'SELECT': None})
            self.game.save_settings()
            self.sfx('menu_ok')
        self.game.pop()

    def update(self):
        super().update()
        c = self.c
        if not c.joysticks:
            if c.back() or c.confirm():
                self.finish(False)
            return
        if c.was_pressed('BACK'):
            self.finish(False)
            return
        b = c.captured
        if b is not None:
            c.captured = None
            name = self.STEPS[self.step]
            if name == 'START' and b == self.got.get('A'):
                b = None   # pressing A again means "my pad has no Start button"
            elif b in self.got.values():
                return
            self.got[name] = b
            self.sfx('menu_move')
            self.step += 1
            if self.step == len(self.STEPS):
                self.finish(True)

    def draw(self, surf):
        self.backdrop(surf)
        r = self.r
        r.text(surf, 'SET UP CONTROLLER', W / 2, 24, UI.GOLD, 'center', 14)
        if not self.c.joysticks:
            r.text(surf, 'No controller found.', W / 2, 90, (255, 255, 255), 'center', 11)
            r.text(surf, 'Plug one in, then come back here.', W / 2, 108, UI.DIM, 'center', 9)
            return
        r.text(surf, (self.c.pad_name() or 'CONTROLLER')[:34], W / 2, 50, UI.DIM, 'center', 8)
        name = self.STEPS[min(self.step, 2)]
        r.text(surf, f'PRESS  {name}', W / 2, 90, (255, 255, 255), 'center', 20)
        if name == 'START':
            r.text(surf, 'No Start button? Press A again.', W / 2, 122, UI.DIM, 'center', 8)
            r.text(surf, 'You can then pause with DOWN + A + B.', W / 2, 134, UI.DIM, 'center', 8)
        for i, s in enumerate(self.STEPS):
            got = self.got.get(s, '—') if s in self.got else '…'
            r.text(surf, f'{s}: {"none" if got is None else got}', 110 + i * 50, 170, UI.GOLD if i < self.step else UI.GREY, 'center', 8)
        r.text(surf, 'ESC ON THE KEYBOARD CANCELS', W / 2, 210, UI.GREY, 'center', 6.5)


# ---------------------------------------------------------------- game over and the end
class GameOverScene(Scene):
    def enter(self):
        self.game.audio.music(None)

    def update(self):
        super().update()
        if self.t > 40 and (self.c.confirm() or self.c.back()):
            self.game.replace(MapScene(self.game))

    def draw(self, surf):
        self.backdrop(surf)
        r = self.r
        r.text(surf, 'GAME OVER', W / 2, 80, UI.RED, 'center', 24)
        r.text(surf, 'Your progress is safe. Dag is ready to try again.', W / 2, 120, (255, 255, 255), 'center', 8.5)
        if self.game.frame % 60 < 40:
            r.text(surf, 'PRESS A', W / 2, 170, UI.ORANGE, 'center', 9)


class SoriaScene(Scene):
    """The end of the secret world: Dag reaches the golden castle."""

    def enter(self):
        self.game.audio.music('ending')

    def update(self):
        super().update()
        if self.t > 90 and self.c.confirm():
            self.game.replace(MapScene(self.game))

    def draw(self, surf):
        r = self.r
        r.background(surf, 'gold', self.t * 0.1, self.game.frame)
        self.shade(surf, 110)
        r.text(surf, 'SORIA MORIA!', W / 2, 30, UI.GOLD, 'center', 22)
        r.text(surf, 'East of the sun and west of the moon, Dag found the golden castle.', W / 2, 64, (255, 255, 255), 'center', 8.5)
        r.text(surf, 'Its gift: from now on he starts every level big.', W / 2, 80, (255, 255, 255), 'center', 8.5)
        hop = abs(math.sin(self.game.frame * 0.08)) * 14
        r.sprite(surf, 'hero_card_jump' if hop > 2 else 'hero_card_stand', self.game.frame // 6, W / 2, 186 - hop)
        if self.t > 90 and self.game.frame % 60 < 40:
            r.text(surf, 'PRESS A', W / 2, 206, UI.ORANGE, 'center', 9)


class EndingScene(Scene):
    def enter(self):
        self.game.audio.music('ending')

    def update(self):
        super().update()
        if self.t > 120 and self.c.confirm():
            g = self.game
            if g.slot['round'] == 1:
                # on to the harder second round, on the same save
                saves.start_round_two(g.slot)
                g.save_slot()
                g.replace(MapScene(g))
            else:
                g.replace(TitleScene(g))

    def draw(self, surf):
        self.backdrop(surf)
        r = self.r
        slot = self.game.slot
        r.text(surf, 'DAG MADE IT HOME!', W / 2, 30, UI.GOLD, 'center', 20)
        r.text(surf, 'The Mountain King is beaten and the hytte is warm.', W / 2, 60, (255, 255, 255), 'center', 9)
        r.text(surf, f'SCORE  {slot["score"]}', W / 2, 80, (255, 255, 255), 'center', 10)
        m = saves.mitten_count(slot)
        r.text(surf, f'MITTENS FOUND  {m} / {campaign.TOTAL_MITTENS}', W / 2, 96, UI.DIM, 'center', 9)
        mins = slot['frames'] // 3600
        r.text(surf, f'TIME PLAYED  {mins // 60}h {mins % 60:02d}m', W / 2, 110, UI.DIM, 'center', 9)
        hop = abs(math.sin(self.game.frame * 0.08)) * 14
        r.sprite(surf, 'hero_card_jump' if hop > 2 else 'hero_card_stand', self.game.frame // 6, W / 2, 186 - hop)
        gate = campaign.GATES[campaign.SORIA.levels[0]]
        r.text(surf, 'THE MITTEN GATE TO SORIA MORIA STANDS OPEN' if m >= gate else f'{gate} MITTENS OPEN A GATE TO A SECRET WORLD',
               W / 2, 143, UI.SOFT, 'center', 7.5)
        if slot['round'] == 1:
            r.text(surf, 'A HARDER ROUND AWAITS', W / 2, 128, UI.GOLD, 'center', 10)
        else:
            r.text(surf, 'BOTH ROUNDS DONE. A TRUE HERO OF THE NORTH!', W / 2, 128, UI.GOLD, 'center', 9)
        if self.t > 120 and self.game.frame % 60 < 40:
            r.text(surf, 'PRESS A', W / 2, 206, UI.ORANGE, 'center', 9)
