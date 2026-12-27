"""The bot, from the command line (run it in the folder above playbot/).

    python3 -m playbot                      play every level and bring the feedback file up to date (over an hour)
    python3 -m playbot world3               only this world
    python3 -m playbot 1-2 1-4              only these levels
    python3 -m playbot changed              only the levels whose map was changed since they were last played
    python3 -m playbot ways [levels]        only the expert: can everything be reached? (minutes; the other comments stay)
    python3 -m playbot tidy                 play nothing; only write the top of the file and the notes by hand again
    python3 -m playbot --dry                the same, but print it and write nothing
    python3 -m playbot show DD-1a2b         watch a comment happen, in a window
    python3 -m playbot monkey 2 0           the random keys of one round again (seed, round)

It needs pygame, and writes only in playbot/feedback/.
"""
import json
import os
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'feedback')
FILE = os.path.join(OUT, 'dags_dash.md')
LEVELS = os.path.join(OUT, 'levels.json')           # what is known of each level, from the last time it was played
NOTES = os.path.join(OUT, 'observations.json')      # what Claude made of the pictures: findings, written by hand


def commit():
    def git(*a):
        return subprocess.run(['git', '-C', os.path.dirname(HERE), *a], capture_output=True, text=True).stdout.strip()
    return git('log', '-1', '--format=%h', '--', 'dags_dash') + (' (with changes)' if git('status', '--porcelain', '--', 'dags_dash') else '')


def evidence(f, id):
    """Keep the buttons and a picture of a finding beside the file."""
    from . import dagsdash as D, shots
    rep = f['replay']
    folder = os.path.join(OUT, 'evidence')
    os.makedirs(folder, exist_ok=True)
    at = f.get('frame') or sum(n for _, n in rep['spans'])
    with open(os.path.join(folder, id + '.json'), 'w') as out:
        json.dump({'level': f['level'], 'start': rep['start'], 'spans': rep['spans'], 'hers': rep.get('hers'), 'frame': at}, out, separators=(',', ':'))
    f['links'] = [('buttons', f'evidence/{id}.json')]
    w = D.start(f['level'], guest=bool(rep.get('hers')), **rep['start'])
    if os.path.exists(os.path.join(folder, id + '.png')):
        os.remove(os.path.join(folder, id + '.png'))        # (they were .png once)
    if shots.strip(w, rep['spans'], os.path.join(folder, id + '.jpg'), at, rep.get('hers')):
        f['links'].insert(0, ('pictures', f'evidence/{id}.jpg'))


def update(levels, dry=False, only_ways=False):
    """Play these levels (none: play nothing) and write the file. only_ways: the expert's part alone."""
    from . import feedback, sweep
    t = time.time()
    s = sweep.run(levels, only_ways=only_ways) if levels else sweep.Sweep([])
    found, now = (sweep.expert_says(s) if only_ways else sweep.findings(s)) if levels else [], commit()
    text = open(FILE, encoding='utf-8').read() if os.path.exists(FILE) else ''
    old = feedback.read(text)
    opinions, explained = [], set()
    if os.path.exists(NOTES):
        with open(NOTES, encoding='utf-8') as f:
            opinions = [dict({'opinion': True}, **o) for o in json.load(f)]        # ("opinion": false for what was tried out)
        explained = {id for o in opinions for id in o.get('explains', ())}          # what the bot said of the same thing, before it was understood

    def covered(c):
        if only_ways:
            return c.level in levels and c.kind in sweep.WAYS
        if 'an opinion, from the pictures' in c.body or c.kind == 'world-curve' or levels and c.kind.startswith('menu-'):
            return True
        return c.level in levels and (c.kind != 'curve' or sweep.before(c.level) in levels)
    if not dry:
        # numbers first, so a picture carries the number of its comment
        for f, c in zip(found, feedback.merge(old, found, now, covered)):
            if f.get('replay') and not c.settled:
                evidence(f, c.id)
    known = {}
    if os.path.exists(LEVELS):
        with open(LEVELS, encoding='utf-8') as f:
            known = json.load(f)
    for lid, f in sweep.facts(s, now).items():
        if not only_ways:
            known[lid] = f
        elif lid in known:
            known[lid].update({k: f[k] for k in ('seconds', 'mittens')})
    comments = [c for c in feedback.merge(old, found + opinions + sweep.worlds_say(known), now, covered) if c.id not in explained or c.decision]
    out = feedback.write(comments, sweep.summary(known), feedback.notes_of(text))
    if dry:
        print(out)
        return
    os.makedirs(OUT, exist_ok=True)
    with open(FILE, 'w', encoding='utf-8') as f:
        f.write(out)
    with open(LEVELS, 'w', encoding='utf-8') as f:
        json.dump(known, f, indent=1, sort_keys=True)
    folder = os.path.join(OUT, 'evidence')
    for name in os.listdir(folder) if os.path.isdir(folder) else ():
        if name.startswith('DD-') and name.rsplit('.', 1)[0] not in {c.id for c in comments}:
            os.remove(os.path.join(folder, name))       # of a comment that is no longer in the file
    print(f'{len(found)} findings and {len(opinions)} opinions in {FILE} ({time.time() - t:.0f} s)')


