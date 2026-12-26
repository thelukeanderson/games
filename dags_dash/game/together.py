"""Two in one world: Dagny, Dag's sister, plays along on a second set of buttons.

World.players holds whoever is up and about, Dag first. One who falls while the other is still up
does not end the level: they drift in a snow globe (World.globes) until the other bursts it. While
in there, no rule sees them. One left behind off the screen gets a lift in a globe as well. Only
when both are down is a life lost.
"""
from .consts import H, T, W

BEHIND = 120            # frames off the screen before a globe fetches somebody
SEALED = 45             # frames before a globe can be burst
DRIFT, STEER = 0.7, 1.3 # how fast it floats to the other by itself, and with the buttons
HEAD_HOP, HEAD_LEAP = -4.6, -7.6        # off the other's head: just landing, and with jump held

SIDESTEP = 1.4          # and to the side, for one who does not steer


class Together:
    def add_player(self, size=0, form=''):
        """Dagny joins, in the air just over Dag's head."""
        p = self.new_player(0, size, form)
        D = self.players[0]
        p.x, p.y, p.face = D.x, max(0, D.y - p.h - 4), D.face
        p.inv = 60
        self.guest = p
        self.players = self.players + [p]
        if self.boss and not self.tougher:
            self.tougher = True         # two against one: the giant stands two hits more
            self.boss.hp_max += 2
            self.boss.hp += 2
        return p

    def remove_player(self):
        """Dagny goes home. If Dag was in a globe, or behind her, he is where she was."""
        p, D = self.guest, self.dag
        if not p:
            return
        if p in self.players:
            was, self.P = self.P, p
            self.drop_shell()
            self.get_off()
            if D not in self.players or self.main is p:
                self.gather()
            self.P = was
        self.late = None
        s = self.surprise
        if s and s.who is p:
            self.surprise_over(s)
        self.guest = None
        self.globes = []
        if D.globe:
            D.globe, D.inv = 0, 90
        self.players = [D]
        self.main = self.P = D

    # ---------- snow globes ----------
    def globe(self, p):
        """Into a globe with this one. (There is always somebody left outside.)"""
        was, self.P = self.P, p
        self.drop_shell()
        if p.goat:
            self.get_off('bolt')
        if p.crouch:
            p.crouch = False
            self.set_height(21)
        self.P = was
        p.climb = p.glide = False
        p.pound = p.charge = p.wall = p.spin = p.star = p.combo = p.away = 0
        p.mount = p.held = p.riding = None
        p.vx = p.vy = p.squash = p.tilt = 0.0
        p.on = False
        p.globe = 1
        p.x = max(self.cam + 12, min(p.x, self.cam + W - 24))
        p.y = max(44, min(p.y, 9 * T))
        self.players = [q for q in self.players if q is not p]
        self.globes = self.globes + [p]
        if self.main is p:
            self.main = self.players[0]
        if self.P is p:
            self.P = self.main
        self.sfx('swoop')

    def update_globes(self, inp):
        """They float to the nearest one outside, helped along by their own buttons."""
        for p in self.globes:
            p.globe += 1
            i = inp if p is self.dag else p.inp
            q = self.nearest(p)
            dx, dy = q.x - p.x, q.y - 6 - p.y
            far = max(1.0, (dx * dx + dy * dy) ** 0.5)
            drift = min(DRIFT, far / 20)
            p.vx += (dx / far * drift + (i.right - i.left) * STEER - p.vx) * 0.12
            p.vy += (dy / far * drift + (i.down - (i.up or i.jump)) * STEER - p.vy) * 0.12
            p.x = max(self.cam + 4, min(p.x + p.vx, self.cam + W - p.w - 4))
            p.y = max(36, min(p.y + p.vy, H - 40))
            if p.globe > SEALED and abs(q.x + q.w / 2 - p.x - p.w / 2) < 18 and abs(q.y + q.h / 2 - p.y - p.h / 2) < 22:
                self.burst_globe(p, q)
        self.main = self.P = self.players[0]    # (Dag again, once he is out)

    def burst_globe(self, p, q):
        """Out again, beside whoever burst it."""
        tiles = [(tx, ty) for tx in (int(p.x // T), int((p.x + p.w) // T)) for ty in (int(p.y // T), int((p.y + p.h) // T))]
        if any(self.solid_at(*t) for t in tiles):
            p.x, p.y = q.x, q.y + q.h - p.h
        p.globe, p.inv, p.vx, p.vy, p.on = 0, 90, 0.0, -3.0, False
        self.globes = [g for g in self.globes if g is not p]
        self.players = sorted(self.players + [p], key=lambda o: o is not self.dag)
        self.sfx('crack')
        self.burst(p.x + p.w / 2, p.y + p.h / 2)

    def free_all(self):
        """The level is done: nobody is left in a globe."""
        for p in self.globes:
            self.burst_globe(p, self.P)

    def fetch_behind(self):
        """Whoever has been off the screen for a while is brought back."""
        if len(self.players) < 2:
            return
        for p in self.players:
            p.away = p.away + 1 if p.x + p.w < self.cam or p.x > self.cam + W else 0
            if p.away > BEHIND:
                self.globe(p)
                return

    # ---------- each other ----------
    def hop_off_head(self, p, inp):
        """Coming down on the other's head: a hop, or with jump held a great leap."""
        for q in self.players:
            if q is not p and q is not p.load and q is not p.lifted and p.vy > 0 and p.overlaps(q) and p.y + p.h - q.y < 9 and not (p.pound or q.mount or q.held or p.climb or q.climb):
                p.vy = HEAD_LEAP if inp.jump else HEAD_HOP
                if not (inp.jump or inp.left or inp.right):     # off to the side, or it would go on for ever
                    p.vx = SIDESTEP * (-1 if p.x < q.x else 1 if p.x > q.x else p.face)
                p.on = False
                p.squash, q.squash = -0.12, -0.2
                p.coyote = p.jump_buffer = 0
                self.sfx('spring')

    def lead(self):
        """Who the camera follows: the one further on."""
        return max(self.players, key=lambda p: p.x * self.way)

    @property
    def leaving(self):
        """Is somebody only now on the way in through a door or hatch? (After that they are all together.)"""
        return self.trans in ('down', 'climb', 'dark') or self.trans == 'pipe' and self.trans_t < self.HATCH_T

    def box_items(self, tx, ty, kinds):
        """A box opens: something for each player, and nobody can take both."""
        n = len(self.players)
        out = []
        for i, kind in enumerate(kinds):
            it = self.item(tx * T + 1 + (i * 10 - 5 if n > 1 else 0), ty * T + 1, kind)
            it.roll = -1 if i else 1
            out.append(it)
        for it in out:
            it.others = [o for o in out if o is not it]
        self.items += out
        self.sfx('appear')
