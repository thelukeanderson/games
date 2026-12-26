# playbot: a bot that plays the games and says what it thinks

It plays Dag's Dash and writes comments in [feedback/dags_dash.md](feedback/dags_dash.md). It never changes the game.
We write what to do about each comment on its **Decision:** line; later runs keep that.

    python3 -m playbot                 play world 1 and update the file (about two minutes, needs pygame)
    python3 -m playbot 1-2 1-4         only these levels
    python3 -m playbot --dry           print the file and write nothing
    python3 -m playbot show DD-1a2b    watch a comment happen, in a window
    python3 playbot/run_tests.py       the bot's own tests

## Who plays
- **The expert** (`expert.py`) looks ahead perfectly: what can be done, and how fast?
- **The careless player** (`fuzz.py`) runs forward and jumps at random, with four sets of dice: where do people come to grief, and where is nothing going on?
- **Random buttons** (`fuzz.py`, `monkey.py`) for one player and for two, in the levels and through the real menus: crashes, dead ends, getting stuck in walls.
- **Claude** looks at the pictures. Those comments are kept in `feedback/observations.json` and marked as opinions.

## What to trust
"No way found" means the bot found none: try it by hand first. The careless player compares places; it is not a person.
Players with human reactions, the other worlds and speed measurements are not built yet.
