# Dag's Dash: feedback from the bot

**Decision:** is ours to fill in: *do it*, *not now* or *leave as is*, and why if you like. The bot never changes what we
write there, and does not raise a *leave as is* again. Everything else in a comment is the bot's and is rewritten by each run.

## The latest run

Played commit 955d980: 1-1, 1-2, 1-3, 1-4, 1-S, 1-B. Random play: 438 minutes on the levels and 16 minutes in the whole game (16 different screens).

| Level | Fastest clear | Mittens (small) | Careless players harmed |
|---|---|---|---|
| 1-1 | 20 s | 3 of 3 | 26% |
| 1-2 | 21 s | 3 of 3 | 47% |
| 1-3 | 22 s | 3 of 3 | 49% |
| 1-4 | 27 s | 2 of 3 | 59% |
| 1-S | 19 s | 3 of 3 | 54% |
| 1-B | 9 s | - | 34% |

"Careless" is someone who only runs forward and jumps at random, tried from every half second of the expert's run for two seconds each. It compares places; it is not a clear rate.

How the human-like players got on (12 skilled, 24 regular, 24 beginner, 12 child; up to 10 tries each, starting small, from the checkpoint once they reached it): cleared at the first try / cleared at all / tries on average.

| Level | Skilled | Regular | Beginner | Child |
|---|---|---|---|---|
| 1-1 | 92% / 100% / 1.1 | 54% / 100% / 1.5 | 33% / 100% / 2.4 | 8% / 100% / 4.3 |
| 1-2 | 50% / 100% / 1.7 | 21% / 96% / 2.9 | 4% / 83% / 6.8 | 0% / 0% / 10.0 |
| 1-3 | 58% / 100% / 1.6 | 38% / 100% / 2.4 | 4% / 71% / 7.4 | 0% / 8% / 9.7 |
| 1-4 | 33% / 100% / 2.2 | 17% / 96% / 3.8 | 4% / 29% / 8.7 | 0% / 0% / 10.0 |
| 1-S | 75% / 100% / 1.3 | 0% / 100% / 4.2 | 0% / 50% / 8.8 | 8% / 8% / 9.2 |
| 1-B | 100% / 100% / 1.0 | 75% / 100% / 1.2 | 58% / 100% / 1.6 | 50% / 100% / 2.2 |

Their reaction times and clumsiness are guesses, not measured on people. Trust the comparisons between levels and places more than the percentages.

## Comments

### DD-6afb: Many beginners do not finish this level

- **Type:** too hard
- **Where:** 1-4
- **Who:** the human-like players
- **What happened:** 29% of the beginners finished it within 10 tries; of the regular players 96%.
- **Suggestion:** In a first world most beginners should get through. Ease the worst spots listed for this level first. How clumsy a beginner is, is a guess: a playtest with a real one would settle it.
- **Last seen in:** 955d980
<!-- playbot id=DD-6afb kind=unfinished level=1-4 column=0 weight=71 -->

**Decision:**

### DD-a1af: Many beginners do not finish this level

- **Type:** too hard
- **Where:** 1-S
- **Who:** the human-like players
- **What happened:** 50% of the beginners finished it within 10 tries; of the regular players 100%.
- **Suggestion:** In a first world most beginners should get through. Ease the worst spots listed for this level first. How clumsy a beginner is, is a guess: a playtest with a real one would settle it.
- **Last seen in:** 955d980
<!-- playbot id=DD-a1af kind=unfinished level=1-S column=0 weight=65 -->

**Decision:**

### DD-5883: A power-up box is hidden behind the score bar

- **Type:** observation
- **Where:** 1-4, column 123
- **Who:** anyone
- **What happened:** It is in one of the top 2 rows of the map, where the score bar is drawn over it.
- **Suggestion:** Move it down a row or two, or fade the bar while Dag is high up. If it is meant as a secret, a hint (a gem trail) would help.
- **Last seen in:** 955d980
<!-- playbot id=DD-5883 kind=behind-bar level=1-4 column=123 weight=50 -->

**Decision:**

### DD-9f91: Nothing much threatens Dag from column 134 to 193

- **Type:** too easy
- **Where:** 1-1, column 163
- **Who:** the careless player, small
- **What happened:** 59 columns (29% of the way) where about one careless player in ten, or fewer, comes to harm. It runs up to the flag. Of all the deaths of the human-like players in this level, 15 of 87 were here.
- **Suggestion:** A breather is good after a hard part. If it is longer than that, one or two enemies or a gap would keep it awake.
- **Last seen in:** 955d980
- **See it:** [pictures](evidence/DD-9f91.png), [buttons](evidence/DD-9f91.json)
<!-- playbot id=DD-9f91 kind=quiet level=1-1 column=163 weight=49 -->

**Decision:**

### DD-2892: Beginners often die at column 101

