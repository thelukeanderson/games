# Plan: falling platforms and balance lifts

Two kinds of platform that move because Dag stands on them.

**Status:** built, with the changes noted below. Tests: `tests/test_lifts_and_vines.py`.

## How they should feel

### Falling platform (`_`)
- **What it is:** a short wooden plank (48 units wide, like the moving platforms),
  hanging in the air.
- **What happens when Dag lands on it:**
  1. It shakes for 18 frames.
  2. Then it drops, speeding up, with Dag riding it until he jumps off.
- **Coming back:** once it has fallen off the bottom of the screen, it comes back to
  its place 4 seconds later. If Dag is standing in that spot, it waits. So a level
  never becomes impossible because a platform has gone.

### Balance lift (`b` … `b`)
- **What it is:** two planks on one rope that runs up over two pulleys, like crates
  hoisted at a fishing quay.
- **How a map shows it:** two `b` characters on the same row form a pair: the first
  `b` with the next one to its right.
- **How it moves:**
  - Standing on one plank makes it sink, speeding up to 1.5 a frame. The other rises
    by the same amount.
  - Stepping off lets them drift to a stop.
- **The rope snaps:** if a plank is pulled up to the pulleys, the rope breaks. Both
  planks fall, and they come back 4 seconds later, like falling platforms.

## Stories

### S1. Falling platforms
- **Parsing:** `_` makes a platform with `axis='fall'`.
- **States:** `still`, `shake`, `fall` and `gone`.
- **Movement:** `update_platforms` moves it. Riding uses the existing `riding`
  code (dx/dy).
- **Snowballs:** they bounce on it like any other platform.
- **Tests:**
  - standing on it starts the shake, then the fall;
  - Dag rides it down;
  - it comes back after falling off;
  - it waits if Dag stands in its spot;
  - a jump off it is a normal jump.

### S2. Balance lifts
- **Parsing:** each `b` makes a platform with `axis='pair'` and a `mate`. The rope
  top is 2 tiles above the higher of the two.
- **Movement:**
  - The plank Dag rides gains weight, and both planks share one speed (vy and −vy).
  - Friction brings them to a stop.
  - A plank at the rope top snaps the pair, and both fall as `fall` platforms.
  - They come back together.
- **Tests:**
  - standing on one lowers it and raises its mate by the same amount;
  - letting go slows them down;
  - the rope snaps at the top;
  - they come back;
  - an odd `b` on a row is a parse error.

### S3. Art and levels
- **Sprites:** the plank, the crate plank, the rope and the pulley wheels, drawn
  per theme like the existing platform.
- **Level checker:**
  - a falling platform counts as standable where it hangs, and for 2 tiles below it;
  - a balance lift counts as standable along its whole track.
- **Placements:**
  - falling platforms: 2-2, 4-3 and 5-4;
  - balance lifts: 3-2 and 5-3.

## Review, and what changed
1. **A rope top 2 tiles above the higher plank** meant two planks at the same height
   could only travel 2 tiles before snapping. That's too twitchy.
   *Change:* the pulleys always hang just under the HUD, and a plank snaps the rope
   when its top reaches row 3 (the pulleys were first at row 1, but the HUD hid them),
   so how much travel a lift has is up to the level design. A plank that sinks past the bottom of the screen just keeps going,
   and Dag on it falls to his death. That's the real danger of a balance lift.
2. **Pairing `b`s across a long row by "the next to its right"** could pair two lifts
   that were meant to be separate. *Change:* the second `b` must be 3 to 12 columns
   from the first, or it's a parse error.
3. **Falling platforms in rooms:** platforms are already in `AREA`, so these come
   along for free.

## Found while building
- **Where the new platforms went:**
  - falling planks replaced stepping stones over gaps in 2-2, 4-3 and 5-4;
  - balance lifts went over the big gaps in 3-2 and 5-3.
