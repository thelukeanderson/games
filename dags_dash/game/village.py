"""The villages between worlds, and their winter sports.

Each village has lost its winter light to the Mountain King's trolls, and wins it back at a
sport: curling in the first (rules in curling.py, played here in CurlingScene), ski jumping in
the second (skijump.py, played in jumping.py) and biathlon in the third (biathlon.py, played in
racing.py). Like everything else, it all works with a
D-pad, A and B.
"""
import math

import pygame

from . import campaign, curling, saves
from .consts import H, W
from .looks import UI
from .render import frame_of
from .ui import Menu, Scene
from .worldmap import MapScene

SIDES = ('red', 'blue')
COLOURS = ((232, 70, 78), (96, 146, 250))
MEDALS = (None, 'BRONZE', 'SILVER', 'GOLD')


class Curl:
    """The first village: who is there, and what they say."""
    HOST, RIVAL, SONG = 'bestemor', 'STEINAR', 'village_curl'
    ASK = ["Welcome, Dag! I would offer you light with your coffee, but the trolls took our winter light.",
           "Steinar the troll has it. He says he will only give it back to someone who beats him at curling.",
           "He has never lost. Then again, nobody has dared to play him. Will you?"]
    DONE = ["The winter light shines again, thanks to you! Steinar comes by every evening now, just to curl."]
    WON = ["You did it! Look, Dag, the light is home!", "Steinar is not even cross. He wants to play again. Come back any time!"]
    LOST = ["Never mind! Watch the marker where the stone will stop, and save your puff for the frost. Try again?"]
    HELP = ["UP and DOWN aim. LEFT and RIGHT choose which way the stone curls. A starts the push, and A again lets go.",
            "Frost slows a stone. While yours slides, tap B to sweep: it clears the frost, and the stone goes further and straighter.",
            "Hold UP or DOWN as you sweep to lean the stone that way. The ring shows where it will stop. Sweeping takes puff, so choose when!",
            "Three stones each, two rounds. Only the side nearest the middle scores: a point for each stone nearer than the other side's best.",
            "Win by one for bronze, by two for silver, by three or more for gold."]


class SkiJump:
    """The second: an old jumper, his hill, and the puffin Lunde."""
    HOST, RIVAL, SONG = 'bestefar', 'LUNDE', 'village_jump'
    ASK = ["Ah, a visitor! Mind the step, it is dark here. The sea eagle carried off our winter light.",
           "It gave the light to Lunde, the puffin. Lunde says: a light like that belongs to the best ski jumper in the land.",
           "I was that once. My knees say no, but there are skis in the shed. What do you say?"]
    DONE = ["Look how the hill shines! Lunde is up there every night. Some say it flaps its wings. I say nothing."]
    WON = ["What a jump! The light is home, and I can see my own hill again!", "Lunde wants to know where you learned that. Come and jump any time!"]
    LOST = ["Everyone lands on their beard now and then. Spring late, and keep still in the air. Once more?"]
    HELP = ["A lets go of the bar. Press A again as close to the edge as you dare: the later the spring, the higher you fly.",
            "In the air, LEFT leans back and RIGHT leans forward. Small taps! Keep the mark in the green: good balance carries you further.",
            "Press A just before you touch the snow for a telemark landing. Too early costs length, and no telemark costs style.",
            "Press B in the air to wave to the crowd: the five judges love it, but it rocks you. Mind the wind flags by the hill!",
            "Two jumps each: metres plus up to 20 for style. Win for bronze, by 15 for silver, by 40 for gold."]


