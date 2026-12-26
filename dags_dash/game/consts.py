"""Sizes shared by the whole game. Everything is measured in game units: the screen is
320 x 240 units and tiles are 16 units square, whatever size the window really is."""
W, H = 320, 240
T = 16
ROWS = 15
FPS = 60
STEP_MS = 1000 / FPS
ART_SCALE = 6            # assets/gfx is exported at 6 pixels per unit (sharp up to the highest detail)
MAX_SCALE = 6            # the highest detail: 6 pixels per unit, 1920 x 1440
OUT = (28, 16, 48)       # the dark outline colour used for text and shapes
SOLID = frozenset('GBPMUSI?LNK[]{}OVAZEJ<>QT123~%W!$')    # H (a hidden box) is not solid until found; D (a door) and F (a fake wall) never
