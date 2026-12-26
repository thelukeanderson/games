"""Synthesize the game's chiptune sound effects and music into WAV files.

    python tools/make_audio.py

Uses the same voices as the browser version (square, triangle and sawtooth tones with an
exponential pitch slide and fade), written offline with the standard library only.
Songs are short scores: a melody, chords and a style, which the band below (two leads, a pad, a
bass and drums) plays as one seamless loop. Output: assets/sfx, assets/music.
"""
import array
import math
import os
import random
import wave

RATE = 22050
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = 0.22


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
    'crunch': [(1100 - i * 160, 500, 0.04, 'sawtooth', 0.09, i * 0.035) for i in range(4)] + [(160, 90, 0.1, 'triangle', 0.5, 0)],     # a snowdrift giving way
    'unlock': seq([72, 76, 79, 84], 0.09),
    'clear': seq([72, 74, 76, 77, 79, 0, 84, 0, 79, 84], 0.11, vol=0.22),
    # the second batch of classics
    # the music blocks: the opening of In the Hall of the Mountain King
    **{f'note{i + 1}': [(mtof(n), mtof(n), 0.35, 'triangle', 0.55, 0), (mtof(n + 12), mtof(n + 12), 0.2, 'square', 0.08, 0)]
       for i, n in enumerate((62, 64, 65, 67, 69, 65, 69, 68))},
    'bleat': [(520 - i % 2 * 70, 480 - i % 2 * 70, 0.05, 'sawtooth', 0.22, i * 0.045) for i in range(8)],
    'boom': [(140, 35, 0.32, 'sawtooth', 0.4, 0), (90, 30, 0.3, 'triangle', 0.7, 0.01), (2200, 600, 0.05, 'square', 0.06, 0)],
    'squawk': [(1400, 900, 0.09, 'sawtooth', 0.14, 0), (1500, 1000, 0.12, 'sawtooth', 0.14, 0.11)],     # a gull
    'snap': [(3000, 500, 0.05, 'square', 0.15, 0), (200, 60, 0.2, 'triangle', 0.5, 0.03)],             # a rope breaking
    'creak': [(210, 180, 0.12, 'sawtooth', 0.1, 0), (190, 230, 0.1, 'sawtooth', 0.08, 0.1)],         # a plank about to give
    'clack': [(900, 500, 0.05, 'triangle', 0.8, 0), (1800, 900, 0.03, 'square', 0.15, 0), (300, 200, 0.08, 'triangle', 0.5, 0.01)],     # curling stones knocking
    'sweep': [(2600, 1500, 0.05, 'sawtooth', 0.07, 0), (1700, 2400, 0.05, 'sawtooth', 0.05, 0.05)],     # a broom on the ice
    'switch': [(90, 50, 0.25, 'triangle', 0.9, 0), (200, 1600, 0.3, 'square', 0.12, 0.05), (1600, 400, 0.2, 'square', 0.1, 0.35)],     # a troll switch
    'crackle': [(2600 - i * 170, 900, 0.03, 'sawtooth', 0.07, i * 0.07 + (i % 3) * 0.02) for i in range(12)],    # lightning on its way
    'thunder': [(95, 32, 0.9, 'sawtooth', 0.42, 0), (60, 26, 1.1, 'triangle', 0.9, 0.03), (3200, 300, 0.09, 'square', 0.14, 0)],
    'surprise': seq([67, 71, 74, 79, 83, 86], 0.055, vol=0.2),
    'hiss': [(3600 - i * 130, 2600, 0.07, 'sawtooth', 0.05, i * 0.05) for i in range(10)],       # a kettle boiling over
    'rumble': [(58, 40, 0.5, 'triangle', 0.8, 0), (74, 36, 0.45, 'sawtooth', 0.14, 0.05), (50, 34, 0.5, 'triangle', 0.7, 0.3)],  # an avalanche
    'ram': [(160, 420, 0.1, 'sawtooth', 0.22, 0), (90, 60, 0.16, 'triangle', 0.7, 0.04)],
    'shot': [(1700, 140, 0.07, 'square', 0.3, 0), (110, 45, 0.16, 'triangle', 0.8, 0)],        # the biathlon
    'ding': [(1760, 1760, 0.3, 'triangle', 0.4, 0), (2640, 2640, 0.2, 'triangle', 0.15, 0)],
    'glide': [(900, 500, 0.12, 'sawtooth', 0.045, 0), (1500, 700, 0.1, 'sawtooth', 0.03, 0.02)],
    'vine': [(330 + i * 60, 360 + i * 60, 0.05, 'triangle', 0.4, i * 0.04) for i in range(8)],       # growing up and up
}