def changed(known, levels):
    """The levels whose map is not the one that was played last (or that never were). Says so if the rules changed too."""
    def differs(since, path):
        return subprocess.run(['git', '-C', os.path.dirname(HERE), 'diff', '--quiet', since, '--', 'dags_dash/' + path], capture_output=True).returncode != 0
    out, rules = [], set()
    for lid in levels:
        since = known[lid]['commit'] if lid in known else ''
        if not since or ' ' in since or differs(since, f'levels/{lid}.txt'):        # ("abc (with changes)": nobody knows which)
            out.append(lid)
        else:
            rules.add(since)
    if any(differs(since, 'game') for since in rules):
        print('The rules of the game (dags_dash/game) have changed too. That may touch every level: run it with no levels named, when there is time.')
    return out


def show(id):
    """Play a finding in a window, at real speed. Close it, or press Esc, to stop."""
    os.environ.pop('SDL_VIDEODRIVER', None)
    if os.path.sep in id or not os.path.exists(os.path.join(OUT, 'evidence', id + '.json')):
        print('No such comment with buttons:', id)
        return 2
    with open(os.path.join(OUT, 'evidence', id + '.json')) as f:
        run = json.load(f)
    from . import dagsdash as D
    os.environ.pop('SDL_VIDEODRIVER', None)
    import pygame
    from .fuzz import frames, run_pair
    from .monkey import open_game
    g = open_game()
    g.set_scale(3)
    clock = pygame.time.Clock()
    w = D.start(run['level'], guest=bool(run['hers']), **run['start'])

    def each(v):
        if any(e.type == pygame.QUIT or e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE for e in pygame.event.get()):
            raise SystemExit
        g.renderer.draw_world(g.screen, v)
        pygame.display.flip()
        clock.tick(D.FPS)
    try:
        if run['hers']:
            run_pair(w, frames(run['spans']), frames(run['hers']), each)
        else:
            D.play(w, run['spans'], each)
    except Exception:
        print('The game crashes here:')
        traceback.print_exc()
    return 0


def main(argv):
    if argv[:1] == ['show'] and len(argv) == 2:
        return show(argv[1])
    from . import dagsdash as D
    if argv[:1] == ['monkey'] and len(argv) == 3:
        from . import monkey
        os.environ['DAGSDASH_DATA'] = os.path.join(os.environ['DAGSDASH_DATA'], 'playbot-monkey')
        print(monkey.one_round(int(argv[1]), int(argv[2])))
        return 0
    if argv == ['tidy']:
        update([])
        return 0
    only_ways = argv[:1] == ['ways']
    argv = argv[only_ways:]
    if argv[:1] == ['changed']:
        known = {}
        if os.path.exists(LEVELS):
            with open(LEVELS, encoding='utf-8') as f:
                known = json.load(f)
        argv = changed(known, [lid for world in D.WORLDS.values() for lid in world]) + argv[1:]
        print('To play:', ', '.join(a for a in argv if a[0] != '-') or 'nothing')
        if not argv or argv[0][0] == '-':
            return 0
    asked = [a for a in argv if not a.startswith('-')]
    levels = [lid for a in asked or D.WORLDS for lid in (D.WORLDS[a[5:]] if a[5:] in D.WORLDS and a[:5] == 'world' else D.WORLDS[a] if not asked else [a])]
    known = [lid for world in D.WORLDS.values() for lid in world]
    if any(lid not in known for lid in levels) or any(a.startswith('-') and a != '--dry' for a in argv):
        print(__doc__ + '\nThe levels it can play so far: ' + ', '.join(known))
        return 2
    if only_ways:
        update(levels, '--dry' in argv, True)
        return 0
    for world in dict.fromkeys(lid.split('-')[0] for lid in levels):        # a world at a time: what is done is written
        update([lid for lid in levels if lid.split('-')[0] == world], '--dry' in argv)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
