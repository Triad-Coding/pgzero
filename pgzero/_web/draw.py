"""pygame.draw: the shapes pgzero's screen.draw makes, as display-list ops."""
from .color import rgb
from .surface import ScreenSurface, ON_SCREEN_ONLY, _point


def _screen(surface):
    if not isinstance(surface, ScreenSurface):
        raise NotImplementedError(ON_SCREEN_ONLY)
    return surface


def line(surface, color, start_pos, end_pos, width=1):
    x1, y1 = _point(start_pos)
    x2, y2 = _point(end_pos)
    _screen(surface)._add(["line"] + rgb(color) + [x1, y1, x2, y2, int(width)])


def circle(surface, color, center, radius, width=0, *args, **kwargs):
    x, y = _point(center)
    _screen(surface)._add(["circle"] + rgb(color) + [x, y, int(radius), int(width)])


def rect(surface, color, rect, width=0, *args, **kwargs):
    try:
        x, y, w, h = (int(v) for v in tuple(rect)[:4])
    except (TypeError, ValueError):
        raise TypeError("Argument must be rect style object") from None
    _screen(surface)._add(["rect"] + rgb(color) + [x, y, w, h, int(width)])