class Biathlon:
    """The third: Ragna's shooting range in the forest, and Harald the mountain hare."""
    HOST, RIVAL, SONG = 'ragna', 'HARALD', 'village_race'
    ASK = ["Hush! Oh, it is only you. I took you for a troll. They were here last night, and now our winter light is gone.",
           "Harald has it. He is a hare, and the fastest on skis for miles. He says: catch me and it is yours.",
           "He can ski, that one. But he shoots before he has got his breath back. You could beat him at that!"]
    DONE = ["The whole track is lit again! Harald trains every evening. He has started counting to three before he shoots."]
    WON = ["You caught him! Look, the light is home, and the forest is not so dark any more!", "Harald wants a rematch. He always does. Come back any time!"]
    LOST = ["He is quick, isn't he? Let your heart slow down before you shoot. A miss costs more than a short rest. Again?"]
    HELP = ["Press A for a stroke, then let the skis glide. A stroke when the bar is full is worth three in a hurry.",
            "Every stroke makes your heart beat faster. Hold DOWN to tuck: downhill it is quick, and you get your breath back.",
            "On the range the sight sways with your pulse. Press A when it is over the black. Waiting steadies it, but the clock runs.",
            "Hold B on the range to hold your breath: the sight goes still, until you have to gasp. On the last range the targets move!",
            "Ski right behind Harald and his wake makes it easier: drafting. Then go past him when it counts.",
            "Five shots, twice. Every miss is a lap of the penalty loop. So ease off before the range, or wait when you get there!",
            "First over the line wins. Win for bronze, by four seconds for silver, by ten for gold."]


SPOTS = {'1-V': Curl, '3-V': SkiJump, '4-V': Biathlon}


def event_for(game, village, friend=False, games=None):
    """The scene that plays a village's sport. `games` is the Winter Games cup it counts for, if any."""
    if SPOTS[village] is SkiJump:
        from .jumping import JumpScene
        return JumpScene(game, village, friend, games=games)
    if SPOTS[village] is Biathlon:
        from .racing import RaceScene
        return RaceScene(game, village, friend, games=games)
    return CurlingScene(game, village, friend, games=games)


