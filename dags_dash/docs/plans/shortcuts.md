# Plan: secret shortcuts

Hidden troll tunnels that skip ahead to a later world.

**Status:** built, with the changes noted below. Tests: `tests/test_secrets_and_rounds.py`.

## How it should feel
- **Finding one:** a shortcut is a troll-tunnel hatch (`Z`, carved with runes) somewhere
  hard to find, such as above the cave ceiling, or past a hidden box and a high ledge.
- **Using it:**
  1. Down on a `Z` sinks Dag into it, like the cellar hatch.
  2. A banner shows the world it leads to: "TROLL TUNNEL TO WORLD 3!".
  3. The game goes straight to that world's first level.
- **What counts as cleared:** the level he took it from counts as cleared, with its
  mittens and score kept, so the next level in order also opens.
- **The skipped levels:** they stay locked until Dag reaches them the normal way, but
  he can walk back on the map to anything already open.
- **Saving:** the levels a shortcut opened are saved in the slot (`opened`), so they
  stay open.

## Stories

### S1. The tunnel tile and the world
- **The tile:** `Z` is added to TILES and SOLID. It needs a level setting `warp = 3-1`.
  A `Z` without one, or one pointing to an unknown or earlier level, is a parse
  error.
- **Taking it:** Down on `Z` (in the main map only) starts the `'down'` transition,
  then `'dark'`. Then `state = 'warp'` and `result = 'warp'`.
- **Tests:**
  - parsing and its errors;
  - Down on `Z` gives the result `'warp'`;
  - Down on an ordinary floor doesn't.

### S2. Campaign and save
- **Campaign:** `campaign.unlocked(cleared, lid, opened=())`. A level is open if the
  one before it is cleared, or if it's in `opened`.
- **Save:** saves get `opened`, tidied on load.
- **Scene:** `PlayScene` handles `'warp'` by recording the clear, adding the target to
  `opened`, saving, and going to the target's card. The map then starts there.
- **Map:** the map walks only between open levels. Walking right past a locked level
  isn't possible, but levels opened by a shortcut can be reached on the map by
  walking left from them.
- **Tests:**
  - a warp opens its target and clears the level it came from;
  - an old save without `opened` loads;
  - tidy drops unknown ids;
  - the map stops at locked levels and moves among the open ones.

### S3. Levels
- **The tunnels:**
  - 1-2: one to World 3, above the start of the level, on the clouds of a hidden
    row of bricks;
  - 2-1: one to World 4, over the cave ceiling, reached from a hidden box.
- **Level checker:** a `Z` must be reachable, and the level's own route to the flag
  must still work without it.

## Review, and what changed
1. **The map walks left freely today,** because every earlier level was always open.
   With shortcuts, walking left from 3-1 reaches 2-B, which is locked, and A there
   would start it.
   *Change:* Dag can walk onto any node up to the furthest open level, but a locked
   level can't be started. A plays the bump sound and its node shows a lock, as now.
   Walking right is allowed while any level further right is open.
2. **`saves.tidy` uses `unlocked`,** for `at` and for checkpoints. A saved `at` of 3-1
   reached by a shortcut would be thrown away. *Change:* tidy reads `opened` first
   and passes it in.
3. **The target must be the first level of a later world,** not a boss or a level
   mid-world. That keeps the map story simple. The parser checks it.

## Found while building
- **How the tunnels are found:** both hide behind an invisible box (`H`). Jumping into
  the box from below makes it solid, and standing on it reaches a high ledge with the
  tunnel. The level checker now counts a hidden box as somewhere Dag can stand (once
  found), or it would call both tunnels unreachable.
- **The 2-1 tunnel** sits at the end of the brick row high over the start, not over the
  cave ceiling (the ceiling is solid all the way up).
