"""The time trial on the screen: the level against the clock and the ghost of the best run. Nothing
in it touches Dag's lives, gems, score or lunchbox (the times and ghosts are kept by trials.py)."""
from . import campaign, level as level_mod, saves, trials
from .consts import W
from .looks import UI
from .render import hero_pose
from .scenes import PlayScene
from .ui import Menu, Scene
from .world import World
from .worldmap import MapScene


def can_race(slot, stop):
    """Time trials open on a level once it is cleared. Not on the giants: they set their own pace."""
    return stop in slot['cleared'] and stop not in slot['skipped'] and not campaign.is_boss(stop)


class LevelScene(Scene):
    """A on a level already cleared: play it again, or race it."""

    def __init__(self, game, level_id):
        super().__init__(game)
        self.level_id = level_id
        self.below = game.scene
        self.menu = Menu(self, ['PLAY', 'TIME TRIAL', 'BACK'])

    def update(self):
        super().update()
        if self.c.back():
            self.leave()
        elif self.menu.update():
            g = self.game
            if self.menu.sel == 0:
                self.below.play(self.level_id)
            elif self.menu.sel == 1:
                g.save_slot()
                g.replace(TrialScene(g, level_mod.load(self.level_id)))
            else:
                self.leave()

    def leave(self):
        self.sfx('menu_back')
        self.game.pop()

    def draw(self, surf):
        self.below.draw(surf)
        self.shade(surf, 200)
        r = self.r
        best = self.game.slot['times'].get(self.level_id)
        r.text(surf, campaign.title(self.level_id), W / 2, 66, (255, 255, 255), 'center', 18)
        r.text(surf, f'BEST TIME  {trials.clock(best)}' if best else 'NO TIME YET: SET ONE!', W / 2, 92, UI.GOLD, 'center', 9)
        self.menu.draw(surf, 114, 18, 11)


class TrialScene(PlayScene):
    TOGETHER = False
    READY = 75              # frames of 3, 2, 1
    LINGER = 80             # frames from the flag to the result

    def __init__(self, game, L):
        Scene.__init__(self, game)
        self.L = L
        slot = game.slot
        self.ghost = trials.load(game.slot_i, L.id)
        # everybody starts alike: small, with nothing packed, on the first round's rules
        self.run = dict(saves.new_slot(), lives=1)
        self.begin(World(L, self.run, False, slot['mittens'].get(L.id, [])))
        self.world.teachers = []
        self.teaching = None
        self.ready = self.READY
        self.recorder = trials.Recorder()
        self.recorder.add(0, self.world, hero_pose(self.world, 0))
        self.best = slot['times'].get(L.id)
        self.time = None        # his time, once he is at the flag
        self.beaten = None      # the best there was before it
        self.after = 0
        self.diff = None        # how far ahead or behind the ghost he was at the checkpoint
        self.diff_t = 0
        self.menu = Menu(self, ['AGAIN', 'BACK TO MAP'])

    def update(self):
        w = self.world
        if self.ready:
            Scene.update(self)
            if self.ready % 25 == 0:
                self.sfx('tick')
            self.ready -= 1
            if not self.ready:
                self.sfx('checkpoint')
            return
        if self.time and self.after >= self.LINGER:
            Scene.update(self)
            if self.c.back():
                self.to_map()
            elif self.menu.update():
                self.restart() if self.menu.sel == 0 else self.to_map()
            return
        was = w.frame
        super().update()
        if self.game.scene is not self:
            return
        if self.time:
            self.after += 1
        elif w.state == 'flag':
            self.arrived()
        elif w.frame != was and w.state == 'play':
            self.recorder.add(w.frame, w, hero_pose(w, w.frame))
        elif w.state == 'dying' and w.die_t < 70:
            self.restart()
        self.diff_t = max(0, self.diff_t - 1)

    def arrived(self):
        """At the flag. The one in the cellar or the sky is a shortcut, so it doesn't count."""
        if self.world.area != 'main':
            self.restart()
            return
        g = self.game
        self.time = self.world.frame
        try:
            self.beaten = trials.finish(g.slot_i, g.slot, self.L.id, self.time, self.recorder)
        except OSError:
            self.beaten = self.best
            g.save_failed = 300
        g.save_slot()
        g.log.note('trial', level=self.L.id, secs=round(self.time / 60, 2), best=self.record)
        if self.record:
            self.sfx('unlock')

    @property
    def record(self):
        return self.time is not None and (self.beaten is None or self.time < self.beaten)

    def reached_checkpoint(self):
        self.recorder.split = self.world.frame
        if self.ghost and self.ghost.split:
            self.diff, self.diff_t = self.world.frame - self.ghost.split, 150

    def restart(self):
        self.game.replace(TrialScene(self.game, self.L))

    def to_map(self):
        self.sfx('menu_back')
        self.game.replace(MapScene(self.game))

    def harmed(self, what):
        pass

    # the ways a level ends: here they change nothing in the save
    def abandon(self):
        pass

    def quitting(self):
        pass

    def died(self):
        self.restart()

    def warped(self):
        self.restart()

    def cleared(self):
        self.after = self.LINGER

    found_secret = cleared

    def focus_lost(self):
        if not self.time:
            super().focus_lost()

    # ---------- drawing ----------
    def draw(self, surf):
        r, w = self.r, self.world
        ghost = self.ghost.at(w.frame) if self.ghost and not self.time else None
        r.draw_world(surf, w, ghost=ghost)
        over = self.time and self.after >= self.LINGER
        if not over:
            self.draw_clock(surf, r)
        if self.ready:
            r.text(surf, str((self.ready + 24) // 25), W / 2, 88, UI.GOLD, 'center', 34)
            r.text(surf, 'RACE YOUR GHOST!' if self.ghost else 'SET A TIME: NEXT TIME YOUR GHOST RUNS TOO', W / 2, 134, (255, 255, 255), 'center', 8.5)
        elif over:
            self.draw_result(surf, r)

    def draw_clock(self, surf, r):
        now = self.time or self.world.frame
        r.text(surf, trials.clock(now), W / 2, 36, (255, 255, 255), 'center', 13)
        if self.best:
            r.text(surf, f'BEST {trials.clock(self.best)}', W / 2, 52, UI.SOFT, 'center', 7)
        if self.diff_t:
            ahead = self.diff <= 0
            r.text(surf, f'{"-" if ahead else "+"}{abs(self.diff) / 60:.2f}', W / 2 + 58, 38, (120, 230, 140) if ahead else (255, 130, 120), 'center', 10)

    def draw_result(self, surf, r):
        self.shade(surf, 170)
        r.text(surf, 'NEW BEST TIME!' if self.record and self.beaten else 'YOUR FIRST TIME!' if self.record else 'HOME!', W / 2, 60, UI.GOLD, 'center', 18)
        r.text(surf, trials.clock(self.time), W / 2, 86, (255, 255, 255), 'center', 22)
        if self.beaten:
            d = self.time - self.beaten
            line = f'{abs(d) / 60:.2f} SECONDS {"FASTER" if d < 0 else "SLOWER"} THAN THE BEST BEFORE' if d else 'EXACTLY AS FAST AS THE BEST'
        else:
            line = 'YOUR GHOST WILL RACE YOU NEXT TIME'
        r.text(surf, line, W / 2, 116, UI.SOFT, 'center', 7.5)
        self.menu.draw(surf, 136, 18, 11)
