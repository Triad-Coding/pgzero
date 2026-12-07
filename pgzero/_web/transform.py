"""pygame.transform, for images: what rotating does to a sprite's box.

pgzero reads the rotated surface's size back to keep an Actor's rect and anchor
right, so the size must be exactly the one pygame gives. Both formulas below
are pygame 2.6.1's, checked against it.
"""
import math

from .surface import ImageSurface, ON_SCREEN_ONLY


def _image(surface):
    if not isinstance(surface, ImageSurface):
        raise NotImplementedError(ON_SCREEN_ONLY)
    return surface


def rotated_size(w, h, angle):
    """The size pygame.transform.rotate() gives a w by h surface."""
    if angle % 90 == 0:
        turns = int(angle / 90) % 4
        return (h, w) if turns % 2 else (w, h)
    r = math.radians(angle)
    s, c = math.sin(r), math.cos(r)
    cx, cy, sx, sy = c * w, c * h, s * w, s * h
    nx = int(max(abs(cx + sy), abs(cx - sy), abs(-cx + sy), abs(-cx - sy)))
    ny = int(max(abs(sx + cy), abs(sx - cy), abs(-sx + cy), abs(-sx - cy)))
    return nx, ny


def rotozoomed_size(w, h, angle, scale):
    """The size pygame.transform.rotozoom() gives a w by h surface (SDL_gfx's formula)."""
    r = math.radians(angle)
    s, c = math.sin(r) * scale, math.cos(r) * scale
    x, y = w / 2, h / 2
    cx, cy, sx, sy = c * x, c * y, s * x, s * y
    half_w = max(math.ceil(max(abs(cx + sy), abs(cx - sy), abs(-cx + sy), abs(-cx - sy))), 1)
    half_h = max(math.ceil(max(abs(sx + cy), abs(sx - cy), abs(-sx + cy), abs(-sx - cy))), 1)
    return 2 * half_w, 2 * half_h


def rotate(surface, angle):
    src = _image(surface)
    size = rotated_size(*src.get_size(), angle)
    return ImageSurface(src.name, size, src.angle + angle, src.natural_size)


def rotozoom(surface, angle, scale):
    if scale != 1:
        raise NotImplementedError("Scaling an image isn't available in the browser yet.")
    src = _image(surface)
    size = rotozoomed_size(*src.get_size(), angle, scale)
    return ImageSurface(src.name, size, src.angle + angle, src.natural_size)
