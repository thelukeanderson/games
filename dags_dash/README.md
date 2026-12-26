# Dag's Dash

A platformer campaign about Dag, a little Norwegian man running home. It started as
`pips_dash/Pips-Dash.html` (still playable in a browser) and was rewritten in Python and pygame,
so it runs as a native game, keeps your progress and can grow.

**The game:** ten Norwegian realms joined by a web of roads. Five have four levels and a giant:
the Fjord Meadows (the Great Moose), the Troll Caves (the Glimmer Mole), the Midnight Sun
Cliffs (the Sea Eagle), the Northern Lights Forest (the Forest Troll) and Jotunheimen (the
Mountain King, fought to Grieg's *In the Hall of the Mountain King*). Around them lie the Deep
Fjord (the Kraken), the Storm Isles (the Draug), Moon Mountain (Hati the Moon Wolf), the Troll
Workshop (the Iron Troll) and Soria Moria. That's 39 levels with three hidden mittens each, 7 side levels without any, and 9 giants, a world map and three save slots. A waffle heart makes Dag
big; a frost crystal lets him throw snowballs that bounce along the ground. Lemmings and
snails can be stomped; hedgehogs can't. Salmon leap out of the fjord gaps (stomp them or keep clear).

Hidden around the levels: a gold Selbu star in some bricks (a few seconds of invincibility,
knocking out anything Dag touches), Dag's red bobble hat for an extra life (in some boxes,
and in hidden boxes that only show up when Dag jumps into them from below) and springboards
(hold jump as you land to go much higher). Passing a level's checkpoint makes small Dag big
again, and he is big when he starts again from it. Stomping many enemies without landing, or knocking out many with one kicked shell,
earns extra lives. At 100 seconds left the clock warns you to hurry and the music speeds up.

Some levels hide a root cellar: stand on a wooden hatch in the ground and press Down to
climb in. It's full of gems, and its door lets you out of another hatch further along.
In the last two boss arenas (the Forest Troll's and the Mountain King's), a hollow-log
pipe stands at each end: press Down on top of one to pop out of the other. Whatever the boss
throws stops at the pipes. A power-up box also hangs in each of those arenas.
Big Dag can crouch (Down) to duck, slide under low overhangs and crawl through them.

In water Dag swims: every press of jump is a stroke, he sinks slowly in between, and a
stroke at the surface lifts him out. Nothing can be stomped under water, and lion's mane
jellyfish sting from every side (snowballs and the Selbu star still work). Level 3-3 is
now **Under the Fjord**, a swim along the bottom of the fjord to a beach, and the 3-1
cellar is half flooded. (A save that had cleared the old 3-3, a windy ridge, keeps it
cleared.)

More trouble along the way:
- **Arctic foxes** pop out of their dens, but never while Dag stands right by one.
- **Winged lemmings** hop along; the first stomp knocks their wings off.
- **Tørrfisk cannons** fire dried cod straight at Dag, through anything, though never
  at point blank. A stomp knocks a fish out of the air.
- **A herring gull** follows Dag along the coast in 3-4, throwing spiky sea urchins.
- **Will-o'-the-wisps** circle stones in the caves and the night forest; time your way
  past them.

Some planks fall soon after Dag lands on them, and come back later. Balance lifts hang two
planks on one rope: Dag's weight lowers one and hauls up the other, and if a plank is
hauled up to the pulleys the rope snaps.

Bump a vine box and a rowan vine grows to the sky. Press Up to climb it, and A or a sideways
jump to let go. In 1-3 and 4-1 it leads to a sky garden full of gems (and one of the level's
mittens); the garden's gate drops Dag back into the level further on.

Secrets: two troll tunnels hide behind invisible boxes, one in World 1 and one in World 2.
Press Down on one to skip ahead to a later world (the level you leave counts as cleared;
the levels skipped stay locked until reached the normal way). Finish a level with a 1, 3
or 6 as the clock's last digit for that many fireworks over the hut, 500 points each.

Beat the Mountain King and the save offers **round 2**: the whole journey again, harder.
Lemmings are snails, enemies are faster, every second power-up box holds a gem, the clock
starts with three quarters of the time, and bosses take two more hits. Mittens and best
scores carry over, and the save shows a gold star once the game is beaten.

