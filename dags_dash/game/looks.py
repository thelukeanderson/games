"""The game's three looks, picked under OPTIONS > THEME: Norway, Colorful and Dark.

A look is two things: its own art (exported per look into assets/gfx/<look>/) and the colours
of the menus and HUD, kept here. `UI` always holds the colours of the look in use, so drawing
code reads `UI.GOLD` and the like; `use()` switches them.
"""

LOOKS = ('norway', 'colorful', 'dark')
NAMES = {'norway': 'NORWAY', 'colorful': 'COLORFUL', 'dark': 'DARK'}
DEFAULT = 'norway'

COLOURS = {
    # fjord blue at night, with gold and Norwegian red
    'norway': dict(BG=(8, 14, 30), GLOW=(26, 50, 94), PANEL=(8, 16, 40), GOLD=(255, 224, 90),
                   DIM=(160, 178, 214), SOFT=(214, 224, 244), ORANGE=(236, 120, 70),
                   RED=(255, 112, 110), GREY=(128, 146, 182), STARS=True),
    # the original bright purple
    'colorful': dict(BG=(11, 8, 22), GLOW=(46, 36, 88), PANEL=(14, 8, 32), GOLD=(255, 224, 90),
                     DIM=(165, 156, 200), SOFT=(216, 208, 240), ORANGE=(240, 138, 58),
                     RED=(255, 122, 112), GREY=(138, 130, 170), STARS=True),
    # near black and quiet greys, easy on the eyes in a dark room
    'dark': dict(BG=(3, 4, 7), GLOW=(16, 18, 26), PANEL=(0, 0, 0), GOLD=(226, 194, 98),
                 DIM=(140, 144, 156), SOFT=(200, 202, 210), ORANGE=(206, 128, 72),
                 RED=(226, 108, 100), GREY=(104, 108, 120), STARS=False),
}


class _UI:
    name = DEFAULT


UI = _UI()


def valid(name):
    return name if name in LOOKS else DEFAULT


def use(name):
    """Switch the menu and HUD colours to look `name` (an unknown name means the default)."""
    UI.name = valid(name)
    for k, v in COLOURS[UI.name].items():
        setattr(UI, k, v)


def next_look(name, d=1):
    return LOOKS[(LOOKS.index(valid(name)) + d) % len(LOOKS)]


use(DEFAULT)