# ---------- music ----------
# A song is eight bars (or four). `mel` is the melody, bars split by |: MIDI notes, . for a rest and
# - to hold the note before. `chords` has one or two (Dm/G) to a bar. `step` is the seconds one
# step takes, and `style` picks how the band plays.
STYLES = {
    #        kick        snare       hat         bass pattern (r root, f fifth, o octave)  pad   lead voice
    'folk':  ('x...x...', '..x...x.', '........', 'r.f.r.f.', 0.10, 'flute'),
    'walk':  ('x.......', '....x...', '..x...x.', 'r...f...', 0.11, 'flute'),
    'drive': ('x..x..x.', '..x...x.', 'x.x.x.x.', 'rrorrror', 0.07, 'pulse'),
    'march': ('x...x...', '..x...xx', '........', 'r.o.f.o.', 0.08, 'pulse'),
    'deep':  ('x.......', '........', '........', 'r.......', 0.17, 'flute'),
    'float': ('........', '........', '..x...x.', 'r..f..o.', 0.15, 'bell'),
    'stomp': ('x.x.x.x.', '....x...', '........', 'r.r.r.r.', 0.08, 'reed'),
    'works': ('x..x....', '....x..x', 'xxxxxxxx', 'r.ro..r.', 0.06, 'pulse'),
    'waltz': ('x.....', '..x.x.', '......', 'r.f.f.', 0.12, 'reed'),
    'sneak': ('x.......', '......x.', '..x...x.', 'r...f...', 0.07, 'pulse'),
}
SONGS = {
    'title': dict(style='folk', step=0.17, chords='G C/G G D Em/D C D G', mel=
                  '67 71 74 79 - 78 79 . | 76 . 72 76 74 - - . | 67 71 74 79 - 81 83 . | 81 78 74 76 74 - - . |'
                  '83 - 81 79 78 . 74 . | 76 - 79 - 84 83 81 79 | 78 . 74 78 81 79 78 76 | 79 - - - 74 . 79 .'),
    'map': dict(style='walk', step=0.21, chords='C F/G C G/C F/C Dm/F G C/G', mel=
                '67 . 72 . 76 74 72 . | 69 . 72 . 74 - - . | 67 . 72 . 76 77 79 . | 77 76 74 72 72 - - . |'
                '81 . 79 77 76 . 72 . | 77 . 76 74 72 . 69 . | 71 . 74 . 79 77 76 74 | 76 - 74 - 67 - - .'),
    # the realms
    'meadow': dict(style='folk', step=0.19, chords='C G C C F C Dm/G C', mel=
                   '72 . 76 79 81 79 76 . | 74 . 77 81 79 - - . | 72 76 79 84 83 79 76 74 | 72 . 74 76 72 - - . |'
                   '81 . 77 81 84 - 81 . | 79 . 76 79 84 - 79 . | 77 81 86 84 83 79 74 77 | 76 - 72 - 67 71 72 .'),
    'cave': dict(style='sneak', step=0.23, chords='Em C Em Em Em D C B', mel=
                 '64 . 67 . 69 . 67 64 | 62 . 64 . 60 - - . | 64 . 67 . 71 . 69 67 | 64 . 62 . 64 - - . |'
                 '71 . 72 . 71 . 67 64 | 69 . 71 . 69 . 66 62 | 67 . 64 . 60 . 64 67 | 66 - - . 71 - - .'),
    'dusk': dict(style='walk', step=0.18, chords='Am/Dm Em/Am Dm/G Am C F Dm/Em Am', mel=
                 '69 72 76 72 74 77 81 77 | 76 79 83 79 81 - 79 . | 77 76 74 72 74 76 77 79 | 76 . 72 . 69 - - . |'
                 '84 - 83 81 79 . 76 . | 81 - 79 77 76 . 72 . | 74 77 81 77 76 79 83 79 | 81 - - - . 76 72 69'),
    'night': dict(style='float', step=0.2, chords='Dm C Dm/Bb Dm Bb/F Gm/Bb Gm/F A/Dm', mel=
                  '62 . 65 69 67 . 65 62 | 60 . 62 65 64 - - . | 62 . 65 69 72 . 70 69 | 67 65 64 62 62 - - . |'
                  '74 - 72 70 69 . 65 . | 70 - 69 67 65 . 62 . | 67 69 70 74 72 . 69 . | 65 64 62 61 62 - - .'),
    'snow': dict(style='walk', step=0.21, chords='Em C G C Am Em F/G C', mel=
                 '76 . 79 . 83 . 81 79 | 76 . 74 . 72 - - . | 74 . 76 . 79 . 81 83 | 84 . 83 . 79 - - . |'
                 '81 . 84 . 88 . 86 84 | 83 . 79 . 76 - - . | 77 79 81 84 83 . 79 . | 76 . 74 . 72 - - .'),
    'gold': dict(style='march', step=0.2, chords='C F/C Dm G/C C/Am F/C Dm/G C', mel=
                 '67 . 72 . 74 76 79 . | 77 76 74 . 76 . 72 . | 69 . 74 . 76 77 81 . | 79 77 76 74 72 - - . |'
                 '84 - 83 . 81 . 79 . | 81 - 79 . 77 . 76 . | 74 76 77 79 81 83 84 86 | 88 - 84 - 79 - 84 .'),
    'deep': dict(style='deep', step=0.26, chords='Bm Bm G A Bm/G D/Bm G F#', mel=
                 '66 - - 69 74 - 73 - | 71 - - 66 69 - - . | 67 - - 71 74 - 78 - | 76 - 73 - 69 - - . |'
                 '78 - 76 - 74 - 73 71 | 74 - 73 - 71 - 69 66 | 67 - 71 - 74 - 76 78 | 73 - - - 70 - - .'),
    'storm': dict(style='drive', step=0.16, chords='Em G Am B C G Am/B Em', mel=
                  '64 64 71 . 69 67 66 64 | 67 67 74 . 72 71 69 67 | 69 69 76 . 74 72 71 69 | 71 - 75 - 78 - 75 71 |'
                  '76 - - 74 72 . 71 . | 74 - - 72 71 . 67 . | 72 71 69 67 66 69 72 75 | 76 - - - . . 71 .'),
    'moon': dict(style='float', step=0.23, chords='F C F Em Am Em F/G C', mel=
                 '72 . 76 . 83 - 81 . | 79 - - . 76 . 74 . | 72 . 76 . 84 - 83 . | 79 - - - . . . . |'
                 '81 . 84 . 88 - 86 . | 84 - 83 . 79 - - . | 77 . 81 . 84 . 83 79 | 76 - - - . . . .'),
    'work': dict(style='works', step=0.15, chords='Dm Dm Dm A/Dm Gm F/Dm Bb/Gm A', mel=
                 '62 . 62 65 . 62 68 . | 67 65 62 . 60 62 . . | 62 . 62 65 . 62 69 . | 68 67 65 62 61 62 . . |'
                 '74 . 72 . 70 69 67 . | 69 . 67 . 65 64 62 . | 70 70 . 69 69 . 67 67 | 69 . 57 . 69 73 76 .'),
    # the haunted stave church
    'church': dict(style='sneak', step=0.25, chords='Dm Dm Gm A Dm Bb Gm/A Dm', mel=
                   '62 . 69 . 68 - 65 . | 62 . 65 . 61 - - . | 67 . 70 . 69 . 67 65 | 64 . 61 . 57 - - . |'
                   '74 - 73 . 74 - 69 . | 70 - 69 . 65 - 62 . | 67 65 64 62 61 . 64 . | 62 - - - . . 50 .'),
    # under the fjord
    'underwater': dict(style='deep', step=0.25, chords='Em D C D/G Em D C B/Em', mel=
                       '64 67 71 72 71 67 64 . | 62 66 69 71 69 66 62 . | 60 64 67 69 67 64 60 . | 62 66 69 74 72 71 67 . |'
                       '76 74 71 67 71 74 76 . | 74 72 69 66 69 72 74 . | 72 71 67 64 67 71 72 . | 71 - 69 - 66 - 64 .'),
    # the giants, each with a fight of its own
    'boss_moose': dict(style='drive', step=0.14, chords='Am Am/E Am Dm/E Am Am F/Dm E', mel=
                       '57 60 64 60 57 60 65 64 | 57 60 64 60 56 59 64 59 | 57 60 64 67 69 67 64 60 | 62 65 69 65 64 . 64 . |'
                       '69 . 69 72 71 . 69 68 | 69 . 69 76 74 . 72 71 | 72 71 69 67 65 64 62 60 | 59 . 64 . 68 . 71 .'),
    'boss_mole': dict(style='works', step=0.145, chords='Cm Eb/Cm Cm G Ab/Eb Fm/Cm Fm/G Cm', mel=
                      '60 . 63 62 60 . 55 . | 58 . 60 . 63 62 60 . | 60 . 63 65 66 65 63 . | 62 . 58 . 55 . 59 . |'
                      '72 . 70 68 67 . 63 . | 68 . 67 65 63 . 60 . | 65 67 68 72 71 . 67 . | 72 . 67 . 60 . . .'),
    'boss_eagle': dict(style='drive', step=0.15, chords='Dm C Dm/F C Bb A Dm A', mel=
                       '74 - - 72 74 - 77 . | 76 - 72 . 69 - - . | 74 - - 76 77 - 81 . | 79 - 76 . 72 - - . |'
                       '82 - 81 79 77 . 74 . | 81 - 79 77 76 . 73 . | 74 77 81 86 84 81 77 74 | 73 . 76 . 81 - - .'),
    'boss_troll': dict(style='stomp', step=0.16, chords='Em Em Em D/Em Em B Em B', mel=
                       '52 . 52 . 55 . 58 57 | 52 . 52 . 50 . 47 . | 52 . 52 . 55 . 59 58 | 57 55 54 50 52 - - . |'
                       '64 . 67 . 70 69 67 64 | 63 . 66 . 69 67 66 63 | 64 67 71 70 69 67 66 64 | 59 . 63 . 66 . 71 .'),
    'boss_kraken': dict(style='stomp', step=0.17, chords='Dm Dm Bb A Dm Gm Bb/A Dm', mel=
                        '50 . 53 . 57 56 53 . | 50 . 53 . 57 60 58 57 | 58 . 57 55 53 . 50 . | 49 . 52 . 57 - - . |'
                        '62 - 61 62 65 . 62 . | 67 - 65 62 58 . 55 . | 58 60 62 65 64 61 57 52 | 50 . 57 . 62 - - .'),
    # a shanty, for a drowned sailor
    'boss_draug': dict(style='waltz', step=0.13, chords='Am G Am E Am G F/E Am', mel=
                       '69 - 69 72 71 69 | 67 - 71 74 - . | 69 - 69 72 71 69 | 68 - 71 76 - . |'
                       '76 - 76 77 76 74 | 74 - 71 67 - . | 69 72 76 74 71 68 | 69 - - 69 - .'),
    'boss_wolf': dict(style='drive', step=0.155, chords='F#m E D C# F#m A D/C# F#m', mel=
                      '66 - 73 - 78 - - 76 | 76 - 71 . 68 - - . | 69 - 74 - 78 - 76 74 | 73 - 77 - 80 - - . |'
                      '78 81 80 78 73 . 69 . | 76 . 73 . 69 - 71 73 | 74 73 71 69 68 71 73 77 | 78 - 73 - 66 - - .'),
    'boss_iron': dict(style='works', step=0.135, chords='Em Em C B Em G Am/B Em', mel=
                      '64 64 . 67 64 . 59 . | 64 64 . 67 71 . 70 . | 72 72 . 67 64 . 60 . | 59 63 66 . 71 . . . |'
                      '76 . 74 71 67 . 64 . | 74 . 71 67 62 . 67 . | 69 72 76 72 71 66 63 59 | 64 . 64 . 52 . . .'),
    # the last boss fights to Grieg's 'In the Hall of the Mountain King' (1875, public domain)
    'final': dict(style='stomp', step=0.13, chords='Bm C#/C Bm D F#m G#/G F#m A', mel=
                  '59 61 62 64 66 62 66 . | 65 61 65 . 64 60 64 . | 59 61 62 64 66 62 66 71 | 69 66 62 66 69 - - . |'
                  '66 68 69 71 73 69 73 . | 72 68 72 . 71 67 71 . | 66 68 69 71 73 69 73 78 | 76 73 69 73 76 - - .'),
    # the villages: a slow dance by the fire, a fast one for the hill, and a march on skis
    'village_curl': dict(style='waltz', step=0.2, chords='G C G D G C D G', mel=
                         '67 - 71 74 - 71 | 72 - 76 74 - . | 71 - 74 79 - 78 | 76 - 74 69 - . |'
                         '67 - 71 74 - 76 | 79 - 76 74 71 . | 72 76 74 71 69 66 | 67 - - - - .'),
    'village_jump': dict(style='folk', step=0.15, chords='D A D A/D D/A G/D Em/A D', mel=
                         '74 78 81 78 83 81 78 . | 76 79 83 79 85 83 81 . | 74 78 81 86 85 83 81 78 | 79 76 73 76 74 - - . |'
                         '86 . 85 83 81 . 78 . | 83 . 81 79 78 . 74 . | 76 78 79 83 81 79 78 76 | 74 . 78 . 74 - - .'),
    'village_race': dict(style='march', step=0.16, chords='A D A E/A D/Bm A D/A E/A', mel=
                         '69 . 73 . 76 . 73 69 | 71 . 74 . 78 - - . | 76 . 73 . 81 . 80 78 | 76 . 71 . 73 - - . |'
                         '78 . 78 76 74 . 71 . | 76 . 76 74 73 . 69 . | 74 73 71 74 73 71 69 73 | 71 . 68 . 69 - - .'),
    # a Selbu star's few seconds of invincibility: quick, bright and bouncing
    'star': dict(style='drive', step=0.1, chords='C C F/C G', mel=
                 '72 . 72 . 72 74 . 72 | . 74 72 . 76 . 76 . | 76 77 . 76 . 77 76 . | 79 . 79 . 81 . 79 .'),
    # a troll switch's spell: sneaking about, round and round
    'switch': dict(style='sneak', step=0.11, chords='Co Do Co Co', mel=
                   '60 63 66 63 60 63 66 69 | 68 65 62 65 68 65 62 59 | 60 63 66 63 60 63 66 69 | 72 69 66 63 60 . 60 .'),
    # on skis, in the mine cart, and with something terrible behind you
    'ski': dict(style='folk', step=0.135, chords='D G/D A D Bm G Em/A D', mel=
                '74 . 78 81 86 . 81 78 | 79 83 79 . 78 81 78 . | 76 . 73 76 81 . 79 76 | 78 . 81 . 86 - - . |'
                '83 . 78 83 86 85 83 . | 79 . 83 86 88 86 83 79 | 76 79 83 . 81 79 76 73 | 74 . 81 . 86 . . .'),
    'cart': dict(style='works', step=0.12, chords='Am Am F E Am C Dm/E Am', mel=
                 '69 . 69 72 . 69 76 . | 74 72 69 . 67 69 . . | 65 . 69 72 . 77 76 . | 71 . 68 . 64 . 68 71 |'
                 '81 . 76 81 . 76 84 . | 79 . 76 79 . 76 72 . | 74 77 81 77 76 80 83 80 | 81 . 76 . 69 . . .'),
    'chase': dict(style='drive', step=0.125, chords='Dm Dm Bb A Dm Gm Bb/A Dm', mel=
                  '62 62 69 62 70 62 69 62 | 62 62 69 62 72 70 69 65 | 70 70 74 70 77 74 70 69 | 69 . 73 . 76 . 79 . |'
                  '81 . 77 74 81 . 77 74 | 82 . 79 74 82 . 79 74 | 82 81 79 77 76 73 69 73 | 74 . 69 . 62 . . .'),
    'ending': dict(style='folk', step=0.23, chords='C Am F G/C C/G Am/Em F/G C', mel=
                   '72 . 76 . 79 . 84 . | 83 79 76 79 81 - - . | 77 . 81 . 84 . 88 . | 86 84 83 81 84 - - . |'
                   '88 - 86 84 83 . 79 . | 84 - 83 81 79 . 76 . | 77 79 81 84 83 81 79 83 | 84 - - - 79 . 84 .'),
}
NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def chord(name):
    """(root, (notes above it)) of a chord name: C, F#, Bb, Dm, or Co for diminished."""
    root, rest = NAMES[name[0]], name[1:]
    if rest[:1] in ('#', 'b') and rest:
        root += 1 if rest[0] == '#' else -1
        rest = rest[1:]
    return root % 12, {'': (0, 4, 7), 'm': (0, 3, 7), 'o': (0, 3, 6)}[rest]


