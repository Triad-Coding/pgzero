"""What the browser backend needs from the page, behind one replaceable object.

Drawing needs nothing from the page: it becomes a display list (see surface.py).
Some things can only be answered or done where the program is shown: how wide
a line of text is in the font the page draws it with, the font's height and line
spacing, and playing a sound. A sound's length the page may know too, for the
sounds it supplies itself; otherwise it is read from the file (soundinfo.py).

A page that runs pgzero installs its own host with install(). Without one,
DefaultHost answers from measurements of pygame 2.6.1's default font
(freesansbold) and records the sounds it is asked to play, so the backend runs,
and is tested, in plain CPython.

A host is any object with these methods:

    measure_text(text: str, px: int, bold: bool, italic: bool) -> int
        The width in pixels of one line of text, drawn at a font size of px.
    font_metrics(px: int) -> (height, linesize, ascent)
        Integers, as pygame.font.Font.get_height(), get_linesize() and
        get_ascent() give them.
    play_sound(name: str) -> None
        Start the sound and return at once. Sounds overlap.
    sound_length(name: str) -> float or None
        The length in seconds of a sound the page supplies, or None to read
        it from the sound's file. With a length here, the file under sounds/
        only has to exist: it may be empty.

Every method is called while the program runs and must answer at once: in a
Web Worker, measure text with an OffscreenCanvas there, and answer lengths
from a table the worker already holds.
"""


class DefaultHost:
    """A host with no page behind it.

    Font numbers approximate pygame 2.6.1's default font, measured at sizes 12,
    24, 30 and 48: its height is the pixel size, its line size about 1.1 times
    that, its ascent about 0.82 times, and a character about half as wide.
    """

    def __init__(self):
        self.sounds_played = []

    def measure_text(self, text, px, bold=False, italic=False):
        return int(round(len(text) * px * 0.51))

    def font_metrics(self, px):
        return px, int(round(px * 1.1)), int(px * 0.82 + 0.5)

    def play_sound(self, name):
        self.sounds_played.append(name)

    def sound_length(self, name):
        return None


_host = DefaultHost()


def install(host):
    """Use `host` for everything this module describes. Returns the previous host."""
    global _host
    previous, _host = _host, host
    return previous


def get():
    """The host in use."""
    return _host
