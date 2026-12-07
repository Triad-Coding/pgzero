"""pygame.sndarray: the browser backend cannot make sounds from samples yet."""


def _unavailable(*args, **kwargs):
    raise NotImplementedError("Making sounds from samples isn't available in the browser yet.")


make_sound = array = samples = _unavailable
