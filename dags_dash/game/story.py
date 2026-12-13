"""The story, told in pictures: why Dag is running, what each giant says once it is beaten, and the
way home he found. Every picture is made of art the game already has. A goes on, B skips."""
from collections import namedtuple

import pygame

from . import campaign
from .consts import H, T, W
from .looks import UI
from .ui import INK, Scene

# cast: (sprite, frames a second, x, height above the ground, facing left)
Panel = namedtuple('Panel', 'theme cast text')
GROUND = 170
TYPE = 1.2              # letters a frame

OPENING = [
    Panel('meadow', [('cabin', 0, 236, 0, False), ('bestefar', 3, 196, 0, True), ('hero_card_stand', 9, 120, 0, False)],
          "Every year, when the first snow falls, Dag runs home to his hytte in the mountains. Bestefar always sees him off."),
    Panel('night', [('king_raise', 0, 210, 0, True), ('village', 0, 60, 0, False), ('troll_walk', 8, 116, 0, False)],
          "But this year the Mountain King wants the winter for himself. He has put out the villages' lights, and set a giant on every road."),
    Panel('storm', [('mitten', 8, 60, 96, False), ('mitten', 8, 132, 70, False), ('mitten', 8, 226, 104, False),
                    ('mitten', 8, 276, 62, False), ('hero_card_jump', 6, 170, 10, False)],
          f"And his storm blew away Dag's mittens. All {campaign.TOTAL_MITTENS} of them! Bestefar had only just finished knitting."),
    Panel('meadow', [('bestefar', 3, 120, 0, False), ('hero_card_walk', 10, 190, 0, False)],
          '"There are many roads home," says Bestefar. "Go round what you cannot go through. Now run, Dag!"'),
]

# what each giant says when it has been beaten for the first time
GIANTS = {
    '1-B': Panel('meadow', [('moose_walk', 4, 214, 0, True)],
                 '"Sorry," says the moose. "The King promised me all the birches I could eat. But who would I eat them with?"'),
    '2-B': Panel('cave', [('mole_idle', 6, 214, 0, True)],
                 '"He said you had come for my crystals," says the mole, and gives Dag one that is nearly new.'),
    '3-B': Panel('dusk', [('eagle_landed', 6, 214, 0, True)],
                 '"From up there everyone looks like supper," says the eagle. "Close by, you look more like a friend."'),
    '4-B': Panel('night', [('troll_walk', 5, 214, 0, True)],
                 '"Nobody ever throws the logs back," says the troll. "It gets lonely. Is there a party at your hytte?"'),
    '7-B': Panel('deep', [('kraken_swim', 8, 214, 0, True)],
                 '"I only wanted a hug," says the Kraken. "It goes wrong when you have eight arms." Dag shakes one of them.'),
    '8-B': Panel('storm', [('draug_fly', 6, 214, 14, True)],
                 '"A hundred years I have looked for the harbour," says the Draug. Dag points. It was behind him all the time.'),
    '9-B': Panel('moon', [('wolf_run', 5, 214, 0, True)],
                 '"And if I ever caught the moon," says the wolf, "what would I do then?" So they sit and look at it instead.'),
    '10-B': Panel('work', [('iron_walk', 6, 214, 0, True)],
                  "The Iron Troll ticks, and stops. Then its furnace lights again, much warmer, and it holds out a hand. Gently."),
}
KING = [
    Panel('snow', [('king_dazed', 8, 214, 0, True), ('hero_card_stand', 9, 90, 0, False)],
          "The King sits down in the snow. \"I wanted the winter,\" he says. \"But it is so cold, and so quiet, when nobody else is in it.\""),
    Panel('snow', [('king_walk', 5, 220, 0, True), ('hero_card_jump', 6, 110, 8, False)],
          '"That is because you are doing it wrong," says Dag. "You have to come in afterwards. I have waffles."'),
]
# who comes to the party, the biggest at the back: giant -> (sprite, frames a second, x, height)
GUESTS = {'4-B': ('troll_walk', 5, 40, 0), '10-B': ('iron_walk', 6, 92, 0), '1-B': ('moose_walk', 4, 290, 0),
          '7-B': ('kraken_swim', 8, 138, 0), '8-B': ('draug_fly', 6, 300, 58), '3-B': ('eagle_fly', 8, 24, 78),
          '9-B': ('wolf_run', 5, 250, -3), '2-B': ('mole_idle', 6, 66, 0)}


def after_giant(level_id):
    """The picture shown after a giant's first defeat, with Dag in it."""
    p = GIANTS[level_id]
    return [p._replace(cast=p.cast + [('hero_card_stand', 9, 100, 0, False)])]


def party(slot):
    """The last picture: the hytte, and every giant Dag met on his way."""
    met = [b for b in GUESTS if b in slot['cleared'] and b not in slot['skipped']]
    cast = [('hut_snow', 0, 128, 0, False)] + [GUESTS[b] + (GUESTS[b][2] > 160,) for b in met]
    cast += [('king_walk', 4, 206, 0, True), ('bestefar', 3, 178, -8, True), ('hero_card_jump', 6, 152, -6, False)]
    others = len(met)
    lights = len(slot['medals'])
    text = 'So Dag came home, and the King came too'
    text += f', and {"a giant" if others == 1 else f"{others} giants"} besides.' if others else '.'
    if lights:
        text += f' {"All three villages were" if lights == 3 else "Down in the valley a village was" if lights == 1 else "Down in the valley two villages were"} lit again.'
    return [Panel('snow', cast, text + ' There were just enough waffles.')]


def wrap(r, text, size, wide):
    lines, line = [], ''
    for word in text.split():
        more = (line + ' ' + word).strip()
        if line and r.text_width(more, size) > wide:
            lines.append(line)
            line = word
        else:
            line = more
    return lines + [line]


