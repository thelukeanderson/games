# Plan: the rowan vine and the sky garden

A box that sprouts a climbing vine when bumped. If the level has a sky garden, climbing off
the top of the screen takes Dag up into it. The vine is a rowan shoot (*rogn*), the
lucky tree of Norse tales.

**Status:** built, with the changes noted below. Tests: `tests/test_lifts_and_vines.py`.

## How it should feel
- **The vine box:** a box (`V`) that looks like the other boxes. Bumping it from below
  grows a vine up out of its top. The vine grows 2 units a frame until it reaches the
  top of the screen, and the box becomes used.
- **Climbing:**
  - Up or Down while touching the vine grabs it. Dag climbs at 1.0 a frame and faces
    the vine.
  - Left or Right lets him swing around to the other side of it.
  - A jump lets go.
  - While climbing, nothing pulls him down. He can't throw snowballs, and enemies
    still hurt him.
- **The sky garden:**
  - **Getting in:** if the level has a `[sky]` map, climbing to the very top fades out
    and Dag arrives standing on a cloud at the garden's `sky_start`.
  - **What's there:** the garden is a row of clouds full of gems.
  - **Getting out:** walking through its gate `D` fades out. Dag then drops back into
    the main level from the top of the screen at the `sky_exit` column, further along
    than the vine.
  - **No sky garden:** without one, the vine just stops at the top of the screen, as a
    ladder.
- **What it shares with the cellars:** the garden is the same kind of room as a cellar,
  and it keeps its own gems and enemies.

## Stories

### S1. The vine box and climbing
- **The tile:** `V` is added to TILES and SOLID. `bump_tile` turns it into `U` and
  adds a vine (`Body` with `top`, `bottom` and `grow`) to `self.vines`, which is part
  of an area's state.
- **Climbing:** a new player state `P.climb`. Climbing physics come before the normal
  movement, with no gravity, and up and down are clamped to the vine.
- **Tests:**
  - bumping grows a vine up to the top;
  - Up grabs it;
  - he climbs and stops at the vine's ends;
  - a jump lets go with a jump's speed;
  - a hurt while climbing still hurts;
  - Left/Right changes his side;
  - a vine box with no sky garden is just a ladder.

### S2. The sky garden
- **Map format:** a `[sky]` section, read like `[room]`, with the settings
  `sky_start`, `sky_exit` and `sky_theme` (default `meadow`).
- **One extra map per level:** a level may have a room or a sky, not both, so the
  world's two-area swap still works.
- **Transitions:**
  - `'climb'` happens when Dag's top passes 0 while he's climbing. It leads to
    `'dark'`, then the swap, then he stands at `sky_start`, then `'light'`.
  - The gate: `'dark'`, then the swap, then he's placed at `sky_exit` above the screen,
    falling, then `'light'`, and play goes on as he drops.
- **The garden's floor:** clouds are a new solid tile `A` (cloud), so falling off the
  side of the garden is falling to his death, as in a cellar pit.
- **Tests:**
  - parsing and its errors (no gate, no `V` box, both a room and a sky);
  - climbing in leads to the garden;
  - the gate drops Dag at `sky_exit`;
  - the gems taken stay taken.

### S3. Art, checker and levels
- **Sprites and tiles:** the vine (stem and leaves, with rowan berries), the cloud
  tiles, and a sky gate (a cloud arch).
- **Level checker:**
  - the `V` box must be bumpable: a standable cell under it, with open space above
    it for the vine;
  - in the sky, the gate must be reachable from `sky_start`;
  - `sky_exit` must have ground under it.
- **Placements:**
  - a vine and sky garden in 1-3 and 4-1;
  - a vine as just a ladder up to a ledge in 4-2.

## Review, and what changed
1. **Up already jumps,** on the keyboard and the D-pad, so Up at a vine would jump
   instead of grabbing.
   *Change:* `Input` gets `a_pressed`, a jump from the A button itself. While Dag
   touches a vine, Up grabs it and doesn't jump. A still jumps. Up away from a vine
   jumps as before.
2. **"Left/Right swings him to the other side"** adds an animation and rules for no
   gain. *Change:* Left and Right only turn him while climbing. A jump lets go, with
   a little push the way he faces (vx 1.4) if Left or Right is held.
3. **The vine box must not be inside a ceiling,** with nothing for the vine to grow
   through. The checker requires open tiles above it all the way to row 0. The vine
   itself is drawn over anything, but climbing through a solid tile would trap him.
4. **Dropping in from the sky over enemies** could hurt him the instant he lands.
   *Change:* he lands with 60 frames of the same flashing safety as after a hurt.

## Found while building
- **Two mittens moved up into the sky gardens,** one each in 1-3 and 4-1, so the gardens
  are worth the climb. That renumbers those levels' mittens, so saves from before
  (version 2) are carried across by `saves.RENUMBERED`, with a test.
- **The sky garden's background** shows only the sky, with clouds drifting below. 4-1's
  garden is a night sky, with the stars and the northern lights.
- **A drawing bug:** a sprite drawn faded once (like the HUD's mittens) lost its
  see-through edges for good on pygame 2.6, so a level mitten on the same frame showed a
  black box. The sky garden's plain background made it obvious. Fixed in `render.py`
  (`set_alpha(255)`, not `None`), with a test.
