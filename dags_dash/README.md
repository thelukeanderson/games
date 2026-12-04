# Dag's Dash

A platformer campaign about Dag, a little Norwegian man running home. It started as
`pips_dash/Pips-Dash.html` (still playable in a browser) and was rewritten in Python and pygame,
so it runs as a native game, keeps your progress and can grow.

**The game:** five Norwegian worlds, each with four levels and a boss: the Fjord Meadows
(the Great Moose), the Troll Caves (the Glimmer Mole), the Midnight Sun Cliffs (the Sea
Eagle), the Northern Lights Forest (the Forest Troll) and Jotunheimen (the Mountain King,
fought to Grieg's *In the Hall of the Mountain King*). That's 20 levels and 5 bosses in all,
three hidden mittens per level, a world map and three save slots. A waffle heart makes Dag
big; a frost crystal lets him throw snowballs that bounce along the ground. Lemmings and
snails can be stomped; hedgehogs can't.

## Playing

```
pip install pygame          # once (on a Raspberry Pi: sudo apt install python3-pygame)
python3 main.py             # windowed;  --fullscreen for full screen
python3 main.py --level 2-3 # jump into one level to try it (nothing is saved)
```

| | Keyboard | Gamepad |
|---|---|---|
| Move | Arrows / WASD | D-pad |
| Jump | Up / Z / Space | Up / A |
| Choose (menus) | Z / Space / Enter | A |
| Run, throw snowballs, back | X / Shift | B |
| Pause | Enter / Esc | Start (or Down + A + B) |
| Fullscreen / mute / FPS | F / M / F3 | |

Any USB gamepad works. Cheap pads number their buttons differently, so if A and B are
wrong, set them in **Options → Set up controller**. Everything can be played with only a
D-pad and two buttons.

Saves and settings live in `~/Library/Application Support/DagsDash` (macOS) or
`~/.local/share/dagsdash` (Linux). The game saves when you clear a level, lose a life, or
leave the map. Running out of lives sends you back to the map with your progress kept.

## How it is put together

```
main.py              start here
game/
  world.py           one level being played: physics, enemies, blocks, items (no drawing)
  bosses.py          the five bosses and what they throw
  render.py          draws a World;  scenes.py: every screen (title, map, pause, ...)
  level.py           reads level files;  levelcheck.py: catches impossible levels
  campaign.py        world and level order;  saves.py / settings.py: what is kept on disk
  controls.py        keys and gamepad buttons -> actions;  audio.py, assets.py, engine.py
levels/              one text file per level (1-1.txt ... 5-B.txt)
assets/              exported art (gfx), sound effects, music and the Fredoka font
tools/               where the art and sound come from (see below)
tests/               python3 run_tests.py
```

The game logic runs at a fixed 60 steps a second. Drawing happens at `scale` pixels per game
unit (the screen is 320 × 240 units): 3 by default, and 2 is lighter for a Raspberry Pi
(Options → Detail, or `--scale 2`). The GPU stretches the picture to the window.

### Making levels

Levels are plain text, so you can edit them in any text editor. `level.py` explains every
character (`G` ground, `B` brick, `?` gem box, `l` lemming, `h` hedgehog, `=` moving platform, `*` mitten, ...).
After editing, run

```
python3 tools/check_levels.py      # gaps too wide, mittens out of reach, misplaced flags, ...
python3 main.py --level 1-3        # play it
```

### Art and sound

All the art is drawn with code in `tools/art.js` (from the browser version) and
`tools/art_more.js` (bosses, mittens, platforms). `python3 tools/export_art.py` draws it in
headless Chrome and writes PNG strips and `manifest.json` to `assets/gfx`. Sounds and songs
are note lists in `tools/make_audio.py`, which writes WAV files. Rerun either script after
changing them.

## Tests

```
python3 run_tests.py          # everything, headless
python3 run_tests.py -k boss  # just the matching tests
```

## Later: Raspberry Pi

This is not set up yet, but the game is built with it in mind. It needs no keyboard or
mouse once it is running (Quit is on the title menu), works with a USB pad, writes saves
safely if the power is pulled, and has a lighter drawing scale. Still to do: an install
script and starting the game on boot.
