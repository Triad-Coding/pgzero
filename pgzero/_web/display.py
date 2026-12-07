"""pygame.display: one screen, which records what is drawn on it (see surface.py)."""
from .surface import ScreenSurface

_screen = None
_caption = ("pygame window", "pygame window")


def init():
    pass


def quit():
    pass


def get_init():
    return True


def set_mode(size=(0, 0), flags=0, *args, **kwargs):
    """A new, black screen of `size`. Its display list starts with a "mode" op."""
    global _screen
    _screen = ScreenSurface(size)
    return _screen


def get_surface():
    return _screen


def set_caption(title, icontitle=None):
    global _caption
    _caption = (str(title), str(icontitle if icontitle is not None else title))


def get_caption():
    return _caption


def set_icon(surface):
    # A page has no window icon.
    pass


def flip():
    pass


def update(*args):
    pass
