"""One run of the whole bot over some levels: play, look, and say what was found."""
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from . import checks, dagsdash as D, expert, fuzz, people
from .feedback import NEAR

KITS = {'small': {}, 'big': {'size': 1}, 'snowball': {'size': 2}, 'cloak': {'size': 2, 'form': 'cloak'}, 'horns': {'size': 2, 'form': 'horns'},
        'mouse': {'size': 0, 'form': 'mouse'}, 'goat': {'goat': True}}
QUIET_SHARE, QUIET_COLUMNS = 0.12, 30       # careless tries that may still come to harm, and how long it must last
HOT_SHARE = 0.6         # of the careless tries that come near, how many must be hurt right there
PASSING = 200           # tries that must have been through a place before it is judged
PLAYERS = {'skilled': 12, 'regular': 24, 'beginner': 24, 'child': 12}      # at every level. Places are judged by the two in the middle
DEADLY = {'regular': .2, 'beginner': .33}       # of those who come by, how many must die right there
CAME, DIED = 20, 5      # tries that must have come by, and died there, before that is judged
STAIRS = 1.5            # tries more to finish a level than the one before it, that make it a big step up
SEEDS, TRIES = 4, 24     # careless tries from each place: enough that another seed would say the same
ENDS = {'secret': 'secret', 'tunnel': 'warp'}       # how a level should end; anything else is 'cleared'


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
    broken = []
    got, log = expert.solve(lid, 'flag' if what == 'checkpoint' else what, mishaps=broken, **start)
    end, spans = None, got.spans
    if got.ok:
        w, spans = D.twin(got.w), spans + [[0, 3000]]
        try:
            end = D.see_out(w)
        except Exception as e:
            broken.append(checks.mishap(e, w, spans))
    return job, {'ok': got.ok, 'end': end, 'spans': got.spans, 'to_the_end': spans, 'frames': got.w.frame, 'log': log, 'best': D.column(got.w),
                 'start': start, 'mishaps': few(broken)}


def few(mishaps, most=20):
    """One of each: the search meets the same crash a thousand times."""
    return list({(m.kind, m.sig, m.column): m for m in mishaps}.values())[:most]


def look(job):
    """The careless and the chaotic, along a run the expert found."""
    what, lid, start, spans, seed, tries = job
    if what == 'danger':
        broken = []
        return job, (fuzz.danger(lid, spans, seed, tries, broken, **start), few(broken))
    return job, fuzz.chaos(lid, spans, seed, tries, guest=what == 'two', **start)


def person(job):
    lid, type, seed = job
    broken = []
    return job, people.session(lid, type, seed, mishaps=broken), broken


def monkeys(seed, length):
    os.environ['DAGSDASH_DATA'] = os.path.join(os.environ['DAGSDASH_DATA'], f'playbot-monkey-{os.getpid()}')
    from . import monkey
    return monkey.play(seed, length)


class Sweep:
    """Everything one run saw."""

    def __init__(self, levels):
        self.levels, self.solved, self.danger, self.mishaps, self.frames = levels, {}, {}, [], 0
        self.people = {}        # (level, type) -> [the tries of each player]
        self.monkey, self.screens, self.monkey_frames = [], Counter(), 0


