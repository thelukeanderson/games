# The Winter Games

Villages between worlds, each with a winter sport to win back its stolen winter light.
**Status:** the first village (1-V, curling) is built. Tests: `tests/test_curling.py`.

- `game/curling.py`: the rules, the ice and the troll. No drawing, no buttons.
- `game/village.py`: the village screen, and the match on the screen.
- `campaign.VILLAGES`: each village and the boss that opens it. Medals are in the save (`medals`).

## Decisions
- **Always optional.** A village hangs below a boss on the map, like a storehouse.
- **Short:** two ends of three stones each, with an extra end only if it is level.
- **The first win gives an extra life and the first gold a Selbu star**, once each, so curling
  is not a way to collect lives. A match against a friend gives nothing.
- **Medals are kept in round 2**; the village opens again after its boss.

## Ideas for later
Ski jumping (after World 3), then a kicksled race, biathlon and downhill; a reward for
bringing every light home; a Winter Games choice on the title screen.
