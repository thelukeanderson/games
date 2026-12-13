# The Winter Games

Villages between worlds, each with a winter sport to win back its stolen winter light, and all of
them together on the title screen.
**Status:** three villages are built: 1-V (curling), 3-V (ski jumping) and 4-V (biathlon), and the
Winter Games. Tests: `tests/test_curling.py`, `test_skijump.py`, `test_biathlon.py`, `test_wintergames.py`.

- `game/curling.py`: the rules, the ice and the troll. No drawing, no buttons.
- `game/skijump.py`: the hill, the flight, the points and the puffin. No drawing, no buttons.
- `game/biathlon.py`: the course, the pulse, the range and the hare. No drawing, no buttons.
  `game/racing.py`: biathlon on the screen.
- `game/wintergames.py`: the title screen's choice of events, the cards between them and the cup.
- `game/village.py`: the village screen, what is said in each village (`SPOTS`), what every sport
  shares (`EventScene`), and the curling match. `game/jumping.py`: ski jumping on the screen.
- `campaign.VILLAGES`: each village and the boss that opens it. Medals are in the save (`medals`).

## Decisions
- **Curling is won with the broom.** At first the marked push stopped on the middle by itself and
  sweeping only spoiled it. Now frost lies across the ice, so a marked push falls short unless it is
  swept; sweeping costs puff, leaves a clean path for later stones, and can lean the stone. A ring
  shows where it will stop. Simulated over 250 matches of straight pushes: about 18% are won without
  sweeping, 24% by hammering B, and 65% by sweeping when the ring falls short,
  leaning the stone back to the middle.
- **Steinar plays by the same rules**: he sweeps, lays guards and curls round them.
- **Always optional.** A village hangs below a boss on the map, like a storehouse.
- **Short:** two ends of three stones each, with an extra end only if it is level.
- **The first win gives an extra life and the first gold a Selbu star**, once each, so curling
  is not a way to collect lives. A match against a friend gives nothing.
- **Medals are kept in round 2**; the village opens again after its boss.

- **The puffin plays by Dag's rules**: the same button, lean and wind, only with slower reactions.
  It jumps first, so Dag knows what to beat; holding A hurries it along.

- **The landing counts in ski jumping.** Standing flat used to cost 4 style points, less than one
  wind gust; now it costs 9. Simulated over 300 matches: only letting go of the bar wins 0%, springing
  alone 4%, a beginner 27%, an average player 67%, a good one 97%.
- **Biathlon hangs on one number, the pulse.** Every stroke raises it, a tuck lowers it, and it sets
  how far and how fast the sight sways. So there are three skills (rhythm, when to rest, when to
  fire) with one button and Down. Simulated over 200 races: mashing wins 0%, a beginner 0 to 10%, an
  average player about 80%, a good one nearly all; gold (by 10 seconds) is for those who ease off
  before the range. `tests/test_biathlon.py` holds the players and checks their order.
- **Harald the hare** skis fast and fires too soon: he hits five or six of ten.
- **Friends ski one after the other**, as they share the buttons. Blue sees red's race as a ghost.
- **The Winter Games touch no save.** Everything in them is open from the start: they are for
  friends, and a friend should not need a save that has got to World 4.

## Ideas for later
A kicksled race and downhill; a reward for bringing every light home.
