# Plan: fireworks at the hut

A little secret reward at the end of a level.

**Status:** built, with the changes noted below. Tests: `tests/test_secrets_and_rounds.py`.

## How it should feel
- **When they go off:** if the clock's last digit is 1, 3 or 6 the moment Dag touches
  the flag pole, fireworks go off over the hut once the time bonus has counted up.
- **How many:** 1, 3 or 6, matching the digit.
- **Each one:** a burst of coloured sparks, in the Norwegian flag's red, white and blue
  and the northern lights' green. Each has a boom and is worth 500 points.
- **The music:** the level-clear jingle isn't cut short. The fireworks start after the
  tally.

## Stories

### S1. The rule and the score
- `start_flag` records `self.fireworks = n` from `self.time % 10`.
- A new flag phase between the tally and the end launches one burst every 32 frames,
  then waits for the last to fade.
- **Tests:**
  - digits 1, 3 and 6 give that many bursts and 500 points each;
  - other digits give none;
  - the level still clears afterwards;
  - when the game is closed mid-flag, `quitting()` still finishes and gets the
    fireworks' points.

### S2. Drawing and sound
- **Parts:** each burst is a `firework` part: a centre, a colour and an age. The
  renderer draws 24 sparks flying outward, slowing and fading.
- **Sound:** a new `boom` sound (shared with the cannon).
- **Check:** a screenshot.

## Review, and what changed
1. **The boom is shared with the cannon, but a cannon going off-screen shouldn't be
   heard.** *Change:* the cannon plays its boom only when it's on screen. The
   fireworks always play theirs.
2. **Fireworks must not show in boss levels.** Those have no flag. Nothing changes
   there, but it now has a test.
