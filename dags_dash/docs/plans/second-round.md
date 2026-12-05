# Plan: the second round

After beating the Mountain King, the save offers a harder second journey through all five
worlds.

**Status:** built, with the changes noted below. Tests: `tests/test_secrets_and_rounds.py`.

## How it should feel
- **Starting it:**
  1. The ending screen says "A HARDER ROUND AWAITS".
  2. Pressing A starts round 2 on the same save.
- **Levels and mittens in round 2:**
  - Levels are locked again and the map starts at 1-1.
  - Mittens already found stay found. They are a collection, so the total still
    counts toward 60.
  - Best scores stay.
- **What makes round 2 harder:**
  - Every lemming is a snail, so there are many more shells about.
  - Enemies move 30% faster (walkers, the fox's cycle, the gull, cannon fish).
  - Every second power-up box (`P`) holds only a gem.
  - The clock starts with three quarters of the time, rounded to 10 seconds.
  - Every boss takes 2 more hits.
- **Showing the round:**
  - The save slot shows "ROUND 2" and a gold Selbu star.
  - The level card shows "ROUND 2".
- **After round 2:** beating round 2 shows the ending again, and that's the end:
  there's no round 3. The slot keeps its gold star, and you can replay any level.

## Stories

### S1. Round in the save
- **Save fields:** slots get `round` (1 or 2), tidied on load (anything else means 1),
  and `won` (the rounds finished).
- **Starting round 2:** `saves.start_round_two(slot)` clears `cleared`, `checkpoints`
  and `opened`, and sets `at` to 1-1 and `round` to 2. It keeps mittens, best scores,
  score, lives and frames.
- **Tests:**
  - starting round 2 keeps and resets the right things;
  - tidying an odd round.

### S2. The ending offers round 2
- **Ending screen:**
  - In round 1, the ending shows the offer, and A starts round 2. It saves and goes
    to the map.
  - In round 2, the ending says the journey is complete, and A goes to the title.
- **Tests:** scene flow for both rounds.

### S3. Round 2 in the world
- **Passing the round:** `World(…, hard=False)`. `PlayScene` passes
  `slot['round'] == 2`.
- **Changes at load:**
  - lemmings become snails;
  - the speeds are multiplied by 1.3;
  - every second `P` (in reading order) becomes `?`;
  - the time is three quarters, rounded to 10 seconds;
  - each boss gets `hp_max + 2`.
- **Tests:** one for each change. Round 1 is unchanged.

### S4. Showing the round
- **Where:** the slot screen (ROUND 2 and the star), the level card and the pause
  screen.
- **Check:** a screenshot. The text is checked by a scene test.

## Review, and what changed
1. **Winged lemmings in round 2:** turning them into snails would lose the wings.
   *Change:* only plain lemmings become snails. Winged lemmings stay, and are faster.
2. **Faster is one number:** `World.pace` is 1.0, or 1.3 in round 2. Every enemy
   speed and cycle is written against it, so nothing is forgotten (see the enemies
   plan).
3. **Shortcuts in round 2:** `opened` is cleared when round 2 starts, so the shortcuts
   are there to be found again.
4. **The gold star:** it shows when `won >= 1`, so it appears after the first win and
   stays.
