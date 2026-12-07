"""pygame.Color, as far as pgzero and the programs written for it use it."""
from .colors import THECOLORS


class Color(tuple):
    """An (r, g, b, a) tuple, built the ways pygame.Color accepts.

    Color("slateblue"), Color("Slate Blue"), Color("#6a5acd"), Color("#6a5acdff"),
    Color("0x6a5acd"), Color(106, 90, 205), Color((106, 90, 205, 255)) and
    Color(0x6a5acdff) are all the same colour.
    """

    def __new__(cls, *args):
        if len(args) == 1:
            value = args[0]
        elif len(args) in (3, 4):
            value = args
        else:
            raise ValueError("invalid color argument")
        return tuple.__new__(cls, _rgba(value))

    r = property(lambda self: self[0])
    g = property(lambda self: self[1])
    b = property(lambda self: self[2])
    a = property(lambda self: self[3])

    def __repr__(self):
        return "Color({}, {}, {}, {})".format(*self)


def _rgba(value):
    if isinstance(value, Color):
        return tuple(value)
    if isinstance(value, str):
        return _from_string(value)
    if isinstance(value, int) and not isinstance(value, bool):
        if not 0 <= value <= 0xFFFFFFFF:
            raise ValueError("invalid color argument")
        return (value >> 24) & 255, (value >> 16) & 255, (value >> 8) & 255, value & 255
    try:
        parts = tuple(value)
    except TypeError:
        raise ValueError("invalid color argument") from None
    if len(parts) not in (3, 4) or not all(_is_byte(p) for p in parts):
        raise ValueError("invalid color argument")
    parts = tuple(int(p) for p in parts)
    return parts if len(parts) == 4 else parts + (255,)


def _from_string(text):
    s = text.strip()
    hexpart = s[1:] if s.startswith("#") else s[2:] if s.lower().startswith("0x") else None
    if hexpart is not None:
        if len(hexpart) in (6, 8):
            try:
                n = int(hexpart, 16)
            except ValueError:
                pass
            else:
                if len(hexpart) == 6:
                    return (n >> 16) & 255, (n >> 8) & 255, n & 255, 255
                return (n >> 24) & 255, (n >> 16) & 255, (n >> 8) & 255, n & 255
        raise ValueError("invalid color argument")
    key = s.replace(" ", "").lower()
    try:
        return THECOLORS[key]
    except KeyError:
        # pygame says only "invalid color name"; naming it helps a child find the typo.
        raise ValueError("invalid color name {!r}".format(text)) from None


def _is_byte(p):
    return isinstance(p, (int, float)) and not isinstance(p, bool) and 0 <= p <= 255


def rgb(color):
    """The (r, g, b) of anything pygame accepts as a colour, as plain ints."""
    return list(_rgba(color)[:3])


def rgba(color):
    """The (r, g, b, a) of anything pygame accepts as a colour, as plain ints."""
    return list(_rgba(color))
