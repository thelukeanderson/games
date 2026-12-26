"""One run of the whole bot over some levels: play, look, and say what was found."""
import os
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

from . import dagsdash as D, expert, fuzz
from .feedback import NEAR

KITS = {'small': {}, 'big': {'size': 1}, 'snowball': {'size': 2}, 'cloak': {'size': 2, 'form': 'cloak'}, 'horns': {'size': 2, 'form': 'horns'},
        'mouse': {'size': 0, 'form': 'mouse'}, 'goat': {'goat': True}}
QUIET_SHARE, QUIET_COLUMNS = 0.1, 30        # careless tries that may still come to harm, and how long it must last
HOT_SHARE = 0.6         # of the careless tries that come near, how many must be hurt right there
PASSING = 60            # tries that must have been through a place before it is judged


def errands(lid):
    """What the expert is asked to do in a level: [(what, kit)]."""
    L = D.level_mod.load(lid)
    out = [('flag', k) for k in KITS]
    if L.boss:
        return out
    if L.checkpoint:
        out.append(('checkpoint', 'small'))
    if any(e[0] == 'mitten' for e in L.ents):
        out += [('mittens', 'small'), ('mittens', 'big')]
    if L.secret:
        out.append(('secret', 'small'))
    if L.warp:
        out.append(('tunnel', 'small'))
    return out


def solve(job):
    lid, what, kit = job
    start = dict(KITS[kit])
    if what == 'checkpoint':
        start['checkpoint'] = True
    got, log = expert.solve(lid, 'flag' if what == 'checkpoint' else what, **start)
    end = D.see_out(D.twin(got.w)) if got.ok else None
    return job, {'ok': got.ok, 'end': end, 'spans': got.spans, 'frames': got.w.frame, 'log': log, 'best': round(got.best_x / D.T), 'start': start}


def look(job):
    """The careless and the chaotic, along a run the expert found."""
    what, lid, start, spans, seed, tries = job
    if what == 'danger':
        return job, fuzz.danger(lid, spans, seed, tries, **start)
    return job, fuzz.chaos(lid, spans, seed, tries, guest=what == 'two', **start)


def monkeys(seed, length):
    os.environ['DAGSDASH_DATA'] = os.path.join(os.environ['DAGSDASH_DATA'], f'playbot-monkey-{os.getpid()}')
    from . import monkey
    return monkey.play(seed, length)


class Sweep:
    """Everything one run saw."""

    def __init__(self, levels):
        self.levels, self.solved, self.danger, self.mishaps, self.frames = levels, {}, {}, [], 0
        self.monkey, self.screens, self.monkey_frames = [], Counter(), 0


