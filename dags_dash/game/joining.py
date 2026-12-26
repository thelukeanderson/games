"""The screen where a friend joins in as Dagny: whatever they press on is theirs from then on."""
from .consts import W
from .looks import UI
from .ui import Scene


class JoinScene(Scene):
    """Over the pause menu. A on a controller, or Space for the left half of the keyboard."""

    def __init__(self, game, play):
        super().__init__(game)
        self.play = play

    def update(self):
        super().update()
        c = self.c
        if self.t < 10:
            return
        if c.asked is not None:
            c.join(c.asked)
            self.sfx('power')
            self.game.pop()             # and out of the pause menu too: straight back to it
            self.game.pop()
            self.play.friend_joins()
        elif c.back():
            self.sfx('menu_back')
            self.game.pop()

    def draw(self, surf):
        self.play.draw(surf)
        self.shade(surf, 205)
        r = self.r
        r.text(surf, 'PLAY TOGETHER', W / 2, 24, UI.GOLD, 'center', 18)
        r.text(surf, "The friend plays Dagny, Dag's sister.", W / 2, 50, (255, 255, 255), 'center', 8.5)
        for x, name, left in ((34, 'hero_card_stand', False), (W - 34, 'dagny_hero_card_stand', True)):
            r.sprite(surf, name, self.t // 8, x, 66, left)
        if self.game.frame % 60 < 46:
            r.text(surf, 'FRIEND: PRESS A ON YOUR CONTROLLER', W / 2, 74, UI.ORANGE, 'center', 10)
        r.text(surf, 'OR SPACE, TO SHARE THE KEYBOARD:', W / 2, 92, UI.ORANGE, 'center', 8)
        for i, row in enumerate((('', 'MOVE', 'JUMP', 'RUN'), ('DAGNY', 'W A S D', 'W / SPACE', 'LEFT SHIFT'), ('DAG', 'ARROWS', 'UP / Z', 'RIGHT SHIFT / X'))):
            for x, s in zip((52, 104, 164, 224), row):
                r.text(surf, s, x, 110 + i * 13, UI.SOFT if i == 0 else UI.GOLD if x == 52 else (255, 255, 255), size=7.5)
        for i, line in enumerate(('One in a snow globe? Touch it, and they are back.', 'Only when both are down is a life lost.',
                                  "Land on the other's head to jump higher.",
                                  'DOWN + RUN beside the other lifts them. Let go of RUN to throw.')):
            r.text(surf, line, W / 2, 157 + i * 12, UI.SOFT, 'center', 8)
        r.text(surf, 'B BACK', W / 2, 214, UI.GREY, 'center', 7.5)
