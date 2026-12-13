# Moves, map branches and Soria Moria

Eight enhancements from comparing the game with the Super Mario series. **Status:** built.
Tests: `tests/test_moves.py`, `tests/test_map_extras.py`.

| # | What | Where |
|---|------|-------|
| 1 | Mitten gates (20 / 35 / 50) to a sixth world, with its own `gold` theme | `campaign.GATES`, `campaign.SORIA` |
| 2 | Carrying and throwing shells; shells break bricks and open boxes | `World.update_carry`, `shell_hit` |
| 3 | The 20 levels reworked, each around one idea, with raised ground | `levels/` |
| 4 | Ground pound | `World.update_pound` |
| 5 | The lunchbox (a reserve power-up) | `World.store`, `use_reserve` |
| 6 | Troll switches (`t`) | `World.swap_bricks` |
| 7 | Secret exits, hidden levels, a branching map | `campaign.SECRETS`, `neighbours` |
| 8 | Storehouses: a barrel-shuffling game | `scenes.StabburScene` |

## Decisions
- **Mittens are counted, not spent**, so a gate never takes anything away. The main road's 60
  are enough for every gate; hidden levels are never required.
- **A secret flag sits in a level's room**, not on the main map, so nobody finds it by just
  running right. Both exits count the level as cleared.
- **A troll switch pops up again** when its spell ends, so a missed crossing never leaves Dag stuck.
- **Down just above the ground is an early crouch**, not a pound, so running slides still work.
- **The lunchbox is opened from the pause menu**: a two-button pad has no button to spare.
- **Mitten numbers are unchanged** in the reworked levels, so old saves stay right.
- Round 2 hides the secrets and refills the storehouses; mittens, the lunchbox and the golden
  castle's gift are kept.

## Found while building
- Pounding at the map's edge looked up a tile that was not there. Dag is now kept on the map.
- A shell thrown straight up landed touching Dag, who then kicked it. It now goes up beside him.
- Growing big in a tunnel one tile high put Dag's head in the roof. He now grows crouching.