**More moves.** Press Down in mid-air for a **ground pound**: big Dag smashes down through
bricks, boxes open from above, and the thump flips hedgehogs. Hold Run beside a snail's shell
to **carry it**; let go to throw it (with Up: straight up; with Down: set it down). A sliding
shell breaks bricks and opens boxes. Spare power-ups go in Dag's **lunchbox** (top right):
pause and choose OPEN LUNCHBOX to use what is in it. Landing on a **troll switch** turns
bricks into gems and gems into bricks for ten seconds.

**Wall jumps.** Jump at a wall and Dag slides down it slowly; jump again and he springs off the
other way. Between two walls he can climb as high as they go.

**Three more power-ups.** All are out of the way, and no level needs one to be finished:
- **The eagle cloak**: hold jump while falling to glide. Warm winds lift him.
- **The ram's horns**: press Run to charge through enemies and cracked rock.
- **The trolls' brew**: small as a mouse, Dag fits through mouse holes and can run across water.

**The runs.** Four levels off the main road, with no mittens to look for. On **skis** (5-5) the slopes do
the work, Down tucks and Run in the air is a spin, as long as he lands it. An **avalanche** (5-6) and
a **cave-in** (2-5) come after him, and the **mine cart** (10-4) has no brakes at all.

**The haunted church** (8-4, beyond 8-2). Press Up at a door to go through it. Some doors lead on, some
lead back, and some are not doors at all: they go up in smoke and let a gjenganger out. One wall hides a
troll tunnel to Jotunheimen. Beyond it lies **the restless crypt** (8-5), where the walls themselves move:
some rise out of the floor and lift Dag, others come down from the ceiling, and all of them shake first.

**Trolls on the roads.** Stone-throwing trolls wander the map, one in each of four realms, each with an arena of its own, and move each
time Dag clears a new level. Walk into one and it is a fight on one screen: knock out every thrower and it
drops something for the lunchbox. Lose three times and it gets bored and leaves. The whole map (B) shows where they are. They turn up in some
late levels too, and in **the trolls' armoury** (10-5, beyond the mine cart) with their powder, drums,
music blocks and Garm.

**A drum, a ring and a ghost.** Bump, pound or send a shell into a **thunder drum** and every enemy
standing on the ground on the screen is knocked out, once. Jump through a **rowan ring** and eight
rowan berries appear for twelve seconds: find them all for a power-up (or an extra life, with the
best already on), or miss some and the ring comes back for another try. A **gjenganger** floats after
Dag through walls and all, but only behind his back: look at it and it hides its face and stops.

**Bukken the goat.** Land on his back to ride him. Run bites whatever is in front of him (a gem for
each), jump again in the air for another hop, and his hooves don't mind spikes. Whatever hurts Dag
only frightens the goat, who bolts: jump on again to catch him. Down and jump together hops off. Ride him to
the flag and he comes along to the next level, though he waits outside where a giant lives.

**More trouble, and more fun.** **Garm** the hound growls, then lunges as far as his chain goes; a ground
pound on his post sets him free. Stomp a **powder keg** to light it, then kick or throw it: it blows
open bricks and cracked rock. **Music blocks** bounce Dag, higher with jump held, and play a tune.
The very top of a flagpole is worth an extra life.

**A surprise in every level.** One thing in each of the 39 happens nowhere else. Go and find them.

**Creatures of the outer realms.** Eels and crabs under the fjord, storm petrels and thunder sheep
(bounce on them, but not while they crackle) on the isles, moon hares and floating moon calves on the
mountain, clockwork trolls and steaming kettles in the workshop.

**Music that builds.** Big drums join in when a giant is half beaten or an avalanche is close behind.

**The card after a level** shows the time, the gems, the score against your best and any new mittens. Press a
button to go on, or wait a moment.

**A web of roads.** Clearing a level opens every level next to it (each new road is laid stone by
stone; press any button to skip that), so there are thousands of ways
home: go round a level you don't like, or head for the realm you want. The Mountain King lets Dag in
once two other giants, any two, are beaten. Walk with the D-pad; press B to see the whole map, travel
to any realm found so far, or save and quit. Each outer realm has a trick of its own: currents,
tides and lightning, light moon gravity, and conveyor belts with stamping presses.

**The outer giants.** Each is beaten with its realm's own trick. The Kraken drinks the fjord dry
and can then be stomped; the Draug has to be hit by the lightning he calls down on Dag; run under
the Moon Wolf's great leaps until it is out of breath; and lead the Iron Troll under a press.

**Normal or relaxed.** A new game asks which. Relaxed means five lives, no clock, giants a quarter
slower that take one stomp less, and, after five falls in one level, a road past it (any but the
Mountain King). On the normal way five falls bring an offer to change. Change it any time in
Options, from the pause menu.

