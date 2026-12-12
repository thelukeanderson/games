# Plan: more detail

The detail setting goes higher, and higher detail draws more.

**Status:** built. Tests: `tests/test_detail.py`.

## How it should feel
- **Range:** detail runs from 1× to 6×. 6× draws at 1920 × 1440, sharp on a big screen.
  The option shows the size it draws at.
- **Applying it:** a new detail takes effect when you leave Options, with no restart.
  The window is reopened and the art is loaded again at the new size.
- **Sharp art:** the art is exported at 6 pixels per unit (it was 4), so it's never
  stretched up.
- **More to see at 3× and up:**
  - soft shadows under Dag, enemies and items standing on something;
  - dust kicked up by a hard landing or a skid;
  - more life in the air in each world:
    - meadow: butterflies and pollen;
    - caves: dust motes;
    - dusk: far-off gulls and the sun glittering on the sea;
    - night: more fireflies and now and then a shooting star;
    - snow: a heavier fall, with big flakes close by.
- **At 5× and 6×:** twice as much of that life.
- **At 1× and 2×:** nothing extra is drawn, so a Raspberry Pi stays smooth.

## Found while building
1. **Reopening the window:** SDL can't give a SCALED window a second renderer
   ("failed to create renderer"). *Fix:* the display is restarted before the window is
   reopened. If a size is still refused, the game goes back to the old one.
2. **The menu backdrop:** its cache was only keyed by look, so after a detail change it
   would draw at the old size. *Fix:* it's keyed by look and detail. The test fails on
   the old code.
3. **Cost:** a frame at 6× draws in about 5 ms on a Mac. Loading the art takes about
   the same time as before.
