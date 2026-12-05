# Plan: swimming

Water that Dag swims through: flooded bonus rooms, and one level underwater, the fjord
itself.

**Status:** built, with the changes noted below. Tests: `tests/test_swim.py`.

## How it should feel

- **In water:**
  - Dag sinks slowly (gravity about a seventh of normal, falling no faster than 1.3).
  - Each press of jump is a swim stroke, pushing him up (vy -2.4), as often as he likes.
  - Holding left or right swims slowly (top speed 1.3), and running doesn't make it
    faster.
  - On the bottom he walks slowly.
- **The surface:** a stroke at the surface lifts him out with a small hop, enough to
  climb onto a ledge at water level.
- **Snowballs** fly straight and slowly in water (no bouncing) and still knock out
  enemies.
- **Stomping doesn't work underwater:** touching an enemy in water hurts Dag.
- **New enemy, the jellyfish** (*brennmanet*): drifts slowly up and down, pulsing. It
  can't be stomped; snowballs and the Selbu star knock it out. It lives only in water.
- **Death:** falling out of the bottom of the screen still kills, so underwater levels
  need a sea floor.
- **Looks and sound:** bubbles rise from Dag. The water is drawn as a blue tint with a
  wavy, light surface line. Underwater levels have their own calmer song.

## Stories

### S1. Water in the level format
- A level setting `water = <row>`: every row from that one down is water, across the
  whole map. `water = 0` is a fully underwater level.
- Rooms get `room_water` (see the bonus rooms plan).
- `World.in_water(body)` is true when the middle of the body is below the surface.
- Tests: parsing, `in_water` at the surface and below it.

### S2. Swimming physics
- `update_player` branches on `in_water(P)`: slow gravity, strokes on every jump press,
  slow horizontal speed, no coyote time or jump buffer, and a surface hop.
- Crouching is not possible in water.
- Items (berry, star, life) fall slowly in water.
- Tests: sinking slowly; a stroke rises; repeated strokes; top swimming speed; walking
  on the bottom; leaving the water at the surface onto a ledge; a pit still kills.

### S3. Enemies and snowballs in water
- In water, touching any enemy hurts Dag (no stomps). The star still knocks enemies out.
- Snowballs in water travel straight at about 2.2 with no gravity, and vanish after
  about a second.
- Lemmings, snails and hedgehogs walk on the sea floor at half speed.
- Jellyfish: a new entity `m` (`'jelly'`). It bobs between its start row and three tiles
  above it. Snowballs and the star knock it out; it can't be stomped.
- Tests for each.

### S4. Drawing and sound
- **Art:**
  - a `swim` pose in `drawHero` (legs kicking, arms stroking), exported for
    small/big/frost in each look;
  - a jellyfish sprite (4 frames);
  - a bubble (drawn live as a small circle, no sprite needed).
- **Renderer:**
  - a translucent blue water overlay below the surface, with a light wavy line at the
    surface;
  - a bubble now and then from Dag's mouth (the world emits them as parts);
  - Dag in the `swim` pose whenever he is in water and not standing on the bottom.
- **Sound:** an `underwater` song in `make_audio.py` (slow, flowing, 3/4 feel), and a
  soft `stroke` sound effect.
- Tests: drawing in water in every look; the music choice.

### S5. Content: an underwater level
- Replace 3-3 (Midnight Sun Cliffs) with **"Under the Fjord"**: `water = 2`, a sea floor
  with gaps, jellyfish, snails on the floor and a couple of currents of gems. The old
  3-3 stays in git history. The campaign keeps 4 levels per world, so the tests and
  saves are unchanged.
- One flooded bonus room.
- The level check learns that in water Dag can go anywhere he can swim to, so
  reachability is a flood fill through open water.
- Update the README.

## Risks
- **Levelcheck in water:** water changes reachability, so S5 needs it, or 3-3 fails the
  check.
- **Replacing 3-3** throws away an existing level. A player who already cleared 3-3
  keeps it as cleared, and their best score stays.

## Review, and what changed

Checked against the code, and against the revised bonus rooms plan:

1. **Water belongs to the level object.** With rooms switching `self.L` (bonus rooms
   review, point 1), `in_water` just reads `self.L.water`. A room's `room_water` becomes
   that room level's `water`. No extra plumbing is needed.
2. **The level check needs real swimming,** not just "standing places": any open cell in
   water is somewhere Dag can be, connected to its open neighbours. From the surface row
   he can jump as from the ground. This is S5's first task, before building the level.
3. **Particles stay in the world.** Bubbles are added by `World` with `self.rand`, never
   by the renderer, as fixed for star sparkles in the last review.
4. **Music:** `PlayScene.song()` picks `underwater` for levels that are mostly water
   (`water <= 3`). `underwater` joins `HURRY_SONGS` so the clock's faster version exists.
5. **Enemy speed:** walkers stay at their normal speed in water. Halving it means
   changing `vx` in and out of water for every enemy, which is fiddly for little gain.
   S3 drops it.
6. **Replacing 3-3:** saves store mittens by number and a checkpoint per level. Both
   still work with a new 3-3: found mitten numbers stay found, and a saved checkpoint
   resumes at the new level's checkpoint. Noted in the README.
7. **Salmon** are not placed in water levels; they are for gaps over water seen from
   above.

## Found while building

- **The flag and the hut need dry land.** With `water = <row>` covering the whole map,
  the end of an underwater level would be underwater too. *Change:* an optional
  `shore = <column>` setting says where the water ends (0 means it never does), so
  "Under the Fjord" finishes on a beach with its flag and hut. `in_water`, the water
  drawing and the level check all respect it.
- **A name clash:** `World.water(x)` already exists (the stretch of open water a salmon
  leaps in). It is renamed `pool(x)`, so `water` only ever means the level's water line.