**The story.** Pictures at the start, after each giant and at the end, where the map shows the
very way this player took home, and the giants they beat come to the party. B skips.

**What mittens are for.** In Bestefar's cabin, by 1-3 on the map, every mitten found hangs on the
wall, and 10, 25, 45, 70, 95 and all 117 of them each earn Dag an outfit.

**Bestefar's Arcade.** Press Up in the cabin to play the old cabinet in the corner: six games
(Northern Lights, Sled Run, Brown Cheese Tower, Snowball Fort, Ice Fishing and Reindeer Round-up),
each with its table of the five best scores and their three letters. A game costs 10 gems, and
today's challenge is free once a day: the same game and the same layout for everyone that day.

**Two can play.** Dag's sister Dagny joins in the middle of any level: press A on a second controller, or
choose PLAY TOGETHER in the pause menu (with one controller the friend takes that or half the keyboard;
the screen shows the keys). PLAY ALONE AGAIN lets her go home. Whoever falls while the other is up drifts
in a snow globe until the other touches it; only when both are down is a life lost. Fall too far behind and a
globe fetches you. A power-up box has one for each, landing on the other's head is a way to jump higher, and
giants stand two hits more. Down and Run together beside the other lifts them overhead: they stay up while Run
is held, and letting go throws them (forwards, straight up with Up held, set down with Down held). In flight they
knock out what they hit; held, they can throw snowballs or jump off. When one is at the flag the other has five
seconds to get there too, for twice the points of that height. Lives, gems, mittens and the save are Dag's. Time trials and Today's Three are for one.

**Leave the title alone** for twenty seconds and the game plays itself, a different level each time. Press
anything to go back.

**Today's Three.** Press Down in the cabin, at the calendar: three levels in a row against one clock,
with a twist that changes every day (low gravity, darkness, half the time, thunder, or faster
creatures). Everyone gets the same three on the same day. Dag has five lives for it, and his own lives
and gems stay out of it. The first finish each day earns an extra life, and the days in a row are counted.

**Ground with a mind of its own.** Some levels go further than left to right: 5-4 is a tower, six
screens straight up; 6-2 runs right to left; the hollows in 2-3 flood once Dag is in; 10-1's
belts roll the screen on by themselves. Thin ice cracks and gives way, drifts of snow can be
ploughed through at a run, a grassy patch may be a stash to ground-pound open, and a wall that
shimmers when Dag is close is no wall at all.

Stop at a door, a hatch, a pipe or a tunnel and the button for it shows over Dag's head (turn it off with
Bestefar's tips, in Options).

Lost? A green arrow and flag on the map point to a good next level, and the little mountains
under a realm's name say how hard it is, from one to five.

**Bestefar teaches.** Dag's grandfather stands by the road where a new move is first useful, and
shows how it is done and on which buttons. Nothing dangerous comes near him. Once he has shown a
move, stand still by him to see it again. Turn him off in Options.

**Time trials.** Press A on a level you have cleared and choose TIME TRIAL. Dag starts small with
nothing packed, and your best run races you as a ghost. Trying costs no lives, and nothing found
in a trial is kept. The giants' levels have no trials.

**A map with secrets.** Four levels hide a second flag in their cellar or sky garden. Each
opens a hidden level (1-S, 2-S, 3-S, 4-S), and clearing that opens a
shortcut further on. Below each world's second level stands a **stabbur**, a storehouse: watch
the prizes, follow the barrels as they are shuffled, and pick one (once per round). Mittens
open the gates to a secret sixth world, **Soria Moria**: 20, 35 and 50 of the 117 there are.
Its road starts above 1-1, and reaching the golden castle means Dag
starts every level big from then on.

**The curling village.** Beat the Great Moose and a village opens below it on the map. The
trolls have taken its winter light, and Steinar the troll only gives it back to someone who
beats him at **curling**. Up and Down aim, Left and Right choose the curl, A starts the push
meter and A again lets go; tap B to sweep while your stone slides. Frost slows a stone,
so sweep it away, but mind your puff; hold Up or Down as you sweep to lean the stone, and watch
the ring that shows where it will stop. Win by one, two or three
for a bronze, silver or gold medal, or take turns with a friend on the same controls.
Steinar also has twenty **puzzles**: trick shots laid out on the ice, from knocking out his stone
to stopping on the button behind two guards, each worth up to three stars.
`python3 main.py --level 1-V` goes straight there.

