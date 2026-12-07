"""pygame.surfarray: the browser backend has no pixels to give."""


def _unavailable(*args, **kwargs):
    raise NotImplementedError("Pixel arrays aren't available in the browser.")


pixels_alpha = pixels3d = pixels2d = array3d = array2d = make_surface = _unavailable
