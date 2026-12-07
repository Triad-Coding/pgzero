"""The browser backend: the parts of pygame that pgzero uses, without pygame.

Triad Coding's fork of Pygame Zero runs in Pyodide, inside a Web Worker, where
pygame cannot. pgzero's modules import this package in place of pygame
(`from . import _web as pygame`) and keep their own code. What changes is
underneath:

- Drawing is recorded, not rasterised. The screen keeps a display list
  (surface.py documents its ops); the page draws it on a canvas.
- A surface is a name and a size. Images are files under images/ whose size is
  read from their header (image.py); rotation computes the box pygame would
  (transform.py).
- Key codes, event types and colour names are pygame 2.6.1's own, generated
  from it (locals.py, colors.py; tools/gen_web_constants.py).
- Text width, font metrics and sounds come from a host the page installs
  (host.py). Without one, a default host lets this run in plain CPython.

Not available yet: music, tone, pixel arrays, fonts from files, scaling images,
and drawing onto anything but the screen. Each says so when called.
"""
from .locals import *  # noqa: F401,F403  (pygame.K_RIGHT, pygame.KEYDOWN, ...)


class error(RuntimeError):
    """pygame.error."""


from . import locals, host  # noqa: E402
from .color import Color  # noqa: E402
from .surface import Surface  # noqa: E402
from . import display, draw, event, font, image, mixer, time, transform  # noqa: E402
from . import surfarray, sndarray  # noqa: E402

__all__ = ["Color", "Rect", "Surface", "error", "init", "quit"]


def init():
    return (6, 0)


def quit():
    pass


def __getattr__(name):
    # pygame.Rect is pgzero's own integer Rect. Imported late: rect.py is pgzero's.
    if name == "Rect":
        from ..rect import Rect
        return Rect
    raise AttributeError("module 'pygame' has no attribute {!r}".format(name))
