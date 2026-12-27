# playbot: a bot that plays the games and says what it thinks

It plays Dag's Dash and writes comments in [feedback/dags_dash.md](feedback/dags_dash.md). It never changes the game.
We write what to do about each comment on its **Decision:** line; later runs keep that. **Start here**, at the top, names
what matters most and has no decision yet: all bugs, then the worst of what is too hard and too easy.

    python3 -m playbot                 play all 55 levels and update the file (needs pygame; it writes after every world, so it can be stopped)
    python3 -m playbot world3          only this world
    python3 -m playbot 1-2 1-4         only these levels
    python3 -m playbot changed         only the levels whose map was changed since they were last played
    python3 -m playbot ways            only the expert, on every level: can everything be reached? (a few minutes; the other comments stay)
    python3 -m playbot tidy            play nothing, only write the top of the file (and the notes by hand) again
    python3 -m playbot --dry           print the file and write nothing
    python3 -m playbot show DD-1a2b    watch a comment happen, in a window
    python3 playbot/run_tests.py       the bot's own tests

## Who plays
- **The expert** (`expert.py`) looks ahead perfectly: what can be done, and how fast?
- **The human-like players** (`people.py`): 12 skilled, 24 regular, 24 beginners and 12 children at every level. They react late, press a bit
  early or late, only reckon with what has been on the screen, die, and try again up to ten times. Where do they die, and do they get through?
- **The careless player** (`fuzz.py`) runs forward and jumps at random, with four sets of dice: where is nothing going on?
- **Random buttons** (`fuzz.py`, `monkey.py`) for one player and for two, in the levels and through the real menus: crashes, dead ends, getting stuck in walls.
- **The stopwatch** (`sweep.py`) times the rules and the drawing along the expert's run, on the computer the bot runs on.
- **Claude** looks at the pictures. Those comments are kept in `feedback/observations.json` and marked as opinions.

## What to trust
"No way found" means the bot found none: try it by hand first. (A mitten it misses on its tour it tries once more by itself,
and it says so when it can touch it but not live on.) A comment nobody has answered goes away when the bot plays the same game
again and no longer says it; when the game has changed since, it moves to *Not seen any more*. The careless player compares places; it is not a person.

The human-like players' reaction times and clumsiness (`TYPES` in `people.py`) are guesses, not measured on people. Trust what
they say about one level or place against another more than the percentages. They know the rules of the game from the start
(what can be stomped, how a wall moves), do not look for secrets or mittens, and never get bored or cross. A diary of a real
player (`python3 main.py --playtest NAME` in `dags_dash/`) would show how far off they are.

How hard a level may be depends on its world: the game's own scale (`campaign.DANGER`, 1 to 5). World 1 should let two in three
beginners through; from the third step on, regular players are the measure (`DEADLY` and `FINISH` in `sweep.py`).

Where the human-like players mostly give up instead of dying, the file says the bot cannot judge the level. That is the bot's
weakness, not the level's.
