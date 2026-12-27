"""The feedback file: comments for people to decide on.

The bot owns everything in a comment but its **Decision:** (and whatever is written below that, up to
the next heading). A new run brings comments up to date by their number, adds new ones, and says so
when it looked and no longer saw one. Settled comments ("leave as is") are not raised again.
"""
import hashlib
import re

NEAR = 6                # columns apart that are still the same comment
SETTLED = re.compile(r'\W*(leave( it)? as( it)? is|won.?t fix|not a problem|by design)\b', re.I)     # how a decision begins
MARK = re.compile(r'<!-- playbot (.*?) -->')
ASK = '**Decision:**'
HOW = f"""{ASK} is ours to fill in: *do it*, *not now* or *leave as is*, and why if you like. The bot never changes what we
write there, and does not raise a *leave as is* again. Everything else in a comment is the bot's and is rewritten by each run."""


class Comment:
    def __init__(self, id, kind, level, column, weight, body, decision='', sig=''):
        self.id, self.kind, self.level, self.column = id, kind, level, column
        self.weight, self.body, self.decision = weight, body, decision
        self.sig = sig

    @property
    def settled(self):
        return bool(SETTLED.match(self.decision))

    @property
    def type(self):
        m = re.search(r'^- \*\*Type:\*\* (.*)$', self.body, re.M)
        return m[1] if m else ''

    @property
    def title(self):
        return self.body.strip().split('\n')[0].split(': ', 1)[-1]

    def text(self):
        mark = f'<!-- playbot id={self.id} kind={self.kind} level={self.level} column={self.column} weight={self.weight}' + (f' sig={self.sig}' if self.sig else '') + ' -->'
        return f'### {self.body.strip()}\n{mark}\n\n{ASK}{(" " + self.decision) if self.decision else ""}\n'


def number(kind, level, column, sig=''):
    return 'DD-' + hashlib.sha1((f'{kind}/{level}/{column}' + (f'/{sig}' if sig else '')).encode()).hexdigest()[:4]


OURS = '## Our notes'
SECTIONS = ('Start here', 'The latest run', 'Comments', 'Not seen any more', 'Settled')


def read(text):
    """The comments already in a file. A heading of ours under a comment belongs to its decision."""
    out = []
    for section in re.split(r'^## ', text.split('\n' + OURS)[0], flags=re.M)[1:]:
        if section.split('\n')[0].strip() not in SECTIONS:
            continue                    # a section of ours: see notes_of
        first = True
        for part in re.split(r'^### ', section, flags=re.M)[1:]:
            m = MARK.search(part)
            if not m:
                if not first:
                    out[-1].decision += '\n\n### ' + part.strip()
                continue
            first = False
            f = dict(p.split('=', 1) for p in m[1].split())
            after = part[m.end():]
            decision = (after.split(ASK, 1)[1] if ASK in after else after).strip()
            out.append(Comment(f['id'], f['kind'], f['level'], int(f['column']), int(f['weight']), part[:m.start()], decision, f.get('sig', '')))
    return out


def notes_of(text):
    """What we wrote ourselves: under Our notes, in sections of our own, or above the first comment of one."""
    before, _, notes = text.partition('\n' + OURS)
    out = [notes.strip()]
    for section in re.split(r'^## ', before, flags=re.M)[1:]:
        if section.split('\n')[0].strip() not in SECTIONS:
            out.append('## ' + section.strip())
            continue
        for part in re.split(r'^### ', section, flags=re.M)[1:]:
            if MARK.search(part):
                break
            out.append('### ' + part.strip())
    return '\n\n'.join(n for n in out if n)


def pairs(old, findings):
    """{finding's place in the list: the comment it already has}: the nearest go together first."""
    near = sorted((abs(c.column - f['column']), i, k) for i, f in enumerate(findings) for k, c in enumerate(old)
                  if (c.kind, c.level, c.sig) == (f['kind'], f['level'], f.get('sig', '')) and abs(c.column - f['column']) <= NEAR)
    out, taken = {}, set()
    for _, i, k in near:
        if i not in out and k not in taken:
            out[i] = old[k]
            taken.add(k)
    return out


