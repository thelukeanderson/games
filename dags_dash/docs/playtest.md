# Playtesting Dag's Dash

Three to five people, about 30 minutes each, one at a time. Best are people who have not seen the
game: someone who plays platformers, someone who rarely plays, and a child if you can.

## Before
1. Start a fresh game for them: `python3 main.py --playtest Kari`. They get saves of their own, and
   the game keeps a diary (levels, deaths and where, giving up, time on the map). The diary stays
   on this computer. Tell them it is kept.
2. Try their keyboard or controller yourself first, and set the sound to a normal level.
3. Say only this: "It's a game about getting home. I'm testing the game, not you. Say out loud what
   you are thinking. I won't help unless you're stuck for good."

## While they play
**Don't help, and don't explain.** If you have to, write down that you did: it is a finding.

| Watch for | Write down |
|---|---|
| The first minute | Do they find run and jump by themselves? |
| Bestefar | Do they read him, or run past? Do they use the move afterwards? |
| The map | Where do they look? Do they see the green arrow, and follow it? |
| A death | Their face: "my fault", or "that's unfair"? |
| A long pause | What were they looking for? |
| Laughing, leaning in | What had just happened? |

Let them stop when they want to. When and why they stop is the most useful thing you will learn.

## Afterwards, five questions
1. What was the best moment? And the worst?
2. Was there anything you didn't understand?
3. What would you do next if you went on playing?
4. Was it too hard, too easy, or about right? Where?
5. Would you play it again tomorrow? Why, or why not?

## Reading the diary
`python3 tools/playtest_report.py` tells each player's story, makes a table of the levels, and
lists what to look at first: levels nobody clears, spots where several people die, and long stays
on the map. A column in the list is the column in the level's text file.

Change something when **two or more people** trip over the same thing. One person's trouble is worth
a note; wait for the next player. Then test again with somebody new.