- **Type:** hard for beginners
- **Where:** 1-3, column 101
- **Who:** the human-like players
- **What happened:** Of the tries that came by, these ended here: skilled 1 of 15, regular 2 of 33, beginner 22 of 52, child 5 of 12. Mostly by falling. The pictures show a beginner player.
- **Suggestion:** Look at what comes just before it: more room to stop, or a gentler version of the same thing earlier on, helps beginners without making it dull.
- **Last seen in:** 955d980
- **See it:** [pictures](evidence/DD-2892.png), [buttons](evidence/DD-2892.json)
<!-- playbot id=DD-2892 kind=hot level=1-3 column=101 weight=48 -->

**Decision:**

### DD-bf9d: Regular players often die at column 99

- **Type:** too hard
- **Where:** 1-S, column 99
- **Who:** the human-like players
- **What happened:** Of the tries that came by, these ended here: skilled 0 of 13, regular 13 of 44, beginner 14 of 38, child 2 of 5. Mostly by an enemy or hazard. (Of the careless players, 67%.) The pictures show a regular player.
- **Suggestion:** Look at what comes just before it: more room to stop, or a gentler version of the same thing earlier on, helps beginners without making it dull.
- **Last seen in:** 955d980
- **See it:** [pictures](evidence/DD-bf9d.png), [buttons](evidence/DD-bf9d.json)
<!-- playbot id=DD-bf9d kind=hot level=1-S column=99 weight=48 -->

**Decision:**

### DD-f72f: Beginners often die at column 103

- **Type:** hard for beginners
- **Where:** 1-4, column 103
- **Who:** the human-like players
- **What happened:** Of the tries that came by, these ended here: skilled 1 of 14, regular 5 of 36, beginner 13 of 35, child 1 of 4. Mostly by an enemy or hazard. (Of the careless players, 78%.) The pictures show a beginner player.
- **Suggestion:** Look at what comes just before it: more room to stop, or a gentler version of the same thing earlier on, helps beginners without making it dull.
- **Last seen in:** 955d980
- **See it:** [pictures](evidence/DD-f72f.png), [buttons](evidence/DD-f72f.json)
<!-- playbot id=DD-f72f kind=hot level=1-4 column=103 weight=47 -->

**Decision:**

### DD-6954: Regular players often die at column 110

- **Type:** too hard
- **Where:** 1-S, column 110
- **Who:** the human-like players
- **What happened:** Of the tries that came by, these ended here: skilled 1 of 13, regular 6 of 30, beginner 9 of 23, child 1 of 3. Mostly by an enemy or hazard. (Of the careless players, 83%.) The pictures show a regular player.
- **Suggestion:** Look at what comes just before it: more room to stop, or a gentler version of the same thing earlier on, helps beginners without making it dull.
- **Last seen in:** 955d980
- **See it:** [pictures](evidence/DD-6954.png), [buttons](evidence/DD-6954.json)
<!-- playbot id=DD-6954 kind=hot level=1-S column=110 weight=47 -->

**Decision:**

### DD-f59f: Beginners often die at column 49

- **Type:** hard for beginners
- **Where:** 1-B, column 49
- **Who:** the human-like players
- **What happened:** Of the tries that came by, these ended here: skilled 0 of 12, regular 4 of 29, beginner 13 of 37, child 10 of 24. Mostly by an enemy or hazard. The pictures show a beginner player.
- **Suggestion:** Look at what comes just before it: more room to stop, or a gentler version of the same thing earlier on, helps beginners without making it dull.
- **Last seen in:** 955d980
- **See it:** [pictures](evidence/DD-f59f.png), [buttons](evidence/DD-f59f.json)
<!-- playbot id=DD-f59f kind=hot level=1-B column=49 weight=46 -->

**Decision:**

### DD-7a1b: 1-2 is a big step up from 1-1

- **Type:** observation
- **Where:** 1-2
- **Who:** the human-like players
- **What happened:** Regular players and beginners need 2.0 tries on average for 1-1, and 4.9 for 1-2.
- **Suggestion:** A gentler step would need fewer threats early in the harder one.
- **Last seen in:** 955d980
<!-- playbot id=DD-7a1b kind=curve level=1-2 column=0 weight=45 -->

**Decision:**

### DD-78cb: Regular players often die at column 49

- **Type:** too hard
- **Where:** 1-2, column 49
- **Who:** the human-like players
- **What happened:** Of the tries that came by, these ended here: skilled 0 of 12, regular 9 of 42, beginner 19 of 68, child 8 of 28. Mostly by falling. (Of the careless players, 63%.) The pictures show a regular player.
- **Suggestion:** Look at what comes just before it: more room to stop, or a gentler version of the same thing earlier on, helps beginners without making it dull.
- **Last seen in:** 955d980
- **See it:** [pictures](evidence/DD-78cb.png), [buttons](evidence/DD-78cb.json)
<!-- playbot id=DD-78cb kind=hot level=1-2 column=49 weight=45 -->

