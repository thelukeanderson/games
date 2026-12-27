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
# How hard a level may be depends on its world (dagsdash.danger, 1 to 5): the first should welcome a beginner, the
# last ones may be tough. Of those who come by a place, how many must die right there before it is named:
DEADLY = {1: {'regular': .2, 'beginner': .33}, 2: {'regular': .25, 'beginner': .4}, 3: {'regular': .3}, 4: {'regular': .35}, 5: {'regular': .4}}
FINISH = {1: ('beginner', .67), 2: ('beginner', .4), 3: ('regular', .75), 4: ('regular', .6), 5: ('regular', .5)}       # who should get through, how many of them
SPOTS = 3               # places named for one level, the worst first
SLOW = 4.0              # ms a frame on this computer (rules and drawing) that a small one may not keep up with
CAME, DIED = 20, 5      # tries that must have come by, and died there, before that is judged
GIANT = 0.5             # of the tries against a giant, how many may be lost before it is worth a comment: he is no pushover
STAIRS = 2.0            # tries more to finish a level than the one before it, that make it a big step up
EASIER, LEAP = 1.0, 2.5  # the same between two whole worlds: fewer tries, and more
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
    if expert.mittens(L):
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
    snatched = {}           # mitten -> the buttons that touch it, but end in a pit
    for i, (name, frame, ok) in enumerate(log):
        # missed on the tour: once more, by itself (a tour goes on from wherever the last errand left him)
        if what == 'mittens' and not ok and name[:6] == 'mitten':
            how, one = expert.alone(lid, int(name.split()[1]) - 1, mishaps=broken, **start)
            log[i] = name, frame, how == 'safe'
            if how == 'a life':
                snatched[name] = one.spans
    end, spans = None, got.spans
    if got.ok:
        w, spans = D.twin(got.w), spans + [[0, 3000]]
        try:
            end = D.see_out(w)
        except Exception as e:
            broken.append(checks.mishap(e, w, spans))
    return job, {'ok': got.ok, 'end': end, 'spans': got.spans, 'to_the_end': spans, 'frames': got.w.frame, 'log': log, 'best': D.column(got.w),
                 'start': start, 'mishaps': few(broken), 'snatched': snatched}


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
        self.speed = {}         # level -> (ms a frame, ms in its slowest second, the column of that)
        self.people = {}        # (level, type) -> [the tries of each player]
        self.monkey, self.screens, self.monkey_frames = [], Counter(), 0


