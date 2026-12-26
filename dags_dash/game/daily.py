"""Today's Three: three levels in a row against one clock, with a twist, the same for everyone on
the same day. The calendar in Bestefar's cabin opens it.

It is played on a throwaway slot, as a time trial is: nothing found or lost in it touches Dag's own
lives, gems, score or map. What is kept (slot['daily']) is the day's best time and how many days
have been finished; the first finish of a day also gives an extra life.
"""
import datetime
import zlib
from collections import namedtuple

from . import campaign, level as level_mod, saves, trials
from .consts import W
from .looks import UI
from .scenes import PlayScene
from .ui import Scene
from .world import World

LIVES = 5
# one level from each, easiest first: plain runs to a flag, which every twist leaves possible
POOLS = (('1-1', '1-2', '1-3', '1-4', '2-1', '2-2', '2-4'),
         ('3-1', '3-2', '3-4', '4-1', '4-2'),
         ('5-1', '5-2', '6-1', '6-3', '10-2', '10-3'))
INDOORS = ('cave', 'work')      # no thunder in there

Twist = namedtuple('Twist', 'id name line')
TWISTS = (Twist('moon', 'LIGHT AS SNOW', 'Everyone falls slowly and jumps high.'),
          Twist('dark', 'THE SUN IS ASLEEP', 'Only a little light around Dag.'),
          Twist('hurry', 'LATE FOR SUPPER', 'Half the time on every clock.'),
          Twist('storm', 'THUNDER IN THE AIR', 'Keep moving when the lightning aims.'),
          Twist('trolls', 'THE TROLLS\' HOUR', 'Everything that walks walks faster.'))


def today():
    return datetime.date.today().isoformat()


def days_between(a, b):
    try:
        return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days
    except ValueError:
        return None


def twist_of(day):
    return TWISTS[datetime.date.fromisoformat(day).toordinal() % len(TWISTS)]


def levels_of(day):
    """The day's three. Worked out with a checksum, so every computer gets the same ones."""
    stormy = twist_of(day).id == 'storm'
    out = []
    for i, pool in enumerate(POOLS):
        if stormy:
            pool = [lid for lid in pool if campaign.world_of(lid).theme not in INDOORS]
        out.append(pool[zlib.crc32(f'{day}/{i}'.encode()) % len(pool)])
    return out


def load(lid, twist):
    """The level with the day's twist on it, in its cellar or sky garden too."""
    L = level_mod.load(lid)
    for part in (L, L.room):
        if part and twist.id == 'moon':
            part.gravity = 0.6
        elif part and twist.id == 'dark':
            part.dark = True
    if twist.id == 'storm':
        L.storm = True
    elif twist.id == 'hurry':
        L.time //= 2
    return L


# ---------------------------------------------------------------- what is kept
def fresh():
    return {'day': '', 'best': 0, 'days': 0, 'row': 0}


def tidy(raw):
    out = fresh()
    if isinstance(raw, dict) and isinstance(raw.get('day'), str) and days_between(raw['day'], raw['day']) == 0:
        nums = {k: raw.get(k) for k in ('best', 'days', 'row')}
        if all(type(v) is int and v > 0 for v in nums.values()) and nums['row'] <= nums['days']:
            out.update(nums, day=raw['day'])
    return out


def best(slot, day):
    """The best time on this day, or None."""
    return slot['daily']['best'] if slot['daily']['day'] == day else None


def row(slot, day):
    """Days in a row, up to this one or the one before (today's may still be to come)."""
    d = slot['daily']
    return d['row'] if d['day'] and days_between(d['day'], day) in (0, 1) else 0


def finish(slot, day, frames):
    """All three done. Returns 'first' (today, and the prize is his), 'best' or ''."""
    was = best(slot, day)
    d = slot['daily']
    if was is None:
        slot['daily'] = {'day': day, 'best': frames, 'days': d['days'] + 1, 'row': row(slot, day) + 1}
        saves.give(slot, 'life')
        return 'first'
    if frames < was:
        d['best'] = frames
        return 'best'
    return ''


# ---------------------------------------------------------------- a go at it
class Attempt:
    """One go at the day's three: how far, how long, and the slot it is played on."""

    def __init__(self, day):
        self.day = day
        self.twist = twist_of(day)
        self.levels = levels_of(day)
        self.splits = []        # the clock after each level done
        self.frames = 0
        self.run = dict(saves.new_slot(), lives=LIVES)

    @property
    def over(self):
        return self.complete or self.run['lives'] <= 0

    @property
    def complete(self):
        return len(self.splits) == len(self.levels)


