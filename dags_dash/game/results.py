"""The card after a level: how long it took, the gems, the mittens and the score, and what was new.

Everything is saved before it shows, so it is only for looking at. Any press goes on, and so does
waiting a little.
"""
from collections import namedtuple

from . import campaign, trials
from .consts import W
from .looks import UI
from .ui import Scene, mitten_row

# best is the best score there was before (None the first time); known the mittens found before
Tally = namedtuple('Tally', 'level frames resumed gems score best mittens known')

FIRST, EVERY = 14, 12           # frames before the first line, and between lines
STAY = 330                      # frames until it goes on by itself


def tally(slot, world):
    """What to show, taken before the level is recorded in the slot."""
    lid = world.L.id
    again = lid in slot['cleared'] and lid not in slot['skipped']
    return Tally(lid, world.goal_frame or world.frame, world.resumed, world.gems_got, world.level_score,
                 slot['best'].get(lid) if again else None, set(world.mittens_found), set(slot['mittens'].get(lid, [])))


class ResultsScene(Scene):
    def __init__(self, game, tally, then):
        super().__init__(game)
        self.tally = tally
        self.then = then        # makes the scene that comes after
        self.lines = [('TIME', trials.clock(tally.frames), 'FROM THE CHECKPOINT' if tally.resumed else ''),
                      ('GEMS', str(tally.gems), ''),
                      ('SCORE', str(tally.score), self.verdict())]
        self.mittens = campaign.has_mittens(tally.level)

    @property
    def record(self):
        return self.tally.best is not None and self.tally.score > self.tally.best

    def verdict(self):
        if self.tally.best is None:
            return ''
        return 'NEW BEST!' if self.record else f'BEST {self.tally.best}'

    @property
    def new(self):
        """The mittens found this time that he did not have."""
        return self.tally.mittens - self.tally.known

    @property
    def whole(self):
        """All three, and the last of them just now."""
        return bool(self.new) and len(self.tally.mittens | self.tally.known) == campaign.MITTENS_PER_LEVEL

    @property
    def shown(self):
        """How many lines are up; the mittens come last."""
        return max(0, (self.t - FIRST) // EVERY + 1) if self.t >= FIRST else 0

    def enter(self):
        self.game.audio.music(None)

    def update(self):
        before = self.shown
        super().update()
        if self.t >= STAY or self.t > 10 and self.c.any_pressed():
            self.game.replace(self.then())
            return
        if self.shown > before and self.shown <= len(self.lines) + self.mittens:
            last = self.shown == len(self.lines) + self.mittens
            self.sfx('ding' if last and (self.record or self.whole) else 'tick')

    def draw(self, surf):
        self.backdrop(surf)
        r, k = self.r, self.game.frame
        r.text(surf, campaign.title(self.tally.level), W / 2, 40, (255, 255, 255), 'center', 18)
        r.text(surf, 'CLEARED!', W / 2, 64, UI.GOLD, 'center', 12)
        for i, (name, value, note) in enumerate(self.lines[:self.shown]):
            y = 92 + i * 17
            r.text(surf, name, 96, y, UI.DIM, size=9)
            r.text(surf, value, 208, y - 1, (255, 255, 255), 'right', 11)
            if note and not (note == 'NEW BEST!' and k % 40 > 32):
                r.text(surf, note, 216, y + 1, UI.GOLD if note == 'NEW BEST!' else UI.SOFT, size=7.5)
        if self.mittens and self.shown > len(self.lines):
            r.text(surf, 'MITTENS', 96, 143, UI.DIM, size=9)
            mitten_row(surf, r, self.tally.mittens | self.tally.known, 187, 149, self.tally.mittens)
            if self.new:
                text = 'ALL THREE!' if self.whole else f'{len(self.new)} NEW'
                r.text(surf, text, 216, 144, UI.GOLD, size=7.5)
        r.sprite(surf, 'hero_card_stand', k // 6, W / 2, 200)
        if self.t > 40 and k % 60 < 40:
            r.text(surf, 'PRESS A', W / 2, 214, UI.ORANGE, 'center', 9)
