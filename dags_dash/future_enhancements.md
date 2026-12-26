# Future enhancements

## Two-player co-op: Dag and his sister

**Status:** step 1 is built: what belongs to a player is kept on the player, and a dozen recorded
runs (`tests/test_same_play.py`) prove that one-player play stays the same. The rest is not built.

A friend picks up a second controller and joins as Dag's sister, **Dagny**, on the same screen.

### How it should feel
- **Join any time.** Press A on a second controller in the middle of a level, and Dagny drops in from
  the sky beside Dag. Hold Start for two seconds to leave. Never a separate mode or save.
- **Helping is the fun.** The game never needs two players, but two can do things one can't.
- **A weaker player is never a burden.** A parent and a child should both enjoy it.

### The rules
| Question | Decision |
|---|---|
| Camera | Follows whoever is further ahead, and never moves faster than now. |
| Falling behind | Off the left edge for two seconds, a player floats back in a snow globe. |
| Dying | No life is lost while the other is alive: the fallen one drifts in a snow globe until the other bursts it. Both down: one life, back to the checkpoint. |
| Lives, gems, mittens, score | Shared. The save stays Dag's. |
| Power-ups | Each has their own. A box gives two when two are playing. The lunchbox is shared. |
| Bumping into each other | They pass through. Jumping on a head gives a higher jump. |
| Carrying | Hold Run next to your partner to carry and throw them, as with a snail's shell. |
| Bosses | Two more hits to beat. A boss goes for the nearer one. |
| Flag | The first to touch it ends the level; the other has five seconds for a bonus. |
| Chase levels | The avalanche goes by the player who is behind, at a gentler pace. |
| Time trials, villages | One player. The Winter Games already have their own two-player play. |

### What has to change
1. **One player becomes a list.** `World.P` is read in nearly every rule. Add `World.players`, keep
   `P` as "the player being updated", and run `update_player` once for each. What belongs to a
   player already lives on the player, except `mount` and `held` (a surprise that has Dag on its
   back or in its hand), which go with the surprises.
2. **Who is meant.** Every use of `P` by enemies, giants and hazards is one of three things:
   "anyone touching me" (loop), "my target" (the nearest), or "the one who did this" (pass it in).
   There are well over a hundred, so this is the real work. Do it one file at a time, with the
   one-player tests passing after each.
3. **Two sets of buttons.** `controls.py` merges every pad and key into one. Give each pad its own
   `Input`, with the keyboard joined to the first. Menus keep listening to everybody.
4. **The camera**, as above, and in a boss arena only once both are in (the late one is brought).
5. **Hatches, vines, pipes, tunnels:** when one goes in, both do.
6. **Art:** Dagny in every pose, size and power-up. `heroSprites` in `tools/export.js` already draws
   Dag in any colours; she needs her own head: plaits and a blue hat, and no beard.
7. **Screen:** a small arrow at the edge for a player off screen, and two power-up icons.

### Steps
| Step | What | Size |
|---|---|---|
| 1 | Player state moved onto the player, with no change in play (**done**) | Medium |
| 2 | `players` list; enemies and hazards | Large |
| 3 | Controllers and joining | Small |
| 4 | Camera, snow globes, dying | Medium |
| 5 | Dagny's art | Medium |
| 6 | Bosses, hatches, chases and rides for two | Medium |
| 7 | Play it with a real friend, and tune | Needs people |

Step 1 is worth doing even if the rest waits.

### Risks
- **It breaks one-player play.** Record a minute of button presses in ten levels first, and test that
  they still lead to exactly the same end.
- **The screen is 20 tiles wide**, narrow for two. If the camera feels like a tether, zoom out a
  little before trying a split screen.
- **Raspberry Pi 5:** the rules cost little; the second player's drawing has to be measured there.

### How to know it is good
A parent and a child play three levels without being told the rules, laugh at least once, and nobody
asks to stop because they are always waiting or always dying.

## Other ideas kept for later
- A level builder on the Pi, with levels to share as text files.
- A kicksled race, and downhill now that there are skis.
