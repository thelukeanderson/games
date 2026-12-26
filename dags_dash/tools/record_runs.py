#!/usr/bin/env python3
"""Records real runs through a dozen very different levels, for tests/test_same_play.py: the same
buttons must lead to exactly the same end, whatever is moved about inside the rules.

    python3 tools/record_runs.py            # all of them (a few minutes)
    python3 tools/record_runs.py 1-1 1-B    # just these
    python3 tools/record_runs.py --demos    # what the title shows when it is left alone

Record again only after a change that is MEANT to change how the game plays (or one of these
levels). The buttons are found by trying: from where Dag is, a few random bits of play, keep the
one that gets furthest alive, and step back when none does.
"""
import copy
import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game import demo, paths  # noqa: E402
from game.demo import BUTTONS, step  # noqa: E402

FILE = os.path.join(paths.ROOT, 'tests', 'runs.json')
BUTTONS = ('left', 'right', 'up', 'down', 'jump', 'run')
LONGEST = 60 * 90
# the title's demos (game/demo.py): level -> what Dag comes in with
DEMOS = {'1-1': {}, '1-4': {'goat': True}, '5-1': {'size': 2}, '3-2': {'size': 2, 'form': 'horns'}}
EVERY = 30              # frames between the moments a run is checked at
# level -> what Dag comes in with
STARTS = {'1-1': {}, '1-2': {'size': 2, 'form': 'cloak'}, '1-4': {'goat': True}, '2-1': {'size': 2}, '3-2': {'size': 2, 'form': 'horns'},
          '3-3': {}, '4-4': {'size': 1}, '5-1': {'size': 2}, '6-2': {'size': 0, 'form': 'mouse'}, '8-5': {'size': 1}, '9-1': {'size': 1}, '1-B': {'size': 2}}


def new_world(lid):
    return demo.new_world(lid, STARTS.get(lid) or DEMOS.get(lid, {}))


def look(w):
    P = w.P
    return [round(P.x), round(P.y), P.size, w.level_score, w.gems_got, sum(not e.dead for e in w.enemies)]


def replay(lid, spans):
    """Play the buttons, [mask, frames] after [mask, frames]. Returns (moments, how it ended)."""
    w, was, seen = new_world(lid), 0, []
    for mask, n in spans:
        for _ in range(n):
            step(w, mask, was)
            was = mask
            if w.frame % EVERY == 0:
                seen.append(look(w))
    return seen, [w.frame, w.state, w.result, w.time, w.run['lives'], w.run['score'], sorted(w.mittens_found)]


def progress(w):
    if w.boss:
        return -w.boss.hp * 1000 - w.frame / 100
    return w.P.x * w.way + (-1e5 if w.area != 'main' else 0) - w.P.y / 50


def find(lid, seed=0):
    r = random.Random(f'{lid}/{seed}')
    ahead = 'left' if new_world(lid).way < 0 else 'right'
    bit = {b: 1 << n for n, b in enumerate(BUTTONS)}
    path = [(new_world(lid), [], 0)]        # (the world, the bits of play that led there, tries used)
    best = path[0]
    while path[-1][0].result is None and path[-1][0].frame < LONGEST:
        w, spans, tries = path[-1]
        if tries >= 6:                      # nothing good from here: step back
            del path[max(1, len(path) - r.randrange(1, 5)):]
            if len(path) == 1:
                path[0] = path[0][0], [], 0
            else:
                path[-1] = path[-1][0], path[-1][1], 0
            continue
        path[-1] = w, spans, tries + 1
        options = []
        for _ in range(6):
            v = copy.deepcopy(w)
            was = spans[-1][0] if spans else 0
            more = []
            for _ in range(r.randrange(2, 5)):
                mask = 0
                if w.boss:
                    mask |= bit[r.choice(('left', 'right'))]
                elif r.random() < .85:
                    mask |= bit[ahead]
                elif r.random() < .5:
                    mask |= bit['left' if ahead == 'right' else 'right']
                mask |= bit['run'] * (r.random() < .6) | bit['jump'] * (r.random() < .55) | bit['down'] * (r.random() < .07) | bit['up'] * (r.random() < .05)
                n = r.randrange(4, 22)
                for _ in range(n):
                    if v.result:
                        break
                    step(v, mask, was)
                    was = mask
                more.append([mask, n])
            if v.state != 'dying' and v.result != 'died':
                options.append((progress(v) + (1e6 if v.state in ('flag', 'won') else 0) + r.random() * 30, v, more))
        if not options:
            path[-1] = w, spans, 6
            continue
        _, v, more = max(options, key=lambda o: o[0])
        path.append((v, spans + more, 0))
        if progress(v) > progress(best[0]) or v.result:
            best = path[-1]
    return best[1]


