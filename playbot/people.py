"""Players with human limits. They meet a level the way people do: a try, a death, another try.

Every few frames a player looks at the world, imagines a handful of things to do, and picks the one that
looks best a second or so ahead. These things keep them human:
- What they decide reaches their fingers a reaction time later, and is off by a few frames.
- They only reckon with creatures that have been on the screen. What hides is not known until it has shown itself.
- Some like to walk, and run only when they see they must. They stick to a plan, and stop dithering after a while.
- They know they are clumsy, some more than others, and prefer what still works when it is a bit off.
- Nothing is undone. After a death they start again (from the checkpoint, if they got there), knowing
  the place a little better.

The numbers in TYPES are set by hand, not measured on people. Trust the order of things (this level is
harder than that one, this spot stops more people than that one) more than the percentages.
"""
import random
from collections import namedtuple

from . import checks, dagsdash as D, expert
from .dagsdash import JUMP, LEFT, RIGHT, RUN, T, UP, W
from .fuzz import frames, squeezed

# react: frames from seeing to doing. jitter: how far off a press is, in frames (one standard deviation).
# think: frames between two looks. ahead: frames they think ahead. ideas: things to do they compare.
# care: how often they imagine it going a bit wrong. run: how much of the time they feel like running. lapse: how often they miss a look.
Type = namedtuple('Type', 'name react jitter think ahead ideas care run lapse')
TYPES = {t.name: t for t in (
    Type('skilled', 12, 1.0, 8, 70, 14, 1, .9, .0),
    Type('regular', 16, 2.0, 10, 60, 11, 2, .6, .02),
    Type('beginner', 22, 3.5, 12, 50, 8, 1, .3, .05),
    Type('child', 28, 5.0, 14, 42, 6, 0, .5, .10))}

TRIES = 10              # then they put the controller down
PATIENCE = 30 * 60      # frames without getting any further before they give up a try (twice that against a giant)
LANDING = 45            # frames more they follow a jump, to see where it comes down
PRACTICE = 0.8          # what is left of the clumsiness at a place, for every death there
MOOD = 150              # frames they go on walking, or running, before they may feel otherwise
UNLIKE = 60             # what running is held against someone who feels like walking, in frames
PUZZLED = 60            # frames of getting nowhere before they think harder about it
BOARD = 6               # tiles: a springboard this close gives them ideas
AFTER = 14              # frames they look past the last thing they mean to do: they will think again by then
FED_UP = 120            # frames of getting nowhere before they stop worrying and go
KNOWN = 8               # columns around a death where that counts
HIDING = ('hide', 'wait', 'hang')
DEATH, BLOW, STRONGER = 6000, 900, 250     # what these are worth, in frames of getting on


def imagine(v, mask, was):
    """One frame in somebody's head. False when Dag dies of it. None when the game falls over: nobody sees
    that coming, so they must not steer clear of it (attempt() reports it when it really happens)."""
    try:
        D.step(v, mask, was)
    except Exception:
        return None
    return D.alive(v)


def label(w):
    """Give every creature a name that is the same in the next try."""
    for area in (w.__dict__, w.other or {}):
        for e in area.get('enemies', []) + area.get('hazards', []):
            e.label = (getattr(e, 'type', None) or getattr(e, 'kind', ''), round(e.x / T))