def run(levels, workers=None, tries=25, monkey_minutes=16, players=PLAYERS, say=print, only_ways=False):
    s = Sweep(levels)
    with ProcessPoolExecutor(workers or max(1, (os.cpu_count() or 2) - 2)) as pool:
        apes = [pool.submit(monkeys, n, monkey_minutes * 3600 // 4) for n in range(4 if monkey_minutes and not only_ways else 0)]
        for (lid, what, kit), got in pool.map(solve, [(lid, *e) for lid in levels for e in errands(lid)]):
            s.solved[lid, what, kit] = got
            s.mishaps += got['mishaps']
        say('the expert is done')
        if only_ways:
            return s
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
    for lid in levels:              # by itself, with nothing else running
        s.speed[lid] = speed(lid, s.solved[lid, 'flag', 'small']['spans'], start={})
    say('the stopwatch is done')
    return s


def speed(lid, spans, start):
    """How long the rules and the drawing take, along the expert's run."""
    import time

    import pygame
    from . import shots
    r, took = shots.renderer(), []
    canvas = pygame.Surface((D.W * shots.SCALE, D.H * shots.SCALE))
    w, was = D.start(lid, **start), 0
    for m in fuzz.frames(spans):
        if w.result:
            break
        t = time.perf_counter()
        D.step(w, m, was)
        rules = time.perf_counter() - t
        was = m
        if w.frame % 4 == 0:
            t = time.perf_counter()
            r.draw_world(canvas, w)
            took.append((1000 * (rules + time.perf_counter() - t), D.column(w)))
    if not took:
        return 0.0, 0.0, 0
    seconds = [(sum(t for t, _ in took[i:i + 15]) / len(took[i:i + 15]), took[i][1]) for i in range(0, len(took), 15)]
    return sum(t for t, _ in took) / len(took), *max(seconds)


# ---------------------------------------------------------------- what it means
def comment(kind, type, level, column, weight, title, what, suggestion, who, **more):
    return dict(kind=kind, type=type, level=level, column=column, place=D.place(level, column), weight=weight, title=title, what=what, suggestion=suggestion, who=who, **more)


def expert_says(s):
    out = []
    for lid in s.levels:
        def got(what, kit='small'):
            return s.solved.get((lid, what, kit))
        ways = {k: got('flag', k) for k in KITS}
        for what, name in (('flag', 'the goal'), ('checkpoint', 'the goal from the checkpoint'), ('secret', 'the secret flag'), ('tunnel', 'the troll tunnel')):
            g = got(what)
            if g and not g['ok'] and (what != 'flag' or not any(w['ok'] for w in ways.values())):
                out.append(comment('no-way-' + what, 'bug' if what == 'flag' else 'possibly a bug', lid, g['best'], 100 if what == 'flag' else 80, f'No way found to {name}',
                                   f"The expert never got to {name}; the furthest it came was {D.place(lid, g['best'])}.",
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
            out.append(comment('kit', 'observation', lid, g['best'], 35, f"No way found to the goal as {', '.join(cannot)}",
                               f"The expert finishes with other power-ups, but not with these. Furthest: {D.place(lid, g['best'])}.", 'Most likely a way the bot missed. Try it by hand with that power-up: nobody should be stuck because of what they carry.', 'the expert', replay=g))
        log = {k: dict((n, ok) for n, _, ok in got('mittens', k)['log']) for k in ('small', 'big') if got('mittens', k)}
        for name in sorted({n for one in log.values() for n in one if n.startswith('mitten')}):
            if log['small'].get(name, False):
                continue
            idx = int(name.split()[1]) - 1
            L = D.level_mod.load(lid)
            spots = expert.mittens(L)
            col = spots[idx][0] + (len(L.storeys) - 1 - spots[idx][1] // D.ROWS) * L.len * bool(L.storeys) if idx < len(spots) else 0
            if log['big'].get(name):
                out.append(comment('mitten-power', 'observation', lid, col, 25, f'{name.capitalize()} was only reached when Dag is big',
                                   'The expert got it starting big, and found no way starting small (it did not think of fetching a power-up first).',
                                   'Fine if it is meant as a reward for keeping a power-up. If so, a power-up box should be close by.', 'the expert, small and big'))
            elif any(got('mittens', k).get('snatched', {}).get(name) for k in log):
                g = next(got('mittens', k) for k in log if got('mittens', k).get('snatched', {}).get(name))
                out.append(comment('mitten-life', 'too hard', lid, col, 60, f'{name.capitalize()} seems to cost a life',
                                   'The expert can touch it, but found no way to land safely afterwards. The game lets Dag keep a mitten he dies with, so it can be had, by jumping into the pit on purpose.',
                                   'Move it a tile or two, or put something to land on within reach, unless that is the joke.', 'the expert, small and big', replay=dict(g, spans=g['snatched'][name])))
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
    for order in (w.levels for w in D.campaign.ALL_WORLDS):
        if lid in order[1:]:
            return order[order.index(lid) - 1]
    return None


def by_danger():
    """The worlds, the gentlest first. (Not by number: the realms, 6 to 10, are reached from the early worlds.)"""
    return sorted(D.campaign.ALL_WORLDS, key=lambda w: (D.campaign.DANGER[w.num], w.num))


def climb(known):
    """{world: the tries regular players and beginners need for one of its levels, on average}, of the worlds
    that were played whole, in the order of how hard they are meant to be. Levels where they only lost the way are left out."""
    out = {}
    for w in by_danger():
        levels = w.levels + ([w.boss] if w.boss else [])
        if all(lid in known and {'regular', 'beginner'} <= set(known[lid]['people']) for lid in levels):
            tries = [known[lid]['people'][type][2] for lid in levels for type in ('regular', 'beginner') if type not in known[lid].get('lost', ())]
            if tries:
                out[w.num] = average_of(tries)
    return out


def average_of(numbers):
    return sum(numbers) / len(numbers)


def worlds_say(known):
    """Do the worlds get harder in step with what they are meant to be?"""
    out, tries = [], climb(known)
    order = [w for w in by_danger() if w.num in tries]
    for a, b in zip(order, order[1:]):
        x, y = tries[a.num], tries[b.num]
        meant = D.campaign.DANGER[b.num] - D.campaign.DANGER[a.num]
        said = f'Regular players and beginners need {x:.1f} tries on average for a level of world {a.num}, and {y:.1f} for one of world {b.num}.'
        if y < x - EASIER:
            out.append(comment('world-curve', 'too easy', b.levels[0], 0, 55, f'World {b.num} is easier than world {a.num}', said + f" It is meant to be {'harder' if meant else 'as hard'}.",
                               f'Ease the worst spots of world {a.num}, or give world {b.num} more to do.', 'the human-like players'))
        elif y > x + LEAP:
            out.append(comment('world-curve', 'too hard', b.levels[0], 0, 55, f'World {b.num} is a big step up from world {a.num}', said,
                               f'Start world {b.num} with a gentler level that shows its new ideas one at a time.', 'the human-like players'))
    return out


def careless_say(s):
    out = []
    for lid, places in s.danger.items():
        L = D.level_mod.load(lid)
        goal, run = L.arena if L.boss else L.flag, s.solved[lid, 'flag', 'small']
        dead = [t.column for (n, _), crowd in s.people.items() if n == lid for tries in crowd for t in tries if t.end == 'died']
        for a, b in stretches(places) if not (L.storeys or L.boss) else ():       # (in a tower a column is not how far he is; and a giant is met standing still)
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


def in_the_fight(crowd, L):
    """(tries that came as far as the giant, those that died there)."""
    came = [t for tries in crowd for t in tries if t.end == 'cleared' or t.column >= L.arena - 2]
    return len(came), [t for t in came if t.end == 'died']


def deadly(s, lid):
    """The worst first: [(column, {type: (came by, the tries that died there)}, the best kind of player it is too much for)]: where many regular players or beginners die."""
    seen = {type: s.people.get((lid, type), []) for type in people.TYPES}
    limits = DEADLY[D.danger(lid)]
    L = D.level_mod.load(lid)
    if L.boss:              # where in the arena he is caught says nothing: it is one fight
        by = {type: in_the_fight(crowd, L) for type, crowd in seen.items()}
        bad = [type for type, share in limits.items() if by[type][0] >= CAME and len(by[type][1]) >= max(DIED, max(GIANT, share) * by[type][0])]
        return [(L.arena, by, bad[0])] if bad else []
    left = Counter(t.column for type in limits for tries in seen[type] for t in tries if t.end == 'died')
    out = []
    while left:
        col = max(left, key=lambda c: (sum(left.get(c + d, 0) * (9 - abs(d)) for d in range(-2, 3)), -c))     # the middle of it
        by = {type: came_by(crowd, lid, col) for type, crowd in seen.items()}
        bad = [type for type, share in limits.items() if by[type][0] >= CAME and len(by[type][1]) >= max(DIED, share * by[type][0])]
        if bad:
            out.append((col, by, bad[0]))
        for c in range(col - NEAR, col + NEAR + 1):
            left.pop(c, None)
    return sorted(out, key=lambda o: -len(o[1][o[2]][1]) / o[1][o[2]][0] / limits[o[2]])


def fares(crowd):
    """How a kind of player got on with a level: (cleared at the first try, cleared at all, tries each on average)."""
    n = max(1, len(crowd))
    return sum(c[0].end == 'cleared' for c in crowd) / n, sum(c[-1].end == 'cleared' for c in crowd) / n, sum(map(len, crowd)) / n


def puzzled(crowd):
    """Of those who never cleared it, how many were at a loss for the way on (and not beaten by the level)."""
    return sum(any(t.end == 'gave up' for t in c) for c in crowd if c[-1].end != 'cleared')


def baffling(crowd):
    """Did most of those who never cleared it lose the way? Then their tries say nothing about how hard it is."""
    return puzzled(crowd) > sum(c[-1].end != 'cleared' for c in crowd) / 2


def people_say(s):
    out = []
    for lid in s.levels:
        spots = {col: share for col, share, *_ in hot_spots(s.danger.get(lid, []), -1 if D.level_mod.load(lid).backwards else 1)}
        named = deadly(s, lid)
        giant = bool(D.level_mod.load(lid).boss)
        for col, by, worst in named[:SPOTS]:
            part = {type: len(died) / max(1, came) for type, (came, died) in by.items()}
            why = Counter(t.why for _, died in by.values() for t in died).most_common(1)[0][0]
            t = next((t for t in by[worst][1] if t.why == why), by[worst][1][0])
            also = next((f' (Of the careless players, {100 * share:.0f}%.)' for c, share in spots.items() if abs(c - col) <= NEAR), '')
            out.append(comment('hot', 'too hard' if worst == 'regular' else 'hard for beginners', lid, col, round(35 + 45 * max(part['regular'], .7 * part['beginner'])),
                               f"{'Regular players' if worst == 'regular' else 'Beginners'} often {'lose to the giant' if giant else 'die at ' + D.place(lid, col)}",
                               'Of the tries that came by, these ended here: ' + ', '.join(f'{type} {len(died)} of {came}' for type, (came, died) in by.items() if came)
                               + f". Mostly {'by falling' if why == 'fell' else 'by an enemy or hazard'}.{also} The pictures show a {worst} player."
                               + (f' This level has {len(named) - SPOTS} more place{'s' * (len(named) > SPOTS + 1)} like it; these are the {SPOTS} worst.' if len(named) > SPOTS else ''),
                               'Give more warning before his blows, or have him need one hit fewer.' if giant else
                               'Look at what comes just before it: more room to stop, or a gentler version of the same thing earlier on, helps beginners without making it dull.', 'the human-like players',
                               replay={'start': t.start, 'spans': t.spans}, frame=t.frames))
        who, enough = FINISH[D.danger(lid)]
        crowd, kind = s.people.get((lid, who), []), 'beginners' if who == 'beginner' else 'regular players'
        done = fares(crowd)[1]
        lost = [c for c in crowd if c[-1].end != 'cleared']
        if crowd and done < enough and baffling(crowd):     # not beaten by the level, but at a loss
            out.append(comment('at-a-loss', 'observation', lid, 0, 30, f'The bot cannot say how hard this level is for {kind}',
                               f'{100 * done:.0f}% of them finished it, but {puzzled(crowd)} of the {len(lost)} who did not were at a loss for the way on, not beaten by it.',
                               'Most likely the bot does not see the way on where a person would (the expert does get through, unless another comment says so). Have someone play this one.', 'the human-like players'))
        elif crowd and done < enough:
            out.append(comment('unfinished', 'too hard', lid, 0, round(55 + 30 * (1 - done / enough)), f'Many {kind} do not finish this level',
                               f"{100 * done:.0f}% of the {kind} finished it within {people.TRIES} tries ({', '.join(f'{type} {100 * fares(s.people.get((lid, type), []))[1]:.0f}%' for type in people.TYPES if type != who)}).",
                               f'In a world this hard ({D.danger(lid)} of 5) at least {100 * enough:.0f}% of them should get through. Ease the worst spots listed for this level first. How clumsy they are is a guess: a playtest would settle it.', 'the human-like players'))
        firsts = [c[0] for type in ('beginner', 'child') for c in s.people.get((lid, type), [])]
        smooth = sum(t.end == 'cleared' and not t.hurts for t in firsts) / max(1, len(firsts))
        if firsts and smooth >= (.9 if D.danger(lid) == 1 else .5):
            out.append(comment('no-trouble', 'too easy', lid, 0, 50, 'Beginners and children walk through this level', f'{100 * smooth:.0f}% of them finish it at the first try without being hurt once.',
                               'Fine for a very first level; further on it needs something to overcome.', 'the human-like players'))
        lost = Counter(t.column // 4 for type in ('skilled', 'regular') for tries in s.people.get((lid, type), []) for t in tries if t.end == 'gave up')
        if lost and lost.most_common(1)[0][1] >= 3:
            at, n = lost.most_common(1)[0]
            out.append(comment('stuck', 'observation', lid, at * 4 + 2, 35, f'Players get stuck around {D.place(lid, at * 4 + 2)}', f'{n} tries of skilled and regular players ended here, half a minute without getting any further.',
                               'Look whether the way on is easy to see. It may also be the bot that is slow on the uptake: try it by hand first.', 'the human-like players'))
    for a, b in ((before(lid), lid) for lid in s.levels):
        both = [[s.people.get((lid, type)) for type in ('regular', 'beginner')] for lid in (a, b)]
        if not all(crowd for two in both for crowd in two):
            continue            # nothing to compare it with
        if any(baffling(crowd) for two in both for crowd in two):
            continue            # that is the bot's trouble, not the level's
        x, y = (sum(fares(crowd)[2] for crowd in two) / 2 for two in both)
        if abs(y - x) >= STAIRS:
            up = y > x
            out.append(comment('curve', 'observation', b, 0, 45, f"{b} is a {'big step up' if up else 'step down'} from {a}",
                               f'Regular players and beginners need {x:.1f} tries on average for {a}, and {y:.1f} for {b}.',
                               'A gentler step would need fewer threats early in the harder one.' if up else 'Consider swapping them, or giving the later one more to do.', 'the human-like players'))
    return out


def stopwatch_says(s):
    return [comment('slow', 'performance', lid, col, 55, f'Slow to draw around {D.place(lid, col)}', f'{worst:.1f} ms a frame in the slowest second, {ms:.1f} ms on average, on the computer the bot ran on. A frame may take 16.7 ms.',
                    'Measure it on the smallest computer the game should run on (a Raspberry Pi 5 is several times slower than a PC).', 'the stopwatch')
            for lid, (ms, worst, col) in s.speed.items() if worst > SLOW]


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


HALFWAY = .25, .75      # how far along a checkpoint may be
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
        if L.checkpoint and not L.boss:
            share = (L.checkpoint - L.start) / (L.flag - L.start)
            if not HALFWAY[0] <= share <= HALFWAY[1]:
                out.append(comment('checkpoint', 'too hard' if share > .5 else 'observation', lid, L.checkpoint, 85 if share > .5 else 40, f"The checkpoint is {100 * share:.0f}% of the way through",
                                   f'It stands at column {L.checkpoint}, and the flag at {L.flag}. ' + ('Whoever dies before it starts all over again.' if share > .5 else 'Most of the level comes after it.'),
                                   'Put it near the middle, as in the other levels.', 'anyone'))
        up = [(x, c) for y in range(BAR) for x, c in enumerate(L.rows[y]) if c in THINGS] + [(x, '*') for kind, x, y in L.ents if kind == 'mitten' and y < BAR]
        rows = []                       # [[things side by side]]: one comment for each
        for x, c in sorted(up):
            if rows and x - rows[-1][-1][0] <= 2:
                rows[-1].append((x, c))
            else:
                rows.append([(x, c)])
        for row in rows:
            x, many = row[0][0], len(row) > 1
            kinds = list(dict.fromkeys(THINGS[c] for _, c in row))
            what = ' and '.join(kinds).capitalize()
            out.append(comment('behind-bar', 'observation', lid, x, 50, f'{what} {f"({len(row)} in a row) " if many else ""}hidden behind the score bar',
                               f"{'They are' if many else 'It is'} in the top {BAR} rows of the map, where the score bar is drawn over {'them' if many else 'it'}.",
                               'Move it down a row or two, or fade the bar while Dag is high up. If it is meant as a secret, a hint (a gem trail) would help.', 'anyone'))
    return out


def findings(s):
    return map_says(s.levels) + expert_says(s) + careless_say(s) + people_say(s) + stopwatch_says(s) + chaotic_say(s)


WAYS = ('no-way-flag', 'no-way-checkpoint', 'no-way-secret', 'no-way-tunnel', 'no-way-in', 'kit', 'mitten-power', 'mitten-life', 'mitten-none')      # what only the expert can tell


def facts(s, commit):
    """What is kept of each level that was played, for the table: {level: facts}."""
    out = {}
    for lid in s.levels:
        f, m = s.solved[lid, 'flag', 'small'], s.solved.get((lid, 'mittens', 'small'))
        got = [ok for n, _, ok in m['log'] if n.startswith('mitten')] if m else []
        out[lid] = {'commit': commit, 'seconds': round(f['frames'] / 60) if f['ok'] else None, 'mittens': [sum(got), len(got)] if got else None,
                    'harm': round(average(s.danger[lid]), 3) if f['ok'] and lid in s.danger else None,
                    'people': {type: [round(n, 3) for n in fares(s.people[lid, type])] for type in people.TYPES if s.people.get((lid, type))},
                    'lost': [type for type in people.TYPES if baffling(s.people.get((lid, type), []))],
                    'ms': [round(n, 1) for n in s.speed[lid][:2]] if lid in s.speed else None,
                    'random': s.frames // 3600 // len(s.levels)}
    return out


def summary(known):
    """The top of the file: a line for each level, from facts()."""
    levels = [lid for world in D.WORLDS.values() for lid in world if lid in known]
    commits = sorted({known[lid]['commit'] for lid in levels})
    out = [f"{len(levels)} of the {sum(map(len, D.WORLDS.values()))} levels played, commit {', '.join(commits)}. Random play: {sum(known[lid]['random'] for lid in levels)} minutes.", '',
           '| Level | Meant to be | Skilled | Regular | Beginner | Child | Expert | Mittens | Careless harmed | Frame |', '|---' * 10 + '|']
    for lid in levels:
        k = known[lid]
        crowd = [f"{100 * k['people'][type][1]:.0f}% ({k['people'][type][2]:.1f})" if type in k['people'] else '-' for type in people.TYPES]
        out.append(f"| {lid} | {D.danger(lid)} of 5 | " + ' | '.join(crowd) + f" | {'%d s' % k['seconds'] if k['seconds'] is not None else 'not finished'} | {'%d of %d' % tuple(k['mittens']) if k['mittens'] else '-'} | "
                   f"{'%.0f%%' % (100 * k['harm']) if k['harm'] is not None else '-'} | {'%.1f ms' % k['ms'][1] if k['ms'] else '-'} |")
    tries = climb(known)
    if len(tries) > 1:
        out += ['', '| World | ' + ' | '.join(map(str, tries)) + ' |', '|---' * (1 + len(tries)) + '|', '| Meant to be | ' + ' | '.join(f'{D.campaign.DANGER[n]} of 5' for n in tries) + ' |',
                '| Tries for a level | ' + ' | '.join(f'{n:.1f}' for n in tries.values()) + ' |', '', 'Tries are those of the regular players and the beginners. It should climb with what the worlds are meant to be.']
    return '\n'.join(out + ['', f'- **Skilled to child:** how many cleared it within {people.TRIES} tries, and the tries they needed on average. They start small, and go on from the checkpoint once they reached it. '
                            'Their reaction times and clumsiness are guesses, not measured on people: trust the comparisons between levels and places more than the percentages.',
                            '- **Expert:** a clear by a player who sees everything ahead; not always the fastest there is. **Mittens:** how many it got starting small.',
                            '- **Careless harmed:** someone who only runs forward and jumps at random, tried from every half second of the expert\'s run for two seconds each.',
                            '- **Frame:** rules and drawing in the slowest second, on the computer the bot ran on. A frame may take 16.7 ms.'])