def run(levels, workers=None, tries=25, monkey_minutes=16, players=PLAYERS, say=print):
    s = Sweep(levels)
    with ProcessPoolExecutor(workers or max(1, (os.cpu_count() or 2) - 2)) as pool:
        apes = [pool.submit(monkeys, n, monkey_minutes * 3600 // 4) for n in range(4 if monkey_minutes else 0)]
        for (lid, what, kit), got in pool.map(solve, [(lid, *e) for lid in levels for e in errands(lid)]):
            s.solved[lid, what, kit] = got
            s.mishaps += got['mishaps']
        say('the expert is done')
        jobs = []
        for lid in levels:
            for kit, start in KITS.items():
                got = s.solved[lid, 'flag', kit]
                if kit == 'small':
                    jobs += [('danger', lid, start, got['spans'], seed, TRIES) for seed in range(SEEDS)]
                jobs.append(('one', lid, start, got['spans'], 0, tries))
                if kit in ('small', 'big', 'snowball'):
                    jobs.append(('two', lid, start, got['spans'], 0, tries))
        crowd = [pool.submit(person, (lid, type, n)) for type, many in players.items() for n in range(many) for lid in levels]
        seen_by = {}
        for job, got in pool.map(look, jobs):
            if job[0] == 'danger':
                seen_by.setdefault(job[1], []).append(got[0])
                s.mishaps += got[1]
            else:
                s.mishaps += got[0]
                s.frames += got[1]
        s.danger = {lid: fuzz.pooled(runs) for lid, runs in seen_by.items()}
        say('the careless and the chaotic are done')
        for c in crowd:
            (lid, type, _), got, broken = c.result()
            s.people.setdefault((lid, type), []).append(got)
            s.mishaps += broken
        say('the human-like players are done')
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
        wrong = [(what, k, g) for (at, what, k), g in s.solved.items() if at == lid and g['ok'] and g['end'] != ENDS.get(what, 'cleared') and not g['mishaps']]
        if wrong:
            what, _, g = wrong[0]
            out.append(comment('no-end', 'bug', lid, 0, 100, 'The level does not end as it should after the goal',
                               f"It ended as {g['end'] or 'nothing at all'}, not {ENDS.get(what, 'cleared')} ({', '.join(sorted({f'{a}, {b}' for a, b, _ in wrong}))}).",
                               'Look at the end of the level.', 'the expert', replay=dict(g, spans=g['to_the_end'])))
        tours = [got('mittens', k)['log'] for k in ('small', 'big') if got('mittens', k)]
        for name in (n for n, *_ in (tours[0] if tours else ()) if n[:6] != 'mitten' and n != 'flag'):
            if not any(ok for log in tours for n, _, ok in log if n == name):
                out.append(comment('no-way-in', 'bug', lid, 0, 80, f'No way found: {name}', 'The bonus room or sky garden could not be got into or out of, so the mittens after it were not tried.',
                                   'Try it by hand first: the bot may be missing a trick.', 'the expert, small and big', sig=name.replace(' ', '-')))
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
    calm = [average(places[max(0, i - 2):i + 3]) for i in range(len(places))] + [1]
    for p, share in zip(places + [None], calm):
        if p and p.area == 'main' and share <= QUIET_SHARE:
            here = (min(here[0], p.column), max(here[1], p.column)) if here else (p.column, p.column)
        else:
            if here and here[1] - here[0] >= QUIET_COLUMNS:
                out.append(here)
            here = None
    return out


def hot_spots(places, way=1):
    """[(column, share hurt there of those who came by, why, a Place to see it from, the buttons)] where most
    careless players come to grief. way is -1 in a level that runs to the left."""
    places = [p for p in places if p.area == 'main']
    hits = Counter()
    for p in places:
        for (col, _), n in p.harmed.items():
            hits[col] += n
    out = []
    while hits:
        col = max(hits, key=lambda c: (sum(hits.get(c + d, 0) for d in range(-2, 3)), -c))
        # those who started a little before it came by, unless they were stopped before they got there
        by = [p for p in places if 0 <= (col - p.column) * way <= 16]
        came = sum(p.tries - sum(n for (c, _), n in p.harmed.items() if (col - c) * way > 2) for p in by)
        here = Counter()
        for p in by:
            here.update({at: n for at, n in p.harmed.items() if abs(at[0] - col) <= 2})
        if came >= PASSING and sum(here.values()) / came >= HOT_SHARE:
            why = Counter()
            for (_, cause), n in here.items():
                why[cause] += n
            cause = why.most_common(1)[0][0]
            # to show it: from as far back as anyone who was caught this way
            p, at = next((p, at) for p in sorted(by, key=lambda p: (p.column - col) * way) for at in p.how if abs(at[0] - col) <= 2 and at[1] == cause)
            out.append((col, sum(here.values()) / came, cause, p, p.how[at]))
        for c in range(col - NEAR, col + NEAR + 1):
            hits.pop(c, None)
    return out


def average(places):
    return sum(p.share for p in places) / max(1, len(places))


def before(lid):
    """The level that comes before this one in its world, or None."""
    for levels in D.WORLDS.values():
        order = [n for n in levels if n[-1].isdigit()]
        if lid in order[1:]:
            return order[order.index(lid) - 1]
    return None


def careless_say(s):
    out = []
    for lid, places in s.danger.items():
        L = D.level_mod.load(lid)
        goal, run = L.arena if L.boss else L.flag, s.solved[lid, 'flag', 'small']
        dead = [t.column for (n, _), crowd in s.people.items() if n == lid for tries in crowd for t in tries if t.end == 'died']
        for a, b in stretches(places):
            at = next(p.frame for p in places if p.column >= a)
            out.append(comment('quiet', 'too easy', lid, (a + b) // 2, min(60, 20 + (b - a) // 2), f'Nothing much threatens Dag from column {a} to {b}',
                               f'{b - a} columns ({100 * (b - a) // goal}% of the way) where about one careless player in ten, or fewer, comes to harm.' + (' It runs up to the flag.' if b > goal - 12 else '')
                               + (f' Of all the deaths of the human-like players in this level, {sum(a <= c <= b for c in dead)} of {len(dead)} were here.' if dead else ''),
                               'A breather is good after a hard part. If it is longer than that, one or two enemies or a gap would keep it awake.', 'the careless player, small', replay=run, frame=at + 60))
    return out


def came_by(crowd, lid, col):
    """(tries that came by this column, those that ended in death there)."""
    L = D.level_mod.load(lid)
    way, came, died = -1 if L.backwards else 1, 0, []
    for t in (t for tries in crowd for t in tries):
        begun = L.checkpoint if t.start.get('checkpoint') else L.start
        if (col - begun) * way >= 0 and (t.end == 'cleared' or (t.column - col) * way >= -2):
            came += 1
            if t.end == 'died' and abs(t.column - col) <= 2:
                died.append(t)
    return came, died


def deadly(s, lid):
    """[(column, {type: (came by, the tries that died there)}, the best kind of player it is too much for)]: where many regular players or beginners die."""
    seen = {type: s.people.get((lid, type), []) for type in people.TYPES}
    left = Counter(t.column for type in DEADLY for tries in seen[type] for t in tries if t.end == 'died')
    out = []
    while left:
        col = max(left, key=lambda c: (sum(left.get(c + d, 0) * (9 - abs(d)) for d in range(-2, 3)), -c))     # the middle of it
        by = {type: came_by(crowd, lid, col) for type, crowd in seen.items()}
        bad = [type for type, share in DEADLY.items() if by[type][0] >= CAME and len(by[type][1]) >= max(DIED, share * by[type][0])]
        if bad:
            out.append((col, by, bad[0]))
        for c in range(col - NEAR, col + NEAR + 1):
            left.pop(c, None)
    return out


def fares(crowd):
    """How a kind of player got on with a level: (cleared at the first try, cleared at all, tries each on average)."""
    n = max(1, len(crowd))
    return sum(c[0].end == 'cleared' for c in crowd) / n, sum(c[-1].end == 'cleared' for c in crowd) / n, sum(map(len, crowd)) / n


def people_say(s):
    out = []
    for lid in s.levels:
        spots = {col: share for col, share, *_ in hot_spots(s.danger.get(lid, []), -1 if D.level_mod.load(lid).backwards else 1)}
        for col, by, worst in deadly(s, lid):
            part = {type: len(died) / max(1, came) for type, (came, died) in by.items()}
            why = Counter(t.why for _, died in by.values() for t in died).most_common(1)[0][0]
            t = next((t for t in by[worst][1] if t.why == why), by[worst][1][0])
            also = next((f' (Of the careless players, {100 * share:.0f}%.)' for c, share in spots.items() if abs(c - col) <= NEAR), '')
            out.append(comment('hot', 'too hard' if worst == 'regular' else 'hard for beginners', lid, col, round(35 + 45 * max(part['regular'], .7 * part['beginner'])),
                               f"{'Regular players' if worst == 'regular' else 'Beginners'} often die at column {col}",
                               'Of the tries that came by, these ended here: ' + ', '.join(f'{type} {len(died)} of {came}' for type, (came, died) in by.items() if came)
                               + f". Mostly {'by falling' if why == 'fell' else 'by an enemy or hazard'}.{also} The pictures show a {worst} player.",
                               'Look at what comes just before it: more room to stop, or a gentler version of the same thing earlier on, helps beginners without making it dull.', 'the human-like players',
                               replay={'start': t.start, 'spans': t.spans}, frame=t.frames))
        _, done, tries = fares(s.people.get((lid, 'beginner'), []))
        if s.people.get((lid, 'beginner')) and done < .67:
            out.append(comment('unfinished', 'too hard', lid, 0, round(80 - 30 * done), 'Many beginners do not finish this level',
                               f"{100 * done:.0f}% of the beginners finished it within {people.TRIES} tries; of the regular players {100 * fares(s.people[lid, 'regular'])[1]:.0f}%.",
                               'In a first world most beginners should get through. Ease the worst spots listed for this level first. How clumsy a beginner is, is a guess: a playtest with a real one would settle it.', 'the human-like players'))
        firsts = [c[0] for type in ('beginner', 'child') for c in s.people.get((lid, type), [])]
        if firsts and sum(t.end == 'cleared' and not t.hurts for t in firsts) >= .9 * len(firsts):
            out.append(comment('no-trouble', 'too easy', lid, 0, 50, 'Beginners and children walk through this level', 'Nine in ten or more finish it at the first try without being hurt once.',
                               'Fine for a very first level; later on it needs something to overcome.', 'the human-like players'))
        lost = Counter(t.column // 4 for type in ('skilled', 'regular') for tries in s.people.get((lid, type), []) for t in tries if t.end == 'gave up')
        if lost and lost.most_common(1)[0][1] >= 3:
            at, n = lost.most_common(1)[0]
            out.append(comment('stuck', 'observation', lid, at * 4 + 2, 35, f'Players get stuck around column {at * 4 + 2}', f'{n} tries of skilled and regular players ended here, half a minute without getting any further.',
                               'Look whether the way on is easy to see. It may also be the bot that is slow on the uptake: try it by hand first.', 'the human-like players'))
    for a, b in ((before(lid), lid) for lid in s.levels):
        both = [[s.people.get((lid, type)) for type in ('regular', 'beginner')] for lid in (a, b)]
        if not all(crowd for two in both for crowd in two):
            continue            # nothing to compare it with
        x, y = (sum(fares(crowd)[2] for crowd in two) / 2 for two in both)
        if abs(y - x) >= STAIRS:
            up = y > x
            out.append(comment('curve', 'observation', b, 0, 45, f"{b} is a {'big step up' if up else 'step down'} from {a}",
                               f'Regular players and beginners need {x:.1f} tries on average for {a}, and {y:.1f} for {b}.',
                               'A gentler step would need fewer threats early in the harder one.' if up else 'Consider swapping them, or giving the later one more to do.', 'the human-like players'))
    return out


def chaotic_say(s):
    out = []
    for m in s.mishaps:
        same = next((c for c in out if (c['kind'], c['level'], c['sig']) == (m.kind, m.level, m.sig) and abs(c['column'] - m.column) <= NEAR), None)
        if same:
            same['times'] += 1
            continue
        out.append(comment(m.kind, 'bug', m.level, m.column, 95 if m.kind in ('crash', 'dead-end', 'no-end') else 75, m.text[0].upper() + m.text[1:], '',
                           'Replay it to see it happen.', 'any of the players' if m.hers is None else 'random buttons, two players', area=m.area, times=1, sig=m.sig,
                           replay={'start': m.start, 'spans': m.spans, 'hers': m.hers}, frame=sum(n for _, n in m.spans)))
    for c in out:
        c['what'] = f"{c['title']}. Seen {c['times']} time{'s' * (c['times'] > 1)}, with {s.frames // 3600} minutes of random play."
    for kind, text, sig, screen, seed, n, f in s.monkey:
        if not any((c['kind'], c['level'], c['sig']) == ('menu-' + kind, screen, sig) for c in out):
            out.append(comment('menu-' + kind, 'bug', screen, 0, 95 if kind == 'crash' else 60, f"{screen}: {'a crash' if kind == 'crash' else 'no way off the screen'}",
                               f'{text}. After {f} frames of round {n}, seed {seed}.', f'See it again: python3 -m playbot monkey {seed} {n}', 'random keys through the whole game', sig=sig))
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
    return map_says(s.levels) + expert_says(s) + careless_say(s) + people_say(s) + chaotic_say(s)


def summary(s, commit):
    """The top of the file: what was played, and a line for each level."""
    out = [f'Played commit {commit}: ' + ', '.join(s.levels) + f". Random play: {s.frames // 3600} minutes on the levels and {s.monkey_frames // 3600} minutes in the whole game "
           f'({len(s.screens)} different screens).', '', '| Level | Fastest clear | Mittens (small) | Careless players harmed |', '|---|---|---|---|']
    for lid in s.levels:
        f, m = s.solved[lid, 'flag', 'small'], s.solved.get((lid, 'mittens', 'small'))
        got = [ok for n, _, ok in m['log'] if n.startswith('mitten')] if m else []
        harm = f'{100 * average(s.danger[lid]):.0f}%' if f['ok'] else '-'
        out.append(f"| {lid} | {f['frames'] / 60:.0f} s{'' if f['ok'] else ' (not finished)'} | {f'{sum(got)} of {len(got)}' if m else '-'} | {harm} |")
    out += ['', '"Careless" is someone who only runs forward and jumps at random, tried from every half second of the expert\'s run for two seconds each. It compares places; it is not a clear rate.']
    if s.people:
        out += ['', 'How the human-like players got on (' + ', '.join(f'{len(s.people.get((s.levels[0], type), []))} {type}' for type in people.TYPES) + f'; up to {people.TRIES} tries each, starting small, from the checkpoint once they reached it): cleared at the first try / cleared at all / tries on average.', '',
                '| Level | ' + ' | '.join(type.capitalize() for type in people.TYPES) + ' |', '|---' * (1 + len(people.TYPES)) + '|']
        for lid in s.levels:
            got = [fares(s.people.get((lid, type), [])) for type in people.TYPES]
            out.append(f'| {lid} | ' + ' | '.join(f'{100 * first:.0f}% / {100 * done:.0f}% / {tries:.1f}' for first, done, tries in got) + ' |')
        out += ['', 'Their reaction times and clumsiness are guesses, not measured on people. Trust the comparisons between levels and places more than the percentages.']
    return '\n'.join(out)
