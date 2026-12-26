"""The feedback file: comments for people to decide on.

The bot owns everything in a comment but its **Decision:** (and whatever is written below that, up to
the next heading). A new run brings comments up to date by their number, adds new ones, and says so
when it looked and no longer saw one. Settled comments ("leave as is") are not raised again.
"""
import hashlib
import re

NEAR = 6                # columns apart that are still the same comment
SETTLED = re.compile(r'\b(leave( it)? as( it)? is|won.?t fix|not a problem|by design)\b', re.I)
MARK = re.compile(r'<!-- playbot (.*?) -->')
ASK = '**Decision:**'
HOW = f"""{ASK} is ours to fill in: *do it*, *not now* or *leave as is*, and why if you like. The bot never changes what we
write there, and does not raise a *leave as is* again. Everything else in a comment is the bot's and is rewritten by each run."""


class Comment:
    def __init__(self, id, kind, level, column, weight, body, decision=''):
        self.id, self.kind, self.level, self.column = id, kind, level, column
        self.weight, self.body, self.decision = weight, body, decision

    @property
    def settled(self):
        return bool(SETTLED.search(self.decision))

    def text(self):
        mark = f'<!-- playbot id={self.id} kind={self.kind} level={self.level} column={self.column} weight={self.weight} -->'
        return f'### {self.body.strip()}\n{mark}\n\n{ASK}{(" " + self.decision) if self.decision else ""}\n'


def number(kind, level, column):
    return 'DD-' + hashlib.sha1(f'{kind}/{level}/{column}'.encode()).hexdigest()[:4]


def read(text):
    """The comments already in a file."""
    out = []
    for part in re.split(r'^### ', text, flags=re.M)[1:]:
        part = re.split(r'^## ', part, flags=re.M)[0]
        m = MARK.search(part)
        if not m:
            continue            # somebody's own heading: kept by write()
        f = dict(p.split('=', 1) for p in m[1].split())
        after = part[m.end():]
        decision = after.split(ASK, 1)[1].strip() if ASK in after else ''
        out.append(Comment(f['id'], f['kind'], f['level'], int(f['column']), int(f['weight']), part[:m.start()], decision))
    return out


def same(c, f):
    return c.kind == f['kind'] and c.level == f['level'] and abs(c.column - f['column']) <= NEAR


def describe(f, id, commit):
    lines = [f"{id}: {f['title']}", '']
    where = f['level'] + (f", column {f['column']}" if f['column'] else '') + (f" ({f['area']})" if f.get('area', 'main') != 'main' else '')
    lines += [f"- **Type:** {f['type']}" + (' (an opinion, from the pictures)' if f.get('opinion') else ''), f'- **Where:** {where}', f"- **Who:** {f['who']}",
              f"- **What happened:** {f['what']}", f"- **Suggestion:** {f['suggestion']}", f'- **Last seen in:** {commit}']
    if f.get('links'):
        lines.append('- **See it:** ' + ', '.join(f'[{name}]({path})' for name, path in f['links']))
    return '\n'.join(lines)


GONE = '- **Not seen in the latest run**'


def merge(old, findings, commit, covered):
    """Old comments and new findings, together. covered(comment) says if this run would have seen it."""
    old, out, used = list(old), [], set()
    for f in findings:
        c = next((c for c in old if c.id not in used and same(c, f)), None)
        id = c.id if c else number(f['kind'], f['level'], f['column'])
        while not c and any(o.id == id for o in old + out):
            id += 'x'
        used.add(id)
        if c and c.settled:
            out.append(c)
        else:
            out.append(Comment(id, f['kind'], f['level'], f['column'], f['weight'], describe(f, id, commit), c.decision if c else ''))
    for c in old:
        if c.id in used:
            continue
        if covered(c) and not c.settled:
            c.body = '\n'.join(ln for ln in c.body.strip().splitlines() if not ln.startswith(GONE)) + f'\n{GONE} ({commit}).'
        out.append(c)
    return out


def write(comments, head, notes=''):
    """The whole file. head: what the last run did. notes: our own section, kept as it is."""
    def block(title, some, none):
        some = sorted(some, key=lambda c: (-c.weight, c.level, c.column))
        return f'## {title}\n\n' + ('\n'.join(c.text() for c in some) if some else none + '\n')
    gone = [c for c in comments if GONE in c.body and not c.settled]
    live = [c for c in comments if c not in gone and not c.settled]
    return '\n'.join([f"# Dag's Dash: feedback from the bot\n\n{HOW}\n", '## The latest run\n\n' + head.strip() + '\n',
                      block('Comments', live, 'Nothing to say.'),
                      block('Not seen any more', gone, 'None.'),
                      block('Settled', [c for c in comments if c.settled], 'None yet.'),
                      '## Our notes\n\n' + (notes.strip() or 'Anything written under this heading is kept.') + '\n'])


def notes_of(text):
    m = re.search(r'^## Our notes\n(.*)', text, flags=re.M | re.S)
    return m[1].strip() if m else ''