class DayScene(Scene):
    """The card before, between and after the three."""

    def __init__(self, game, attempt=None):
        super().__init__(game)
        self.a = attempt or Attempt(today())
        self.before = best(game.slot, self.a.day)
        self.news = None
        if self.a.complete:
            self.news = finish(game.slot, self.a.day, self.a.frames)
            game.save_slot()
            game.log.note('daily', day=self.a.day, secs=round(self.a.frames / 60, 2))

    def enter(self):
        self.game.audio.music(None if self.a.splits or self.a.over else 'map')
        if self.a.over:
            self.sfx('unlock' if self.a.complete else 'menu_back')

    def update(self):
        super().update()
        if self.t < 20:
            return
        if self.c.confirm():
            self.sfx('menu_ok')
            if self.a.over:
                self.game.replace(DayScene(self.game, Attempt(self.a.day)))
            else:
                self.game.replace(DailyScene(self.game, self.a))
        elif self.c.back():
            from .cabin import CabinScene
            self.sfx('menu_back')
            self.game.replace(CabinScene(self.game))

    def heading(self):
        if self.a.complete:
            return {'first': 'ALL THREE!  AN EXTRA LIFE', 'best': 'YOUR BEST TODAY!'}.get(self.news, 'ALL THREE!')
        return 'OUT OF LIVES' if self.a.over else self.a.twist.name

    def draw(self, surf):
        self.backdrop(surf)
        r, a, slot = self.r, self.a, self.game.slot
        r.text(surf, "TODAY'S THREE", W / 2, 18, (255, 255, 255), 'center', 20)
        r.text(surf, datetime.date.fromisoformat(a.day).strftime('%d.%m.%Y'), W / 2, 44, UI.DIM, 'center', 8)
        r.text(surf, self.heading(), W / 2, 60, UI.RED if a.over and not a.complete else UI.GOLD, 'center', 12)
        if not a.over:
            r.text(surf, a.twist.line, W / 2, 78, UI.SOFT, 'center', 8)
        for i, lid in enumerate(a.levels):
            y = 98 + i * 17
            done, now = i < len(a.splits), i == len(a.splits) and not a.over
            r.text(surf, campaign.title(lid), 90, y, UI.GOLD if now else (255, 255, 255) if done else UI.DIM, size=10)
            r.text(surf, trials.clock(a.splits[i]) if done else 'NEXT' if now else '-', 232, y, UI.GOLD if now else (255, 255, 255), 'right', 10)
        kept = best(slot, a.day)
        days = row(slot, a.day)
        line = [f'BEST TODAY {trials.clock(kept)}' if kept else 'FINISH THEM FOR AN EXTRA LIFE',
                f'{days} DAYS IN A ROW' if days > 1 else '']
        r.text(surf, '     '.join(x for x in line if x), W / 2, 156, UI.SOFT, 'center', 8)
        r.sprite(surf, 'hero_card_stand' if a.over else 'hero_card_walk', int(self.game.frame * 0.15), W / 2 - 14, 200)
        r.text(surf, f'× {a.run["lives"]}', W / 2 + 4, 178, UI.ORANGE, 'left', 13)
        r.text(surf, f'A {"ONCE MORE" if a.over else "GO"}    B CABIN', W / 2, 218, UI.SOFT, 'center', 8)


class DailyScene(PlayScene):
    """One of the three, on the attempt's own slot."""

    TOGETHER = False

    def __init__(self, game, attempt, from_checkpoint=False):
        Scene.__init__(self, game)
        self.a = attempt
        lid = attempt.levels[len(attempt.splits)]
        self.L = load(lid, attempt.twist)
        self.begin(World(self.L, attempt.run, from_checkpoint, game.slot['mittens'].get(lid, []), hard=attempt.twist.id == 'trolls'))
        self.world.teachers = []
        self.teaching = None

    @property
    def clock(self):
        return self.a.frames + (self.world.goal_frame or self.world.frame)

    def cleared(self):
        self.a.frames = self.clock
        self.a.splits.append(self.a.frames)
        self.game.replace(DayScene(self.game, self.a))

    # any way out of the level will do, and a shortcut found is a shortcut earned
    found_secret = warped = cleared

    def died(self):
        self.a.frames = self.clock
        if not self.game.slot['easy']:      # the relaxed way: a fall costs only time
            self.a.run['lives'] -= 1
        if self.a.over:
            self.game.replace(DayScene(self.game, self.a))
        else:
            self.game.replace(DailyScene(self.game, self.a, self.world.checkpoint))

    def restart(self):
        self.a.frames = self.clock          # starting over does not wind the clock back
        self.game.replace(DailyScene(self.game, self.a))

    # Dag's own save has no part in it
    def abandon(self):
        pass

    def quitting(self):
        pass

    def reached_checkpoint(self):
        pass

    def harmed(self, what):
        pass

    def draw(self, surf):
        r = self.r
        r.draw_world(surf, self.world)
        r.text(surf, trials.clock(self.clock), W / 2, 36, (255, 255, 255), 'center', 13)
        r.text(surf, f'{len(self.a.splits) + 1} OF {len(self.a.levels)}', W / 2, 52, UI.SOFT, 'center', 7)