**Decision:**

### DD-35e4: Regular players often die at column 139

- **Type:** too hard
- **Where:** 1-2, column 139
- **Who:** the human-like players
- **What happened:** Of the tries that came by, these ended here: skilled 0 of 12, regular 7 of 33, beginner 14 of 45, child 0 of 2. Mostly by an enemy or hazard. The pictures show a regular player.
- **Suggestion:** Look at what comes just before it: more room to stop, or a gentler version of the same thing earlier on, helps beginners without making it dull.
- **Last seen in:** 955d980
- **See it:** [pictures](evidence/DD-35e4.png), [buttons](evidence/DD-35e4.json)
<!-- playbot id=DD-35e4 kind=hot level=1-2 column=139 weight=45 -->

**Decision:**

### DD-9c21: Regular players often die at column 122

- **Type:** too hard
- **Where:** 1-4, column 122
- **Who:** the human-like players
- **What happened:** Of the tries that came by, these ended here: skilled 1 of 13, regular 7 of 31, beginner 7 of 22, child 1 of 3. Mostly by an enemy or hazard. (Of the careless players, 71%.) The pictures show a regular player.
- **Suggestion:** Look at what comes just before it: more room to stop, or a gentler version of the same thing earlier on, helps beginners without making it dull.
- **Last seen in:** 955d980
- **See it:** [pictures](evidence/DD-9c21.png), [buttons](evidence/DD-9c21.json)
<!-- playbot id=DD-9c21 kind=hot level=1-4 column=122 weight=45 -->

**Decision:**

### DD-d357: Regular players often die at column 25

- **Type:** too hard
- **Where:** 1-S, column 25
- **Who:** the human-like players
- **What happened:** Of the tries that came by, these ended here: skilled 2 of 15, regular 18 of 80, beginner 45 of 147, child 36 of 71. Mostly by falling. The pictures show a regular player.
- **Suggestion:** Look at what comes just before it: more room to stop, or a gentler version of the same thing earlier on, helps beginners without making it dull.
- **Last seen in:** 955d980
- **See it:** [pictures](evidence/DD-d357.png), [buttons](evidence/DD-d357.json)
<!-- playbot id=DD-d357 kind=hot level=1-S column=25 weight=45 -->

**Decision:**

### DD-3e80: Five levels in a row end the same way

- **Type:** observation (an opinion, from the pictures)
- **Where:** 1-1, column 189
- **Who:** Claude, looking at the whole maps
- **What happened:** 1-1, 1-2, 1-3, 1-4 and 1-S all finish with the same eight-step stone staircase, a gap of flat ground, the flag and the hut. By the third time it holds no surprise.
- **Suggestion:** Keep the staircase in 1-1, where it teaches the high flag grab. Give the others an ending from their own idea: springboards in 1-2, a moving platform in 1-3, bricks to break in 1-4, clouds in 1-S.
- **Last seen in:** 955d980
<!-- playbot id=DD-3e80 kind=same-ending level=1-1 column=189 weight=42 -->

**Decision:**

### DD-dc11: 1-1 is harder at the start than at the end

- **Type:** possibly too easy (an opinion, from the pictures)
- **Where:** 1-1, column 160
- **Who:** Claude, from the careless player and the map
- **What happened:** In the first 125 columns a careless player came to harm in roughly four tries out of ten; from there to the flag it was fewer than one in ten. The threats thin out just as a new player gets the hang of it.
- **Suggestion:** Move one or two lemmings from the first half to between the staircases (columns 129 to 185), so it builds up gently.
- **Last seen in:** 955d980
<!-- playbot id=DD-dc11 kind=soft-second-half level=1-1 column=160 weight=38 -->

**Decision:**

### DD-5730: World 1 looks the same from start to finish

- **Type:** observation (an opinion, from the pictures)
- **Where:** 1-2
- **Who:** Claude, looking at the whole maps
- **What happened:** All five levels have the same blue sky, peaks, fjord and round green hills, at the same hour of the day. In a still picture it is hard to tell which level it is.
- **Suggestion:** Change the light or the weather from level to level (morning, noon, a shower, evening before the Moose), without new tiles.
- **Last seen in:** 955d980
<!-- playbot id=DD-5730 kind=same-view level=1-2 column=0 weight=34 -->

**Decision:**

### DD-62af: Mitten 1 was only reached when Dag is big

- **Type:** observation
- **Where:** 1-4, column 23
- **Who:** the expert, small and big
- **What happened:** The expert got it starting big, and found no way starting small (it did not think of fetching a power-up first).
- **Suggestion:** Fine if it is meant as a reward for keeping a power-up. If so, a power-up box should be close by.
- **Last seen in:** 955d980
<!-- playbot id=DD-62af kind=mitten-power level=1-4 column=23 weight=25 -->

**Decision:**

## Not seen any more

None.

## Settled

None yet.

## Our notes

Anything written under this heading is kept.
