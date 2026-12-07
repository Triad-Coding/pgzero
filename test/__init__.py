# Modified by Triad Coding, 2026-12: this fork has no pygame. pgzero's own tests
# say "import pygame"; here that imports the browser backend that replaces it,
# so the upstream tests run unchanged against what the fork really uses.
# See WEB.md.
import sys

from pgzero import _web

sys.modules["pygame"] = _web
for _name in ("locals", "display", "draw", "event", "font", "image", "mixer",
              "time", "transform", "surfarray", "sndarray"):
    sys.modules["pygame." + _name] = getattr(_web, _name)
