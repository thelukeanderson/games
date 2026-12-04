"""Sound effects and looping music from assets/sfx and assets/music.
If there is no sound device the game just runs silently."""
import os

import pygame

from . import paths

SFX = os.path.join(paths.ASSETS, 'sfx')
MUSIC = os.path.join(paths.ASSETS, 'music')


class Audio:
    def __init__(self, settings):
        self.settings = settings
        self.ok = False
        self.muted = False
        self.sounds = {}
        self.songs = {}
        self.song = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(1)
            self.music_ch = pygame.mixer.Channel(0)
            for f in os.listdir(SFX):
                if f.endswith('.wav'):
                    self.sounds[f[:-4]] = pygame.mixer.Sound(os.path.join(SFX, f))
            self.ok = True
        except (pygame.error, OSError):
            self.ok = False
        self.apply_volume()

    def apply_volume(self):
        if not self.ok:
            return
        sv = 0 if self.muted else self.settings['sfx'] / 10
        for s in self.sounds.values():
            s.set_volume(sv)
        self.music_ch.set_volume(0 if self.muted else self.settings['music'] / 10)

    def play(self, name):
        if self.ok and name in self.sounds:
            self.sounds[name].play()

    def music(self, name):
        """Start a song looping, unless it is already the one playing; None stops the music."""
        if not self.ok or name == self.song:
            return
        self.song = name
        if name is None:
            self.music_ch.stop()
            return
        if name not in self.songs:
            path = os.path.join(MUSIC, name + '.wav')
            if not os.path.exists(path):
                return
            self.songs[name] = pygame.mixer.Sound(path)
        self.music_ch.play(self.songs[name], loops=-1)

    def toggle_mute(self):
        self.muted = not self.muted
        self.apply_volume()
