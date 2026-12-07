"""Run a Pygame Zero program from a page: start it, then step it.

The page writes the program's files into the interpreter's filesystem (the
program at, say, /game/game.py, its pictures under /game/images and its sounds
under /game/sounds), installs a host (host.py), then:

    from pgzero._web import play
    game, frame = play.start(source, "/game/game.py")
    # draw `frame`, a display list (surface.py)

    # On each key press:
    frame = game.step([play.key_down(code, mod, char)])
    # `frame` is None when nothing needed drawing.

    # Only while game.needs_ticks() (the program has update(), or something is
    # scheduled on the clock), about 60 times a second:
    frame = game.step([], dt)

An events-only program needs no ticks: nothing happens between presses.

Key codes and modifiers are pygame 2's (locals.py), so the page maps the
browser's KeyboardEvent.code onto them. pygame doesn't repeat keys unless asked
to, and pgzero never asks, so the page drops repeated keydowns.

A program that ends (Ctrl+Q, a QUIT event, exit()) raises SystemExit from
start() or step(). An error in the program raises from them too, with the
program's own traceback.
"""
import os
import sys
from types import ModuleType

from . import event, locals as _locals


def start(source, path):
    """Run the program's top level, as pgzrun does, and draw its first frame.

    Returns (game, frame): the PGZeroGame to step, and the first display list.
    """
    from .. import runner
    from ..game import PGZeroGame

    reset()
    # As under pgzrun: pgzrun.go() at the end of the program then does nothing.
    sys._pgzrun = True
    name = os.path.splitext(os.path.basename(path))[0]
    mod = ModuleType(name)
    mod.__file__ = path
    sys.modules[name] = mod
    runner.prepare_mod(mod)
    code = compile(source, os.path.basename(path), "exec", dont_inherit=True)
    exec(code, mod.__dict__)
    game = PGZeroGame(mod)
    return game, game.start()


def reset():
    """Forget the last program: its clock, keys held, loaded files and text layouts.

    The page may run many programs in one interpreter; start() calls this first.
    """
    from .. import clock, keyboard, loaders, ptext
    clock.clock.__init__()
    keyboard.keyboard._pressed.clear()
    for loader in (loaders.images, loaders.sounds, loaders.fonts):
        loader.cache.clear()
    for cache in (ptext._font_cache, ptext._fit_cache, ptext._surf_cache,
                  ptext._surf_tick_usage, ptext._unrotated_size):
        cache.clear()
    ptext._surf_size_total = 0
    event.clear()


def key_down(key, mod=0, unicode=""):
    """A key press: `key` and `mod` are pygame codes, `unicode` the character typed."""
    return event.Event(_locals.KEYDOWN, key=int(key), mod=int(mod), unicode=unicode, scancode=0)


def key_up(key, mod=0):
    return event.Event(_locals.KEYUP, key=int(key), mod=int(mod), scancode=0)


def mouse_down(pos, button):
    """`button` is pygame's: 1 left, 2 middle, 3 right, 4 and 5 the wheel."""
    return event.Event(_locals.MOUSEBUTTONDOWN, pos=_pos(pos), button=int(button))


def mouse_up(pos, button):
    return event.Event(_locals.MOUSEBUTTONUP, pos=_pos(pos), button=int(button))


def mouse_move(pos, rel, buttons=(0, 0, 0)):
    """`buttons` is (left, middle, right), each 0 or 1."""
    return event.Event(_locals.MOUSEMOTION, pos=_pos(pos), rel=_pos(rel),
                       buttons=tuple(int(b) for b in buttons))


def quit():
    return event.Event(_locals.QUIT)


def _pos(p):
    return int(p[0]), int(p[1])
