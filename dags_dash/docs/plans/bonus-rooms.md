# Plan: bonus rooms (root cellars)

Some levels have a hatch in the ground. Press **Down** on it and Dag climbs down into a
small root cellar (a *jordkjeller*) full of gems. A door at the far end lets him out
again, further along the level, out of a second hatch.

**Status:** built, with the changes noted below. Tests: `tests/test_rooms.py`.

## Design

- **The hatch** is a new tile `K`: solid ground with a wooden trapdoor drawn on it. Dag
  enters by standing on it, fully or mostly, and pressing Down. Entering takes priority
  over crouching.
- **The exit** is a hatch `K` in the main map. Dag rises out of it at the column given by
  a new setting, `exit = <column>`. A level with a room must have both.
- **The room** is a second map in the same level file, after the main one:

  ```
  [room]
  ...15 rows...
  ```

  It can be any width, at least one screen (20 columns). Dag starts in it at the column
  given by `room_start` (default 2), dropping in from the top. The door out is a new
  tile `D` (two tiles tall, drawn as a cellar door), which Dag goes through by walking
  into it.
- **Room settings:** `room_theme` (the look of its walls; default `cave`), and
  `room_water` for flooded rooms (see the swimming plan).
- **While in the room:**
  - The clock keeps running.
  - The camera clamps to the room's width.
  - Dying in the room is like dying anywhere: back to the start or the checkpoint.
  - Mittens can be hidden in rooms. They are numbered after the main map's, still three
    in all per level.
- **Transitions:** going in, Dag sinks into the hatch (about half a second), the screen
  fades to black and back, and he drops into the room. Going out, he steps through the
  door, fades, then rises out of the exit hatch. Nothing else moves during a transition.

## Stories

### B1. Level format
- `Level` gets `room` (a sub-level: rows, ents, len, theme), plus `exit` and
  `room_start`.
- `parse` reads an optional `[room]` block. Room entities (gems, mittens, enemies,
  springs) go in the room's own list.
- Tiles `K` and `D` are added. `K` is solid. `D` is not solid (it is drawn over the room's
  back wall) and is found by the world.
- **Validation:** a room needs `exit`, at least one `K` on the main map, and a `D` in the
  room. `exit` must have a `K` on the ground under it, and the room must be at least 20
  columns wide.
- Tests for each error, and that a level without a room is unchanged.

### B2. Areas in the world
- `World` keeps the state that belongs to a map in an *area*: rows, enemies, items,
  platforms, springs, hazards, mittens, multi-gem counts and bumps. `self.area` is
  `'main'` or `'room'`.
- `enter_room()` and `leave_room()` swap the areas over, and put Dag and the camera in
  place. Everything else (score, gems, time, size, star, checkpoint) carries over.
- A `transition` state: `'down'` (sinking into the hatch), `'fade'`, `'up'` (rising out
  of the exit hatch). `state` stays `'play'`, but `update_player` is skipped while a
  transition runs.
- Pressing Down on a hatch starts the transition. In the room, overlapping the door
  starts the way out.
- Things that use `self.L.len` or `self.L.theme` must use the current area's: camera
  limits, `solid_at`, the renderer's background and tiles.
- Tests:
  - entering and leaving put Dag where they should;
  - room things don't exist in the main map, and the other way round;
  - the room's state is kept if he could go back (he can't, but bumped boxes stay
    bumped);
  - hatches only work on the ground and when pressing Down;
  - the clock keeps running;
  - dying in the room restarts in the main level.

### B3. Drawing
- Tiles `K` (a trapdoor on the ground tile) and `D` (a cellar door) are added to
  `tilesFor` in `art.js`, so every look gets them.
- The renderer draws the current area: its tiles, and the background of `room_theme`.
- The fade is a black overlay whose alpha follows the transition.
- Dag sinking or rising is clipped at the hatch so he appears to go through it.
- A test draws a level with a room, in the room and during each transition, in every
  look.

### B4. Mittens and the level checker
- Mittens are numbered: main map first, then the room.
- `levelcheck`:
  - the main route must not need the room;
  - the room's door must be reachable from `room_start`;
  - mittens in the room must be reachable from `room_start`.

### B5. Content
- Rooms in two or three levels, e.g. 1-2 (a meadow root cellar) and 3-1. Maybe one in
  the Troll Caves, with a flooded room once swimming exists.
- Rooms give gems, or an extra life.
- Update the README and the `level.py` docstring.

## Risks
- **The world assumes one map:** `rows`, `L.len` and `L.theme` are read in many places.
  Go through every use of `self.L.` in world.py, render.py and bosses.py. Rooms are not
  allowed in boss levels.
- **Saved checkpoints:** the save only stores the checkpoint column, which is in the main
  map, so there is nothing to change there.

## Review, and what changed

Checked against the code:

1. **Simpler design: switch the world's level instead of swapping its fields.**
   `self.L.len` is read in 7 places in world.py and `w.L.theme`/`w.L.len` in 7 in
   render.py, plus `rows` in 11 places. Rather than routing all of these through a new
   "area", the room becomes its own `Level` object. It shares the main level's id, name
   and time, and has no flag, checkpoint or wind. Entering the room swaps `self.L`,
   `self.rows` and the per-map lists; leaving swaps them back. Every existing use keeps
   working, and B2 shrinks to: build both maps at the start, and swap them.
2. **`parse` reads every line after `[map]` as the map.** It must stop at `[room]`.
   Room settings (`room_theme`, `room_start`, `room_water`) live in the header with the
   others.
3. **Mittens:** `levelcheck` counts mittens in the main map only, so it must count main
   plus room (still 3).
4. **Clear things in flight when switching:** snowballs, particles and the ridden
   platform (`riding`). Otherwise a snowball thrown in the main map turns up in the room.
5. **Starting from the checkpoint** skips enemies near it only in the main map, never in
   the room.
6. **No rooms in boss levels:** this is checked in `parse`.
7. **Hatch versus crouch:** both use Down on the ground. The hatch check runs first, then
   crouching.
8. **The camera** snaps on entering and leaving (no glide), so the room starts framed.
