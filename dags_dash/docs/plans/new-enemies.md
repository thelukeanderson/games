# Plan: five new enemies

Five new kinds of trouble. Each is a classic platformer idea done Dag's way: Norwegian
animals and folklore, never copied art or names.

**Status:** built, with the changes noted below. Tests: `tests/test_new_enemies.py`.

| # | Enemy | Map character | What it asks of the player |
|---|-------|---------------|----------------------------|
| 1 | Arctic fox in a den (*fjellrev*) | `v` | timing: wait for it to sink, then pass |
| 2 | Winged lemming | `w` | air play: stomp it twice, or slip under its hops |
| 3 | Tørrfisk cannon | `O` (a tile) | keep moving; jump or stomp the fish it fires |
| 4 | Herring gull (*måke*) dropping sea urchins | `g` | it follows you: keep going, or snowball it |
| 5 | Will-o'-the-wisps (*lyktemenn*) circling a stone | `r` / `R` | read the rotation and slip through |

## How each should feel

### 1. Arctic fox den (`v`)
- **The den:** a dark burrow hole drawn on the ground. The fox lives in the tile
  under it.
- **The cycle:** the fox rises out of the den (16 frames), looks round (70 frames),
  then sinks back (16 frames). It stays hidden for 100 frames before rising again.
- **The rule that makes it fair:** it won't rise while Dag is standing on or right
  next to the den (within 1.5 tiles of its middle). So you can always wait on the
  den, or beside it, for your moment.
- **Hurting and being hurt:** touching it while it's up hurts Dag. It can't be
  stomped. Snowballs, a kicked shell and the Selbu star knock it out. While it's
  hidden it can't be hit, and it can't hurt Dag.
- **Drawing:** clipped at the den, the same way the Glimmer Mole is, so the part
  still underground never shows.

### 2. Winged lemming (`w`)
- **Movement:** a lemming with little white wings that hops along: every time it
  lands it springs up again (vy −4.8). It walks at the lemming's speed.
- **Stomping:** the first stomp knocks off its wings. It becomes an ordinary lemming,
  with stomp points, and Dag bounces. A second stomp flattens it as usual.
- **Other hits:** snowballs, a shell and the star knock it out at once.

### 3. Tørrfisk cannon (`O`)
- **The tile:** a solid tile, an old coastal-fortress cannon. It can be stacked on
  stones to fire from higher up.
- **Firing:** while on screen it fires a dried cod (*tørrfisk*) every 3 seconds. The
  fish flies straight toward Dag's side at 1.3 a frame, through everything, until
  it's well off screen.
- **Holding fire:** like the classics, it won't fire while Dag stands right in front
  of it (within 2 tiles), so you can always get past it. There are at most two fish
  per cannon at a time.
- **Dealing with a fish:** stomping one knocks it out of the air (it tumbles down).
  Touching it from the side or below hurts. Snowballs, a shell and the star knock it
  out.

### 4. Herring gull with sea urchins (`g`)
- **Waking up:** it waits until it is on screen, then flies along the top of the
  screen (around row 2).
- **Following:** it trails Dag, sweeping back and forth a little around him, and can
  keep up with him at full run.
- **Throwing:** every 2.5 seconds it throws a sea urchin (*kråkebolle*), at most
  three on screen at once. Each urchin arcs up, falls, lands and walks toward Dag.
  Urchins are spiky like the hedgehog: they hurt to stomp. Snowballs, a shell and the
  star knock them out.
- **Getting rid of it:** a stomp (if you can reach it), a snowball or the star knocks
  the gull out.
- **Where it stops:** it gives up and flies away off the top of the screen once Dag
  is 12 columns from the flag, so the end of the level is calm. It never comes back
  once knocked out.

### 5. Will-o'-the-wisps (`r` clockwise, `R` anticlockwise)
- **The setup:** a chain of five small lights circling a stone block. The block is
  the tile under the character, which the map must make an `S`.
- **The lights:** spaced 8 units apart from the middle, turning once every 4
  seconds. Each light hurts on touch. They can't be knocked out, but the Selbu star
  goes through them unharmed.
