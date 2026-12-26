"""Pictures of a run: four moments side by side, drawn by the game itself."""
from . import dagsdash as D
from .fuzz import frames, run_pair

SCALE = 2
_game = None


def renderer():
    global _game
    if _game is None:
        from .monkey import open_game
        _game = open_game()
        _game.set_scale(SCALE)
    return _game.renderer


def strip(world, spans, path, at, hers=None, gaps=(150, 90, 40, 0)):
    """Draw the moments `gaps` frames before frame `at` of a run, left to right."""
    import pygame
    r = renderer()
    want = {max(1, at - g) for g in gaps}
    out = []

    def each(w):
        if w.frame in want and len(out) < len(gaps):
            s = pygame.Surface((D.W * SCALE, D.H * SCALE))
            r.draw_world(s, w)
            out.append(s)
    try:
        if hers:
            run_pair(world, frames(spans), frames(hers), each)
        else:
            D.play(world, spans, each)
    except Exception:
        pass            # what is being shown may well be a crash: the moments before it are the picture
    if not out:
        return False
    w, h = out[0].get_size()
    sheet = pygame.Surface((len(out) * (w + 6) - 6, h))
    sheet.fill((255, 255, 255))
    for i, s in enumerate(out):
        sheet.blit(s, (i * (w + 6), 0))
    pygame.image.save(sheet, str(path))         # (.jpg: a tenth of the size)
    return True
