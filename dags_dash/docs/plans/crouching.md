# Plan: crouching

Big Dag (and frost Dag) can crouch: he ducks under things and slides under low gaps.
Small Dag is already one tile tall, so Down does nothing for him.

**Status:** built, with the changes noted below. Tests: `tests/test_crouch.py`.

## How it should feel

- Hold **Down** on the ground while big: Dag crouches. His box drops from 21 to 14 units
  tall (the size of small Dag), so he fits through gaps one tile high.
- He can't walk while crouched, but he keeps sliding with ground friction. A running
  crouch is a slide: the way to get under a low gap.
- He can jump while crouched (a crouch-jump) and stays crouched in the air until he lands
  or lets go of Down.
- Letting go of Down stands him up, unless there is a ceiling right above him. Then he
  stays crouched until there is room (so he can't get stuck inside a block).
- Crouching makes him a smaller target: things at head height pass over him.
- Frost Dag can't throw snowballs while crouched.

## Stories

### C1. Crouch physics and input
- `Input` already has `down`; `Controls.for_world` must set it (check it does).
- `World.update_player`: a `P.crouch` flag. Set it when big, on the ground and Down is
  held; clear it when Down is let go and there is headroom.
- Changing between crouched and standing resizes the box like `set_size` does (keeping
  the feet in place). Pull this out as a `set_height` helper used by both.
- While crouched on the ground he can only crawl slowly; any extra speed from running
  bleeds off as a slide (see "Found while building").
- Getting hurt while crouched (big to small): the crouch ends, and the box becomes small
  Dag's.
- **Watch out:** on a gamepad, Down + A + B pauses on pads without Start. Crouch,
  crouch-jump (Down + A) and running into a crouch (B, then Down) are fine; only all
  three pressed at once pauses. Note this in the README.
- Tests: crouching makes the box short; Dag slides under a one-tile gap with a run and
  can't get through standing; standing up under a ceiling waits for room; no walking
  while crouched; a crouch-jump works; small Dag can't crouch; being hurt while
  crouched; no snowballs while crouched.

### C2. Crouching art
- `drawHero` gets a `'crouch'` pose: knees bent, body lower, arms forward, the hat
  flopped forward. It must fit inside the same sprite box as the other poses, with the
  feet on the anchor.
- Exported per look for `hero_big` and `hero_frost` (`styleJobs` in `export.js`):
  `hero_big_crouch`, `hero_frost_crouch`.
- Re-run `tools/export_art.py`; check the art in a screenshot in all three looks.

### C3. Drawing
- `Renderer.player` picks the `crouch` pose when `P.crouch`, both on the ground and in
  the air.
- A test draws crouched Dag in every look (catches a missing sprite).

### C4. Somewhere to use it
- A low tunnel with gems at its end in a couple of levels (one tile high, two or three
  long), off the main route, so the level check needs no changes.
- A test that the campaign has at least one such tunnel.

## Not in this plan
- Small Dag ducking, and crouching on a moving platform's edge beyond what the existing
  physics does.

## Review, and what changed

Checked against the code (`world.py`, `controls.py`):

1. **Bug in the plan: a hurt while crouched would sink Dag into the floor.** `set_size`
   moves the box by a fixed 7 units when he goes between small and big. A crouched big
   Dag is already 14 tall, so a hurt would push him 7 units into the ground. *Change:*
   `set_height(h)` resizes from his current height, keeping the feet in place. Both
   `set_size` and crouching use it. A test covers a hurt while crouched.
2. **The pause combo clashes with crouching.** `Controls` pauses on Down + A + B on pads
   without Start. A crouch-slide (B held for running, then Down) followed by a jump (A)
   would pause the game. *Change:* on those pads the combo must be held for 3/4 of a
   second (45 frames). A crouch-jump never holds all three that long, and pausing still
   works when meant. Tests for both. (Pads with Start or Select are unaffected.)
   *Code review:* a full crouch-jump held a moment past landing still reached 45 frames,
   and the buttons still down then scrolled the pause menu on their own. Now the hold is
   90 frames, only counts on a pad with no Start or Select (never the keyboard), and the
   held buttons are ignored by the pause menu until they are let go.
3. **Crouching only starts on the ground.** Pressing Down in mid-air does nothing, but a
   crouch-jump stays crouched until he lands.
4. **Clear the crouch at the flag and on death,** so the flag slide and the death
   animation use the normal pose.
5. **A crouch-jump into a low tunnel** must keep him crouched on landing if there is no
   headroom. This is already covered by "stand only with headroom"; add a test.
6. Power-ups while crouched (berry, crystal) don't change his height, because he is
   already big. The headroom rule then stands him up normally. No change needed.

## Found while building

- **A low tunnel could trap Dag.** A running slide only carries him about 2.5 tiles. With
  no walking while crouched, he could stop halfway along a longer tunnel, unable to stand
  or move. *Change:* crouched on the ground, he crawls slowly (top speed 0.6) instead of
  not moving at all. A slide still carries him faster. A test crawls through a 6-tile
  tunnel.