def score(song):
    """The song as steps: the melody's (note, start, length) list, one chord per step, and how many
    steps there are to a bar."""
    bars = [b.split() for b in song['mel'].split('|')]
    chords = song['chords'].split()
    n = len(STYLES[song['style']][0])
    if len(bars) != len(chords) or any(len(b) != n for b in bars):
        raise ValueError(f'the tune needs {len(chords)} bars of {n} steps: {[len(b) for b in bars]}')
    notes, steps = [], [t for b in bars for t in b]
    for i, t in enumerate(steps):
        if t == '-':
            notes[-1][2] += 1
        elif t != '.':
            notes.append([int(t), i, 1])
    per = []
    for c in chords:
        two = c.split('/')
        per += [chord(two[j * len(two) // n]) for j in range(n)]
    return notes, per, n


class Band:
    """Plays a score into a looping track, one voice at a time."""

    def __init__(self, seconds):
        self.n = int(seconds * RATE)
        self.buf = [0.0] * self.n
        self.rand = random.Random(7)

    def note(self, midi, start, dur, vol, voice):
        """One sung note: an attack, a slow fade and a short release, with a little vibrato on
        long ones. The voice is a sum of sines, so it is soft at any pitch."""
        parts = {'flute': ((1, 1.0), (2, 0.35), (3, 0.12)), 'bell': ((1, 1.0), (2, 0.2), (4, 0.28), (6, 0.1)),
                 'reed': ((1, 0.8), (2, 0.55), (3, 0.5), (4, 0.25), (5, 0.2)), 'pulse': ((1, 0.9), (3, 0.42), (5, 0.24), (7, 0.12)),
                 'pad': ((1, 0.7), (2, 0.25)), 'bass': ((1, 1.0), (2, 0.5), (3, 0.18))}[voice]
        f = mtof(midi)
        w = 2 * math.pi * f / RATE
        n = int((dur + 0.05) * RATE)
        attack = 0.07 if voice == 'pad' else 0.008
        fade = {'bell': 5.0, 'pad': 0.6, 'bass': 3.2}.get(voice, 2.0)
        buf, size, j0 = self.buf, self.n, int(start * RATE)
        sin = math.sin
        step = int(0.004 * RATE)
        amp = last = 0.0
        ph = 0.0
        for i in range(n):
            if i % step == 0:           # the loudness and vibrato change every few milliseconds
                t = i / RATE
                last = amp
                amp = vol * min(1.0, t / attack) * math.exp(-fade * t) * min(1.0, max(0.0, (dur + 0.05 - t) / 0.05))
                bend = 1 + (0.004 * sin(2 * math.pi * 5.5 * t) if dur > 0.3 and t > 0.15 and voice not in ('bass', 'pad', 'bell') else 0)
            ph += w * bend
            a = last + (amp - last) * (i % step) / step
            v = 0.0
            for k, g in parts:
                v += g * sin(k * ph)
            buf[(j0 + i) % size] += v * a

    def drum(self, kind, start, vol):
        dur = {'kick': 0.16, 'snare': 0.12, 'hat': 0.035}[kind]
        j0, ph, last = int(start * RATE), 0.0, 0.0
        for i in range(int(dur * RATE)):
            t = i / RATE
            if kind == 'kick':
                ph += 2 * math.pi * (45 + 95 * math.exp(-t * 34)) / RATE
                v = math.sin(ph) * math.exp(-t * 16)
            else:
                white = self.rand.uniform(-1, 1)
                v = (white - last) * math.exp(-t * (26 if kind == 'snare' else 90))
                last = white
                if kind == 'snare':
                    v = v * 0.6 + 0.4 * math.sin(2 * math.pi * 185 * t) * math.exp(-t * 30)
            self.buf[(j0 + i) % self.n] += v * vol

    def wav(self, path):
        """Written at one loudness whatever the song, so none of them jumps out."""
        power = math.sqrt(sum(v * v for v in self.buf) / self.n) or 1
        k = min(0.024 / power, 0.5 / max(abs(v) for v in self.buf))
        t = Track(0)
        t.buf = [v * k for v in self.buf]
        t.write(path)


def render_song(song, quick=1.0):
    notes, chords, n = score(song)
    kick, snare, hat, bass, pad, voice = STYLES[song['style']]
    step = song['step'] * quick
    band = Band(len(chords) * step)
    for midi, i, long in notes:
        dur = step * long * 0.94
        band.note(midi, i * step, dur, 0.30, voice)
        band.note(midi, (i + 1.5) * step, dur * 0.8, 0.07, voice)           # an echo, off the beat
        # a second voice a chord note below, on the notes that are held
        if long > 1 or i % (n // 2) == 0:
            root, above = chords[i]
            under = next(m for m in range(midi - 3, midi - 12, -1) if (m - root) % 12 in above)
            band.note(under, i * step, dur, 0.13, voice)
    for i, (root, above) in enumerate(chords):
        j = i % n
        if j == 0 or chords[i] != chords[i - 1]:
            long = next((m for m in range(1, n - j) if chords[i + m] != chords[i]), n - j)
            for a in above:
                m = 48 + (root + a) % 12
                band.note(m if m >= 52 else m + 12, i * step, long * step, pad, 'pad')
        b = {'r': 0, 'f': above[2], 'o': 12}.get(bass[j])
        if b is not None:
            low = 36 + root if root < 8 else 24 + root
            band.note(low + b, i * step, step * 1.7, 0.36, 'bass')
        if kick[j] == 'x':
            band.drum('kick', i * step, 0.5)
        if snare[j] == 'x':
            band.drum('snare', i * step, 0.17)
        if hat[j] == 'x':
            band.drum('hat', i * step, 0.10)
    return band


BOSS_SONGS = ('boss_moose', 'boss_mole', 'boss_eagle', 'boss_troll', 'final', 'boss_kraken', 'boss_draug', 'boss_wolf', 'boss_iron')
HURRY_SONGS = ('meadow', 'cave', 'dusk', 'night', 'snow', 'gold', 'deep', 'storm', 'moon', 'work', 'church', 'underwater') + BOSS_SONGS


BEAT_SONGS = BOSS_SONGS + ('ski', 'cart', 'chase')


def render_beat(song):
    """A layer to play on top of a song, the same length to the sample: big drums and a racing
    arpeggio. The game fades it in when things get exciting."""
    notes, chords, n = score(song)
    step = song['step']
    band = Band(len(chords) * step)
    for i, (root, above) in enumerate(chords):
        j = i % n
        for half in (0, 1):
            note = 72 + (root + above[(i * 2 + half) % len(above)]) % 12
            band.note(note, (i + half / 2) * step, step * 0.4, 0.13, 'pulse')
            band.drum('hat', (i + half / 2) * step, 0.12)
        if j % 2 == 0:
            band.drum('kick', i * step, 0.6)
        if j % 4 == 2 or j == n - 1:
            band.drum('snare', i * step, 0.26)
    return band


def main():
    for name, tones in SFX.items():
        length = max(d + dur for _, _, dur, _, _, d in tones) + 0.05
        t = Track(length)
        for f1, f2, dur, kind, vol, delay in tones:
            t.tone(f1, f2, dur, kind, vol, delay)
        t.write(os.path.join(ROOT, 'assets', 'sfx', name + '.wav'))
    music = os.path.join(ROOT, 'assets', 'music')
    for name, song in SONGS.items():
        render_song(song).wav(os.path.join(music, name + '.wav'))
    # the level songs again, faster, for when the clock says hurry
    for name in HURRY_SONGS:
        render_song(SONGS[name], 0.78).wav(os.path.join(music, name + '_fast.wav'))
    for name in BEAT_SONGS:
        render_beat(SONGS[name]).wav(os.path.join(music, name + '_beat.wav'))
    print(f'Wrote {len(SFX)} sound effects and {len(SONGS) + len(HURRY_SONGS)} songs, {len(BEAT_SONGS)} of them with a layer to build with.')


if __name__ == '__main__':
    main()