**The ski jump village.** Below the Sea Eagle, the puffin Lunde has the next winter light. A lets
go of the bar, A again at the very edge springs, Left and Right keep the balance in the air, and
A just before the snow makes a telemark landing. B in the air waves to the crowd: five animal
judges love it, but it rocks the balance. Wind flags by the hill show the wind, and the hill
keeps its record. Two jumps each; metres and style make the points.
`python3 main.py --level 3-V` goes straight there.

**The biathlon village.** Below the Forest Troll, race Harald the hare. A is a stroke: let the skis
glide until the bar is full before the next. Down tucks, for speed downhill and to get your breath
back. On the range the sight sways with your pulse, A fires, and every miss is a lap of the penalty
loop; hold B to hold your breath, until you must gasp. The last range's targets move, and skiing
right behind Harald saves strength. `python3 main.py --level 4-V` goes straight there.

**The Winter Games.** On the title screen: all three sports for the cup, with a friend on the same
controls or against the villages' champions, or just one of them. No save is needed or changed.
**The Championship** there is three cups for each sport against sharper and sharper rivals, and
once all nine are won, the final against the Champions of the North.

## Playing

To make a program to double-click, or to send to a friend, see `docs/sharing.md`.

```
pip install pygame          # once (on a Raspberry Pi: sudo apt install python3-pygame)
python3 main.py             # windowed;  --fullscreen for full screen
python3 main.py --level 2-3 # jump into one level to try it (nothing is saved)
python3 main.py --playtest Kari   # a playtest with saves of its own: see docs/playtest.md
```

| | Keyboard | Gamepad |
|---|---|---|
| Move | Arrows / WASD | D-pad |
| Jump | Up / Z / Space | Up / A |
| Choose (menus) | Z / Space / Enter | A |
| Run, throw snowballs, back | X / Shift | B |
| Crouch (when big): duck, slide, crawl | Down / S | D-pad down |
| Ground pound (in the air) | Down / S | D-pad down |
| Carry a shell; let go to throw | hold X / Shift | hold B |
| Pause | Enter / Esc | Start (or hold Down + A + B) |
| Fullscreen / mute / FPS | F / M / F3 | |

Any USB gamepad works. Cheap pads number their buttons differently, so if A and B are
wrong, set them in **Options → Set up controller**. Everything can be played with only a
D-pad and two buttons. On a pad with no Start button, hold Down + A + B for a second and a
half to pause. Jumps are forgiving: a jump pressed just before landing, or just
after running off a ledge, still counts. The pause menu shows the controls and the mittens
found so far. It also has QUIT GAME, which asks once more and then closes the game. As with
leaving to the map, whatever was picked up in the unfinished level is given back.

**Options → Theme** picks the look, and it changes straight away:

- **Norway** (the default): fjords, red cabins, birch, stave churches and the Norwegian flag.
- **Colorful**: the original bright look, with sunny hills, crystal caves and sunset mesas.
- **Dark**: Norway at night, with dark skies, dimmed scenery and near-black menus. Dag and
  everything that can hurt him keep their colours, so they stay easy to see.

Saves and settings live in `~/Library/Application Support/DagsDash` (macOS) or
`~/.local/share/dagsdash` (Linux), one file per slot (`slot1.json` ...). The game saves when
you start a new game, clear a level, lose a life, leave the map, and when it closes (even if
it crashes). Each save is written safely (a power cut mid-save leaves the old file), and the
save before it is kept as `slotN.json.bak`, which the game falls back to if a save file is
ever damaged. A small "SAVED" note shows each time; if a save cannot be written (a full
disk), the game says so instead and keeps going.

Passing a level's checkpoint raises a little pennant and is saved straight away, so after
closing the game the level starts again from the checkpoint (with any mittens found before
it). Restarting the level from the pause menu, clearing it, or running out of lives forgets
it.

A level only counts once it is cleared: quitting, restarting or closing the game mid-level
puts back the lives, gems, score and power-up Dag came in with. Running out of lives sends
you back to the map with your progress kept.

## How it is put together

