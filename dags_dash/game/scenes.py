"""Every screen of the game: title, save slots, world map, level cards, play, pause,
options, controller setup, game over and the ending.

Each scene has update() (one 60th of a second) and draw(surface). Menus are driven only
by the D-pad, A (choose) and B (back), so a two-button pad reaches everything.
"""
import math
import random

import pygame

from . import campaign, demo, lessons, level as level_mod, looks, results, saves, story, trolls
from .body import Body
from .looks import UI
from .consts import H, MAX_SCALE, T, W
from .controls import DAG, FRIEND
from .render import frame_of
from .teaching import Teaching, bubble
from .ui import Bar, Choice, Menu, Scene, mitten_row
from .world import World
from .worldmap import MapScene

TAU = math.pi * 2


# ---------------------------------------------------------------- title
class TitleScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.world = World(level_mod.load('1-1'))
        self.menu = Menu(self, ['PLAY', 'WINTER GAMES', 'OPTIONS', 'QUIT'])
        self.idle = 0           # frames since anything was pressed
        self.demos = demo.load()
        self.shown = 0          # demos shown so far: they take turns

    def enter(self):
        self.idle = 0
        self.game.audio.music('title')

    def resume(self):
        self.enter()

    def update(self):
        super().update()
        w = self.world
        w.frame += 1
        w.cam = (self.t * 0.35) % (w.L.len * T - W - 40)
        self.idle = 0 if self.c.any_pressed() else self.idle + 1
        if self.idle >= demo.IDLE and self.demos:
            self.game.push(demo.DemoScene(self.game, self.demos[self.shown % len(self.demos)]))
            self.shown += 1
        elif self.menu.update():
            choice = self.menu.sel
            if choice == 0:
                self.game.push(SlotScene(self.game))
            elif choice == 1:
                from .wintergames import GamesScene
                self.game.replace(GamesScene(self.game))
            elif choice == 2:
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
        r.text(surf, 'A little Norwegian man, ten realms, a hundred ways home to his hytte.', W / 2, 94, (255, 255, 255), 'center', 8.5)
        self.menu.draw(surf, 116, 17, 11)
        pad = self.c.pad_name()
        hint = 'D-PAD MOVE    UP / A JUMP    B RUN / SNOWBALLS' if pad else 'ARROWS MOVE    UP / Z JUMP    X RUN / SNOWBALLS    ENTER PAUSE'
        r.text(surf, hint, W / 2, 196, UI.SOFT, 'center', 7)
        r.text(surf, 'F FULLSCREEN    M MUTE' if not pad else 'CONTROLLER: ' + pad[:28].upper(), W / 2, 210, UI.GREY, 'center', 6.5)


# ---------------------------------------------------------------- save slots
RELAXED = ['Five lives, no clock and gentler giants,', 'and a road past any level that will not let you through.']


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
                    self.mode, self.opt = 'new', 0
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
                if self.mode == 'new':
                    self.sfx('menu_ok')
                    self.start(saves.new_slot(easy=self.opt == 1), new=True)
                elif self.mode == 'slot':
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

    def start(self, slot, new=False):
        g = self.game
        g.slot_i = self.sel
        g.slot = slot
        g.save_slot()
        if new:
            g.replace(story.StoryScene(g, story.OPENING, lambda: MapScene(g), 'title'))
        else:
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
                done = len(s['cleared'])
                r.text(surf, f'WORLD {w.num}  {w.name.upper()}', 50, y + 20, (255, 255, 255), size=9)
                rnd = ('    ROUND 2' if s['round'] == 2 else '') + ('    RELAXED' if s['easy'] else '')
                r.text(surf, f'{done}/{len(campaign.LEVELS)} CLEARED    LIVES {s["lives"]}{rnd}', 50, y + 32, UI.DIM, size=7)
                if s['won']:
                    r.sprite(surf, 'star', frame_of(self.game.frame * 0.15, 8), 218, y + 30)
                r.sprite(surf, 'mitten', 0, 238, y + 26)
                r.text(surf, f'{saves.mitten_count(s)}', 248, y + 20, (255, 255, 255), size=10)
            if on and self.mode != 'pick':
                opts = ('NORMAL', 'RELAXED') if self.mode == 'new' else ('PLAY', 'DELETE') if self.mode == 'slot' else ('KEEP IT', 'YES, DELETE')
                for j, o in enumerate(opts):
                    sel = j == self.opt
                    col = (UI.RED if j == 1 and self.mode != 'new' else UI.GOLD) if sel else UI.GREY
                    r.text(surf, ('› ' + o) if sel else o, 182 if j == 0 else 236, y + 6, col, 'center', 7.5)
        if self.mode == 'new':
            for i, line in enumerate(RELAXED if self.opt else ['Three lives, a clock, and giants at their full strength.']):
                r.text(surf, line, W / 2, 204 + i * 10, (255, 255, 255), 'center', 7.5)
        r.text(surf, 'A CHOOSE    B BACK', W / 2, 227, UI.GREY, 'center', 7)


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
            if campaign.has_mittens(self.level_id):
                mitten_row(surf, r, found, W / 2, 124)
            if self.from_checkpoint:
                r.text(surf, 'FROM THE CHECKPOINT', W / 2, 200, UI.GOLD, 'center', 8)
        r.sprite(surf, 'hero_card_walk', int(self.game.frame * 0.15 / TAU * 8 * 2), W / 2 - 14, 165)
        r.text(surf, '× ' + str(self.game.slot['lives']), W / 2 + 4, 141, UI.ORANGE, 'left', 13)


