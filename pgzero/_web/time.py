"""pygame.time, from the interpreter's clock."""
import time as _time

_start = _time.perf_counter()


def get_ticks():
    return int((_time.perf_counter() - _start) * 1000)


class Clock:
    def __init__(self):
        self._last = None
        self._elapsed = 0

    def tick(self, framerate=0):
        """Milliseconds since the last tick. Never sleeps: in a browser the page sets the pace."""
        now = _time.perf_counter()
        self._elapsed = 0 if self._last is None else int((now - self._last) * 1000)
        self._last = now
        return self._elapsed

    def get_time(self):
        return self._elapsed

    def get_fps(self):
        return 1000.0 / self._elapsed if self._elapsed else 0.0
