"""Lays out the four levels that are played another way (2-5, 5-5, 5-6 and 10-4) from short recipes,
because hills are easier to write as ups and downs than as rows of letters.

    python3 tools/make_runs.py        # writes levels/2-5.txt and the rest

A recipe is words: f6 flat, d4 down four, u3 up three, g4 a gap, r3 a step up of 3, l2 a step down,
with things set on the flat by a letter after a colon (f6:l a lemming in the middle of it) and gems
over anything with a * at its end.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP, LOW = 5, 12        # the highest and lowest rows the ground's surface may be on


def build(recipe, start_row, roof=0, ground='G'):
    cols = []                                   # each column: {row: tile}
    row = start_row

    def column(top, extra=None):
        c = {y: ground for y in range(top, 15)} if top is not None else {}
        for y in range(roof):
            c[y] = 'S'
        c.update(extra or {})
        cols.append(c)
    for word in recipe.split():
        m = re.fullmatch(r'([fdugrl])(\d+)(?::(\S+?))?(\*)?', word)
        if not m:
            raise ValueError(f'cannot read {word!r}')
        kind, n, thing, gems = m[1], int(m[2]), m[3], m[4]
        for i in range(n if kind in 'fdug' else 0):
            if kind == 'f':
                column(row)
                if gems and i % 2:
                    cols[-1][row - 3] = 'C'
            elif kind == 'd':
                column(row + 1, {row: '\\'})
                row += 1
                if gems:
                    cols[-1][row - 3] = 'C'
            elif kind == 'u':
                row -= 1
                column(row + 1, {row: '/'})
                if gems:
                    cols[-1][row - 2] = 'C'
            else:
                column(None)
                if gems:
                    lift = round(3.2 * (1 - ((i + 0.5) / n * 2 - 1) ** 2))
                    cols[-1][row - 3 - lift] = 'C'
        if kind == 'r':
            row -= n
        elif kind == 'l':
            row += n
        if not TOP <= row <= LOW + 1:
            raise ValueError(f'{word!r} takes the ground to row {row}')
        if thing and kind == 'f':
            at = len(cols) - n // 2 - 1
            for j, ch in enumerate(thing):
                if ch == 'y':
                    cols[at + j][roof] = 'y'
                elif ch in '?PMBL123':
                    cols[at + j][row - 4] = ch
                elif ch == '_':
                    cols[at + j][row] = '_'
                elif ch != '.':
                    cols[at + j][row - 1] = ch
        elif thing:                             # planks over a gap
            for j in range(n):
                if thing[j % len(thing)] == '_' and j % 4 == 0:
                    cols[len(cols) - n + j][row] = '_'
    return cols, row


def write(level_id, note, settings, recipe, start_row=13, roof=0, ground='G', checkpoint=None):
    """The checkpoint goes on the first low, flat ground after the middle, unless a column is named for it."""
    cols, row = build(recipe, start_row, roof, ground)
    down = []                                   # back to the bottom for the flag, in steps of two
    while row < 13:
        row += 1
        down += [row] * (3 if roof else 2)
    for r in down + [13] * 26:
        cols.append({**{y: 'S' for y in range(roof)}, **{y: ground for y in range(r, 15)}})
    flag = len(cols) - 13
    cols[flag][12] = 'S'
    mid = checkpoint or next(i for i in range(len(cols) // 2, len(cols)) if all(cols[i + d].get(13) == ground and 12 not in cols[i + d] for d in range(-2, 3)))
    head = {'name': level_id, **settings, 'start': 3, 'checkpoint': mid, 'flag': flag, 'hut': flag + 5}
    with open(os.path.join(ROOT, 'levels', level_id + '.txt'), 'w') as f:
        f.write(f'# {note} (laid out by tools/make_runs.py)\n')
        f.write(''.join(f'{k} = {v}\n' for k, v in head.items()) + '[map]\n')
        for y in range(15):
            f.write(''.join(c.get(y, '.') for c in cols) + '\n')


SKI = """f10 f6 u4 f8 d4 f8 u3 f6* d3 f10:l.l f4 u4 g5* f6 d4 f12:s f6 u5 f5 d3* g5* d2 f12:h.l f6 u3 f3 d3 u4 f3 d4 f8:P
 f10 u5 f4 g5* d3 f4 d2* f12:l.s f8 f12 u4 f4 d4* u5 g6* d3 f6 d2 f10:l.h.l f6 u6 f6 d3 g5* d3 f10:L f8 u4 g6* d2 f6 d2 f12:s.s f6 u5 f3 d5*
 f10 u3 g5* d2 f8 u4 f4 d5* f12 u6 g5* d2 f5 d4* f10:h.h f6 u3 f2 d3 u5 g6* d5 f12:s f8 u7 f5 d3* g5* d4* f14:l.l.l
 u4 f3 d4 u6 f4 d6* f10:P f6 u5 g6* d3 f4 u3 g5* d5* f12:h.s f6 u7 f8 d7* f14"""
AVALANCHE = """f10 f6 u4 f6 d4* f10:l u3 f3 d3 f6 u5 g5* d5 f10:h f6 u4 f3 d2 g4* d2 f8 u3 d3* u4 f3 d4 f8:P f10
 u5 g5* d3 f4 d2 f12:l.l u3 f4 d3 f4 u4 g5* d4 f10:s f6 u5 f3 d5* f6 u3 g5* d3 f10:l.h f6 u4 f3 d4* f8 f12
 u5 g6* d5 f8 u3 f2 d3 u3 f2 d3* f10:l.s.l u4 g5* d4 f8"""
CAVEIN = """f12 f6 r2 f5 g3* f6:l r2 f5 l3 f6:y g4* f8:s r2 f4 r2 f5* l4 f7:y g3 f5 g4:_* f6:P r3 f4 l3 f8:l.l
 f8 f10:y.y g4* f5 r2 f4 g3* f4 r2 f5 g8:_* f6 l2 f6:h l2 f8:y.y r3 f4 g3 f4 l3 f8:l
 f6 g4* f6 r2 f3 r2 f3 r2 f4* l4 f6:y g10:_* f7 l2 f8:y.y.y g4* f8:s r3 f5"""
CART = """f10 f8 g3* f10 d1 f6 g4* f8:l u3 f8* d3 f8 g3 f6 g4* f8:h f6 u4 f5 g4* f6 d4* f12:P f6 g4* f7 g3* f7 u2 g4* f6 d2 f10:s
 f12 u3 f4 d2 g4* f6 u3 f6 g5* f8:h f8 d4* f10 g3 f6 g3 f6 g4* f8:l.l u5 f4 d3 g4* f8 d2* f10:h f6 u3 g5* f6 d3* f10 g4* f8 f8:s.s u4 f3 d2 g4* d2 f8 g3 f5 g4* f5 g5* f10:h f6 u2 g3* f4 u2 g3* f4 d4* f12:P g4* f7
 f6:l.l u6 f4 d3 g4* f4 d3* f10 g3 f5 g3 f5 g3* f8:h f6 u3 g5* d3 f8 g5* f12"""


def main():
    write('5-5', 'on skis: a long run down through the hills', dict(theme='snow', time=300, skis='yes', lesson='9 skis'), SKI)
    write('5-6', 'on skis, with an avalanche behind', dict(theme='snow', time=240, skis='yes', chase='avalanche', chase_speed=2.7), AVALANCHE)
    write('2-5', 'the roof of the cave is coming down', dict(theme='cave', time=240, chase='cavein', chase_speed=1.75), CAVEIN, roof=3,
          checkpoint=141)       # on the hill before the wide gap: the only low ground after the middle is at the flag
    write('10-4', 'a runaway mine cart', dict(theme='work', time=240, cart='yes', lesson='7 cart'), CART.replace('d1 f6', 'f6'), roof=0)


if __name__ == '__main__':
    main()
