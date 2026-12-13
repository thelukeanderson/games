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
        self.heat = 0.0         # how loud the song's second layer is, 0 to 1
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(2)
            self.music_ch = pygame.mixer.Channel(0)
            self.beat_ch = pygame.mixer.Channel(1)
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
        self.beat_ch.set_volume(0 if self.muted else self.settings['music'] / 10 * self.heat)

    def excite(self, want):
        """Once a frame: fade the song's big drums in (want 1) or out (0), if it has any."""
        if not self.ok or want == self.heat:
            return
        self.heat = min(want, self.heat + 0.03) if want > self.heat else max(want, self.heat - 0.012)
        self.beat_ch.set_volume(0 if self.muted else self.settings['music'] / 10 * self.heat)

    def play(self, name):
        if self.ok and name in self.sounds:
            self.sounds[name].play()

    def music(self, name):
        """Start a song looping, unless it is already the one playing; None stops the music."""
        if not self.ok or name == self.song:
            return
        self.song = name
        self.beat_ch.stop()
        self.heat = 0.0
        self.beat_ch.set_volume(0)
        if name is None:
            self.music_ch.stop()
            return
        song, beat = self.load(name), self.load(name + '_beat')
        if song:
            self.music_ch.play(song, loops=-1)
            if beat:            # started together and just as long, so they stay together
                self.beat_ch.play(beat, loops=-1)

    def load(self, name):
        if name not in self.songs:
            path = os.path.join(MUSIC, name + '.wav')
            self.songs[name] = pygame.mixer.Sound(path) if os.path.exists(path) else None
        return self.songs[name]

    def toggle_mute(self):
        self.muted = not self.muted
        self.apply_volume()