def run(levels, workers=None, tries=25, monkey_minutes=16, say=print):
    s = Sweep(levels)
    with ProcessPoolExecutor(workers or max(1, (os.cpu_count() or 2) - 2)) as pool:
        apes = [pool.submit(monkeys, n, monkey_minutes * 3600 // 4) for n in range(4 if monkey_minutes else 0)]
        for (lid, what, kit), got in pool.map(solve, [(lid, *e) for lid in levels for e in errands(lid)]):
            s.solved[lid, what, kit] = got
        say('the expert is done')
        jobs = []
        for lid in levels:
            for kit, start in KITS.items():
                got = s.solved[lid, 'flag', kit]
                if kit == 'small':
                    jobs.append(('danger', lid, start, got['spans'], 0, 24))
                jobs.append(('one', lid, start, got['spans'], 0, tries))
                if kit in ('small', 'big', 'snowball'):
                    jobs.append(('two', lid, start, got['spans'], 0, tries))
        for job, got in pool.map(look, jobs):
            if job[0] == 'danger':
                s.danger[job[1]] = got
            else:
                s.mishaps += got[0]
                s.frames += got[1]
        say('the careless and the chaotic are done')
        for a in apes:
            out, seen, n = a.result()
            s.monkey += out
            s.screens += seen
            s.monkey_frames += n
    return s


# ---------------------------------------------------------------- what it means
def comment(kind, type, level, column, weight, title, what, suggestion, who, **more):
    return dict(kind=kind, type=type, level=level, column=column, weight=weight, title=title, what=what, suggestion=suggestion, who=who, **more)


def expert_says(s):
    out = []
    for lid in s.levels:
        def got(what, kit='small'):
            return s.solved.get((lid, what, kit))
        ways = {k: got('flag', k) for k in KITS}
        for what, name in (('flag', 'the goal'), ('checkpoint', 'the goal from the checkpoint'), ('secret', 'the secret flag'), ('tunnel', 'the troll tunnel')):
            g = got(what)
            if g and not g['ok'] and (what != 'flag' or not any(w['ok'] for w in ways.values())):
                out.append(comment('no-way-' + what, 'bug', lid, g['best'], 100 if what == 'flag' else 80, f'No way found to {name}',
                                   f"The expert never got to {name}; the furthest it came was column {g['best']}.",
                                   'Try it by hand first: the bot may be missing a trick. If nobody can, the level needs a way.', 'the expert', replay=g))
            elif g and g['ok'] and g['end'] is None:
                out.append(comment('no-end', 'bug', lid, 0, 100, 'The level does not end after the goal', f'{name} was reached, but the level never finished.', 'Look at the end of the level.', 'the expert', replay=g))
        cannot = [k for k, w in ways.items() if not w['ok']]
        if cannot and len(cannot) < len(ways):
            g = ways[cannot[0]]
            out.append(comment('kit', 'too hard', lid, g['best'], 60, f"No way found to the goal as {', '.join(cannot)}",
                               f"The expert finishes with other power-ups, but not with these. Furthest: column {g['best']}.", 'Check that nobody can be stuck here with what they carry.', 'the expert', replay=g))
        log = {k: dict((n, ok) for n, _, ok in got('mittens', k)['log']) for k in ('small', 'big') if got('mittens', k)}
        for name in sorted({n for one in log.values() for n in one if n.startswith('mitten')}):
            if log['small'].get(name, False):
                continue
            idx = int(name.split()[1]) - 1
            spots = [(x, y) for kind, x, y in D.level_mod.load(lid).ents if kind == 'mitten']
            col = spots[idx][0] if idx < len(spots) else 0
            if log['big'].get(name):
                out.append(comment('mitten-power', 'observation', lid, col, 25, f'{name.capitalize()} was only reached when Dag is big',
                                   'The expert got it starting big, and found no way starting small (it did not think of fetching a power-up first).',
                                   'Fine if it is meant as a reward for keeping a power-up. If so, a power-up box should be close by.', 'the expert, small and big'))
            else:
                out.append(comment('mitten-none', 'too hard', lid, col, 70, f'{name.capitalize()} was never reached', 'Neither small nor big did the expert find a way to it.',
                                   'Try it by hand. It may need a trick the bot does not know (a shell, a power-up).', 'the expert, small and big'))
    return out


def stretches(places):
    """[(first column, last column)] of the long parts where the careless come to no harm."""
    out, here = [], None
    calm = [sum(p[2] for p in places[max(0, i - 1):i + 2]) / len(places[max(0, i - 1):i + 2]) for i in range(len(places))]
    for (area, col, *_), share in zip(places + [('end', 0)], calm + [1]):
        if area == 'main' and share <= QUIET_SHARE:
            here = (min(here[0], col), max(here[1], col)) if here else (col, col)
        else:
            if here and here[1] - here[0] >= QUIET_COLUMNS:
                out.append(here)
            here = None
    return out


def hot_spots(places):
    """[(column, share hurt there of those who came by, why, frame)] where most careless players come to grief."""
    hits, why = Counter(), defaultdict(Counter)
    for area, _, _, where, _ in places:
        if area == 'main':
            for (col, cause), n in where.items():
                hits[col] += n
                why[col][cause] += n
    out = []
    while hits:
        col = max(hits, key=lambda c: (sum(hits[c + d] for d in range(-2, 3)), -c))
        near = [c for c in range(col - 2, col + 3) if hits[c]]
        n = sum(hits[c] for c in near)
        # whoever started a little before it came by, unless they were stopped before they got there
        by = [p for p in places if p[0] == 'main' and 0 <= (col - p[1]) <= 16]
        came = sum(24 for _ in by) - sum(k for p in by for (c, _), k in p[3].items() if c < col - 2)
        if came >= PASSING and n / came >= HOT_SHARE:
            cause = sum((why[c] for c in near), Counter()).most_common(1)[0][0]
            out.append((col, min(1.0, n / came), cause, min(by, key=lambda p: abs(col - 6 - p[1]))[4]))
        for c in range(col - NEAR, col + NEAR + 1):
            hits.pop(c, None)
    return out


def average(places):
    return sum(p[2] for p in places) / max(1, len(places))


def careless_say(s):
    out = []
    for lid, places in s.danger.items():
        L = D.level_mod.load(lid)
        goal, run = L.arena if L.boss else L.flag, s.solved[lid, 'flag', 'small']
        for a, b in stretches(places):
            at = next(p[4] for p in places if p[1] >= a)
            out.append(comment('quiet', 'too easy', lid, (a + b) // 2, min(60, 20 + (b - a) // 2), f'Nothing much threatens Dag from column {a} to {b}',
                               f'{b - a} columns ({100 * (b - a) // goal}% of the way) where about one careless player in ten, or fewer, comes to harm.' + (' It runs up to the flag.' if b > goal - 12 else ''),
                               'A breather is good after a hard part. If it is longer than that, one or two enemies or a gap would keep it awake.', 'the careless player, small', replay=run, frame=at + 60))
        for col, share, cause, at in hot_spots(places):
            out.append(comment('hot', 'possibly too hard', lid, col, round(30 + 40 * share), f'A spot that catches people out, at column {col}',
                               f"{100 * share:.0f}% of the careless players who came by were stopped here, mostly {'by falling' if cause == 'fell' else 'by an enemy or hazard'}. The expert passes unhurt.",
                               'See if it can be read in time by a first-timer; the human-like players (the next step of the plan) will say how hard it really is.', 'the careless player, small', replay=run, frame=at + 60))
    order = [lid for lid in s.levels if lid in s.danger and lid[-1].isdigit()]
    for a, b in zip(order, order[1:]):
        x, y = average(s.danger[a]), average(s.danger[b])
        if y > x + .2 or y < x - .12:
            up = y > x
            out.append(comment('curve', 'observation', b, 0, 45, f"{b} is a {'big step up' if up else 'step down'} from {a}",
                               f'A careless player comes to harm in {100 * x:.0f}% of the moments tried in {a}, and in {100 * y:.0f}% in {b}.',
                               'Expected after a first level; a gentler step would need fewer threats early in the harder one.' if up else 'Consider swapping them, or giving the later one more to do.', 'the careless player, small'))
    return out


def chaotic_say(s):
    out = []
    for m in s.mishaps:
        same = next((c for c in out if c['kind'] == m.kind and c['level'] == m.level and abs(c['column'] - m.column) <= NEAR), None)
        if same:
            same['times'] += 1
            continue
        two = m.hers is not None
        out.append(comment(m.kind, 'bug', m.level, m.column, 95 if m.kind in ('crash', 'dead-end', 'no-end') else 75, m.text[0].upper() + m.text[1:], '',
                           'Replay it to see it happen.', 'random buttons, two players' if two else 'random buttons', area=m.area, times=1,
                           replay={'start': m.start, 'spans': m.spans, 'hers': m.hers}, frame=sum(n for _, n in m.spans)))
    for c in out:
        c['what'] = f"{c['title']}. Seen {c['times']} time{'s' * (c['times'] > 1)} in {s.frames // 3600} minutes of random play."
    for kind, text, screen, seed, n, f in s.monkey:
        if not any(c['kind'] == 'menu-' + kind and c['level'] == screen and text in c['what'] for c in out):
            out.append(comment('menu-' + kind, 'bug', screen, 0, 95 if kind == 'crash' else 60, f"{screen}: {'a crash' if kind == 'crash' else 'no way off the screen'}",
                               f'{text}. After {f} frames of round {n}, seed {seed}.', f'See it again: python3 -m playbot monkey {seed} {n}', 'random keys through the whole game'))
    return out


BAR = 2                 # rows at the top of the screen that the score bar covers
THINGS = {'P': 'a power-up box', '?': 'a gem box', 'M': 'a brick full of gems', 'L': 'an extra-life box', 'N': 'a star brick', 'C': 'a gem', '*': 'a mitten',
          '1': 'a box with the cloak', '2': 'a box with the horns', '3': "a box with the trolls' brew"}


def map_says(levels):
    """What can be told from the map alone."""
    out = []
    for lid in levels:
        L = D.level_mod.load(lid)
        if L.storeys:
            continue
        up = [(x, c) for y in range(BAR) for x, c in enumerate(L.rows[y]) if c in THINGS] + [(x, '*') for kind, x, y in L.ents if kind == 'mitten' and y < BAR]
        for x, c in sorted(up):
            out.append(comment('behind-bar', 'observation', lid, x, 50, f'{THINGS[c].capitalize()} is hidden behind the score bar', f'It is in one of the top {BAR} rows of the map, where the score bar is drawn over it.',
                               'Move it down a row or two, or fade the bar while Dag is high up. If it is meant as a secret, a hint (a gem trail) would help.', 'anyone'))
    return out


def findings(s):
    return map_says(s.levels) + expert_says(s) + careless_say(s) + chaotic_say(s)


def summary(s, commit):
    """The top of the file: what was played, and a line for each level."""
    out = [f'Played commit {commit}: ' + ', '.join(s.levels) + f". Random play: {s.frames // 3600} minutes on the levels and {s.monkey_frames // 3600} minutes in the whole game "
           f'({len(s.screens)} different screens).', '', '| Level | Fastest clear | Mittens (small) | Careless players harmed |', '|---|---|---|---|']
    for lid in s.levels:
        f, m = s.solved[lid, 'flag', 'small'], s.solved.get((lid, 'mittens', 'small'))
        got = [ok for n, _, ok in m['log'] if n.startswith('mitten')] if m else []
        out.append(f"| {lid} | {f['frames'] / 60:.0f} s{'' if f['ok'] else ' (not finished)'} | {f'{sum(got)} of {len(got)}' if m else '-'} | {100 * average(s.danger[lid]):.0f}% |")
    return '\n'.join(out + ['', '"Careless" is someone who only runs forward and jumps at random, tried from every half second of the expert\'s run for two seconds each. It compares places; it is not a clear rate.'])
