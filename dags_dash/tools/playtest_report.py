"""Read the diaries of the playtests and say where to look.

    python3 tools/playtest_report.py                 every playtest on this computer
    python3 tools/playtest_report.py Kari Ola        only these players
    python3 tools/playtest_report.py path/to/log-....jsonl

Start a playtest with `python3 main.py --playtest NAME`; docs/playtest.md says how to run one.
"""
import glob
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game import campaign, playlog  # noqa: E402

NEAR = 4            # deaths this many columns apart are the same spot
LOST = 30           # seconds on the map between two levels that look like being lost


def read(path):
    """The events in a diary. A half-written last line (a crash, a pulled plug) is skipped."""
    out = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                ev = json.loads(line)
                if isinstance(ev, dict) and isinstance(ev.get('t'), (int, float)) and isinstance(ev.get('what'), str):
                    out.append(ev)
            except ValueError:
                pass
    return out


def minutes(secs):
    return f'{int(secs) // 60}m{int(secs) % 60:02d}s'


def spots(cols):
    """Columns gathered into spots: [(middle column, how many)], the worst first."""
    out = []
    for c in sorted(cols):
        if out and c - out[-1][-1] <= NEAR:
            out[-1].append(c)
        else:
            out.append([c])
    return sorted(((g[len(g) // 2], len(g)) for g in out), key=lambda s: -s[1])


def map_visits(events):
    """How long each stay on the map was, ending with a level, a village or the end."""
    out, since = [], None
    for ev in events:
        if ev['what'] == 'screen':
            if ev.get('name') in ('Map', 'WholeMap', 'Level'):
                since = ev['t'] if since is None else since
            elif since is not None:
                out.append(ev['t'] - since)
                since = None
    return out


def player(name, sessions):
    """One player's story, as lines."""
    events = [ev for s in sessions for ev in s]
    whats = Counter(ev['what'] for ev in events)
    played = sum(s[-1]['t'] for s in sessions if s)
    out = [f'{name}: {len(sessions)} session{"s" * (len(sessions) != 1)}, {minutes(played)}. {whats["cleared"]} cleared, '
           f'{whats["died"]} deaths, {whats["game_over"]} game overs, gave up {whats["gave_up"]} times.']
    for s in sessions:
        if not s:
            continue
        end = s[-1]
        if end['what'] == 'quit':
            bad = next((ev for ev in reversed(s[:-1]) if ev['what'] in ('died', 'cleared', 'gave_up', 'game_over')), None)
            after = f', after: {bad["what"].replace("_", " ")} {bad.get("level", "")}'.rstrip() if bad else ''
            out.append(f'  stopped at {end.get("at") or end.get("screen")} ({end.get("screen")}) at {minutes(end["t"])}{after}')
        else:
            out.append(f'  the diary just ends at {minutes(end["t"])}: did the game crash?')
    stays = map_visits(events) if len(sessions) == 1 else [v for s in sessions for v in map_visits(s)]
    long = [v for v in stays if v >= LOST]
    if long:
        out.append(f'  lost on the map? {len(long)} stays of over {LOST}s, the longest {minutes(max(long))}')
    learned = {ev.get('name') for ev in events if ev['what'] == 'lesson'}
    if learned:
        out.append('  lessons seen: ' + ', '.join(sorted(map(str, learned))))
    return out


def levels(players):
    """A table of every level played, and the things in it worth a look."""
    tries, clears, gave_up = Counter(), defaultdict(list), Counter()
    deaths, hurts, who = defaultdict(list), Counter(), defaultdict(set)
    for name, sessions in players.items():
        for ev in (ev for s in sessions for ev in s):
            lid = ev.get('level')
            if lid not in campaign.LEVELS:
                continue
            if ev['what'] == 'level':
                tries[lid] += 1
                who[lid].add(name)
            elif ev['what'] == 'cleared':
                clears[lid].append(ev.get('secs', 0))
            elif ev['what'] == 'died':
                deaths[lid].append(('cellar' if ev.get('room') else 'map', ev.get('col', 0), ev.get('why', '?'), name))
            elif ev['what'] == 'hurt':
                hurts[lid] += 1
            elif ev['what'] == 'gave_up':
                gave_up[lid] += 1
    out = ['level  players  tries  cleared  deaths  hurt  gave up  usual time']
    look = []
    for lid in campaign.LEVELS:
        if not tries[lid]:
            continue
        done = sorted(clears[lid])
        usual = minutes(done[len(done) // 2]) if done else '-'
        out.append(f'{lid:5}{len(who[lid]):8}{tries[lid]:8}{len(done):8}{len(deaths[lid]):9}{hurts[lid]:6}{gave_up[lid]:8}{usual:>12}')
        if not done:
            look.append((50, f'{lid}: nobody has cleared it ({tries[lid]} tries)'))
        elif len(deaths[lid]) >= 3 * len(done):
            look.append((len(deaths[lid]), f'{lid}: {len(deaths[lid])} deaths for {len(done)} clears'))
        if gave_up[lid] >= 2:
            look.append((gave_up[lid], f'{lid}: given up {gave_up[lid]} times'))
        for area in ('map', 'cellar'):
            here = [d for d in deaths[lid] if d[0] == area]
            for col, n in spots([d[1] for d in here]):
                near = [d for d in here if abs(d[1] - col) <= NEAR * 2]
                people = len({d[3] for d in near})
                if n >= 3 or people >= 2:
                    why = Counter(d[2] for d in near).most_common(1)[0][0]
                    place = f'column {col}' + (' of the cellar or sky' if area == 'cellar' else '')
                    look.append((n + people, f'{lid}, {place}: {n} deaths by {people} player{"s" * (people != 1)}, mostly "{why}"'))
    return out, [line for _, line in sorted(look, key=lambda x: -x[0])]


def report(players):
    if not players:
        return ['No playtests yet. Start one with: python3 main.py --playtest NAME']
    out = []
    for name, sessions in players.items():
        out += player(name, sessions)
    table, look = levels(players)
    out += [''] + table + ['', 'LOOK HERE FIRST' if look else 'Nothing stands out yet: more players will tell you more.']
    return out + ['  ' + line for line in look[:12]]


def find(args):
    """{player: [their sessions' events]} for names, diary files, or everybody."""
    files = [a for a in args if a.endswith('.jsonl')]
    names = [playlog.safe_name(a) for a in args if not a.endswith('.jsonl')]
    if not args or names:
        for path in sorted(glob.glob(os.path.join(playlog.folder(), '*', 'log-*.jsonl'))):
            if not names or os.path.basename(os.path.dirname(path)) in names:
                files.append(path)
    players = defaultdict(list)
    for path in files:
        players[os.path.basename(os.path.dirname(os.path.abspath(path)))].append(read(path))
    return dict(players)


if __name__ == '__main__':
    print('\n'.join(report(find(sys.argv[1:]))))
