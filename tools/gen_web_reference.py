"""Write test/web/pygame_reference.json: answers from a real pygame to compare with.

The browser backend copies behaviour that programs can see: the integers a
Rect rounds to, the box a rotated sprite grows to, a sound's length, the
numbers of keys and colours. test/test_web_parity.py checks the backend against
these answers, recorded once from pygame itself, so the tests need no pygame.

    pip install pygame==2.6.1
    python tools/gen_web_reference.py
"""
import glob
import json
import os
import random

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "test", "web", "pygame_reference.json")

SCALARS = ["x", "y", "w", "h", "left", "top", "width", "height",
           "right", "bottom", "centerx", "centery"]
PAIRS = ["topleft", "topright", "bottomleft", "bottomright", "midtop", "midleft",
         "midbottom", "midright", "center", "size"]


def number(rng, low, high):
    return rng.choice([rng.randint(low, high), rng.randint(low, high) + 0.5,
                       round(rng.uniform(low, high), 2)])


def rect_cases(count=400):
    """Build a Rect, set one attribute, read them all back, inflate it."""
    rng = random.Random(7)
    cases = []
    for _ in range(count):
        args = [number(rng, -20, 20) for _ in range(4)]
        attr = rng.choice(SCALARS + PAIRS)
        value = number(rng, -30, 30) if attr in SCALARS else [number(rng, -30, 30) for _ in range(2)]
        inflate = [rng.randint(-5, 5), rng.randint(-5, 5)]
        r = pygame.Rect(*args)
        built = list(r)
        setattr(r, attr, value)
        cases.append({
            "args": args, "built": built, "set": [attr, value], "after": list(r),
            "read": {name: (list(getattr(r, name)) if name in PAIRS else getattr(r, name))
                     for name in SCALARS + PAIRS},
            "inflate": inflate, "inflated": list(r.inflate(*inflate)),
        })
    return cases


def main():
    pygame.init()
    pygame.display.set_mode((10, 10))
    pygame.mixer.init()
    alien = pygame.image.load(os.path.join(ROOT, "test", "images", "alien.png"))
    angles = [0, 3, 10, 30, 45, 89, 90, 91, 135, 180, 200, 270, 359.5, 720, -30, -90]
    sounds = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "test", "sounds", "*"))):
        name = os.path.basename(path)
        try:
            sounds[name] = pygame.mixer.Sound(path).get_length()
        except pygame.error:
            sounds[name] = None
    reference = {
        "pygame": pygame.version.ver,
        "sdl": ".".join(map(str, pygame.get_sdl_version())),
        "rect": rect_cases(),
        "alien_size": list(alien.get_size()),
        "rotate": [[a, list(pygame.transform.rotate(alien, a).get_size())] for a in angles],
        "rotozoom": [[a, list(pygame.transform.rotozoom(alien, a, 1.0).get_size())] for a in angles],
        "sound_length": sounds,
        "keys": {name: getattr(pygame, name) for name in
                 ["K_RIGHT", "K_LEFT", "K_UP", "K_DOWN", "K_SPACE", "K_RETURN", "K_a", "K_z",
                  "K_0", "K_KP0", "K_KP_0", "K_ESCAPE", "K_LSHIFT", "KMOD_SHIFT", "KMOD_CTRL",
                  "QUIT", "KEYDOWN", "KEYUP", "MOUSEMOTION", "MOUSEBUTTONDOWN", "MOUSEBUTTONUP"]},
        "colors": {spec: list(pygame.Color(spec)) for spec in
                   ["orange", "dark slate gray", "DarkSlateGray", "#12345678", "#abc123", "0xff0000"]},
    }
    with open(OUT, "w") as f:
        json.dump(reference, f, separators=(",", ":"))
        f.write("\n")
    print("wrote", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