- **The chain:** it passes through walls, as in the classics. Level design keeps it
  out of the floor Dag walks on.

## Stories

### S1. The fox den
- Parse `v`; the world's enemy has `type='fox'` and states `hide`, `rise`, `up` and
  `sink`.
- Hurt on touch only when it's not hidden. Snowball, shell and star kill only when
  it's not hidden.
- Render clips it to the den.
- **Tests:**
  - the full cycle;
  - it waits while Dag is near;
  - touching it while hidden is safe;
  - touching it while it's up hurts;
  - a stomp hurts;
  - a snowball kills it only while it's up.

### S2. The winged lemming
- `w` makes a lemming with `wings=True`. In `update_enemies`, a winged lemming on the
  ground hops.
- `touch_enemy` takes the wings off first.
- **Tests:**
  - it hops;
  - the first stomp leaves an ordinary walking lemming;
  - the second stomp flattens it;
  - a snowball kills it outright.

### S3. The tørrfisk cannon
- `O` is added to TILES and SOLID.
- The world finds the cannons at load (and in rooms) and fires `type='fish'` enemies
  that fly straight.
- **Tests:**
  - it fires on a timer toward Dag;
  - it holds fire when he's close;
  - two fish at most;
  - a fish goes through walls;
  - a stomp knocks it down;
  - a touch from the side hurts;
  - off-screen fish are cleared away.

### S4. The gull and its urchins
- `g` makes a `type='gull'` enemy that ignores tiles and gravity.
- Urchins are `type='urchin'` enemies that move like walkers but touch like the
  hedgehog.
- **Tests:**
  - it stays over Dag;
  - it throws on its timer, at most three urchins;
  - an urchin lands and walks;
  - stomping an urchin hurts;
  - a snowball kills the gull;
  - it leaves near the flag.

### S5. The wisps
- `r` and `R` make a hazard object (in `hazards`) whose box covers the whole circle.
- Its `touch` checks each light against Dag.
- **Tests:**
  - the positions after a quarter turn, both ways;
  - each light hurts;
  - the gaps don't;
  - the star passes through.

### S6. Art, sound and levels
- **Sprites**, drawn in `tools/art_more.js`: fox (rise, up, den hole), wings, the
  cannon tile, the fish, the gull, the urchin and a wisp light.
- **Sounds:** a cannon `boom` and a gull `squawk`.
- **Placements:**
  - fox: 1-3 and 2-4;
  - winged lemming: 1-4 and 2-2;
  - cannon: 3-2 and 5-1;
  - gull: 3-4 (the coast);
  - wisps: 2-3 and 4-4 (caves and the night forest).
- **Level checker:**
  - cannons are standable tiles;
  - `r`/`R` must sit on an `S`;
  - a fox den needs ground under it.

## Review, and what changed
1. **"The block is the tile under the character" was awkward to design with.**
   *Change:* `r` and `R` leave a stone (`S`) behind in their own cell, and that's the
   pivot. Designers place one character and get the stone.
2. **Hidden or waiting enemies could still be hit.** Several places decide whether an
   enemy can be hit: bumping a block under it, snowballs, shells, and the
   enemy-against-enemy turnaround. Each lists the states that can't be hit, and a
   hidden fox would slip through some of those lists.
   *Change:* one helper, `World.hittable(e)`, used everywhere. A fox that is down and
   a salmon that is waiting are never hittable.
3. **Cannons and fish in a cellar.** The cannon list must be part of an area's state,
   or a cellar cannon would fire into the main map. *Change:* `cannons` is added to
   `AREA`.
4. **The gull following at "full run speed" makes it impossible to outrun,** which is
   the whole point of keeping going. *Change:* it flies at up to 2.4. Dag's top run
   speed is 2.7, so a running Dag slowly leaves it behind, but anyone dawdling has it
   overhead.
5. **Round 2 speeds.** Every new enemy speed is written as `base * self.pace`, so the
   second round can scale them all in one place (see `second-round.md`).