class VillageScene(Scene):
    """One screen: whoever runs the place, the lantern, and the one who holds its light."""

    def __init__(self, game, village, say=None):
        super().__init__(game)
        self.village = village
        self.spot = SPOTS[village]
        extra = ["STEINAR'S PUZZLES"] if self.spot is Curl else []
        self.menu = Menu(self, ['PLAY ' + self.spot.RIVAL, 'PLAY A FRIEND'] + extra + ['HOW TO PLAY', 'BACK TO THE MAP'])
        self.pages = list(say or (self.spot.DONE if self.lit else self.spot.ASK))

    def play(self, friend=False):
        self.game.replace(event_for(self.game, self.village, friend))

    @property
    def lit(self):
        return self.village in self.game.slot['medals']

    def enter(self):
        self.game.audio.music(self.spot.SONG)

    def update(self):
        super().update()
        c = self.c
        if self.pages:
            if c.confirm():
                self.pages.pop(0)
                self.sfx('menu_move')
            elif c.back():
                self.pages = []
            return
        if c.back():
            self.sfx('menu_back')
            self.leave()
        elif self.menu.update():
            choice = self.menu.label(self.menu.sel)
            if self.menu.sel == 0:
                self.play()
            elif self.menu.sel == 1:
                self.play(friend=True)
            elif choice == "STEINAR'S PUZZLES":
                from .puzzlescene import PuzzleListScene
                self.game.replace(PuzzleListScene(self.game))
            elif choice == 'HOW TO PLAY':
                self.pages = list(self.spot.HELP)
            else:
                self.leave()

    def leave(self):
        self.game.slot['at'] = self.village
        self.game.save_slot()
        self.game.replace(MapScene(self.game))

    def draw(self, surf):
        r = self.r
        k = self.game.frame
        r.ox = r.oy = 0
        r.background(surf, 'snow', 60, k)
        night = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        night.fill((10, 16, 48, 110 if self.lit else 185))
        surf.blit(night, (0, 0))
        floor = 150
        pygame.draw.rect(surf, (214, 228, 246) if self.lit else (132, 146, 182), (0, r.px(floor), r.px(W), r.px(H - floor)))
        r.sprite(surf, 'hut_snow', 0, 14, floor + 2)
        if self.spot is SkiJump:
            self.draw_hill(surf, floor)
        else:
            r.sprite(surf, 'hut_snow', 0, 240, floor + 2)
        if self.lit:
            for size, a in ((1, 120), (0, 200)):
                r.sprite(surf, 'glow_gold' if size else 'glow_white', 0, 160, floor - 44, alpha=round(a + 40 * math.sin(k * 0.06)))
        r.sprite(surf, 'lantern', 1 if self.lit else 0, 160, floor + 4)
        r.sprite(surf, self.spot.HOST, frame_of(k * 0.05, 4), 122, floor + 8)
        r.sprite(surf, 'hero_big_stand', k // 6, 96, floor + 8)
        if self.spot is SkiJump:
            r.sprite(surf, 'puffin', 0, 198, floor + 8 - abs(math.sin(k * 0.07)) * 2, True)
        elif self.spot is Biathlon:
            r.sprite(surf, 'hare', 0, 206, floor + 8 - abs(math.sin(k * 0.11)) * 4, True)
            for x in (243, 301):        # two old targets stand by the door
                r.sprite(surf, 'target', int(self.lit), x, floor - 8)
        else:
            r.sprite(surf, 'troll_walk', 0, 212, floor + 8, True)
            r.sprite(surf, 'stone_blue', 0, 186, floor + 4)
        medal = self.game.slot['medals'].get(self.village, 0)
        r.text(surf, campaign.title(self.village), W / 2, 12, UI.GOLD, 'center', 14)
        if medal:
            r.sprite(surf, f'medal_{medal}', 0, W / 2, 38)
        panel = pygame.Surface((r.px(W - 16), r.px(72)), pygame.SRCALPHA)
        pygame.draw.rect(panel, UI.PANEL + (215,), panel.get_rect(), border_radius=r.px(6))
        surf.blit(panel, (r.px(8), r.px(162)))
        if self.pages:
            for i, ln in enumerate(wrap(self.pages[0], 54)):
                r.text(surf, ln, W / 2, 171 + i * 13, (255, 255, 255), 'center', 8.5)
            r.text(surf, 'A NEXT    B SKIP', W / 2, 222, UI.GREY, 'center', 6.5)
        else:
            self.menu.draw(surf, 169, 15, 10)

    def draw_hill(self, surf, floor):
        """The ski jump in the distance: the tower, the in-run and the landing hill."""
        r = self.r
        snow = (220, 232, 248) if self.lit else (140, 154, 190)
        wood = (92, 62, 40) if self.lit else (58, 44, 44)
        for x, y in ((304, 52), (290, 63), (276, 78), (264, 90)):
            pygame.draw.line(surf, wood, (r.px(x), r.px(y)), (r.px(x), r.px(floor + 2)), r.px(2))
        pygame.draw.polygon(surf, snow, [(r.px(x), r.px(y)) for x, y in
                                         ((W, 104), (254, 104), (238, 118), (220, 138), (206, floor + 2), (W, floor + 2))])
        pygame.draw.lines(surf, wood, False, [(r.px(x), r.px(y)) for x, y in ((310, 50), (296, 60), (276, 80), (262, 92), (250, 95))], r.px(4))
        pygame.draw.lines(surf, snow, False, [(r.px(x), r.px(y - 2)) for x, y in ((310, 50), (296, 60), (276, 80), (262, 92), (250, 95))], r.px(2))


def wrap(s, n):
    """The words of s in lines of at most n letters."""
    lines = ['']
    for word in s.split():
        if lines[-1] and len(lines[-1]) + 1 + len(word) > n:
            lines.append('')
        lines[-1] += (' ' if lines[-1] else '') + word
    return lines


class EventScene(Scene):
    """What every sport shares: the rival or a friend, giving up, and the medal."""

    def __init__(self, game, village, friend=False, games=None):
        super().__init__(game)
        self.village = village
        self.games = games          # the Winter Games cup this counts for: then no save is touched
        self.skill = games.skill if games else 1.0      # the rival's: below 1 sharper than in the village
        self.winner = None          # 0 or 1 once it is over (None: a dead heat)
        self.friend = friend
        self.stopped = False        # the "give up?" question is up
        self.ask = Menu(self, ['KEEP PLAYING', 'GIVE UP'])
        self.medal = 0
        self.prize = None
        self.first_win = False

    def enter(self):
        self.game.audio.music(SPOTS[self.village].SONG)

    def focus_lost(self):
        self.stopped = True

    def stop(self):
        self.sfx('pause')
        self.stopped, self.ask.sel = True, 0

    def update_stopped(self):
        if self.c.back():
            self.stopped = False
        elif self.ask.update():
            if self.ask.sel == 1:
                self.give_up()
            self.stopped = False

    def give_up(self):
        if self.games:
            self.game.replace(self.games.home(self.game))
        else:
            self.game.replace(VillageScene(self.game, self.village))

    def award(self, medal, draw=False):
        """It is over. medal is 0 if side 0 lost. Keep the medal, if it was for one."""
        self.winner = None if draw else 0 if medal else 1
        if self.friend or self.games:
            self.sfx('clear')
            return
        self.medal = medal
        if medal:
            slot = self.game.slot
            self.first_win = self.village not in slot['medals']
            self.prize = saves.record_medal(slot, self.village, medal)
            self.game.save_slot()
        self.sfx('clear' if medal else 'hurt')

    def leave(self):
        if self.games:
            from .wintergames import CupScene
            self.games.wins.append(self.winner)
            self.game.replace(CupScene(self.game, self.games))
            return
        spot = SPOTS[self.village]
        say = None
        if not self.friend:
            say = spot.WON if self.first_win else spot.DONE if self.medal else spot.LOST
        self.game.replace(VillageScene(self.game, self.village, say))

    def who(self, side):
        return ('RED', 'BLUE')[side] if self.friend else ('DAG', SPOTS[self.village].RIVAL)[side]

    @property
    def on_line(self):
        return 'A GOES ON' if self.games else 'A BACK TO THE VILLAGE'

    def medal_line(self):
        extra = {'life': '  +  AN EXTRA LIFE', 'star': '  +  A SELBU STAR FOR THE LUNCHBOX'}.get(self.prize, '')
        return f'{MEDALS[self.medal]} MEDAL{extra}'

    def draw_stopped(self, surf, title):
        self.shade(surf, 170)
        self.r.text(surf, title, W / 2, 80, (255, 255, 255), 'center', 16)
        self.ask.draw(surf, 116, 18, 11)


class CurlingScene(EventScene):
    """A match on the ice. Dag (or the first player) is red; Steinar, or a friend using the same
    controls, is blue."""
    ICE = 136           # where the middle of the ice is on the screen
    TURN = 0.0015       # how fast the aim turns, in radians a frame
    METER = 110         # frames for the push meter to fill
    THINK = 70          # frames Steinar takes over a push
    MAP_Y = 54          # the little picture of the whole sheet, and its scale
    MAP_K = 0.38

    def __init__(self, game, village, friend=False, rand=None, games=None):
        super().__init__(game, village, friend, games)
        self.match = curling.Curling(rand, self.skill)
        self.cam = 0.0
        self.ready()

    def ready(self):
        self.ghost = None           # where the sliding stone would stop, unswept
        self.mode = 'aim'           # aim | push (the meter is running)
        self.angle, self.spin, self.meter = 0.0, 0, 0
        self.wait = self.THINK

    @property
    def trolls_turn(self):
        return not self.friend and self.match.turn == 1

    @property
    def power(self):
        """The meter runs up and back down until A stops it."""
        k = self.meter % (2 * self.METER) / self.METER
        return k if k <= 1 else 2 - k

    def update(self):
        super().update()
        c, m = self.c, self.match
        if self.stopped:
            self.update_stopped()
            return
        if m.state != 'done' and (c.was_pressed('START') or c.was_pressed('BACK')
                                  or c.back() and m.state == 'ready' and self.mode == 'aim'):
            self.stop()
            return
        if m.state == 'ready':
            if self.trolls_turn:
                self.wait -= 1
                if self.wait <= 0:
                    m.push(*m.troll_push())
            else:
                self.update_push(c, m)
        elif m.state == 'moving':
            if self.trolls_turn:
                m.troll_sweep()
            elif c.was_pressed('B'):
                m.sweep(c.held('DOWN') - c.held('UP'))
            m.step()
            if not m.sweepable:
                self.ghost = None
            elif self.ghost is None or self.t % 4 == 0:
                self.ghost = m.stop_of(m.live)
            if m.state != 'moving':
                self.ready()
                self.t = 0
                if m.state == 'done':
                    self.finish()
        elif self.t > 30 and c.confirm():
            if m.state == 'scored':
                m.next_end()
                self.ready()
            else:
                self.leave()
                return
        for name in m.events:
            self.sfx(name)
        m.events.clear()
        self.update_camera()

    def update_push(self, c, m):
        if self.mode == 'aim':
            self.angle += self.TURN * (c.held('DOWN') - c.held('UP'))
            self.angle = max(-curling.MAX_ANGLE, min(curling.MAX_ANGLE, self.angle))
            for key, d in (('LEFT', -1), ('RIGHT', 1)):
                if c.was_pressed(key):
                    self.spin = max(-1, min(1, self.spin + d))
                    self.sfx('menu_move')
            if c.was_pressed('A'):
                self.mode, self.meter = 'push', 0
                self.sfx('menu_ok')
        elif c.was_pressed('A'):
            m.push(self.angle, self.power, self.spin)
        elif c.was_pressed('B'):
            self.mode = 'aim'
            self.sfx('menu_back')
        else:
            self.meter += 1

    def update_camera(self):
        m = self.match
        want = m.live.x - 130 if m.live else curling.LENGTH - W if m.state in ('scored', 'done') else 0
        want = max(0, min(curling.LENGTH - W, want))
        self.cam += (want - self.cam) * 0.12

    def finish(self):
        self.award(curling.medal(self.match.score))

    # ---------- drawing ----------
    def draw(self, surf):
        r, m = self.r, self.match
        R = r.R
        r.ox = r.oy = 0
        surf.fill((40, 58, 96))
        cam = round(self.cam * R) / R
        top, half = self.ICE, curling.HALF
        # the ice, with boards along both sides
        pygame.draw.rect(surf, (120, 76, 44), (0, r.px(top - half - 4), r.px(W), r.px(2 * half + 8)))
        pygame.draw.rect(surf, (226, 240, 252), (0, r.px(top - half), r.px(W), r.px(2 * half)))
        clip = pygame.Rect(0, r.px(top - half), r.px(W), r.px(2 * half))
        surf.set_clip(clip)
        for i in range(40):     # scuffs, so the ice is seen to slide by
            x = (i * 83) % curling.LENGTH - cam
            if -20 < x < W:
                y = top - half + (i * 37) % (2 * half)
                pygame.draw.line(surf, (206, 224, 242), (r.px(x), r.px(y)), (r.px(x + 12), r.px(y + 1)), max(1, R // 2))
        self.draw_frost(surf, r, m, cam)
        for x, col in ((curling.START, (150, 170, 200)), (curling.HOG, (214, 70, 70))):
            pygame.draw.line(surf, col, (r.px(x - cam), r.px(top - half)), (r.px(x - cam), r.px(top + half)), R)
        tx = r.px(curling.TEE - cam)
        for rad, col in zip(curling.RINGS, ((70, 110, 200), (246, 250, 255), (214, 60, 66), (246, 250, 255))):
            pygame.draw.circle(surf, col, (tx, r.px(top)), r.px(rad))
        pygame.draw.line(surf, (180, 196, 216), (r.px(-cam), r.px(top)), (r.px(curling.LENGTH - cam), r.px(top)), max(1, R // 3))
        mine = m.state == 'ready' and not self.trolls_turn
        if m.state == 'ready':
            x, y = curling.START - cam, top
            if mine:
                for px, py in self.line():
                    if px > curling.START + 12:
                        r.dot(surf, px - cam, top + py, 1.1, COLOURS[m.turn] + (220,))
            r.sprite(surf, 'stone_' + SIDES[m.turn], 0, x, y)
        for s in m.stones:
            turn = s.x * 0.02 * (s.spin or 0)
            r.sprite(surf, 'stone_' + SIDES[s.side], frame_of(turn, 8), s.x - cam, top + s.y)
        if self.ghost:
            gx, gy = self.ghost[0] - cam, top + self.ghost[1]
            # dark, then white, then the side's colour, so it shows on the ice and on every ring
            for rad, wide, col in ((curling.R + 1.6, 3.6, UI.PANEL), (curling.R + 1, 2.4, (255, 255, 255)),
                                   (curling.R, 1, COLOURS[m.live.side])):
                pygame.draw.circle(surf, col, (r.px(gx), r.px(gy)), r.px(rad), max(1, r.px(wide)))
        surf.set_clip(None)
        if m.sweepable:
            self.draw_sweeper(surf, r, m, m.live.x - cam, top + m.live.y)
        # whoever is pushing stands behind the stone
        if m.state == 'ready':
            if m.turn == 0 or self.friend:
                r.sprite(surf, 'hero_big_crouch' if self.mode == 'push' else 'hero_big_stand', 0, 38 - cam, top + 12)
            else:
                r.sprite(surf, 'troll_raise' if self.wait < 20 else 'troll_walk', 0, 30 - cam, top + 24)
        self.draw_top(surf, r, m)
        self.draw_bottom(surf, r, m, mine)
        if self.stopped:
            self.draw_stopped(surf, 'LEAVE THE ICE?')

    def line(self):
        """The line the aimed push would take over clean ice, if let go at the green mark."""
        want = (self.angle, self.spin)
        if getattr(self, '_line', (None,))[0] != want:
            self._line = want, self.match.path(self.angle, curling.TEE_POWER, self.spin)
        return self._line[1]

    def draw_frost(self, surf, r, m, cam):
        c, top = curling.CELL, self.ICE
        seen = [(i, j, i * c - cam, top + j * c) for i, j in m.frost if -2 * c < i * c - cam < W + c]
        # round blots that run together, a pale rim first, so a patch has a soft edge
        for rad, col in ((7.2, (204, 221, 241)), (5.9, (180, 203, 232))):
            for i, j, x, y in seen:
                pygame.draw.circle(surf, col, (r.px(x + c / 2), r.px(y + c / 2)), r.px(rad))
        for i, j, x, y in seen:
            for n in range(2):      # a couple of crystals, always in the same place
                dx, dy = (i * 5 + j * 3 + n * 4) % 7, (i * 3 + j * 5 + n * 3) % 7
                r.dot(surf, x + dx + 0.5, y + dy + 0.5, 0.7, (250, 253, 255, 255))

    def draw_sweeper(self, surf, r, m, x, y):
        """Whoever pushed it runs ahead of the stone with a broom, scrubbing when they sweep."""
        k = self.game.frame
        scrub = m.sweep_t > 0
        hx, hy = x + 12, y + (math.sin(k * 1.2) * 5 if scrub else -4) + m.lean * 3 * scrub
        px, py = x + 25, y - 5
        # the handle goes from the sweeper's hands down to the ice in front of the stone
        pygame.draw.line(surf, (150, 100, 56), (r.px(px - 1), r.px(py - 11)), (r.px(hx), r.px(hy)), max(1, r.px(1.6)))
        pygame.draw.rect(surf, (216, 50, 60), (r.px(hx - 2), r.px(hy - 4), r.px(4), r.px(8)), border_radius=r.R)
        if scrub:
            for n in range(3):
                r.dot(surf, hx + 3 + (k * 3 + n * 5) % 9, hy - 4 + (k * 5 + n * 7) % 9, 0.9, (255, 255, 255, 220))
        step = m.live.x * 0.05
        if m.live.side == 0 or self.friend:
            r.sprite(surf, 'hero_big_walk', frame_of(step * 3, r.A.sprite('hero_big_walk').n), px, py)
        else:
            r.sprite(surf, 'troll_walk', frame_of(step, r.A.sprite('troll_walk').n), px + 10, py)

    def draw_top(self, surf, r, m):
        self.draw_scores(surf, r, m)
        self.draw_map(surf, r, m)

    def draw_scores(self, surf, r, m):
        for side, x, align in ((0, 10, 'left'), (1, W - 10, 'right')):
            r.text(surf, self.who(side), x, 4, COLOURS[side], align, 8)
            r.text(surf, str(m.score[side]), x, 14, (255, 255, 255), align, 13)
            for i in range(m.left(side) if m.state in ('ready', 'moving') else 0):
                d = 26 + i * 9
                r.dot(surf, x + (d if side == 0 else -d), 22, 3, COLOURS[side] + (255,))
        r.text(surf, f'ROUND {m.end} OF {curling.ENDS}' if m.end <= curling.ENDS else 'EXTRA ROUND', W / 2, 8, UI.GOLD, 'center', 9)

    def draw_map(self, surf, r, m):
        """The whole sheet, small, so the house is always in sight."""
        R = r.R
        k = self.MAP_K
        x0, y0 = W / 2 - curling.LENGTH * k / 2, self.MAP_Y
        box = pygame.Rect(r.px(x0), r.px(y0 - curling.HALF * k), r.px(curling.LENGTH * k), r.px(2 * curling.HALF * k))
        pygame.draw.rect(surf, (226, 240, 252), box)
        for i, j in m.frost:
            c = curling.CELL * k
            pygame.draw.rect(surf, (176, 200, 230), (r.px(x0 + i * c), r.px(y0 + j * c), r.px(c) + 1, r.px(c) + 1))
        for rad, col in zip(curling.RINGS[:3], ((70, 110, 200), (246, 250, 255), (214, 60, 66))):
            pygame.draw.circle(surf, col, (r.px(x0 + curling.TEE * k), r.px(y0)), r.px(rad * k))
        hog = r.px(x0 + curling.HOG * k)
        pygame.draw.line(surf, (214, 70, 70), (hog, box.top), (hog, box.bottom - 1), max(1, R // 2))
        if m.state == 'ready' and not self.trolls_turn:
            pts = [(r.px(x0 + x * k), r.px(y0 + y * k)) for x, y in self.line() if abs(y) < curling.HALF]
            if len(pts) > 1:
                pygame.draw.lines(surf, COLOURS[m.turn], False, pts, max(1, R // 2))
        if self.ghost and abs(self.ghost[1]) < curling.HALF and self.ghost[0] < curling.LENGTH:
            at = r.px(x0 + self.ghost[0] * k), r.px(y0 + self.ghost[1] * k)
            pygame.draw.circle(surf, UI.PANEL, at, r.px(curling.R * k + 1.6), max(1, r.px(1.4)))
            pygame.draw.circle(surf, (255, 255, 255), at, r.px(curling.R * k + 1), max(1, R // 2))
        for s in m.stones:
            r.dot(surf, x0 + s.x * k, y0 + s.y * k, curling.R * k, COLOURS[s.side] + (255,))
        pygame.draw.rect(surf, (28, 16, 48), box, width=max(1, R // 2))

    def draw_bottom(self, surf, r, m, mine):
        R = r.R
        y = 206
        if m.state in ('scored', 'done'):
            side, n = m.points
            line = f'{self.who(side)} SCORES {n}' if side is not None else 'NO SCORE'
            hint = 'A NEXT ROUND'
            if m.state == 'done':
                winner = 0 if m.score[0] > m.score[1] else 1
                line = f'{self.who(winner)} WINS {max(m.score)} TO {min(m.score)}!'
                hint = self.on_line
                if self.medal:
                    r.sprite(surf, f'medal_{self.medal}', 0, 24, y + 8)
                    hint = self.medal_line()
            r.text(surf, line, W / 2, y - 4, UI.GOLD, 'center', 13)
            r.text(surf, hint, W / 2, y + 16, UI.SOFT, 'center', 7.5)
            return
        if m.state == 'moving':
            if not m.sweepable:
                return
            if self.trolls_turn:
                r.text(surf, 'STEINAR SWEEPS!' if m.sweep_t else 'STEINAR WATCHES HIS STONE...', W / 2, y, UI.SOFT, 'center', 11)
                return
            ahead = any(m.frosty(m.live.x + d, m.live.y) for d in (0, 12, 24, 36))
            tired = m.puff < curling.STROKE
            say = 'OUT OF PUFF!' if tired else 'FROST! TAP B TO SWEEP!' if ahead else 'TAP B TO SWEEP'
            r.text(surf, say, W / 2, y - 6, UI.ORANGE if tired else UI.GOLD if ahead else UI.SOFT, 'center', 11)
            x, w = 110, 100
            r.text(surf, 'PUFF', x - 6, y + 9, UI.SOFT, 'right', 7)
            pygame.draw.rect(surf, UI.PANEL, (r.px(x) - R, r.px(y + 10) - R, r.px(w) + 2 * R, r.px(6) + 2 * R), border_radius=2 * R)
            pygame.draw.rect(surf, UI.ORANGE if m.puff < 0.3 else (110, 230, 130),
                             (r.px(x), r.px(y + 10), max(1, r.px(w * m.puff)), r.px(6)), border_radius=R)
            r.text(surf, 'HOLD UP / DOWN WHILE SWEEPING TO LEAN THE STONE', W / 2, 224, UI.SOFT, 'center', 7)
            return
        if not mine:
            r.text(surf, 'STEINAR IS THINKING...', W / 2, y, UI.SOFT, 'center', 10)
            return
        if self.friend:
            r.text(surf, f"{self.who(m.turn)}'S TURN", 10, y - 2, COLOURS[m.turn], size=9)
        r.text(surf, 'CURL ' + {-1: 'UP', 0: 'NONE', 1: 'DOWN'}[self.spin], W - 10, y - 2, (255, 255, 255), 'right', 9)
        # the push meter: the green mark slides a stone to the middle over clean ice
        x, w = 90, 140
        pygame.draw.rect(surf, UI.PANEL, (r.px(x) - R, r.px(y) - R, r.px(w) + 2 * R, r.px(9) + 2 * R), border_radius=2 * R)
        if self.mode == 'push':
            pygame.draw.rect(surf, UI.ORANGE, (r.px(x), r.px(y), max(1, r.px(w * self.power)), r.px(9)), border_radius=R)
        pygame.draw.rect(surf, (110, 230, 130), (r.px(x + w * curling.TEE_POWER - 1), r.px(y - 2), r.px(2), r.px(13)))
        hint = 'A LET GO    B AIM AGAIN' if self.mode == 'push' else 'UP / DOWN AIM    LEFT / RIGHT CURL    A PUSH    B LEAVE'
        r.text(surf, hint, W / 2, 224, UI.SOFT, 'center', 7)
