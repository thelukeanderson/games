"""Biathlon on the screen; the course and the rules are in biathlon.py."""
import math

import pygame

from . import biathlon as bi
from .consts import H, W
from .looks import UI
from .village import COLOURS, EventScene

SNOW, SHADE = (236, 244, 254), (176, 198, 226)


class RaceScene(EventScene):
    """Dag against Harald the hare, side by side. With a friend, red races the clock first, and then
    blue chases red's ghost round the same course."""
    SNOWLINE = 168          # where Dag's skis are on the screen

    def __init__(self, game, village, friend=False, rand=None, games=None):
        super().__init__(game, village, friend, games)
        self.rand = rand
        self.first = None       # the first friend's race, once it is over
        self.ended = False
        self.start(bi.Race(rand, alone=friend, skill=self.skill))

    def start(self, race):
        self.race = race
        self.shown = 0
        self.cam = -110.0
        self.beat = 0.0
        self.result = None      # what the last shot did, and for how long it is shown
        self.result_t = 0

    @property
    def turn(self):
        """Whose skis the buttons move: 0 red, 1 blue."""
        return 1 if self.first else 0

    def update(self):
        super().update()
        c, race = self.c, self.race
        if self.stopped:
            self.update_stopped()
            return
        if self.ended or race.over:
            self.shown += 1
            if self.shown > 40 and c.confirm():
                self.leave() if self.ended else self.next_friend()
            return
        aiming = race.me.state == bi.AIM
        if c.was_pressed('START') or c.was_pressed('BACK') or c.was_pressed('B') and not aiming:
            self.stop()
            return
        shots = sum(map(len, race.me.hits))
        race.step(c.was_pressed('A'), c.held('DOWN'), c.held('B'))
        if sum(map(len, race.me.hits)) > shots:
            self.result, self.result_t = race.me.hits[-1][-1], 40
            c.rumble(0.5, 60)
        self.result_t = max(0, self.result_t - 1)
        self.beat += 0.05 + 0.16 * race.me.pulse
        self.cam += (race.me.x + race.me.v * 14 - 110 - self.cam) * 0.15
        for name in race.events:
            self.sfx(name)
        race.events.clear()
        if race.over and (not self.friend or self.first):
            self.ended, self.shown = True, 0
            # in a friends' race blue is on the snow last, so the lead is turned round for red
            self.lead = race.lead if not self.friend else -race.lead
            self.award(bi.medal(self.lead), draw=not self.lead)

    def next_friend(self):
        self.first = self.race
        self.start(bi.Race(self.rand, bi.Ghost(self.race.trace, self.race.me.time)))

    # ---------- drawing ----------
    def draw(self, surf):
        r, me = self.r, self.race.me
        r.ox = r.oy = 0
        lift = self.SNOWLINE - me.y
        r.background(surf, 'snow', max(0, self.cam + 110) * 0.5, self.game.frame)
        self.draw_snow(surf, r, lift)
        if self.race.other:
            self.draw_racer(surf, r, self.race.other, 1 - self.turn, lift - 10)
        self.draw_racer(surf, r, me, self.turn, lift)
        self.draw_course(surf, r)
        if me.state == bi.AIM or me.state == bi.LOOP and me.loop_t < bi.RELOAD:
            self.draw_range(surf, r)
        self.draw_bottom(surf, r)
        if self.stopped:
            self.draw_stopped(surf, 'LEAVE THE RACE?')

    def draw_snow(self, surf, r, lift):
        R = r.R
        cam = self.cam
        xs = list(range(int(cam) - 8, int(cam) + W + 12, 5))
        top = [(r.px(x - cam), r.px(bi.ground(x) + lift - 4)) for x in xs]
        low = r.px(H) + 4
        # a far field behind the track, so the background's own hills end behind snow everywhere
        far = [(r.px(x), r.px(152 + 7 * math.sin((x + cam * 0.6) * 0.017) + 4 * math.sin((x + cam * 0.6) * 0.041))) for x in range(-4, W + 9, 6)]
        pygame.draw.polygon(surf, (74, 88, 122) if UI.name == 'dark' else (216, 229, 246), far + [(far[-1][0], low), (far[0][0], low)])
        pygame.draw.polygon(surf, SNOW, top + [(top[-1][0], low), (top[0][0], low)])
        pygame.draw.lines(surf, SHADE, False, top, max(1, R))
        for dy in (4, 7):       # the tracks
            pygame.draw.lines(surf, SHADE, False, [(x, y + dy * R) for x, y in top], max(1, R // 2))
        for i in range(int(cam // 90) - 1, int((cam + W) // 90) + 2):       # spruces by the track
            x = i * 90 + (i * 37) % 50
            if min(abs(x - k * bi.LEG) for k in range(bi.LEGS + 1)) > 60:
                r.sprite(surf, 'stabbur', 0, x - cam, bi.ground(x) + lift - 4) if i % 11 == 5 else self.spruce(surf, r, x - cam, bi.ground(x) + lift - 3, 20 + i * 13 % 12)
        for k in range(1, bi.LEGS):         # the penalty loops
            x, y = k * bi.LEG - cam, lift + 19 - 4
            pygame.draw.ellipse(surf, SHADE, (r.px(x - 34), r.px(y - 8), r.px(68), r.px(16)), max(1, R))
        for k in range(1, bi.LEGS + 1):
            x = k * bi.LEG - cam
            if -80 < x < W + 80:
                y = bi.ground(k * bi.LEG) + lift - 4
                if k < bi.LEGS:
                    for i in range(bi.SHOTS):
                        hits = self.race.me.hits[k - 1] if len(self.race.me.hits) >= k else []
                        r.sprite(surf, 'target', int(i < len(hits) and hits[i]), x + 46 + i * 22, y - 34)
                else:
                    for dx in (0, 40):
                        pygame.draw.line(surf, (60, 60, 80), (r.px(x + dx), r.px(y + 8)), (r.px(x + dx), r.px(y - 56)), 2 * R)
                    pygame.draw.rect(surf, (200, 32, 46), (r.px(x), r.px(y - 58), r.px(40), r.px(13)))
                    r.text(surf, 'MÅL', x + 20, y - 56, (255, 255, 255), 'center', 8)

    @staticmethod
    def spruce(surf, r, x, y, h):
        for k, w in ((0.0, 0.42), (0.3, 0.34), (0.6, 0.24)):
            pts = [(x - h * w, y - h * k), (x, y - h * (k + 0.5)), (x + h * w, y - h * k)]
            pygame.draw.polygon(surf, (38, 84, 84), [(r.px(a), r.px(b)) for a, b in pts])
            pts = [(x - h * w * 0.4, y - h * (k + 0.3)), (x, y - h * (k + 0.5)), (x + h * w * 0.4, y - h * (k + 0.3))]
            pygame.draw.polygon(surf, (236, 244, 254), [(r.px(a), r.px(b)) for a, b in pts])

    def draw_racer(self, surf, r, racer, side, lift):
        x = racer.x - self.cam
        if not -40 < x < W + 40:
            return
        name = 'dag' if side == 0 else 'friend' if self.friend else 'hare'
        y = racer.y + lift
        ghost = 130 if self.friend and racer is self.race.other else None
        if racer.state == bi.AIM:
            r.sprite(surf, f'race_{name}_aim', 0, x, y, alpha=ghost)
        elif racer.state == bi.LOOP and racer.loop_t > bi.RELOAD:
            # round the penalty loop, on the snow in front of the track
            a = (racer.loop_t - bi.RELOAD) / bi.PENALTY * math.tau
            r.sprite(surf, f'race_{name}_stride', racer.loop_t // 5, x + 34 * math.sin(a), self.SNOWLINE + 19 - 8 * math.cos(a), math.cos(a) < 0, alpha=ghost)
        elif racer.tucked:
            r.sprite(surf, f'race_{name}_tuck', 0, x, y, alpha=ghost)
        else:
            # each stroke swings the legs half way round, and then he glides
            swing = racer.strokes * 4 + min(3, racer.since // 5)
            r.sprite(surf, f'race_{name}_stride', swing, x, y, alpha=ghost)

    def draw_course(self, surf, r):
        """The bar along the top: the whole course, the two ranges, and where everybody is."""
        R, race = r.R, self.race
        panel = pygame.Surface((r.px(W - 8), r.px(33)), pygame.SRCALPHA)
        pygame.draw.rect(panel, UI.PANEL + (180,), panel.get_rect(), border_radius=r.px(5))
        surf.blit(panel, (r.px(4), r.px(3)))
        x0, x1, y = 62, W - 62, 25
        at = lambda x: x0 + (x1 - x0) * x / bi.FINISH
        pts = [(r.px(at(x)), r.px(y + bi.ground(x) * 0.12)) for x in range(0, bi.FINISH + 1, 60)]
        pygame.draw.lines(surf, SNOW, False, pts, max(1, R))
        for k in (1, 2):
            for size, col in ((4.2, (255, 255, 255, 255)), (3, (24, 20, 34, 255))):
                r.dot(surf, at(k * bi.LEG), y - 5, size, col)
        for racer, side in ((race.other, 1 - self.turn), (race.me, self.turn)):
            if racer:
                r.dot(surf, at(racer.x), y + bi.ground(racer.x) * 0.12, 3.4, (28, 16, 48, 255))
                r.dot(surf, at(racer.x), y + bi.ground(racer.x) * 0.12, 2.6, COLOURS[side] + (255,))
        for side, x, align in ((0, 11, 'left'), (1, W - 11, 'right')):
            r.text(surf, self.who(side), x, 5, COLOURS[side], align, 8)
            racer = race.me if side == self.turn else race.other or (self.first and self.first.me)
            if racer:
                misses = sum(h.count(False) for h in racer.hits)
                r.text(surf, f'{misses} MISSED', x, 17, UI.SOFT, align, 6.5)
        r.text(surf, bi.clock(race.me.t), W / 2, 3, (255, 255, 255), 'center', 9)

    def draw_range(self, surf, r):
        """The view down the rifle: five targets, and the sight swaying over the one to hit."""
        R, me = r.R, self.race.me
        cx, cy, w, h = W / 2, 92, 250, 92
        box = pygame.Rect(r.px(cx - w / 2), r.px(cy - h / 2), r.px(w), r.px(h))
        pygame.draw.rect(surf, (206, 220, 238), box, border_radius=6 * R)
        pygame.draw.rect(surf, (150, 170, 200), (box.x, r.px(cy + 24), box.w, box.bottom - r.px(cy + 24)), border_radius=6 * R)
        hits = me.hits[-1]
        now = min(len(hits), bi.SHOTS - 1)
        for i in range(bi.SHOTS):
            x = cx + (i - 2) * 46 + me.drift
            if i < len(hits):
                r.sprite(surf, 'target', int(hits[i]), x, cy)
                if not hits[i]:
                    for d in (-1, 1):
                        pygame.draw.line(surf, (214, 50, 56), (r.px(x - 7), r.px(cy - 7 * d)), (r.px(x + 7), r.px(cy + 7 * d)), 2 * R)
            else:
                r.sprite(surf, 'target', 0, x, cy)
        pygame.draw.rect(surf, (28, 16, 48), box, width=2 * R, border_radius=6 * R)
        if me.state == bi.AIM:
            dx, dy = me.sight
            x, y = cx + (now - 2) * 46 + me.drift + dx, cy + dy
            surf.set_clip(box)
            ready = not me.reload
            col = (40, 150, 70) if ready and math.hypot(dx, dy) <= bi.TARGET else (200, 32, 46) if ready else (120, 120, 140)
            pygame.draw.circle(surf, col, (r.px(x), r.px(y)), r.px(12), 2 * R)
            for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                pygame.draw.line(surf, col, (r.px(x + ax * 4), r.px(y + ay * 4)), (r.px(x + ax * 16), r.px(y + ay * 16)), R)
            r.dot(surf, x, y, 1, col + (255,))
            surf.set_clip(None)
        if self.result_t:
            r.text(surf, 'HIT!' if self.result else 'MISSED', cx, cy + 27, (40, 150, 70) if self.result else (200, 32, 46), 'center', 11)

    def draw_bottom(self, surf, r):
        R, race, me = r.R, self.race, self.race.me
        y = 203
        panel = pygame.Surface((r.px(W - 8), r.px(38)), pygame.SRCALPHA)
        pygame.draw.rect(panel, UI.PANEL + (200,), panel.get_rect(), border_radius=r.px(5))
        surf.blit(panel, (r.px(4), r.px(y - 4)))
        if self.ended:
            win = 0 if self.winner == 0 else 1
            line = f'{self.who(win)} WINS BY {abs(self.lead):.1f} SECONDS!' if self.lead else 'A DEAD HEAT!'
            r.text(surf, line, W / 2, y - 1, UI.GOLD, 'center', 12)
            if self.medal:
                r.sprite(surf, f'medal_{self.medal}', 0, 22, y + 14)
            r.text(surf, self.medal_line() if self.medal else f'{bi.clock(me.time)}    {self.on_line}', W / 2, y + 18, UI.SOFT, 'center', 7.5)
            return
        if race.over:
            r.text(surf, f'{self.who(0)} IS HOME IN {bi.clock(me.time)}', W / 2, y - 1, UI.GOLD, 'center', 12)
            r.text(surf, f'A WHEN {self.who(1)} IS READY', W / 2, y + 18, UI.SOFT, 'center', 8)
            return
        # the pulse: a beating heart and a bar
        thump = max(0.0, math.sin(self.beat * 2)) ** 6
        s = 4.2 + thump * 1.8
        for dx in (-0.5, 0.5):
            r.dot(surf, 20 + dx * s, y + 11, s * 0.62, (232, 60, 70, 255))
        pygame.draw.polygon(surf, (232, 60, 70), [(r.px(20 - s * 1.08), r.px(y + 11.8)), (r.px(20 + s * 1.08), r.px(y + 11.8)), (r.px(20), r.px(y + 11 + s * 1.5))])
        pygame.draw.rect(surf, (28, 16, 48), (r.px(32) - R, r.px(y + 8) - R, r.px(70) + 2 * R, r.px(8) + 2 * R))
        col = (80, 200, 110) if me.pulse < 0.5 else (240, 190, 70) if me.pulse < 0.78 else (226, 66, 66)
        pygame.draw.rect(surf, col, (r.px(32), r.px(y + 8), r.px(70 * me.pulse), r.px(8)))
        r.text(surf, 'PULSE', 67, y + 20, UI.GREY, 'center', 6.5)
        mid = 210
        if race.wait:
            n = math.ceil(race.wait / 40)
            r.text(surf, f'{self.who(self.turn)}, GET READY!' if n > 3 else str(n), mid, y + 1, UI.GOLD, 'center', 13 if n <= 3 else 10)
            r.text(surf, 'A: ONE STROKE PER GLIDE    DOWN: TUCK', mid, y + 20, UI.SOFT, 'center', 7)
        elif me.state == bi.AIM:
            moving = len(me.hits) == bi.LEGS - 1
            r.text(surf, 'PRESS A ON THE BLACK' if not moving else 'THEY MOVE! A ON THE BLACK', mid, y + 1, UI.GOLD, 'center', 11)
            line = ('GASP!' if me.gasp else 'HOLDING YOUR BREATH...' if me.holding else 'HOLD B TO HOLD YOUR BREATH: NOT TOO LONG')
            r.text(surf, line, mid, y + 20, (255, 160, 140) if me.gasp else UI.SOFT, 'center', 6.5)
            pygame.draw.rect(surf, (28, 16, 48), (r.px(mid + 70) - R, r.px(y + 2) - R, r.px(6) + 2 * R, r.px(14) + 2 * R))
            pygame.draw.rect(surf, (120, 200, 255), (r.px(mid + 70), r.px(y + 2 + 14 * (1 - me.breath)), r.px(6), max(1, r.px(14 * me.breath))))
        elif me.state == bi.LOOP:
            n = me.loops
            line = 'ALL FIVE! STRAIGHT ON' if not n else f'PENALTY LOOP: {n} LAP{"S" if n > 1 else ""}'
            r.text(surf, line, mid, y + 5, UI.GOLD if not n else (255, 160, 140), 'center', 10)
        else:
            # the glide: press when the bar is full
            full = me.ripe >= 1
            pygame.draw.rect(surf, (28, 16, 48), (r.px(mid - 60) - R, r.px(y + 3) - R, r.px(120) + 2 * R, r.px(9) + 2 * R))
            pygame.draw.rect(surf, (80, 200, 110) if full else (120, 150, 210), (r.px(mid - 60), r.px(y + 3), r.px(120 * min(1, me.since / bi.RIPE)), r.px(9)))
            down = bi.slope(me.x) > 0.08
            left = (me.leg + 1) * bi.LEG - me.x
            line = ('DOWNHILL: HOLD DOWN TO TUCK' if down and not me.tucked else 'TUCKED: GET YOUR BREATH BACK' if me.tucked else
                    'THE RANGE IS NEAR: LET YOUR PULSE SINK' if me.leg < 2 and left < 330 and me.pulse > 0.5 else
                    'OUT OF BREATH!' if me.pulse > bi.WINDED else 'IN HIS WAKE: DRAFTING!' if me.draft else 'STROKE!' if full else 'GLIDE...')
            r.text(surf, line, mid, y + 19, UI.GOLD if full or down else UI.SOFT, 'center', 7.5)