# ---------------------------------------------------------------- playing a level
# what each blow feels like: frames the picture holds still, then the pad's shake (strength, ms)
FEEL = {'stomp': (3, 0.3, 60), 'pound': (3, 0.6, 130), 'hurt': (6, 0.8, 200), 'die': (8, 1.0, 350),
        'boss': (7, 0.8, 180), 'beaten': (16, 1.0, 500), 'thunder': (0, 0.9, 300),
        'knock': (2, 0.25, 50), 'smash': (5, 0.7, 150), 'charge': (0, 0.3, 80), 'wall': (0, 0.15, 40)}


PRESSES = ('jump_pressed', 'run_pressed', 'a_pressed')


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
        self.begin(World(L, slot, from_checkpoint, slot['mittens'].get(L.id, []), taken, hard=slot['round'] == 2, easy=slot['easy']))
        self.teaching = Teaching(self)
        game.log.note('level', level=L.id, checkpoint=bool(from_checkpoint), round=slot['round'], easy=slot['easy'])

    TOGETHER = True         # a friend can play along

    def begin(self, world):
        self.world = world
        if self.TOGETHER and self.c.friend is not None:
            world.add_player(*self.game.friend_kit)
        self.banner = None
        self.banner_t = 0
        self.hold = 0           # frames the picture still holds after a blow
        self.kept = set()       # buttons pressed while it held, for the world's next step
        self.hers_kept = set()

    def song(self):
        """The music that fits the moment: the level's song (faster once the clock says
        hurry), or the Selbu star's while Dag has one."""
        w = self.world
        if w.P.star > 0:
            return 'star'
        if w.switch_t:
            return 'switch'
        if self.L.chase or self.L.skis or self.L.cart:
            return 'chase' if self.L.chase else 'ski' if self.L.skis else 'cart'
        cw = campaign.world_of(self.L.id) if self.L.id else None
        if self.L.boss:
            name = 'final' if self.L.boss == 'king' else 'boss_' + self.L.boss
        elif self.L.water is not None and self.L.water <= 3 and self.L.theme != 'deep':
            name = 'underwater'
        else:
            name = cw.theme if cw and self.L.theme != 'church' else self.L.theme     # the church has its own
        return name + '_fast' if w.hurry and w.start_time > 100 else name

    def heat(self):
        """Whether the music's big drums should play: a giant half beaten, an avalanche close
        behind, or the last stretch on skis or in the cart."""
        w = self.world
        if w.boss:
            return float(w.boss.hp <= w.boss.hp_max / 2)
        if w.chase:
            return float(w.chase.danger(w) > 0.35)
        return float((w.L.skis or w.L.cart) and (abs(w.P.vx) > 4.6 or w.P.x > w.L.flag * 16 * 0.75))

    def friend_joins(self):
        """The controls know who the friend is (joining.py, or a press of A on a second pad)."""
        if not self.world.guest:
            self.world.add_player()
            self.banner, self.banner_t = 'DAGNY IS HERE!', 150

    def friend_leaves(self):
        self.c.part()
        self.game.friend_kit = (0, '')
        if self.world.guest:
            self.world.remove_player()
            self.banner, self.banner_t = 'DAGNY HAS GONE HOME', 150

    def enter(self):
        self.c.claim()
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
        self.gave_up('restart')
        self.abandon()
        self.game.slot['checkpoints'].pop(self.L.id, None)
        self.game.replace(CardScene(self.game, self.L.id, length=60))

    def gave_up(self, how):
        self.game.log.note('gave_up', level=self.L.id, how=how, col=round(self.world.P.x / T), secs=self.world.frame // 60)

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
        if self.TOGETHER and w.state == 'play' and not w.trans:
            if w.guest and c.friend is None:
                self.friend_leaves()        # the controller was pulled out
            elif not w.guest and c.knock() is not None:
                c.join(c.knock())
                self.sfx('power')
                self.friend_joins()
        now = c.for_world(DAG if w.guest else None)
        hers = c.for_world(FRIEND) if w.guest else None
        presses = {k for k in PRESSES if getattr(now, k)}
        if self.hold:
            self.hold -= 1
            self.kept |= presses
            if hers:
                self.hers_kept |= {k for k in PRESSES if getattr(hers, k)}
            return
        for k in self.kept:
            setattr(now, k, True)
        for k in self.hers_kept if hers else ():
            setattr(hers, k, True)
        self.kept, self.hers_kept = set(), set()
        before = lessons.state(w)
        w.step(now, *[hers] if hers else [])
        if self.teaching:
            self.teaching.update(before)
        for ev in w.take_events():
            if ev[0] == 'sfx':
                self.sfx(ev[1])
                if ev[1] == 'die':
                    self.game.audio.music(None)
                elif ev[1] == 'flag':
                    self.game.audio.music(None)
            elif ev[0] == 'banner':
                self.banner, self.banner_t = ev[1], 150
            elif ev[0] == 'feel':
                if ev[1] in ('hurt', 'die'):
                    self.harmed(ev[1])
                hold, strength, ms = FEEL[ev[1]]
                self.hold = max(self.hold, hold)
                c.rumble(strength, ms, FRIEND if len(ev) > 2 else DAG)
            elif ev[0] == 'checkpoint':
                self.reached_checkpoint()
        if w.state == 'play':
            self.game.audio.music(self.song())
            self.game.audio.excite(self.heat())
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

    def harmed(self, what):
        """For the playtest diary: where it happened, and what did it."""
        w = self.world
        why = 'fell' if w.P.y > H else 'out of time' if w.time <= 0 else 'hit'
        self.game.log.note('hurt' if what == 'hurt' else 'died', level=self.L.id, col=round(w.P.x / T), why=why,
                           room=w.area != 'main', secs=w.frame // 60)

    def done(self):
        w = self.world
        self.game.friend_kit = (w.guest.size, w.guest.form) if w.guest else (0, '')
        self.game.log.note('cleared', level=self.L.id, how=w.result, secs=w.frame // 60, mittens=len(w.mittens_found))

    def died(self):
        g = self.game
        slot = g.slot
        lid, w = self.L.id, self.world
        hand = saves.fell(slot, lid)
        if slot['lives'] <= 0:
            saves.game_over(slot)
            g.log.note('game_over', level=lid)
            g.save_slot()
            g.replace(GameOverScene(g, (lambda: HelpScene(g, lid, lambda: MapScene(g))) if hand else None))
            return
        g.save_slot()

        def again():
            return CardScene(g, lid, w.checkpoint, sorted(w.mittens_found), 110)
        g.replace(HelpScene(g, lid, again) if hand else again())

    def cleared(self):
        self.done()
        g = self.game
        slot = g.slot
        lid = self.L.id
        card = results.tally(slot, self.world)
        first = saves.record_clear(slot, lid, self.world.level_score, sorted(self.world.mittens_found))
        slot['at'] = lid
        g.save_slot()
        if lid == campaign.KING:
            saves.record_win(slot)
            g.save_slot()
            g.replace(story.finale(g))
            return
        if lid in story.GIANTS and lid not in slot['told']:
            slot['told'].append(lid)
            g.save_slot()

            def then():
                return story.StoryScene(g, story.after_giant(lid), lambda: MapScene(g, lid, first))
        elif lid == campaign.SORIA.levels[-1] and first:
            def then():
                return SoriaScene(g)
        else:
            def then():
                return MapScene(g, lid, first)
        g.replace(results.ResultsScene(g, card, then))

    def found_secret(self):
        """Out by the secret exit: the level is cleared, and a hidden level appears on the map."""
        self.done()
        g = self.game
        card = results.tally(g.slot, self.world)
        new = saves.record_secret(g.slot, self.L.id, self.world.level_score, sorted(self.world.mittens_found), self.L.secret)
        g.save_slot()
        g.replace(results.ResultsScene(g, card, lambda: MapScene(g, self.L.id, new, self.L.secret)))

    def warped(self):
        """Down a troll tunnel: this level counts as cleared, and the tunnel's world opens."""
        self.done()
        g = self.game
        saves.record_warp(g.slot, self.L.id, self.world.level_score, sorted(self.world.mittens_found), self.L.warp)
        g.save_slot()
        g.replace(CardScene(g, self.L.warp))

    def draw(self, surf):
        self.r.draw_world(surf, self.world)
        bubble(surf, self.r, self.world, self.game.slot['lessons'], self.game.frame)
        self.teaching.draw(surf)
        if self.banner_t:
            k = min(1, (150 - self.banner_t) / 15, self.banner_t / 15)
            r = self.r
            band = pygame.Surface((W * r.R, r.px(34)), pygame.SRCALPHA)
            band.fill(UI.BG + (round(170 * k),))
            surf.blit(band, (0, r.px(92)))
            r.text(surf, self.banner, W / 2 + (1 - k) * 120, 100, UI.GOLD, 'center', 16)
        if self.world.state == 'won' and self.world.won_t < 170:
            self.r.text(surf, 'THE ROAD IS CLEAR!' if self.L.fight else 'BOSS DEFEATED!', W / 2, 96, UI.GOLD, 'center', 18)


class FightScene(PlayScene):
    """A wandering troll on the road from one stop to another: a fight on one screen."""

    def __init__(self, game, name, start, onward):
        self.name, self.start, self.onward = name, start, onward
        L = level_mod.load(trolls.TROLLS[name].fight)
        L.id = ''               # not a stop on the map
        L.theme = campaign.world_of(start).theme
        if game.slot['easy']:   # only one troll, however many there are
            foes = [e for e in L.ents if e[0] == 'thrower']
            L.ents = [e for e in L.ents if e not in foes[1:]]
        super().__init__(game, L)
        self.banner, self.banner_t = 'A TROLL IN THE ROAD!', 150
        self.got = None         # the prize, once he has won
        self.troll = self.gift = None
        self.t_won = 0

    # ---------- the end of it: the troll runs for it, and Dag picks up what it dropped ----------
    HANDS = 80              # frames until the prize is in Dag's hands

    def update(self):
        super().update()
        if self.world.state == 'won' and self.game.scene is self:
            if self.got is None:
                self.flee()
            self.after_the_fight()

    def flee(self):
        w = self.world
        e = [e for e in w.enemies if e.type == 'thrower'][-1:] or [w.P]
        x, y = max(12, min(W - 12, e[0].x + 7)), min(e[0].y + 20, 13 * T)
        w.enemies = [o for o in w.enemies if o.type != 'thrower']
        self.got = self.won()
        self.troll = Body(x, y, 0, 0, vx=2.6 if x >= w.P.x else -2.6)
        self.gift = Body(x, y - 10, 0, 0)
        self.gift.vy = -4.5
        self.sfx('squawk')

    def after_the_fight(self):
        P, a, b = self.world.P, self.troll, self.gift
        self.t_won += 1
        a.vy = -2.4 if a.y >= 13 * T else a.vy + 0.3        # away it goes, in little hops
        a.x += a.vx
        a.y = min(a.y + a.vy, 13 * T)
        if self.t_won < self.HANDS - 24:
            b.vy += 0.25
            b.y += b.vy
            if b.y >= 13 * T:
                b.y, b.vy = 13 * T, -b.vy * 0.5
        else:
            near = min(1.0, 0.15 + max(0, self.t_won - self.HANDS + 24) / 24)
            b.x += (P.x + P.w / 2 - b.x) * near
            b.y += (P.y - 4 - b.y) * near
            if self.t_won == self.HANDS:
                self.sfx('power')

    def draw(self, surf):
        super().draw(surf)
        if not self.gift:
            return
        r, k = self.r, self.game.frame
        r.sprite(surf, 'thrower_walk', k // 3 % 6, self.troll.x, self.troll.y, self.troll.vx < 0)
        if self.got == 'gems':
            r.sprite(surf, 'gem', 0, self.gift.x, self.gift.y - 7)
        else:
            r.sprite(surf, self.got, k // 5 % 8 if self.got == 'star' else 0, self.gift.x, self.gift.y)
        if self.t_won > self.HANDS:
            r.text(surf, StabburScene.NAMES[self.got] + '!', W / 2, 120, (255, 255, 255), 'center', 9)

    def abandon(self):
        if self.got is None:        # (once won, it stays won)
            super().abandon()

    def restart(self):
        if self.got:
            self.cleared()
            return
        self.gave_up('restart')
        self.abandon()
        self.game.replace(FightScene(self.game, self.name, self.start, self.onward))

    def back(self, news, onward=None):
        self.game.save_slot()
        self.game.replace(MapScene(self.game, news=news, onward=onward))

    def won(self):
        """The troll drops what it had. Returns what Dag really got."""
        self.done()
        return trolls.beaten(self.game.slot, self.name)

    def cleared(self):
        self.back('THE TROLL DROPPED ' + StabburScene.NAMES[self.got or self.won()] + '!', self.onward)

    def died(self):
        slot = self.game.slot
        bored = trolls.lost(slot, self.name)
        if slot['lives'] <= 0:
            saves.game_over(slot)
            self.game.log.note('game_over', level='troll')
            self.game.save_slot()
            self.game.replace(GameOverScene(self.game))
            return
        self.back('THE TROLL GOT BORED AND WANDERED OFF' if bored else 'THE TROLL STILL STANDS IN THE ROAD')

    def quitting(self):
        if self.world.state == 'won' and self.got is None:
            self.got = self.won()
        self.abandon()


class PauseScene(Scene):
    def __init__(self, game, play):
        super().__init__(game)
        self.play = play
        self.what = ['resume', 'lunchbox', 'restart', 'map', 'options', 'quit']
        items = ['RESUME', 'OPEN LUNCHBOX', 'RESTART LEVEL', 'BACK TO MAP', 'OPTIONS',
                 lambda: 'REALLY QUIT?   A YES' if self.sure else 'QUIT GAME']
        if play.TOGETHER:
            self.what.insert(4, 'friend')
            items.insert(4, lambda: 'PLAY ALONE AGAIN' if play.world.guest else 'PLAY TOGETHER')
        self.menu = Menu(self, items)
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
        if self.what[self.menu.sel] != 'quit':
            self.sure = False
        if chose:
            g = self.game
            s = self.what[self.menu.sel]
            if s == 'quit':
                if self.sure:
                    g.running = False   # closing saves: the level is given back, as at the map
                self.sure = True
            elif s == 'resume':
                g.pop()
            elif s == 'friend':
                if self.play.world.guest:
                    g.pop()
                    self.play.friend_leaves()
                else:
                    from .joining import JoinScene
                    g.push(JoinScene(g, self.play))
            elif s == 'restart':
                self.play.restart()
            elif s == 'map':
                self.play.gave_up('map')
                self.play.abandon()
                g.save_slot()
                g.replace(MapScene(g))
            elif s == 'lunchbox':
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
        self.menu = Menu(self, [Bar('MUSIC', lambda: s['music']), Bar('SOUNDS', lambda: s['sfx']),
                                lambda: 'FULLSCREEN   ' + ('ON' if s['fullscreen'] else 'OFF'),
                                Choice('THEME', lambda: looks.NAMES[s['theme']]),
                                Choice('DETAIL', lambda: f'{s["scale"]}×  {W * s["scale"]}×{H * s["scale"]}'
                                       + ('  (on leaving)' if s['scale'] != game.scale else '')),
                                lambda: "BESTEFAR'S LESSONS   " + ('ON' if s['tips'] else 'OFF'),
                                'SET UP CONTROLLER', 'BACK'])
        # how hard the journey is belongs to the save, so it is only here when a level is paused
        below = game.scenes[-1] if game.scenes else None
        self.play = below.play if isinstance(below, PauseScene) and below.play.teaching else None
        if self.play:
            self.menu.items.insert(self.EASY, Choice('DIFFICULTY', self.difficulty))

    EASY = 6

    def difficulty(self):
        easy = self.game.slot['easy']
        return ('RELAXED' if easy else 'NORMAL') + ('  (from the next try)' if easy != self.play.world.easy else '')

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
        if self.play and sel >= self.EASY:          # the items after it have moved down one
            if sel == self.EASY and (d or c.confirm()):
                self.game.slot['easy'] = not self.game.slot['easy']
                self.sfx('menu_move')
                return
            sel = sel - 1 if sel > self.EASY else None
        if self.menu.update() or (d and sel in (2, 5)):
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
                s['tips'] = not s['tips']       # from the next level on
                self.sfx('menu_move')
            elif sel == 6:
                self.game.push(PadScene(self.game))
            elif sel == 7:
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
        self.menu.draw(surf, 54, 17 if self.play else 18, 10)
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
class HelpScene(Scene):
    """After many falls in one level, the game offers a hand: the relaxed way to play or, for someone
    who plays that way already, a road past the level. then() makes the scene to go on with."""

    def __init__(self, game, level_id, then):
        super().__init__(game)
        self.level_id, self.then = level_id, then
        self.easy = game.slot['easy']
        self.menu = Menu(self, ['KEEP TRYING', 'GO PAST IT' if self.easy else 'PLAY RELAXED'])

    def enter(self):
        self.game.audio.music('map')

    def update(self):
        super().update()
        if self.t < 20:         # he may still be hammering the buttons
            return
        g = self.game
        chose = self.menu.update()
        if self.c.back() or (chose and self.menu.sel == 0):
            g.replace(self.then())
        elif chose:
            g.log.note('help', level=self.level_id, took='skip' if self.easy else 'easy')
            if self.easy:
                saves.skip(g.slot, self.level_id)
                g.save_slot()
                g.replace(MapScene(g, self.level_id, True))
            else:
                saves.set_easy(g.slot, True)
                g.save_slot()
                g.replace(self.then())

    def draw(self, surf):
        self.backdrop(surf)
        r = self.r
        r.sprite(surf, 'bestefar', int(self.game.frame * 0.05), W / 2 + 22, 84, True)
        r.sprite(surf, 'hero_card_stand', self.game.frame // 6, W / 2 - 18, 84)
        r.text(surf, f'{campaign.title(self.level_id)} IS A HARD ONE!', W / 2, 96, UI.GOLD, 'center', 14)
        lines = (['"There is another road," says Bestefar.', 'The way on opens, and you can come back for this one any time.'] if self.easy else
                 ['"No shame in an easier road," says Bestefar.', *RELAXED, 'You can change back in Options, from the pause menu.'])
        for i, line in enumerate(lines):
            r.text(surf, line, W / 2, 120 + i * 12, (255, 255, 255) if i else UI.SOFT, 'center', 8)
        self.menu.draw(surf, 182, 18, 11)


class GameOverScene(Scene):
    def __init__(self, game, then=None):
        super().__init__(game)
        self.then = then or (lambda: MapScene(game))

    def enter(self):
        self.game.audio.music(None)

    def update(self):
        super().update()
        if self.t > 40 and (self.c.confirm() or self.c.back()):
            self.game.replace(self.then())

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
