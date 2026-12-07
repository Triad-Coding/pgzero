"""pygame.mixer: sounds are played by the host, by name. Music is not available yet."""
import os

from . import host, soundinfo

_initialised = False


def pre_init(*args, **kwargs):
    pass


def init(*args, **kwargs):
    global _initialised
    _initialised = True


def quit():
    global _initialised
    _initialised = False


def get_init():
    return _initialised


def get_busy():
    # Sounds play on the page; Python cannot see them finish. pgzero's exit()
    # waits on this, so answering False lets it end at once.
    return False


def stop():
    pass


class Sound:
    """A sound file under sounds/, played by the host under its name (the file name
    without its extension). Sounds overlap: play() starts one and returns."""

    def __init__(self, file=None, **kwargs):
        from . import error
        if file is None or hasattr(file, "read"):
            raise NotImplementedError("Sounds come from the sounds/ folder in the browser.")
        path = os.fspath(file)
        self.name = os.path.splitext(os.path.basename(path))[0]
        self._volume = 1.0
        # A sound the page supplies has its length from the page; any other is
        # read from its file.
        length = getattr(host.get(), "sound_length", lambda name: None)(self.name)
        if length is None:
            with open(path, "rb") as f:
                data = f.read()
            try:
                length = soundinfo.length(data)
            except soundinfo.UnsupportedSound as e:
                raise error("Unsupported audio format: {}".format(e)) from None
        self._length = float(length)

    def play(self, loops=0, maxtime=0, fade_ms=0):
        host.get().play_sound(self.name)

    def stop(self):
        pass

    def fadeout(self, time):
        pass

    def set_volume(self, value):
        self._volume = max(0.0, min(1.0, float(value)))

    def get_volume(self):
        return self._volume

    def get_length(self):
        return self._length

    def get_num_channels(self):
        return 0

    def __repr__(self):
        return "<Sound {!r}>".format(self.name)


class _Music:
    """pygame.mixer.music. pgzero's music module imports it, so it must exist;
    loading a track says plainly that music isn't available yet."""

    _endevent = 0

    def load(self, *args, **kwargs):
        raise NotImplementedError("Music isn't available in the browser yet. Try sounds instead.")

    play = queue = load

    def set_endevent(self, event_type=0):
        self._endevent = event_type

    def get_endevent(self):
        return self._endevent

    def get_busy(self):
        return False

    def get_volume(self):
        return 1.0

    def get_pos(self):
        return -1

    def stop(self):
        pass

    rewind = pause = unpause = stop

    def fadeout(self, time):
        pass

    def set_volume(self, value):
        pass

    def set_pos(self, pos):
        pass


music = _Music()
