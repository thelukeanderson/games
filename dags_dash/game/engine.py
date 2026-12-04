"""The window and the main loop.

The game logic runs at a fixed 60 steps a second whatever the screen does: on a slow
machine frames are dropped rather than the game slowing down. The picture is drawn at
`scale` pixels per game unit (320 x 240 units) and SDL stretches it to the window or the
whole screen on the graphics card.
"""
import os
import time

import pygame

from . import saves, settings as settings_mod
from .assets import Assets
from .audio import Audio
from .consts import H, STEP_MS, W
from .controls import Controls
from .render import Renderer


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
        self.assets = Assets(self.scale)
        self.renderer = Renderer(self.assets)
        # load all the art now (about a second on a Raspberry Pi) so nothing stutters mid-level
        self.screen.fill((11, 8, 22))
        self.renderer.text(self.screen, 'LOADING…', W / 2, H / 2 - 6, (165, 156, 200), 'center', 10)
        pygame.display.flip()
        self.assets.preload()
        self.audio = Audio(settings)
        self.controls = Controls(settings['pad'])
        for i in range(pygame.joystick.get_count()):
            j = pygame.joystick.Joystick(i)
            j.init()
            self.controls.joysticks[j.get_instance_id()] = j
        self.slot_i = None
        self.slot = None
        self.frame = 0
        self.show_fps = False
        self.fps = 0.0
        self.running = True
        self.scenes = []
        pygame.mouse.set_visible(False)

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
        scene.enter()

    def pop(self):
        self.scenes.pop()
        if self.scenes:
            self.scene.resume()

    def replace(self, scene):
        """Swap the whole stack for one scene."""
        self.scenes = []
        self.push(scene)

    # ---------- saving ----------
    def save_slot(self):
        if self.slot is not None and self.slot_i is not None:
            saves.save(self.slot_i, self.slot)

    def save_settings(self):
        settings_mod.save(self.settings)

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
        self.controls.end_frame()
        self.frame += 1

    def draw(self):
        self.scene.draw(self.screen)
        if self.show_fps:
            self.renderer.text(self.screen, f'{self.fps:.0f} FPS', W - 4, H - 12, (160, 255, 160), 'right', 7)
        pygame.display.flip()

    def run(self, first_scene):
        self.push(first_scene)
        clock = pygame.time.Clock()
        acc = 0.0
        last = time.perf_counter()
        frames, fps_t = 0, last
        while self.running:
            now = time.perf_counter()
            acc += min((now - last) * 1000, 100)
            last = now
            self.handle_events()
            steps = 0
            while acc >= STEP_MS and self.running:
                self.step()
                acc -= STEP_MS
                steps += 1
            if not self.scenes:
                break
            self.draw()
            frames += 1
            if now - fps_t >= 0.5:
                self.fps = frames / (now - fps_t)
                frames, fps_t = 0, now
            clock.tick(120)
        self.save_slot()
        pygame.quit()


def headless():
    """Set SDL up to run with no window or sound (for tests)."""
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
