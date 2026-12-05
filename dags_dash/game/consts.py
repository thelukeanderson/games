"""Sizes shared by the whole game. Everything is measured in game units: the screen is
320 x 240 units and tiles are 16 units square, whatever size the window really is."""
W, H = 320, 240
T = 16
ROWS = 15
FPS = 60
STEP_MS = 1000 / FPS
ART_SCALE = 4            # assets/gfx is exported at 4 pixels per unit
OUT = (28, 16, 48)       # the dark outline colour used for text and shapes
SOLID = frozenset('GBPMUSI?LNK[]{}OVAZ')    # H (a hidden box) is not solid until found; D (a door) never
