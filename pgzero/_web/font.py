"""pygame.font: what ptext needs to lay text out, measured by the host.

pygame's default font is drawn at 0.6875 times the size asked for, so
screen.draw.text(..., fontsize=24) is 16 pixels tall on a desktop. Font(None,
size) keeps that scaling, so text takes the same room here as there.
"""
from . import host

DEFAULT_FONT_SCALE = 0.6875

_initialised = False


def init():
    global _initialised
    _initialised = True


def quit():
    global _initialised
    _initialised = False


def get_init():
    return _initialised


def get_default_font():
    return "freesansbold.ttf"


class Font:
    """The default font at one size. A font file is not available in the browser yet."""

    def __init__(self, file=None, size=12):
        if file is not None:
            raise NotImplementedError(
                "Fonts from a file aren't available in the browser yet; leave out fontname."
            )
        self._px = max(1, int(size * DEFAULT_FONT_SCALE))
        self._bold = self._italic = self._underline = False

    @property
    def px(self):
        return self._px

    def size(self, text):
        width = host.get().measure_text(text, self._px, self._bold, self._italic)
        return int(width), self.get_height()

    def _metrics(self):
        height, linesize, ascent = host.get().font_metrics(self._px)
        return int(height), int(linesize), int(ascent)

    def get_height(self):
        return self._metrics()[0]

    def get_linesize(self):
        return self._metrics()[1]

    def get_ascent(self):
        return self._metrics()[2]

    def get_descent(self):
        height, _, ascent = self._metrics()
        return ascent - height

    def set_bold(self, value):
        self._bold = bool(value)

    def set_italic(self, value):
        self._italic = bool(value)

    def set_underline(self, value):
        self._underline = bool(value)

    def get_bold(self):
        return self._bold

    def get_italic(self):
        return self._italic

    def get_underline(self):
        return self._underline

    def render(self, *args, **kwargs):
        raise NotImplementedError("Draw text with screen.draw.text() in the browser.")


def SysFont(name, size, bold=False, italic=False):
    """No system fonts in the browser: the default font, at the size asked for."""
    font = Font(None)
    font._px = max(1, int(size))
    font.set_bold(bold)
    font.set_italic(italic)
    return font
