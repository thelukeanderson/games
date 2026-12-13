# The Winter Games

Villages between worlds, each with a winter sport to win back its stolen winter light.
**Status:** two villages are built: 1-V (curling) and 3-V (ski jumping).
Tests: `tests/test_curling.py`, `tests/test_skijump.py`.

- `game/curling.py`: the rules, the ice and the troll. No drawing, no buttons.
- `game/skijump.py`: the hill, the flight, the points and the puffin. No drawing, no buttons.
- `game/village.py`: the village screen, what is said in each village (`SPOTS`), what every sport
  shares (`EventScene`), and the curling match. `game/jumping.py`: ski jumping on the screen.
- `campaign.VILLAGES`: each village and the boss that opens it. Medals are in the save (`medals`).

## Decisions
- **Always optional.** A village hangs below a boss on the map, like a storehouse.
- **Short:** two ends of three stones each, with an extra end only if it is level.
- **The first win gives an extra life and the first gold a Selbu star**, once each, so curling
  is not a way to collect lives. A match against a friend gives nothing.
- **Medals are kept in round 2**; the village opens again after its boss.

- **The puffin plays by Dag's rules**: the same button, lean and wind, only with slower reactions.
  It jumps first, so Dag knows what to beat; holding A hurries it along.

## Ideas for later
A kicksled race, biathlon and downhill; a reward for
bringing every light home; a Winter Games choice on the title screen.
