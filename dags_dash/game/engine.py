"""The window and the main loop.

The game logic runs at a fixed 60 steps a second whatever the screen does: on a slow
machine frames are dropped rather than the game slowing down, and on a fast screen nothing is
drawn until something has moved. The picture is drawn at
`scale` pixels per game unit (320 x 240 units) and SDL stretches it to the window or the
whole screen on the graphics card.
"""
import os
import time

import pygame

from . import looks, outfits, playlog, saves, settings as settings_mod
from .assets import Assets
from .audio import Audio
from .consts import H, MAX_SCALE, STEP_MS, W
from .controls import Controls
from .render import Renderer


FADE = 16               # frames one screen takes to melt into the next


class Game:
    def __init__(self, settings, scale=None, fullscreen=None):
        self.settings = settings
        self.scale = scale or settings['scale']
        if fullscreen is not None:
            settings['fullscreen'] = fullscreen
        pygame.init()
        pygame.display.set_caption("Dag's Dash")
        self.size = (W * self.scale, H * self.scale)
        self.screen = self._open_window()
        looks.use(settings['theme'])
        self.load_art()
        self.audio = Audio(settings)
        self.controls = Controls(settings['pad'])
        for i in range(pygame.joystick.get_count()):
            j = pygame.joystick.Joystick(i)
            j.init()
            self.controls.joysticks[j.get_instance_id()] = j
        self.friend_kit = (0, '')   # Dagny's size and power-up, from the last level they finished
        self.slot_i = None
        self.slot = None
        self.log = playlog.Off()    # the playtest diary (main.py --playtest)
        self.frame = 0
        self.show_fps = False
        self.fps = 0.0
        self.running = True
        self.scenes = []
        self.fade_from = None       # the last picture of the screen just left, while it fades
        self.fade_t = 0
        self.save_failed = 0        # frames left to show the "could not save" warning
        self.saved_t = 0            # frames left to show "saved"
        pygame.mouse.set_visible(False)

    def load_art(self):
        """Load all the art at the current detail now (about a second on a Raspberry Pi), so
        nothing stutters mid-level."""
        self.assets = Assets(self.scale, self.settings['theme'])
        self.renderer = Renderer(self.assets)
        self.screen.fill(looks.UI.BG)
        self.renderer.text(self.screen, 'LOADING…', W / 2, H / 2 - 6, looks.UI.DIM, 'center', 10)
        pygame.display.flip()
        self.assets.preload()

    def set_scale(self, scale):
        """Change the detail (pixels per game unit) straight away: a new window size, and the
        art loaded again at the new size."""
        scale = max(1, min(MAX_SCALE, scale))
        if scale == self.scale:
            return True
        old = self.scale
        self.scale, self.size = scale, (W * scale, H * scale)
        try:
            self.screen = self._reopen_window()
        except pygame.error:
            # the display can't make a window that size: stay as we were
            self.scale, self.size = old, (W * old, H * old)
            self.screen = self._reopen_window()
            self.settings['scale'] = old
            return False
        self.settings['scale'] = scale
        self.load_art()
        return True

    def set_look(self, look):
        """Change the look (the THEME option) straight away, art and colours both."""
        look = looks.valid(look)
        self.settings['theme'] = look
        looks.use(look)
        self.assets.use_look(look)
        self.renderer.restyle()

    def _reopen_window(self):
        """A window at a new size. SDL can't give a SCALED window a second renderer, so the
        display starts afresh (the art is loaded again after, so nothing is lost)."""
        pygame.display.quit()
        pygame.display.init()
        pygame.display.set_caption("Dag's Dash")
        screen = self._open_window()
        pygame.mouse.set_visible(False)
        return screen

    def _open_window(self):
        flags = pygame.SCALED | (pygame.FULLSCREEN if self.settings['fullscreen'] else pygame.RESIZABLE)
        try:
            return pygame.display.set_mode(self.size, flags, vsync=1)
        except pygame.error:
            return pygame.display.set_mode(self.size, flags)

    # ---------- scenes ----------
    @property
    def scene(self):
        return self.scenes[-1]

    def push(self, scene):
        self.scenes.append(scene)
        self.log.note('screen', name=type(scene).__name__.replace('Scene', ''))
        scene.enter()

    def pop(self):
        self.scenes.pop()
        if self.scenes:
            self.scene.resume()

    def replace(self, scene):
        """Swap the whole stack for one scene. The new one starts at once; only the picture melts
        across from the old one."""
        if self.scenes:
            self.fade_from, self.fade_t = self.screen.copy(), FADE
        self.scenes = []
        self.push(scene)

    # ---------- saving ----------
    def save_slot(self, data=None):
        """Write the current save (or `data` in its place). A failed write (a full disk, a
        read-only folder) must not crash the game and lose the session: it shows a warning
        and the game carries on."""
        if self.slot is not None and self.slot_i is not None:
            try:
                saves.save(self.slot_i, self.slot if data is None else data)
                self.saved_t = 100
            except OSError:
                self.save_failed = 300

    def save_settings(self):
        try:
            settings_mod.save(self.settings)
        except OSError:
            self.save_failed = 300

    def toggle_fullscreen(self):
        self.settings['fullscreen'] = not self.settings['fullscreen']
        try:
            pygame.display.toggle_fullscreen()
        except pygame.error:
            self.screen = self._open_window()
        self.save_settings()

    # ---------- loop ----------
    def handle_events(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.running = False
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_q and ev.mod & pygame.KMOD_META:
                self.running = False
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_f:
                self.toggle_fullscreen()
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_m:
                self.audio.toggle_mute()
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_F3:
                self.show_fps = not self.show_fps
            elif ev.type == getattr(pygame, 'WINDOWFOCUSLOST', -1):
                self.controls.release_all()
                self.scene.focus_lost()
            else:
                self.controls.handle(ev)

    def step(self):
        self.controls.begin_frame()
        self.scene.update()
        self.fade_t = max(0, self.fade_t - 1)
        self.controls.end_frame()
        self.frame += 1

    def draw(self):
        self.renderer.dress(outfits.wearing(self.slot))
        self.scene.draw(self.screen)
        self.draw_fade()
        if self.saved_t and not self.save_failed:
            self.saved_t -= 1
            a = min(1.0, self.saved_t / 30)
            col = tuple(round(c * a) for c in (216, 236, 216))
            self.renderer.text(self.screen, 'SAVED', W - 6, H - 13, col, 'right', 7)
        if self.save_failed:
            self.save_failed -= 1
            self.renderer.text(self.screen, 'COULD NOT SAVE: IS THE DISK FULL?', W / 2, H - 14, (255, 122, 112), 'center', 8)
        if self.show_fps:
            self.renderer.text(self.screen, f'{self.fps:.0f} FPS', W - 4, H - 12, (160, 255, 160), 'right', 7)
        pygame.display.flip()

    def draw_fade(self):
        old = self.fade_from
        if old is None:
            return
        if not self.fade_t or old.get_size() != self.screen.get_size():
            self.fade_from = None
            return
        old.set_alpha(round(255 * self.fade_t / FADE))
        self.screen.blit(old, (0, 0))

    def run(self, first_scene):
        self.push(first_scene)
        try:
            self.loop()
        finally:
            # whatever ended the game, even a crash, keep the player's progress; a problem
            # saving must not hide the crash that got us here, nor leave the window open
            try:
                self.save_on_exit()
            except Exception:
                import traceback
                traceback.print_exc()
            finally:
                pygame.quit()

    def save_on_exit(self):
        """Tell every screen the game is closing (a level under the pause menu and its
        options must still give back what it picked up), then save."""
        for scene in reversed(self.scenes):
            scene.quitting()
        if self.scenes:
            at = self.slot['at'] if self.slot else None
            level = getattr(self.scenes[0], 'L', None)
            self.log.note('quit', screen=type(self.scenes[0]).__name__.replace('Scene', ''), at=level.id if level else at)
        self.log.close()
        self.save_slot()

    def loop(self):
        clock = pygame.time.Clock()
        acc = 0.0
        last = time.perf_counter()
        frames, fps_t = 0, last
        while self.running:
            now = time.perf_counter()
            acc += min((now - last) * 1000, 100)
            last = now
            self.handle_events()
            moved = False
            while acc >= STEP_MS and self.running:
                self.step()
                acc -= STEP_MS
                moved = True
            if not self.scenes:
                break
            if moved:
                self.draw()
                frames += 1
            if now - fps_t >= 0.5:
                self.fps = frames / (now - fps_t)
                frames, fps_t = 0, now
            clock.tick(120)


def headless():
    """Set SDL up to run with no window or sound (for tests)."""
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
