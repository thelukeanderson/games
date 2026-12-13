"""Synthesize the game's chiptune sound effects and music into WAV files.

    python tools/make_audio.py

Uses the same voices as the browser version (square, triangle and sawtooth tones with an
exponential pitch slide and fade), written offline with the standard library only.
Songs are note lists; each is rendered as one seamless loop. Output: assets/sfx, assets/music.
"""
import array
import math
import os
import wave

RATE = 22050
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = 0.22
MUSIC = 0.45


def osc(kind, phase):
    p = phase % 1.0
    if kind == 'square':
        return 1.0 if p < 0.5 else -1.0
    if kind == 'triangle':
        return 4 * p - 1 if p < 0.5 else 3 - 4 * p
    if kind == 'sawtooth':
        return 2 * p - 1
    return math.sin(p * 2 * math.pi)


class Track:
    def __init__(self, seconds, loop=False):
        self.buf = [0.0] * int(seconds * RATE)
        self.loop = loop

    def tone(self, f1, f2, dur, kind='square', vol=0.5, delay=0.0, gain=MASTER):
        """One note: pitch slides f1 -> f2 and volume fades vol -> 0.001, both exponentially, over dur."""
        f2 = max(f2, 20)
        start = int(delay * RATE)
        n = int((dur + 0.03) * RATE)
        phase = 0.0
        size = len(self.buf)
        for i in range(n):
            t = i / RATE
            k = min(t / dur, 1.0)
            f = f1 * (f2 / f1) ** k
            amp = vol * (0.001 / vol) ** k if t < dur else 0.001
            phase += f / RATE
            j = start + i
            if j >= size:
                if not self.loop:
                    break
                j %= size
            self.buf[j] += osc(kind, phase) * amp * gain

    def write(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = array.array('h', (int(max(-1.0, min(1.0, v)) * 32000) for v in self.buf))
        with wave.open(path, 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(data.tobytes())


def mtof(m):
    return 440 * 2 ** ((m - 69) / 12)


def seq(notes, step, kind='square', vol=0.2):
    """A list of (f1, f2, dur, kind, vol, delay) for a little run of MIDI notes."""
    return [(mtof(n), mtof(n), step * 0.9, kind, vol, i * step) for i, n in enumerate(notes) if n]


SFX = {
    'jump': [(260, 620, 0.16, 'square', 0.25, 0)],
    'coin': [(988, 988, 0.07, 'square', 0.22, 0), (1319, 1319, 0.22, 'square', 0.22, 0.07)],
    'stomp': [(420, 90, 0.13, 'square', 0.35, 0)],
    'bump': [(160, 80, 0.09, 'triangle', 0.7, 0)],
    'break': [(220, 40, 0.22, 'sawtooth', 0.3, 0), (120, 30, 0.2, 'square', 0.2, 0.03)],
    'appear': [(300 + i * 90, 330 + i * 90, 0.07, 'triangle', 0.5, i * 0.05) for i in range(4)],
    'power': [(392 * 2 ** (i / 6), 392 * 2 ** (i / 6), 0.07, 'square', 0.2, i * 0.055) for i in range(7)],
    'hurt': [(700 - i * 180, 600 - i * 180, 0.09, 'square', 0.25, i * 0.08) for i in range(3)],
    'snowball': [(900, 260, 0.07, 'triangle', 0.3, 0), (2400, 1200, 0.03, 'square', 0.05, 0)],
    'kick': [(700, 200, 0.08, 'square', 0.3, 0)],
    'pat': [(520, 300, 0.05, 'triangle', 0.22, 0)],      # a snowball bouncing: soft and short
    'spring': [(180, 900, 0.18, 'triangle', 0.5, 0), (900, 1400, 0.06, 'square', 0.08, 0.12)],
    'splash': [(1400, 300, 0.12, 'sawtooth', 0.12, 0), (500, 900, 0.08, 'triangle', 0.2, 0.02)],
    'hatch': [(220, 120, 0.12, 'triangle', 0.5, 0), (160, 90, 0.1, 'square', 0.12, 0.08)],     # a wooden trapdoor
    'door': [(330, 330, 0.06, 'triangle', 0.4, 0), (247, 247, 0.12, 'triangle', 0.4, 0.07)],
    'stroke': [(300, 520, 0.1, 'triangle', 0.25, 0)],        # a swim stroke: a soft whoosh up
    'hurry': seq([84, 0, 84, 0, 88, 0, 88, 0, 91, 91], 0.07, vol=0.2),
    'checkpoint': [(f, f, 0.1, 'triangle', 0.45, i * 0.08) for i, f in enumerate([587, 740, 880, 1175])],
    'die': [(f, f, 0.12, 'square', 0.25, 0.25 + i * 0.11) for i, f in enumerate([523, 494, 466, 440, 392, 349, 330, 262])],
    'flag': [(f, f, 0.12, 'square', 0.22, i * 0.1) for i, f in enumerate([523, 659, 784, 1047, 784, 1047])],
    'oneup': [(f, f, 0.09, 'square', 0.2, i * 0.08) for i, f in enumerate([659, 784, 1319, 1047, 1175, 1568])],
    'tick': [(1800, 1800, 0.03, 'square', 0.08, 0)],
    'pause': [(880, 440, 0.1, 'square', 0.2, 0)],
    # new for the campaign
    'mitten': [(f, f, 0.08, 'triangle', 0.5, i * 0.06) for i, f in enumerate([784, 988, 1175, 1568])],
    'menu_move': [(660, 660, 0.04, 'square', 0.12, 0)],
    'menu_ok': [(660, 660, 0.05, 'square', 0.18, 0), (990, 990, 0.09, 'square', 0.18, 0.05)],
    'menu_back': [(500, 330, 0.08, 'square', 0.15, 0)],
    'boss_hit': [(300, 60, 0.25, 'sawtooth', 0.35, 0), (900, 300, 0.12, 'square', 0.2, 0)],
    'boss_die': [(400 - i * 40, 80, 0.3, 'sawtooth', 0.3, i * 0.12) for i in range(6)] + [(f, f, 0.14, 'square', 0.22, 0.9 + i * 0.12) for i, f in enumerate([523, 659, 784, 1047])],
    'thud': [(120, 40, 0.3, 'triangle', 0.9, 0), (80, 30, 0.25, 'sawtooth', 0.25, 0)],
    'throw': [(500, 900, 0.1, 'triangle', 0.35, 0)],
    'swoop': [(300, 1200, 0.35, 'sawtooth', 0.12, 0)],
    'roar': [(140, 70, 0.5, 'sawtooth', 0.35, 0), (148, 72, 0.5, 'square', 0.15, 0)],
    'crack': [(2000, 400, 0.06, 'square', 0.15, 0), (300, 100, 0.12, 'triangle', 0.4, 0.03)],
    'unlock': seq([72, 76, 79, 84], 0.09),
    'clear': seq([72, 74, 76, 77, 79, 0, 84, 0, 79, 84], 0.11, vol=0.22),
    # the second batch of classics
    'boom': [(140, 35, 0.32, 'sawtooth', 0.4, 0), (90, 30, 0.3, 'triangle', 0.7, 0.01), (2200, 600, 0.05, 'square', 0.06, 0)],
    'squawk': [(1400, 900, 0.09, 'sawtooth', 0.14, 0), (1500, 1000, 0.12, 'sawtooth', 0.14, 0.11)],     # a gull
    'snap': [(3000, 500, 0.05, 'square', 0.15, 0), (200, 60, 0.2, 'triangle', 0.5, 0.03)],             # a rope breaking
    'creak': [(210, 180, 0.12, 'sawtooth', 0.1, 0), (190, 230, 0.1, 'sawtooth', 0.08, 0.1)],         # a plank about to give
    'clack': [(900, 500, 0.05, 'triangle', 0.8, 0), (1800, 900, 0.03, 'square', 0.15, 0), (300, 200, 0.08, 'triangle', 0.5, 0.01)],     # curling stones knocking
    'sweep': [(2600, 1500, 0.05, 'sawtooth', 0.07, 0), (1700, 2400, 0.05, 'sawtooth', 0.05, 0.05)],     # a broom on the ice
    'switch': [(90, 50, 0.25, 'triangle', 0.9, 0), (200, 1600, 0.3, 'square', 0.12, 0.05), (1600, 400, 0.2, 'square', 0.1, 0.35)],     # a troll switch
    'vine': [(330 + i * 60, 360 + i * 60, 0.05, 'triangle', 0.4, i * 0.04) for i in range(8)],       # growing up and up
}

# melody and bass in MIDI notes (0 = rest), one melody step per `step` seconds; the bass plays every
# other step, an octave up on the off-beat, changing note every four steps
SONGS = {
    'meadow': dict(mel=[72, 0, 76, 79, 81, 79, 76, 0, 74, 0, 77, 81, 79, 0, 0, 0, 72, 76, 79, 84, 83, 79, 76, 74, 72, 0, 74, 76, 72, 0, 0, 0], bass=[48, 48, 53, 53, 55, 55, 48, 48], step=0.2),
    'cave': dict(mel=[64, 0, 67, 0, 69, 0, 67, 64, 62, 0, 64, 0, 60, 0, 0, 0, 64, 0, 67, 0, 71, 0, 69, 67, 64, 0, 62, 0, 64, 0, 0, 0], bass=[40, 40, 43, 43, 45, 45, 40, 40], step=0.24),
    'dusk': dict(mel=[69, 72, 76, 72, 74, 77, 81, 77, 76, 79, 83, 79, 81, 0, 79, 0, 77, 76, 74, 72, 74, 76, 77, 79, 76, 0, 72, 0, 69, 0, 0, 0], bass=[45, 50, 52, 57, 50, 52, 45, 45], step=0.19),
    'night': dict(mel=[62, 0, 65, 69, 67, 0, 65, 62, 60, 0, 62, 65, 64, 0, 0, 0, 62, 0, 65, 69, 72, 0, 70, 69, 67, 65, 64, 62, 62, 0, 0, 0], bass=[38, 38, 46, 46, 41, 41, 45, 45], step=0.21),
    'snow': dict(mel=[76, 0, 79, 0, 83, 0, 81, 79, 76, 0, 74, 0, 72, 0, 0, 0, 74, 0, 76, 0, 79, 0, 81, 83, 84, 0, 83, 0, 79, 0, 0, 0], bass=[45, 45, 52, 52, 48, 48, 43, 43], step=0.22),
    # new for the campaign
    'map': dict(mel=[67, 0, 72, 0, 76, 74, 72, 0, 69, 0, 72, 0, 74, 0, 0, 0, 67, 0, 72, 0, 76, 77, 79, 0, 77, 76, 74, 72, 72, 0, 0, 0], bass=[48, 48, 53, 53, 50, 50, 55, 48], step=0.23),
    'boss': dict(mel=[57, 60, 64, 60, 57, 60, 65, 64, 57, 60, 64, 60, 56, 59, 64, 59, 57, 60, 64, 67, 69, 67, 64, 60, 62, 65, 69, 65, 64, 0, 64, 0], bass=[33, 33, 36, 32, 33, 33, 38, 40], step=0.14),
    # the last boss fights to Grieg's 'In the Hall of the Mountain King' (1875, public domain)
    'final': dict(mel=[59, 61, 62, 64, 66, 62, 66, 0, 65, 61, 65, 0, 64, 60, 64, 0, 59, 61, 62, 64, 66, 62, 66, 71, 69, 66, 62, 66, 69, 0, 0, 0], bass=[35, 35, 37, 36, 35, 35, 38, 42], step=0.12),
    # a Selbu star's few seconds of invincibility: quick, bright and bouncing
    'star': dict(mel=[72, 0, 72, 0, 72, 74, 0, 72, 0, 74, 72, 0, 76, 0, 76, 0, 76, 77, 0, 76, 0, 77, 76, 0, 79, 0, 79, 0, 81, 0, 79, 0], bass=[48, 48, 50, 50, 52, 52, 55, 53], step=0.09),
    # under the fjord: slow and rolling, in three
    'underwater': dict(mel=[64, 67, 71, 72, 71, 67, 64, 0, 62, 66, 69, 71, 69, 66, 62, 0, 60, 64, 67, 69, 67, 64, 60, 0, 62, 66, 69, 74, 72, 71, 67, 0], bass=[40, 40, 38, 38, 36, 36, 38, 43], step=0.26),
    # a troll switch's spell: sneaking about, round and round
    'switch': dict(mel=[60, 63, 66, 63, 60, 63, 66, 69, 68, 65, 62, 65, 68, 65, 62, 59, 60, 63, 66, 63, 60, 63, 66, 69, 72, 69, 66, 63, 60, 0, 60, 0], bass=[36, 36, 41, 41, 36, 36, 42, 36], step=0.11),
    # Soria Moria: grand and glad
    'gold': dict(mel=[67, 0, 72, 0, 74, 76, 79, 0, 77, 76, 74, 0, 76, 0, 72, 0, 69, 0, 74, 0, 76, 77, 81, 0, 79, 77, 76, 74, 72, 0, 0, 0], bass=[48, 52, 53, 48, 50, 53, 55, 48], step=0.2),
    'ending': dict(mel=[72, 0, 76, 0, 79, 0, 84, 0, 83, 79, 76, 79, 81, 0, 0, 0, 77, 0, 81, 0, 84, 0, 88, 0, 86, 84, 83, 81, 84, 0, 0, 0], bass=[48, 48, 45, 45, 41, 41, 43, 43], step=0.24),
}


def render_song(song):
    steps = len(song['mel'])
    step = song['step']
    t = Track(steps * step, loop=True)
    g = MASTER * MUSIC
    for i in range(steps):
        n = song['mel'][i]
        if n:
            t.tone(mtof(n), mtof(n), step * 0.9, 'square', 0.18, i * step, gain=g)
        if i % 2 == 0:
            b = song['bass'][(i // 4) % len(song['bass'])] + (12 if i % 4 == 2 else 0)
            t.tone(mtof(b), mtof(b), step * 1.6, 'triangle', 0.5, i * step, gain=g)
    return t


HURRY_SONGS = ('meadow', 'cave', 'dusk', 'night', 'snow', 'boss', 'final', 'underwater', 'gold')


def main():
    for name, tones in SFX.items():
        length = max(d + dur for _, _, dur, _, _, d in tones) + 0.05
        t = Track(length)
        for f1, f2, dur, kind, vol, delay in tones:
            t.tone(f1, f2, dur, kind, vol, delay)
        t.write(os.path.join(ROOT, 'assets', 'sfx', name + '.wav'))
    for name, song in SONGS.items():
        render_song(song).write(os.path.join(ROOT, 'assets', 'music', name + '.wav'))
    # the level songs again, faster, for when the clock says hurry
    for name in HURRY_SONGS:
        render_song(dict(SONGS[name], step=SONGS[name]['step'] * 0.78)).write(os.path.join(ROOT, 'assets', 'music', name + '_fast.wav'))
    print(f'Wrote {len(SFX)} sound effects and {len(SONGS) + len(HURRY_SONGS)} songs.')


if __name__ == '__main__':
    main()
