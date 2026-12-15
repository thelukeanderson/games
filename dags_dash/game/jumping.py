"""Ski jumping on the screen; the hill and the rules are in skijump.py."""
import math

import pygame

from . import skijump as sj
from .consts import H, W
from .looks import UI
from .village import COLOURS, EventScene


class JumpScene(EventScene):
    """Two jumps each. Dag (or the first player) is red; the puffin, or a friend using the same
    controls, is blue and jumps first."""
    FAST = 4            # how much quicker the puffin's jump goes while A is held
    TELL = 110          # frames its result stays up, at most

    def __init__(self, game, village, friend=False, rand=None, games=None):
        super().__init__(game, village, friend, games)
        self.contest = sj.Contest(rand)
        self.ended = False
        slot = None if games or friend else game.slot
        self.slot = slot            # where a hill record is kept: Dag's own jumps in the village only
        self.ready()

    @property
    def record(self):
        """The longest jump on this hill: (metres, by whom)."""
        mine = self.slot['hill'] if self.slot else 0.0
        return (mine, 'DAG') if mine > sj.RECORD[0] else sj.RECORD

    def ready(self):
        self.shown = 0          # frames the result has been up
        self.pilot = sj.Pilot(self.contest.rand, self.skill) if self.rivals_turn else None
        self.cam = [-110.0, -110.0]
        self.landed = False         # the record has been looked at for this jump
        self.new_record = False

    @property
    def jump(self):
        return self.contest.jump

    @property
    def rivals_turn(self):
        return not self.friend and self.contest.turn == 1

    def update(self):
        super().update()
        c, j = self.c, self.jump
        if self.stopped:
            self.update_stopped()
            return
        if self.ended:
            self.shown += 1
            if self.shown > 30 and c.confirm():
                self.leave()
            return
        if c.was_pressed('START') or c.was_pressed('BACK') or c.back() and j.state in (sj.BAR, sj.DONE):
            self.stop()
            return
        if j.state == sj.DONE:
            self.shown += 1
            if self.shown > 20 and (c.was_pressed('A') or self.pilot and self.shown > self.TELL):
                self.contest.record()
                if self.contest.over:
                    self.ended, self.shown = True, 0
                    self.award(sj.medal(self.contest.totals))
                else:
                    self.ready()
            return
        if self.pilot:
            for _ in range(self.FAST if c.held('A') else 1):
                if j.state != sj.DONE:
                    self.pilot.step(j)
                    self.update_camera()
        else:
            if c.was_pressed('A'):
                j.press()
            if c.was_pressed('B'):
                j.wave()
            j.step(c.held('RIGHT') - c.held('LEFT'))
            self.update_camera()
            if j.state in (sj.SLIDE, sj.DONE) and not self.landed:
                self.landed = True
                self.check_record(j)
        for name in j.events:
            self.sfx(name)
        j.events.clear()

    def check_record(self, j):
        if self.slot is None or self.contest.turn != 0 or j.fell or j.metres <= self.record[0]:
            return
        self.slot['hill'] = j.metres
        self.new_record = True
        self.game.save_slot()
        self.sfx('oneup')

    def update_camera(self):
        j = self.jump
        want = (j.x - 110, j.y - 112)
        for i in (0, 1):
            self.cam[i] += (want[i] - self.cam[i]) * 0.2

    # ---------- drawing ----------
    def draw(self, surf):
        r, j = self.r, self.jump
        r.ox = r.oy = 0
        cx, cy = self.cam
        r.background(surf, 'snow', max(0, cx + 110) * 0.4, self.game.frame)
        self.draw_hill(surf, r, cx, cy)
        self.draw_jumper(surf, r, j, cx, cy)
        self.draw_top(surf, r)
        self.draw_bottom(surf, r, j)
        if self.stopped:
            self.draw_stopped(surf, 'LEAVE THE HILL?')

    def draw_hill(self, surf, r, cx, cy):
        R = r.R
        left, right = int(cx) - 8, int(cx) + W + 8
        bottom = r.px(H) + 4
        lip = sj.LIP - 1
        if right > lip:         # the landing hill
            xs = list(range(max(left, sj.LIP), right, 5)) + [right]
            top = [(r.px(x - cx), r.px(sj.ground(x) - cy)) for x in xs]
            pygame.draw.polygon(surf, (236, 244, 254), top + [(top[-1][0], bottom), (top[0][0], bottom)])
            pygame.draw.lines(surf, (176, 198, 226), False, top, max(1, R))
            for m in range(50, 141, 10):
                x = sj.LIP + m * sj.METRE
                if left < x < right:
                    y = sj.ground(x) - cy
                    k = m == sj.K_POINT
                    pygame.draw.line(surf, (222, 54, 60) if k else (96, 138, 200), (r.px(x - cx), r.px(y)),
                                     (r.px(x - cx), r.px(y + (14 if k else 8))), (2 if k else 1) * R)
                    r.text(surf, str(m), x - cx, y + 15, (222, 54, 60) if k else (96, 138, 200), 'center', 9 if k else 7)
            self.draw_flags(surf, r, cx, cy, left, right)
        if left < lip:          # the in-run, on its trestles
            xs = [x for x in range(max(left, -60), min(right, lip), 5)] + [min(right, lip)]
            for x in range(-40, sj.LIP, 44):
                if left - 44 < x < right:
                    y = sj.ground(x) - cy
                    pygame.draw.line(surf, (84, 58, 40), (r.px(x - cx), r.px(y)), (r.px(x - cx), bottom), 2 * R)
                    pygame.draw.line(surf, (104, 74, 52), (r.px(x - cx), r.px(y + 6)), (r.px(x + 44 - cx), r.px(y + 80)), R)
            top = [(r.px(x - cx), r.px(sj.ground(x) - cy)) for x in xs]
            if len(top) > 1:
                pygame.draw.lines(surf, (104, 74, 52), False, [(x, y + 4 * R) for x, y in top], 5 * R)
                pygame.draw.lines(surf, (236, 244, 254), False, [(x, y + R) for x, y in top], 3 * R)
            # green where a spring is good, and a flag at the very edge
            good = [(r.px(x - cx), r.px(sj.ground(x) - cy) + R) for x in range(sj.LIP - 24, sj.LIP, 4) if left < x < right]
            if len(good) > 1:
                pygame.draw.lines(surf, (70, 200, 110), False, good, 3 * R)
            x, y = lip - cx, sj.ground(lip) - cy
            pygame.draw.line(surf, (60, 60, 80), (r.px(x), r.px(y)), (r.px(x), r.px(y - 20)), R)
            pygame.draw.polygon(surf, (222, 54, 60), [(r.px(x), r.px(y - 20)), (r.px(x - 10), r.px(y - 16)), (r.px(x), r.px(y - 12))])

    def draw_flags(self, surf, r, cx, cy, left, right):
        """Wind flags beside the landing hill: they stream back up the hill in a headwind, down it in a tailwind."""
        wind, k = self.contest.wind, self.game.frame
        for m in (55, 75, 95, 115):
            x = sj.LIP + m * sj.METRE
            if not left - 20 < x < right + 20:
                continue
            gx, gy = x - cx, sj.ground(x) - cy - 6
            pygame.draw.line(surf, (70, 70, 90), (r.px(gx), r.px(gy)), (r.px(gx), r.px(gy - 22)), max(1, r.R))
            d = -1 if wind > 0 else 1
            long = 4 + 9 * abs(wind)
            flap = math.sin(k * (0.2 + 0.25 * abs(wind)) + m) * (1 + 2 * abs(wind))
            tip = (gx + d * long, gy - 19 + flap)
            col = (255, 140, 40) if abs(wind) > 0.05 else (200, 200, 210)
            if abs(wind) <= 0.05:
                tip = (gx + 1.5, gy - 12)           # no wind: it hangs down the pole
            pygame.draw.polygon(surf, col, [(r.px(gx), r.px(gy - 22)), (r.px(tip[0]), r.px(tip[1])), (r.px(gx), r.px(gy - 16))])

    def draw_jumper(self, surf, r, j, cx, cy):
        name = 'dag' if self.contest.turn == 0 else 'friend' if self.friend else 'puffin'
        if self.ended:
            name = 'dag'
        x, y = j.x - cx, j.y - cy
        if j.state == sj.AIR:
            # its shadow tells how far there is to fall
            r.dot(surf, x, sj.ground(j.x) - cy + 2, max(2, 8 - j.height * 0.06), (60, 80, 130, 90))
            angle = 0.55 * math.atan2(j.vy, j.vx) + 0.5 * j.lean
            r.sprite(surf, f'ski_{name}_air', max(0, min(16, round(math.degrees(angle) / 6) + 6)), x, y)
            return
        tilt = max(0, min(6, round(math.degrees(sj.slope(j.x)) / 6)))
        if j.fell:
            r.sprite(surf, f'ski_{name}_fallen', 0, x, y)
        elif j.state in (sj.SLIDE, sj.DONE) and j.telemark:
            r.sprite(surf, f'ski_{name}_telemark', tilt, x, y)
        else:
            r.sprite(surf, f'ski_{name}_tuck', tilt, x, y)
        if j.state == sj.SLIDE:
            for i in range(4):
                a = self.game.frame * 0.9 + i * 1.7
                r.dot(surf, x - 14 - i * 5, y - 2 - abs(math.sin(a)) * 6, 1.6, (255, 255, 255, 220))

    def draw_top(self, surf, r):
        con = self.contest
        panel = pygame.Surface((r.px(W - 8), r.px(33)), pygame.SRCALPHA)
        pygame.draw.rect(panel, UI.PANEL + (170,), panel.get_rect(), border_radius=r.px(5))
        surf.blit(panel, (r.px(4), r.px(3)))
        for side, x, align in ((0, 11, 'left'), (1, W - 11, 'right')):
            r.text(surf, self.who(side), x, 5, COLOURS[side], align, 8)
            r.text(surf, f'{con.totals[side]:.1f}', x, 15, (255, 255, 255), align, 12)
        n = min(con.round, len(con.points[1])) if self.ended else con.round
        r.text(surf, f'JUMP {n} OF {sj.ROUNDS}' if n <= sj.ROUNDS else 'EXTRA JUMP', W / 2, 6, UI.GOLD, 'center', 9)
        if not self.ended and self.jump.state == sj.BAR:
            metres, who = self.record
            r.text(surf, f'HILL RECORD {metres:g} M  ({who})', W / 2, 40, (255, 255, 255), 'center', 7)
        if not self.ended:
            w = round(con.wind * 5)
            r.text(surf, 'NO WIND' if not w else f'{"HEADWIND" if w > 0 else "TAILWIND"} {abs(w)} M/S', W / 2, 20,
                   (130, 235, 150) if w > 0 else (255, 160, 140) if w < 0 else UI.SOFT, 'center', 7.5)

    def draw_bottom(self, surf, r, j):
        y = 203
        panel = pygame.Surface((r.px(W - 8), r.px(38)), pygame.SRCALPHA)
        pygame.draw.rect(panel, UI.PANEL + (190,), panel.get_rect(), border_radius=r.px(5))
        surf.blit(panel, (r.px(4), r.px(y - 4)))
        con = self.contest
        if self.ended:
            t = con.totals
            win = 0 if t[0] > t[1] else 1
            r.text(surf, f'{self.who(win)} WINS BY {abs(t[0] - t[1]):.1f}!', W / 2, y - 1, UI.GOLD, 'center', 12)
            if self.medal:
                r.sprite(surf, f'medal_{self.medal}', 0, 22, y + 14)
            r.text(surf, self.medal_line() if self.medal else self.on_line, W / 2, y + 18, UI.SOFT, 'center', 7.5)
            return
        if j.state in (sj.SLIDE, sj.DONE):
            self.draw_cards(surf, r, j)
            if self.new_record and self.game.frame % 40 < 30:
                r.text(surf, 'NEW HILL RECORD!', W / 2, 46, UI.GOLD, 'center', 14)
            r.text(surf, f'{j.metres:g} METRES!', W / 2, y - 1, UI.GOLD, 'center', 12)
            note = 'FELL' if j.fell else 'TELEMARK!' if (j.telemark or 0) > 0.8 else ''
            r.text(surf, f'STYLE {j.style:g}    POINTS {j.points:g}' + ('    ' + note if note else ''), W / 2, y + 18, UI.SOFT, 'center', 8)
            return
        if self.rivals_turn:
            r.text(surf, f'{self.who(1)} IS JUMPING', W / 2, y, UI.SOFT, 'center', 10)
            r.text(surf, 'HOLD A TO HURRY', W / 2, y + 18, UI.GREY, 'center', 7)
            return
        if j.state == sj.BAR:
            line = f'{self.who(con.turn)}: PRESS A TO GO'
            # in the last round there is a score to beat
            if con.turn == 0 and con.round >= sj.ROUNDS:
                need = con.totals[1] - con.totals[0]
                if need > 0:
                    line = f'{self.who(0)} NEEDS MORE THAN {need:.1f}'
            r.text(surf, line, W / 2, y, (255, 255, 255), 'center', 10)
            r.text(surf, 'A GO    THEN A AT THE EDGE    B LEAVE', W / 2, y + 18, UI.SOFT, 'center', 7)
        elif j.state == sj.RUN:
            if j.spring is None:
                r.text(surf, 'PRESS A IN THE GREEN!', W / 2, y + 4, UI.GOLD, 'center', 12)
            else:
                r.text(surf, 'GREAT SPRING!' if j.spring > 0.75 else 'A BIT EARLY...', W / 2, y + 4, UI.GOLD, 'center', 12)
        else:
            self.draw_balance(surf, r, j, y)

    def draw_cards(self, surf, r, j):
        """The five judges hold up their marks; the highest and lowest are set aside."""
        if not j.cards:
            return
        out = {j.cards.index(min(j.cards)), len(j.cards) - 1 - j.cards[::-1].index(max(j.cards))}
        for i, (name, mark) in enumerate(zip(sj.JUDGES, j.cards)):
            x, y = W / 2 + (i - 2) * 42, 166
            pygame.draw.rect(surf, UI.PANEL if i not in out else (84, 80, 104),
                             (r.px(x - 15), r.px(y), r.px(30), r.px(16)), border_radius=r.px(2))
            pygame.draw.rect(surf, (255, 255, 255) if i not in out else (130, 126, 150),
                             (r.px(x - 15), r.px(y), r.px(30), r.px(16)), width=max(1, r.R // 2), border_radius=r.px(2))
            r.text(surf, f'{mark:g}', x, y + 2, (255, 255, 255) if i not in out else (150, 146, 170), 'center', 10)
            r.text(surf, name, x, y + 18, (255, 255, 255), 'center', 6)

    def draw_balance(self, surf, r, j, y):
        R = r.R
        x, w = 90, 140
        pygame.draw.rect(surf, (28, 16, 48), (r.px(x) - R, r.px(y + 2) - R, r.px(w) + 2 * R, r.px(9) + 2 * R))
        for half, col in ((1.0, (214, 70, 70)), (0.75, (240, 190, 70)), (0.3, (80, 200, 110))):
            pygame.draw.rect(surf, col, (r.px(x + w / 2 * (1 - half)), r.px(y + 2), r.px(w * half), r.px(9)))
        m = x + w / 2 * (1 + j.lean)
        pygame.draw.rect(surf, (255, 255, 255), (r.px(m - 1.5), r.px(y), r.px(3), r.px(13)))
        pygame.draw.rect(surf, (28, 16, 48), (r.px(m - 1.5), r.px(y), r.px(3), r.px(13)), width=max(1, R // 3))
        r.text(surf, 'BACK', x - 6, y + 1, UI.SOFT, 'right', 8)
        r.text(surf, 'FORWARD', x + w + 6, y + 1, UI.SOFT, size=8)
        low = j.to_go <= sj.WARN and j.telemark is None
        hint = 'LEFT / RIGHT: KEEP IT IN THE GREEN' + ('    B: WAVE!' if j.waves < sj.WAVES and not self.pilot else '')
        r.text(surf, 'A TO LAND!' if low else hint, W / 2, y + 19, UI.GOLD if low else UI.SOFT, 'center', 7.5)