class Player:
    """Somebody at the controls, for all their tries at one level."""

    def __init__(self, type, seed=0):
        self.type, self.seed = type, seed
        self.known, self.deaths, self.field = set(), [], {}

    # -------------------------------------------------------------- what they see
    def look(self, w):
        """Notice what is on the screen. (The reaction time comes after, in what they do about it.)"""
        for e in w.enemies + w.hazards:
            if id(e) in self.noticed or not (w.cam - 8 <= e.x <= w.cam + W - 8 and e.y < D.H) or getattr(e, 'state', '') in HIDING:
                continue
            self.noticed[id(e)] = e         # (e is kept, so its id stays its own)
            if getattr(e, 'label', None):
                self.known.add(e.label)

    def picture(self, w):
        """The world as they have it in their head: a copy without what they have not noticed."""
        near = [w.cam - 4 * T, w.cam + W + 4 * T]

        def seen(things):
            return [e for e in things if near[0] <= e.x <= near[1] and
                    (id(e) in self.noticed or getattr(e, 'label', None) in self.known)]
        real = w.enemies, w.hazards, w.parts
        w.enemies, w.hazards, w.parts = seen(w.enemies), seen(w.hazards), []
        try:
            return D.twin(w)
        finally:
            w.enemies, w.hazards, w.parts = real

    # -------------------------------------------------------------- what they think of
    def ideas(self, w, r, was):
        way, back = (RIGHT, LEFT) if w.way > 0 else (LEFT, RIGHT)
        t, long = self.type, 200
        if not w.boss and (w.storeys or self.stalled > PUZZLED):        # the way on may well be back, or up
            self.far(w)
            leads = getattr(self.field[w.area == 'room'], 'ahead', lambda w: 0)(w)
            if leads and leads != w.way or not leads and w.storeys and r.random() < .5:
                way, back = back, way
        if w.boss:              # towards the giant, or away from it
            way, back = (RIGHT, LEFT) if w.boss.x > w.P.x else (LEFT, RIGHT)
        out = [[[way, long]], [[way | JUMP, 24], [way, long]], [[way | RUN, long]], [[0, 20], [way, long]]]
        if w.in_water(w.P):
            return self.strokes(r, way, back, was)
        if w.L.doors and w.area == 'main' and w.door_here(w.P):
            out.append([[0, 2], [UP, 4], [0, 30]])
        while len(out) < t.ideas:
            go = way | RUN * (r.random() < (.8 if self.running else .3))
            hold = r.randrange(5, 30)
            out.append(r.choice((
                [[go | JUMP, hold], [go, long]],
                [[go, r.randrange(4, 30)], [go | JUMP, hold], [go, long]],
                [[go, r.randrange(4, 30)], [go | JUMP, hold], [go, long]],
                [[go | JUMP, hold], [0, 14], [go, long]],
                [[0, r.randrange(10, 50)], [go | JUMP, hold], [go, long]],
                [[JUMP, hold], [way, long]],
                [[back, r.randrange(10, 40)], [go, long]],
                [[back, r.randrange(10, 40)], [go, 16], [go | JUMP, hold], [go, long]],
                [[back | JUMP, hold], [0, 10], [go, long]])))
        if w.boss and w.boss.state != 'wait' or w.boss and r.random() < .5:     # nobody ends every move by running into a giant
            out = [p[:-1] + [[r.choice((way, 0, back, back | RUN)), long]] for p in out] + [[[0, long]], [[back | RUN, long]]]
        if not w.boss and (w.storeys or self.stalled > PUZZLED):        # small ledges: jump, steer, and stand still
            board = any(abs(b.x - w.P.x) < 5 * T for b in w.springs)
            for _ in range(t.ideas):
                go = r.choice((way, way, back)) | RUN * (r.random() < .4)
                lead = r.choice(([], [], [[go, r.randrange(3, 20)]], [[(go ^ way ^ back) & ~RUN, r.randrange(4, 24)]]))
                hold = 80 if board and r.random() < .4 else r.randrange(6, 30)      # (a springboard throws who holds jump higher)
                out.append(lead + [[go | JUMP, hold], [go & ~RUN, r.randrange(1, 24)], [0, long]])
            if not (w.P.on or w.P.riding):      # in the air: hold it, and steer
                for go in (way, back, 0, way, back):
                    up = JUMP * (w.P.vy < 0)
                    out.append([[go | up, r.randrange(6, 40)], [r.choice((way, back, 0)) | up, r.randrange(4, 24)], [0, long]])
        if not w.boss and w.P.on:
            fast = way | RUN
            leads = [([], fast if self.running else way), ([], fast), ([[back, r.randrange(12, 45)]], fast)]
            if self.stalled > PUZZLED:
                leads += [([[r.choice((0, 0, back)), r.randrange(8, 60)]], fast) for _ in range(5)]
            for lead, go in leads:
                edge = self.to_the_edge(w, lead, go, r, was)
                if edge:
                    out.append(edge)
        if not w.boss and w.P.on:
            for b in w.springs:
                if abs(b.x - w.P.x) < BOARD * T and abs(b.y + b.h - w.P.y - w.P.h) < T:
                    out += [plan for plan in (self.off_the_board(w, b, r, was) for _ in range(t.ideas // 3)) if plan]
        if was & JUMP and (w.P.on or w.P.vy >= 0 or w.P.riding):        # (on the way up he can just go on holding it) the button has to come up before it can go down again
            out = [[[p[0][0] & ~JUMP, 3]] + p if p[0][0] & JUMP else p for p in out]
        return out

    def strokes(self, r, way, back, was):
        """Things to do in the water: every press is a stroke up, and without one he sinks."""
        out = [[[way, 30]], [[0, 24]], [[back, 24], [way, 10]]]
        while len(out) < self.type.ideas:
            go, plan = r.choice((way, way, way, way, 0, back)), []
            if r.random() < .4:
                plan.append([go, r.randrange(6, 30)])
            for _ in range(r.randrange(1, 5)):
                plan += [[go | JUMP, r.randrange(3, 9)], [go, r.randrange(4, 22)]]
            out.append(plan + [[way, 20]])
        return [[[p[0][0] & ~JUMP, 3]] + p if was & p[0][0] & JUMP else p for p in out]

    @staticmethod
    def to_the_edge(w, lead, go, r, was):
        """Run (after lead) and jump off the edge of the ground, if one is near: spans, or None."""
        v = D.twin(w)
        for n, m in enumerate(frames(lead) + [go] * 70):
            on = v.P.on
            if not imagine(v, m, was) or v.result:
                return None
            was = m
            if n > sum(k for _, k in lead) + 2 and on and not v.P.on:
                return lead + [[go, max(2, n - sum(k for _, k in lead) - r.randrange(1, 5))], [go | JUMP, r.randrange(16, 34)], [go, 200]]
        return None

    @staticmethod
    def off_the_board(w, b, r, was):
        """Hop onto a springboard, hold jump to be thrown high, and steer to one side up there: spans, or None."""
        v, masks = D.twin(w), [0, 0] if was & JUMP else []
        for m in masks:
            if not imagine(v, m, was):
                return None
            was = m
        near, up = r.randrange(20, 44), r.randrange(8, 20)
        for _ in range(150):
            off = b.x + b.w / 2 - v.P.x - v.P.w / 2 - 5 * v.P.vx        # (he slides on a little)
            m = 0 if abs(off) < 3 else RIGHT if off > 0 else LEFT
            if v.P.on and abs(off) < near or not v.P.on and up > 0:
                m, up = m | JUMP, up - 1
            elif not v.P.on and v.P.vy > 0:
                m |= JUMP           # held when he comes down on it
            if not imagine(v, m, was) or v.result or v.trans:
                return None
            masks, was = masks + [m], m
            if v.P.vy < -6 and len(masks) > 12 and any(s.t > 12 for s in v.springs):
                side = r.choice((LEFT, RIGHT))
                return squeezed(masks) + [[JUMP, r.randrange(1, 40)], [side | JUMP, r.randrange(6, 44)], [side ^ LEFT ^ RIGHT, r.randrange(1, 8)], [0, 200]]
        return None

    @staticmethod
    def tweaks(rest):
        """What they were going to do anyway, a little sooner, later, longer or shorter."""
        plan, out = squeezed(rest), []
        for i in range(min(3, len(plan) - 1)):
            for by in (-9, -5, -2, 2, 5, 9):
                if plan[i][1] + by > 1:
                    out.append([[m, n + by * (i == k)] for k, (m, n) in enumerate(plan)])
        return out

    def worth(self, w, masks, was, follow):
        """How good these buttons are: what they lead to, and how long that and the rest of the way take."""
        tail = len(masks)
        while tail and masks[tail - 1] == masks[-1]:
            tail -= 1
        if tail and not w.boss:
            follow = tail + AFTER
        v, hits, size, had = D.twin(w), len(w.hits), w.P.size, w.run['lives']
        asleep, hp = bool(w.boss) and w.boss.state == 'wait', w.boss.hp if w.boss else 0
        for n, m in enumerate(masks):
            if n >= follow and not v.trans and (v.P.on or v.P.riding or v.in_water(v.P) or n >= follow + LANDING):
                break
            lives = imagine(v, m, was)
            if lives is None:
                break
            if not lives:
                return -DEATH - 300 + n
            was = m
            if D.finished(v) or v.result:
                return DEATH - n
        good = -BLOW * (len(v.hits) - hits) + STRONGER * (max(0, v.P.size - size) + max(0, v.run['lives'] - had))
        if v.P.y > D.H and not v.storey:
            return good - DEATH
        if v.boss:
            b = v.boss
            if asleep:                  # it wakes up when he walks in, and that has to be done
                return good + v.P.x * v.way + 2000 * (b.state != 'wait')
            gap = abs(v.P.x + v.P.w / 2 - b.x - b.w / 2)
            return good + 800 * (hp - b.hp) - (gap if b.stompable() else max(0, 90 - gap))
        return good - self.far(v) - (v.frame - w.frame)

    def far(self, w):
        inside = w.area == 'room'
        if inside not in self.field:
            self.field[inside] = (expert.way_out(w.L) if inside else expert.to_flag(w.whole)).far         # (a Field, or a function)
        return self.field[inside](w)

    def clumsy(self, w):
        """How far off a press is here: less where they have died before."""
        there = sum(abs(D.column(w) - c) <= KNOWN for c in self.deaths)
        return self.type.jitter * PRACTICE ** there

    @staticmethod
    def fumbled(spans, r, by, lead):
        """The same buttons, every change a little early or late: single-frame masks to put after `lead`."""
        out, due = list(lead), len(lead)
        for i, (mask, n) in enumerate(spans):
            at = max(len(out) - (len(lead) if not i else 0) + (2 if i else 0), round(due + r.gauss(0, by)))
            if at < len(out):
                del out[at:]
            else:
                last = spans[i - 1][0] if i else (lead[-1] if lead else 0)
                out += [last] * (at - len(out))
            due += n
            if i == len(spans) - 1:
                out += [mask] * n
        return out

    def decide(self, w, r, plan, was):
        """What to do from a reaction time from now on: spans, or None to go on as planned."""
        t = self.type
        v = self.picture(w)
        lead = plan[:t.react]
        for m in lead:              # by then this will have happened, if all goes as they mean it to
            if v.result or not imagine(v, m, was):
                return None
            was = m
        if v.trans or not D.alive(v) or v.result:
            return None
        rest = plan[t.react:]
        now = self.far(v) if not v.boss else 0
        keep = self.worth(v, rest, was, t.ahead)
        if w.frame + t.react < self.busy and keep > -DEATH / 2:
            return None             # in the middle of something: see it through, unless it goes wrong
        if not self.running and any(m & RUN for m in rest[:t.ahead]):
            keep -= UNLIKE
        if not v.boss and keep > -now - t.ahead * .6:
            return None             # going well: no need to think again
        best, scored = None, []
        care = t.care if self.stalled < FED_UP else 0
        ideas = self.ideas(v, r, was)
        if keep < -DEATH / 2:       # it is going wrong: put it right, if a small change will do
            tweaks = self.tweaks(rest)
            ideas += r.sample(tweaks, min(len(tweaks), t.ideas // 2))
        for n, spans in enumerate(ideas):
            unlike = UNLIKE * (not self.running and any(m & RUN for m, _ in spans))
            scored.append((self.worth(v, frames(spans), was, t.ahead) - unlike, -n, spans))
        scored.sort(reverse=True)
        by = self.clumsy(w)
        for value, _, spans in scored[:3 if care else 1]:
            for _ in range(care):
                value += self.worth(v, self.fumbled(spans, r, by, [was]), was, t.ahead)
            value /= 1 + care
            if best is None or value > best[0]:
                best = value, spans
        return best[1] if best[0] > keep + 5 else None

    # -------------------------------------------------------------- a try
    def attempt(self, lid, n, checkpoint=False, **start):
        """One try. Returns (the world as it ended, the buttons, 'cleared', 'died', 'gave up' or a Mishap)."""
        t = self.type
        r = random.Random(f'{lid if isinstance(lid, str) else lid.id}/{t.name}/{self.seed}/{n}')
        w = D.start(lid, checkpoint=checkpoint, **start)
        label(w)
        self.noticed, self.running, self.stalled, self.busy = {}, r.random() < t.run, 0, 0
        plan, hands, played, was, next_look = [0] * 400, [0] * 400, [], 0, r.randrange(20, 50)
        best, since = None, 0
        while D.alive(w) and not D.finished(w) and not w.result:
            self.look(w)
            if w.frame % MOOD == 0:
                self.running = r.random() < t.run
            self.stalled = w.frame - since
            if w.frame >= next_look and not w.trans:
                next_look = w.frame + t.think
                if r.random() >= t.lapse:
                    spans = self.decide(w, r, plan, was)
                    if spans:
                        self.busy = w.frame + t.react + sum(n for _, n in spans[:-1])
                        hands = self.fumbled(spans, r, self.clumsy(w), hands[:t.react])
                        plan = plan[:t.react] + frames(spans)
            m = hands.pop(0) if hands else 0
            plan.pop(0)
            for q in (hands, plan):
                if len(q) < 300:
                    q += [q[-1] if q else 0] * 100
            played.append(m)
            try:
                D.step(w, m, was)
            except Exception as e:
                return w, squeezed(played), checks.mishap(e, w, squeezed(played))
            was = m
            far = w.boss.hp if w.boss else self.far(w)
            if best is None or far < best - 8 or w.boss and far < best:
                best, since = far, w.frame
            if w.frame - since > PATIENCE * (1 + bool(w.boss)):
                return w, squeezed(played), 'gave up'
        return w, squeezed(played), 'cleared' if D.alive(w) else 'died'


Try = namedtuple('Try', 'end column why frames hurts start spans')        # start: the level as they began it


def session(lid, type, seed=0, tries=TRIES, mishaps=None, **start):
    """Everything one player does at a level until it is cleared, or they have had enough: [Try]."""
    p, out, checkpoint = Player(TYPES[type], seed), [], False
    L = D.level_mod.load(lid) if isinstance(lid, str) else lid
    for n in range(tries):
        w, spans, end = p.attempt(L, n, checkpoint, **(start if not n else {}))
        if isinstance(end, checks.Mishap):
            if mishaps is not None:
                mishaps.append(end)
            end = 'broken'
        why = w.hits[-1][4] if end == 'died' and w.hits else ''
        col = w.hits[-1][2] if end == 'died' and w.hits else D.column(w)
        out.append(Try(end, col, why, w.frame, sum(h[1] == 'hurt' for h in w.hits), w.begun[1], spans))
        if end == 'cleared':
            break
        if end == 'died':
            p.deaths.append(col)
        checkpoint = checkpoint or w.checkpoint
    return out