def show(job):
    """A demo: a run worth watching. Calm hands: onward, long jumps, and only now and then a wait or a
    step back. Nothing hurts him, and what he picks up or stomps on the way counts. It need not reach
    the flag, but it should last a while. Returns (how good it is, the buttons), or None."""
    lid, seed = job
    ahead, back = (1 << BUTTONS.index(b) for b in (('left', 'right') if new_world(lid).way < 0 else ('right', 'left')))
    walk, ahead = ahead, ahead | 1 << BUTTONS.index('run')
    jump = 1 << BUTTONS.index('jump')
    r = random.Random(f'{lid}/show/{seed}')
    path, tried = [(new_world(lid), [])], 0
    best = path[0]
    while path[-1][0].result is None and tried < 400:
        tried += 1
        w, spans = path[-1]
        options = []
        for hold in (0, 6, 12, 18, 26, 12, 20):
            v, go = copy.deepcopy(w), ahead if r.random() < .75 else walk
            more = [[go, r.randrange(2, 20)]]
            if r.random() < .15:
                more.insert(0, [r.choice((0, back)), r.randrange(10, 26)])
            if hold:
                more += [[go | jump, hold], [go, r.randrange(6, 30)]]
            was = spans[-1][0] if spans else 0
            for mask, n in more:
                for _ in range(n):
                    if not v.result:
                        step(v, mask, was)
                    was = mask
            if v.state != 'dying' and v.result != 'died' and v.P.size >= w.P.size and v.P.goat >= w.P.goat:
                pace = (progress(v) - progress(w)) / (v.frame - w.frame)
                options.append((pace * 40 + (v.gems_got - w.gems_got) * 12 + (v.level_score - w.level_score) / 20 + r.random() * 10, v, more))
        if options and pace_ok(options):
            _, v, more = max(options, key=lambda o: o[0])
            path.append((v, spans + more))
            if v.result or progress(v) > progress(best[0]) and v.state == 'play' and v.P.on:
                best = path[-1]
        else:
            del path[max(1, len(path) - r.randrange(1, 7)):]
    w, spans = best
    return (5000 * bool(w.result) + w.P.x + w.gems_got * 20, spans) if w.frame > 60 * 15 else None


def pace_ok(options):
    """False when he is only running on the spot, against a wall."""
    return any(v.state != 'play' or v.trans or abs(v.P.vx) > 0.5 for _, v, _ in options)


def record(lid):
    spans = find(lid)
    seen, end = replay(lid, spans)
    return lid, {'buttons': spans, 'seen': seen, 'end': end}


def main(ids):
    if ids == ['--demos']:
        with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 2)) as pool:
            jobs = [(lid, seed) for lid in DEMOS for seed in range(8)]
            found = list(zip(jobs, pool.map(show, jobs)))
        demos = []
        for lid in DEMOS:
            runs = [run for (at, _), run in found if at == lid and run]
            print(lid, len(runs), 'runs')
            if runs:
                demos.append({'level': lid, 'start': DEMOS[lid], 'buttons': max(runs)[1]})
        for d in demos:
            print(d['level'], sum(n for _, n in d['buttons']) // 60, 'seconds')
        with open(demo.FILE, 'w') as f:
            f.write('[\n' + ',\n'.join(json.dumps(d, separators=(',', ':')) for d in demos) + '\n]\n')
        return
    try:
        with open(FILE) as f:
            runs = json.load(f)
    except OSError:
        runs = {}
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 2)) as pool:
        for lid, run in pool.map(record, ids or STARTS):
            runs[lid] = run
            print(lid, run['end'], flush=True)
    with open(FILE, 'w') as f:
        f.write('{\n' + ',\n'.join(f'"{lid}": {json.dumps(runs[lid], separators=(",", ":"))}' for lid in STARTS if lid in runs) + '\n}\n')


if __name__ == '__main__':
    main(sys.argv[1:])
