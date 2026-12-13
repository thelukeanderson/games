# The map as a web

Ten realms joined by many roads, instead of five worlds in a row.
**Status:** built. Tests: `tests/test_web_map.py` and `tests/test_realms.py`.

- `game/campaign.py`: the realms, the levels, `ROADS` (every link), and what opens what.
- `game/worldmap.py`: the map Dag walks on, and the whole map (B on the map).
- `game/level.py`, `game/world.py`: the settings, tiles and presses the new realms use.

## The map
- **A level opens once any neighbour on an open road is cleared.** Nearly every level has two or
  more ways on, so a hard level can always be walked round.
- **Every way leads to the Mountain King.** He waits at the end of Jotunheimen until two other
  giants are beaten, whichever two. Counting routes of at most 24 levels there are 3,522, and the
  shortest is 13 levels. `test_there_are_very_many_ways_to_the_king` keeps it a web.
- **Giants guard the roads between realms**, but there is always another road round them.
- **At most four roads from a stop**, as the D-pad has four directions. Each gets the direction
  nearest to where it really goes. A hidden road gets none until it is found.
- **Realms stay in mist until a road reaches them.** Hidden levels, troll tunnels, storehouses and
  Soria Moria's mitten gates work as before. A tunnel shows as a road once it has been taken.
- **Old saves carry on.** Everything open before is still open, and a cleared level never shuts.
- The map scrolls both ways. B shows all of it: pick a found realm and go straight there.

## The new realms
| | Realm | Its trick |
|---|---|---|
| 7 | The Deep Fjord | A current that carries Dag; one level against it, one in the dark |
| 8 | The Storm Isles | Tides that rise and fall, wind, and lightning that crackles before it strikes |
| 9 | Moon Mountain | Low gravity: long floating leaps |
| 10 | The Troll Workshop | Conveyor belts and presses; a troll switch turns the belts round |

Each has three levels: one to learn the trick, one to use it and one that mixes it with older ones.
No new giants: the five there are guard the old realms.

New in a level file: `current`, `tide`, `gravity` and `storm = yes`; tiles `<` and `>` (belts); `p`
(a press, with room under it). `tools/check_levels.py` knows about them. The twelve levels were laid
out by a small script and then checked by a solver that plays the real physics.

## Feel and music
- A blow holds the picture still for a few frames (`FEEL` in scenes.py). Buttons pressed meanwhile
  are kept for the next step. Pads that can rumble do, while they are what is being played on.
- Dag stretches as he jumps and flattens as he lands. Only the picture: his body never changes size.
- Screens melt into each other. The new screen runs at once, so nothing has to be waited for.
- Every realm, giant and village has a tune, written as text in `tools/make_audio.py` and played by
  a small band (lead, second voice, chords, bass, drums). All are evened out to one loudness.

## Finding the way
- `campaign.suggest`: the nearest open level, unless a realm one step easier is at most three roads
  further. Following it clears everything that can be opened (tested). It is only advice.
- `campaign.DANGER`: how hard each realm is, 1 to 5. Set by hand; adjust it after playtests.

## The outer giants
- 7-B, 8-B, 9-B and 10-B hang off each outer realm's last level, so no old road changed. They count
  towards the two giants the King asks for.
- Rules they keep (tested): the intro is harmless, a stomp never costs a hit, only one wave of the
  Kraken's arms is up at a time, every moon stone is down before the Wolf rests, and the Iron Troll
  throws nothing at point blank.

## Ideas for later
Giants for the new realms; a level that ends in two places on the open map.