def describe(f, id, commit):
    lines = [f"{id}: {f['title']}", '']
    where = f['level'] + (f", {f.get('place') or 'column ' + str(f['column'])}" if f['column'] else '') + (f" ({f['area']})" if f.get('area', 'main') != 'main' else '')
    lines += [f"- **Type:** {f['type']}" + (' (an opinion, from the pictures)' if f.get('opinion') else ''), f'- **Where:** {where}', f"- **Who:** {f['who']}",
              f"- **What happened:** {f['what']}", f"- **Suggestion:** {f['suggestion']}", f'- **Last seen in:** {commit}']
    if f.get('links'):
        lines.append('- **See it:** ' + ', '.join(f'[{name}]({path})' for name, path in f['links']))
    return '\n'.join(lines)


GONE = '- **Not seen in the latest run**'


def merge(old, findings, commit, covered):
    """Old comments and new findings, together. covered(comment) says if this run would have seen it."""
    old, out, used = list(old), [], set()
    known = pairs(old, findings)
    for i, f in enumerate(findings):
        c = known.get(i)
        id = c.id if c else number(f['kind'], f['level'], f['column'], f.get('sig', ''))
        while not c and any(o.id == id for o in old + out):
            id += 'x'
        used.add(id)
        if c and c.settled:
            out.append(c)
        else:
            out.append(Comment(id, f['kind'], f['level'], f['column'], f['weight'], describe(f, id, commit), c.decision if c else '', f.get('sig', '')))
    for c in old:
        if c.id in used:
            continue
        if covered(c) and not c.settled and not c.decision and f'- **Last seen in:** {commit}\n' in c.body.strip() + '\n':
            continue        # the same game, nobody has answered yet, and the bot no longer says so: it was wrong, or in doubt
        if covered(c) and not c.settled:
            c.body = '\n'.join(ln for ln in c.body.strip().splitlines() if not ln.startswith(GONE)) + f'\n{GONE} ({commit}).'
        out.append(c)
    return out


HARD, EASY, A_LEVEL = 10, 5, 2      # how many are named at the top, and at most for one level


def anchor(heading):
    """The link GitHub gives a heading."""
    return '#' + re.sub(r'[^\w\- ]', '', heading.strip().lower()).replace(' ', '-')


def start_here(live):
    """What to read first: the comments nobody has decided on yet, the ones that matter most."""
    def few(some, most):
        out, of = [], {}
        for c in sorted(some, key=lambda c: (-c.weight, c.level, c.column)):
            of[c.level] = of.get(c.level, 0) + 1
            if len(out) < most and of[c.level] <= A_LEVEL:
                out.append(c)
        return out

    def lines(name, some, total):
        heads = [(c, f'{c.id}: {c.title}') for c in some]
        return [f"**{name}** ({'all' if len(some) == total else f'the first {len(some)} of'} {total})", ''] + [f'- {c.level}: [{c.title}]({anchor(h)})' for c, h in heads] + [''] if some else []
    todo = [c for c in live if c.decision]
    new = [c for c in live if not c.decision]
    bugs = [c for c in new if c.type.startswith(('bug', 'possibly a bug'))]
    hard = [c for c in new if c.type.startswith(('too hard', 'hard for beginners'))]
    easy = [c for c in new if c.type.startswith('too easy')]
    out = (lines('Bugs', few(bugs, len(bugs)), len(bugs)) + lines('Too hard', few(hard, HARD), len(hard)) + lines('Too easy', few(easy, EASY), len(easy)))
    if todo:
        out += [f"{len(todo)} comment{'s have' if len(todo) > 1 else ' has'} a decision of ours already, not listed here.", '']
    return '\n'.join(out).strip() or 'Nothing that needs a decision.'


def write(comments, head, notes=''):
    """The whole file. head: what the last run did. notes: our own section, kept as it is."""
    def block(title, some, none):
        some = sorted(some, key=lambda c: (-c.weight, c.level, c.column))
        return f'## {title}\n\n' + ('\n'.join(c.text() for c in some) if some else none + '\n')
    gone = [c for c in comments if GONE in c.body and not c.settled]
    live = [c for c in comments if c not in gone and not c.settled]
    return '\n'.join([f"# Dag's Dash: feedback from the bot\n\n{HOW}\n", '## Start here\n\n' + start_here(live) + '\n', '## The latest run\n\n' + head.strip() + '\n',
                      block('Comments', live, 'Nothing to say.'),
                      block('Not seen any more', gone, 'None.'),
                      block('Settled', [c for c in comments if c.settled], 'None yet.'),
                      OURS + '\n\n' + (notes.strip() or 'Anything written under this heading is kept.') + '\n'])