class StoryScene(Scene):
    """Some pictures, one after another; then() says what comes after them."""

    def __init__(self, game, panels, then, song='map'):
        super().__init__(game)
        self.panels, self.then, self.song = panels, then, song
        self.i = 0

    def enter(self):
        self.game.audio.music(self.song)

    @property
    def told(self):
        """How many letters have been written so far."""
        return int(max(0, self.t - 15) * TYPE)

    def update(self):
        super().update()
        c = self.c
        if c.back() or c.was_pressed('START'):
            self.leave()
        elif c.confirm():
            if self.told < len(self.panels[self.i].text):
                self.t = 10000              # all of it at once
            elif self.i + 1 < len(self.panels):
                self.i, self.t = self.i + 1, 0
                self.sfx('menu_move')
            else:
                self.leave()

    def leave(self):
        self.sfx('menu_ok')
        self.game.replace(self.then())

    def draw(self, surf):
        r, k = self.r, self.game.frame
        p = self.panels[self.i]
        r.background(surf, p.theme, k * 0.06, k)
        tiles = r.A.tiles(p.theme)
        for i in range(W // T + 1):
            surf.blit(tiles['Gtop'][i % 3], (r.px(i * T), r.px(GROUND)))
        for name, speed, x, up, left in p.cast:
            r.sprite(surf, name, int(k * speed / 60), x, GROUND - up, left)
        box = pygame.Rect(0, r.px(GROUND + 10), surf.get_width(), surf.get_height())
        pygame.draw.rect(surf, UI.PANEL, box)
        pygame.draw.line(surf, UI.GOLD, box.topleft, box.topright, max(1, r.R // 2))
        left = self.told
        for i, line in enumerate(wrap(r, p.text, 8.5, W - 36)):
            r.text(surf, line[:max(0, left)], 18, GROUND + 17 + i * 12, (255, 255, 255), size=8.5)
            left -= len(line) + 1
        if self.told >= len(p.text) and k % 60 < 40:
            r.text(surf, 'A GO ON', W - 10, 229, UI.GOLD, 'right', 6.5)
        r.text(surf, 'B SKIP', 10, 229, UI.GREY, size=6.5)


class JourneyScene(Scene):
    """The way home this player found, drawn stop by stop on the whole map."""
    PACE = 14           # frames from one stop to the next

    def __init__(self, game, then):
        super().__init__(game)
        self.then = then
        slot = game.slot
        # a save from before the journey was written down only knows which levels, not the order
        self.stops = slot['journey'] or [s for s in slot['cleared'] if s not in slot['skipped']]
        self.realms = []
        for s in self.stops:
            name = campaign.world_of(s).name
            if name not in self.realms:
                self.realms.append(name)

    def enter(self):
        self.game.audio.music('ending')

    @property
    def length(self):
        return 20 + self.PACE * len(self.stops)

    def update(self):
        super().update()
        if self.c.back() or self.c.was_pressed('START') or self.c.confirm():
            if self.t < self.length:
                self.t = self.length
            else:
                self.game.replace(self.then())

    def draw(self, surf):
        from .worldmap import REALM_AT, WholeMapScene, scenery
        self.backdrop(surf)
        r, R = self.r, self.r.R
        sc, k = scenery(self.game), WholeMapScene.SCALE

        def spot(x, y):
            return WholeMapScene.X0 + x * k, 36 + y * k
        r.text(surf, "DAG'S WAY HOME", W / 2, 12, UI.GOLD, 'center', 15)
        size = (round(W * k * R), round(H * k * R))
        been = {campaign.world_of(s).num for s in self.stops}
        for (cx, cy), num in REALM_AT.items():
            x, y = spot(cx * W, cy * H)
            box = pygame.Rect((r.px(x), r.px(y)), size)
            if num in been:
                surf.blit(sc.thumb(num, size), box)
            else:
                pygame.draw.rect(surf, tuple((a + b) // 2 for a, b in zip(UI.BG, UI.GLOW)), box)
            pygame.draw.rect(surf, INK, box, width=max(1, R // 2))
        far = max(0.0, (self.t - 20) / self.PACE)
        pts = [spot(*campaign.node_pos(s)) for s in self.stops]
        line = pts[:int(far) + 1]
        if line and int(far) + 1 < len(pts):
            (ax, ay), (bx, by), f = line[-1], pts[int(far) + 1], far % 1
            line = line + [(ax + (bx - ax) * f, ay + (by - ay) * f)]
        if len(line) > 1:
            px = [(r.px(x), r.px(y)) for x, y in line]
            pygame.draw.lines(surf, INK, False, px, 2 * R + 1)
            pygame.draw.lines(surf, UI.GOLD, False, px, R)
        for x, y in line[:int(far) + 1]:
            r.dot(surf, x, y, 1.5, (255, 255, 255, 255))
        if line:
            r.sprite(surf, 'hero_small_walk', self.game.frame // 6, *line[-1])
        if self.t >= self.length and self.realms:
            names = self.realms
            text = f'{len(self.stops)} levels, by way of ' + (', '.join(names[:-1]) + ' and ' if len(names) > 1 else '') + names[-1] + '.'
            for i, s in enumerate(wrap(r, text, 8, 280)):
                r.text(surf, s, W / 2, 188 + i * 11, (255, 255, 255), 'center', 8)
            if self.game.frame % 60 < 40:
                r.text(surf, 'PRESS A', W / 2, 226, UI.ORANGE, 'center', 8)


def finale(game):
    """Everything from the King's fall to the last page."""
    from .scenes import EndingScene
    return StoryScene(game, KING, lambda: JourneyScene(game, lambda: StoryScene(
        game, party(game.slot), lambda: EndingScene(game), 'ending')), 'ending')
