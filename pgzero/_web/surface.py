"""Surfaces that know their size and what they show, and the screen's display list.

pygame draws into pixels. This backend records what was drawn instead: each
call on the screen appends one op to its display list, and the page that shows
the game draws the ops onto a canvas. A frame's ops paint over the previous
frame, exactly as drawing on a pygame display does, so a draw() that does not
call screen.clear() leaves the last frame underneath, as on a desktop.

Ops, version 1. Numbers are ints unless marked; colours are [r, g, b] ints, or
[r, g, b, a] where marked rgba.

    ["mode", w, h]
        The screen was (re)created at w by h. Resize the canvas and paint it black.
    ["fill", r, g, b]
        Paint the whole screen.
    ["image", name, x, y, w, h, angle]
        Draw the image called `name` (its path under images/, without the
        extension, with "/" between folders) at its own size, rotated `angle`
        degrees anticlockwise (a float), centred in the box x, y, w, h. The box
        is where pygame would blit the rotated image: for angle 0 it is the
        image's own size.
    ["line", r, g, b, x1, y1, x2, y2, width]
    ["circle", r, g, b, x, y, radius, width]
        width 0 fills the circle.
    ["rect", r, g, b, x, y, w, h, width]
        width 0 fills the rectangle; otherwise a width-pixel outline drawn
        inside x, y, w, h, as pygame draws it.
    ["text", x, y, w, h, angle, uw, uh, alpha, px, bold, italic,
             color, background, gcolor, outline, shadow, lines]
        A block of text laid out by pgzero's own ptext. x, y, w, h is its box
        on screen. The block itself is uw by uh: draw it centred in the box,
        rotated `angle` degrees anticlockwise. alpha is 0..1 (a float). px is
        the font's pixel size; bold and italic are booleans. background is
        rgba or None and fills the whole block. gcolor is None or the colour
        the text shades into towards its baseline. outline is None or
        [width, colour]. shadow is None or [dx, dy, colour], drawn under the
        text at that offset. lines is [[text, dx, dy], ...], each line's
        top-left within the block.

The page validates every op before drawing it: this module is the program's
side, and the program is the child's.
"""
from .color import rgb

#: Ops beyond this many in one frame are dropped, and `truncated` is set, so a
#: runaway loop of draw calls cannot grow a frame without bound.
MAX_OPS_PER_FRAME = 20000

ON_SCREEN_ONLY = (
    "In the browser you can draw only on the screen, not onto an image. "
    "Draw on screen instead, for example with screen.blit() or screen.draw."
)


def _point(p):
    """A position as pygame takes one: an (x, y) pair or a rect's top-left, truncated."""
    if hasattr(p, "topleft") and not isinstance(p, (tuple, list)):
        p = p.topleft
    x, y = p[0], p[1]
    return int(x), int(y)


class Surface:
    """A picture's size, never its pixels."""

    def __init__(self, size, flags=0, *args, **kwargs):
        self._size = (int(size[0]), int(size[1]))

    def get_size(self):
        return self._size

    def get_width(self):
        return self._size[0]

    def get_height(self):
        return self._size[1]

    def get_rect(self, **kwargs):
        from ..rect import Rect
        r = Rect(0, 0, self._size[0], self._size[1])
        for k, v in kwargs.items():
            setattr(r, k, v)
        return r

    def copy(self):
        dup = object.__new__(type(self))
        dup.__dict__.update(self.__dict__)
        return dup

    def convert(self, *args):
        return self

    def convert_alpha(self, *args):
        return self

    def blit(self, source, dest, area=None, special_flags=0):
        raise NotImplementedError(ON_SCREEN_ONLY)

    def fill(self, color, rect=None, special_flags=0):
        raise NotImplementedError(ON_SCREEN_ONLY)


class ImageSurface(Surface):
    """An image file, by name: what Actor and screen.blit() draw."""

    def __init__(self, name, size, angle=0.0, natural_size=None):
        super().__init__(size)
        self.name = name
        self.angle = angle
        # The image's own size, before any rotation grew its box.
        self.natural_size = natural_size or self._size

    def __repr__(self):
        return "<Surface({}x{}) {!r}>".format(self._size[0], self._size[1], self.name)


class TextSurface(Surface):
    """A block of text laid out by ptext, with what the page needs to draw it."""

    def __init__(self, size, unrotated_size, angle, alpha, px, bold, italic,
                 color, background, gcolor, outline, shadow, lines):
        super().__init__(size)
        self.unrotated_size = unrotated_size
        self.angle = angle
        self.alpha = alpha
        self.px = px
        self.bold = bool(bold)
        self.italic = bool(italic)
        self.color = color
        self.background = background
        self.gcolor = gcolor
        self.outline = outline
        self.shadow = shadow
        self.lines = lines


class ScreenSurface(Surface):
    """The display: what is drawn on it becomes its display list."""

    def __init__(self, size):
        super().__init__(size)
        self.ops = [["mode", self._size[0], self._size[1]]]
        self.truncated = False

    def _add(self, op):
        if len(self.ops) < MAX_OPS_PER_FRAME:
            self.ops.append(op)
        else:
            self.truncated = True

    def take_ops(self):
        """The ops drawn since the last call, which are then cleared."""
        ops, self.ops, self.truncated = self.ops, [], False
        return ops

    def fill(self, color, rect=None, special_flags=0):
        if rect is None:
            self._add(["fill"] + rgb(color))
        else:
            x, y, w, h = (int(v) for v in tuple(rect)[:4])
            self._add(["rect"] + rgb(color) + [x, y, w, h, 0])

    def blit(self, source, dest, area=None, special_flags=0):
        if area is not None:
            raise NotImplementedError("Blitting part of an image (area=) isn't available in the browser.")
        x, y = _point(dest)
        w, h = source.get_size()
        if isinstance(source, ImageSurface):
            self._add(["image", source.name, x, y, w, h, float(source.angle)])
        elif isinstance(source, TextSurface):
            uw, uh = source.unrotated_size
            self._add([
                "text", x, y, w, h, source.angle, uw, uh, source.alpha, source.px,
                source.bold, source.italic, source.color, source.background,
                source.gcolor, source.outline, source.shadow, source.lines,
            ])
        else:
            raise NotImplementedError(ON_SCREEN_ONLY)

    def __repr__(self):
        return "<Surface({}x{}) screen>".format(*self._size)