```
main.py              start here
game/
  world.py           one level being played: physics, enemies, blocks, items (no drawing)
  body.py            anything that moves;  moves.py: power-ups, walls, skis, the cart and what chases Dag
  together.py        two players in one world: snow globes, sharing;  joining.py: the screen where a friend joins
  partners.py        lifting and throwing each other, and the race to the flag
  creatures.py       the outer realms' creatures;  surprises.py: each level's own surprise
  classics.py        the thunder drum, the rowan ring, the gjenganger, Garm, powder kegs and music blocks
  goat.py            Bukken the goat, and riding him
  bosses.py          the giants and what they throw
  render.py          draws a World;  scenes.py: the screens (title, play, pause, ...)
  worldmap.py        the map and the whole map;  ui.py: what every screen and menu shares
  lessons.py         what Bestefar teaches, and when;  teaching.py: the panel it shows in
  trials.py          best times and ghosts;  trialrun.py: the time trial on screen
  playlog.py         the playtest diary (tools/playtest_report.py reads it)
  story.py           the story's pictures, and the way home
  cabin.py           Bestefar's cabin;  outfits.py: what mittens earn
  arcade.py          Bestefar's Arcade on screen;  arcadegames.py: the six games' rules
  demo.py            the game playing itself behind the title (assets/demos.json)
  daily.py           Today's Three: the day's levels, the twist and its screens
  puzzles.py         Steinar's curling puzzles;  puzzlescene.py: on screen
  village.py         the villages and curling on screen;  jumping.py, racing.py: the other two sports
  wintergames.py     the Winter Games;  curling.py, skijump.py, biathlon.py: the sports' rules
  level.py           reads level files;  levelcheck.py: catches impossible levels
  campaign.py        world and level order, secrets, gates and the map's ways;  saves.py / settings.py: what is kept on disk
  controls.py        keys and gamepad buttons -> actions;  audio.py, assets.py, engine.py
levels/              one text file per level (1-1.txt ... 10-3.txt, and the hidden 1-S.txt ... 4-S.txt)
assets/              exported art (gfx), sound effects, music and the Fredoka font
tools/               where the art and sound come from (see below)
tests/               python3 run_tests.py
```

The game logic runs at a fixed 60 steps a second. Drawing happens at `scale` pixels per game
unit (the screen is 320 × 240 units), from 1 to 6: 3 by default, 2 is lighter for a Raspberry
Pi, and 6 draws a full 1920 × 1440 (Options → Detail, or `--scale 6`). A new detail takes
effect on leaving Options. The GPU stretches the picture to the window. The art is exported
at 6 pixels per unit, so it is never stretched up. From 3× up the game draws more as well:
soft shadows under everyone, dust from hard landings and skids, and more life in the air
(butterflies and pollen, dust motes in the caves, far gulls and sparkling sea at dusk,
extra fireflies and shooting stars at night, heavier snow). At 5× and 6× there's twice as
much of that life.

### Making levels

Levels are plain text, so you can edit them in any text editor. `level.py` explains every
character (`G` ground, `B` brick, `?` gem box, `l` lemming, `h` hedgehog, `=` moving platform, `*` mitten, ...).
After editing, run

```
python3 tools/record_runs.py --demos  # after changing 1-1, 1-4, 3-2 or 5-1: what the title shows
python3 tools/check_levels.py      # gaps too wide, mittens out of reach, misplaced flags, ...
python3 main.py --level 1-3        # play it
```

### Art and sound

All the art is drawn with code in `tools/art.js` (from the browser version),
`tools/art_more.js` (bosses, mittens, platforms) and `tools/art_styles.js` (the three looks).
The power-ups, runs, creatures and surprises are in `tools/art_moves.js`, and `tools/make_runs.py` writes
the four runs' level files (running it again overwrites them).
`python3 tools/export_art.py` draws it in headless Chrome and writes PNG strips and
`manifest.json` to `assets/gfx`. Art that is the same in every look goes in
`assets/gfx/sprites`; each look's Dag, flags, huts, tiles and backgrounds go in
`assets/gfx/<look>/`. Menu and HUD colours for each look are in `game/looks.py`. Sounds and songs
are note lists in `tools/make_audio.py`, which writes WAV files. Rerun either script after
changing them.

## Tests

```
python3 run_tests.py          # everything, headless
python3 run_tests.py -k boss  # just the matching tests
```

To see which lines no test reaches, with [coverage](https://coverage.readthedocs.io) installed:

```
python3 -m coverage run --branch --source=game,tools run_tests.py
python3 -m coverage report -m
```

What may come next, such as two players at once, is in `future_enhancements.md`.

## Later: Raspberry Pi

This is not set up yet, but the game is built with it in mind. It needs no keyboard or
mouse once it is running (Quit is on the title menu), works with a USB pad, writes saves
safely if the power is pulled, and has a lighter drawing scale. Still to do: an install
script and starting the game on boot.
