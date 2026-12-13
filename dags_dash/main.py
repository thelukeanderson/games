#!/usr/bin/env python3
"""Dag's Dash: a little Norwegian man, ten realms, a hundred ways home.

    python3 main.py                 play (in a window)
    python3 main.py --fullscreen    play full screen (F toggles it while playing)
    python3 main.py --scale 2       draw at 2 pixels per game unit: lighter, for a Raspberry Pi
    python3 main.py --scale 6       draw at 6 (the most detail, 1920 x 1440)
    python3 main.py --level 3-2     jump straight into a level (for testing; nothing is saved)
    python3 main.py --playtest Kari   let Kari play with saves of their own, and keep a diary of it
                                    (see docs/playtest.md; it stays on this computer)

Keys: arrows / WASD move, Up, Z or Space jumps, X or Shift runs and throws snowballs, Enter pauses,
M mutes, F fullscreen, F3 shows frames per second. A USB gamepad works too: D-pad, A and B.
Needs Python 3.9+ and pygame 2 (pip install pygame, or apt install python3-pygame).
"""
import argparse
import sys


def main(argv=None):
    ap = argparse.ArgumentParser(description="Dag's Dash")
    ap.add_argument('--fullscreen', action='store_true', default=None)
    ap.add_argument('--windowed', dest='fullscreen', action='store_false')
    ap.add_argument('--scale', type=int, choices=range(1, 7))
    ap.add_argument('--level', help='start a level directly, e.g. 1-1 or 2-B (or a village: 1-V curling, 3-V ski jumping, 4-V biathlon)')
    ap.add_argument('--playtest', metavar='NAME', help='a playtest: this player gets saves of their own, and a diary is kept')
    args = ap.parse_args(argv)

    from game import campaign, playlog, saves, scenes, settings
    from game.engine import Game

    log = playlog.begin(args.playtest) if args.playtest else None
    s = settings.load()
    game = Game(s, args.scale, args.fullscreen)
    if log:
        game.log = log
        print('Playtest diary:', log.path)
    if args.level:
        if args.level not in campaign.LEVELS and args.level not in campaign.VILLAGES:
            print('No such level:', args.level)
            return 2
        # a throwaway save, so trying a level never touches the real ones
        game.slot_i = None
        game.slot = saves.new_slot()
        game.slot['at'] = args.level
        if args.level in campaign.VILLAGES:
            from game import village
            game.slot['cleared'] = list(campaign.ORDER[:campaign.ORDER.index(campaign.VILLAGES[args.level]) + 1])
            game.run(village.VillageScene(game, args.level))
        else:
            game.run(scenes.CardScene(game, args.level, length=40))
    else:
        game.run(scenes.TitleScene(game))
    return 0


if __name__ == '__main__':
    sys.exit(main())
