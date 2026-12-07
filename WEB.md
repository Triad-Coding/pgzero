# Pygame Zero in the browser

This is Triad Coding's fork of Pygame Zero 1.2.1. It runs Pygame Zero programs in a web page, in
[Pyodide](https://pyodide.org) inside a Web Worker, with no pygame. The changes were made in
December 2026; this file lists every one of them.

## Why there is no pygame

pygame needs SDL and a real canvas on the page's main thread. Pyodide does carry a build of
pygame-ce, but it must run on the main thread, is marked experimental, and adds about 3.9 MB to
download. A program that runs on the main thread can freeze the page, and the site runs children's
code in a worker for that reason.

Pygame Zero uses a small part of pygame: open a screen, draw shapes, pictures and text on it, play
sounds, read keys. This fork keeps Pygame Zero's own code and replaces that part of pygame with a
pure-Python package, `pgzero/_web/`. Pygame Zero's modules import it in its place:

```python
from . import _web as pygame
```

## How it works

**Drawing is recorded, not rasterised.** The screen keeps a display list: each `screen.blit()`,
`screen.draw.*()`, `screen.fill()` and `screen.draw.text()` adds one op. The page draws the ops on a
canvas. The ops and their fields are documented at the top of
[`pgzero/_web/surface.py`](pgzero/_web/surface.py) (version 1). A frame's ops paint over the last
frame, as drawing on a pygame display does. A frame holds at most 20,000 ops; past that they are
dropped and `truncated` is set.

**A picture is a name and a size.** Python never decodes pixels. `images/player.png` loads as a
surface named `player` whose size comes from the file's header (PNG, GIF, JPEG, BMP). Rotating it
computes the box pygame would give the rotated picture, so an Actor's rect and anchor come out the
same as on a desktop.

**Text is laid out by Pygame Zero's own ptext.** `getsurf()` keeps ptext's wrapping, line spacing,
alignment, outline, shadow, alpha and rotation rules and returns the laid-out lines and their sizes
instead of pixels. Widths and font metrics come from the page, through the host.

**The host is what only the page can answer.** [`pgzero/_web/host.py`](pgzero/_web/host.py)
defines it: `measure_text()`, `font_metrics()`, `play_sound()` and `sound_length()`. A page
installs its own with `host.install()`. Without one, `DefaultHost` approximates pygame's default
font and records the sounds asked for, so the fork runs and is tested in plain CPython. Every
answer must come at once, because a worker can't wait on the page. A sound's length comes from the
host when the page supplies that sound itself (then the file under `sounds/` may be an empty
placeholder); otherwise it is read from the file ([`soundinfo.py`](pgzero/_web/soundinfo.py)).

**The main loop is split so a page can drive it.** `PGZeroGame.mainloop()` was one `while True`
loop. Its set-up is now `start()`, and the body of the loop is `step(events, dt)`: handle the
events, advance the clock, call `update()`, and draw if anything changed. `step()` returns the
frame's display list, or `None` when nothing needed drawing. `needs_ticks()` says whether the game
must be stepped every frame (it has `update()`, or something is scheduled on the clock) or only on
events. `mainloop()` still exists and calls the two in a loop.

An events-only program, like this one, needs no ticks at all. One key press is one call to
`on_key_down()` and one new frame, and nothing runs between presses:

```python
player = Actor("player")

def draw():
    screen.clear()
    player.draw()

def on_key_down(key):
    if key == keys.RIGHT:
        player.x += 40
```

## Running a program from a page

[`pgzero/_web/play.py`](pgzero/_web/play.py) is what a page calls:

```python
from pgzero._web import play
game, frame = play.start(source, "/game/game.py")    # files under /game/images, /game/sounds
frame = game.step([play.key_down(code, mod, char)])  # on each key press
frame = game.step([], dt)                            # each frame, only while game.needs_ticks()
```

The page ships the `pgzero` package and `pgzrun.py` into Pyodide's filesystem, writes the
program's pictures and sounds beside it, and installs its host. `play.start()` runs the program's
top level as `pgzrun` does, so `import pgzrun` and `pgzrun.go()` work and `go()` returns at once.
It also forgets the last program's clock, keys and caches, so one interpreter can run many
programs.

Key codes and modifiers are pygame 2's, so the page maps `KeyboardEvent.code` onto them. pygame
doesn't repeat keys unless asked, and Pygame Zero never asks, so the page drops repeated keydowns.
A program that ends (Ctrl+Q, `exit()`, a quit event) raises `SystemExit` from `start()` or
`step()`; an error in the program raises from them with the program's own traceback.

## What behaves exactly as pygame 2.6.1

These are things a program can see, so they are copied exactly and checked against answers
recorded from pygame 2.6.1 itself:

- **Key codes, modifiers and event types**, generated from pygame (`_web/locals.py`).
- **Colour names**, all 665, generated from pygame (`_web/colors.py`). An unknown name raises
  `ValueError: invalid color name 'redd'`, as pygame does.
- **`Rect`'s integers**: building one truncates, setting an attribute rounds half away from zero,
  half a width is floor-divided, `inflate()` halves toward zero. Checked on 400 random cases.
- **Rotated boxes**, for `rotate()` and `rotozoom()`, at awkward angles included.
- **Positions** passed to `blit()` and the draw functions, truncated toward zero.
- **The default font's size**: `fontsize=24` draws 16-pixel text, as pygame's default font does.
- **Sound lengths**, within a millisecond (pygame resamples; the fork reads the file).
- **Sound formats**: a WAV holding GSM or MP3 is refused with Pygame Zero's own explanation.

`tools/gen_web_constants.py` and `tools/gen_web_reference.py` write the tables and the answers
(`test/web/pygame_reference.json`) from a real pygame. CI regenerates them and fails if they change.

## What differs

- **Text width and font metrics** come from the font the page draws with, so text can be a few
  pixels wider or narrower than on a desktop. Layout rules are ptext's.
- **Fonts**: only the default font. `sysfontname` gives the default font at the size asked for.
- **A quit event** raises `SystemExit` from `step()` where `mainloop()` used to return. Run from
  `pgzrun`, the program ends the same way.
- **The window icon** (`ICON`) is ignored: a page has none.
- `pygame.mixer.get_busy()` is always false: Python can't see a sound finish on the page.

## Not available yet

Each of these raises an error that says so, in plain words, when a program uses it:

- music (`music.play()` and the rest), and `tone`;
- fonts from a file (`fontname=`);
- scaling pictures (`rotozoom()` with a scale other than 1);
- drawing onto anything but the screen, and `blit()` with `area=`;
- `surfarray`, `sndarray` and saving pictures.

## Tests

```bash
python -m unittest discover -s test -t . -p "*test*.py"   # CPython; numpy for test_tone
cd tools/pyodide && npm ci && npm test                     # the same tests inside Pyodide 0.26.4
```

Pygame Zero's own tests run unchanged against the backend: `test/__init__.py` makes `import pygame`
import it. The new tests are `test/test_web_*.py`: the main loop and `play.py`, the display list,
text layout, sounds, parity with pygame, and that no module imports pygame. The workflow in
`.github/workflows/ci.yml` runs both, and the regeneration check, on every push.

## Branches

As in Triad Coding's site repository: work happens on a work branch, which merges into `dev`;
`dev` is promoted to `staging`, and `staging` to `main`. All three descend from the `1.2.1` tag.
Upstream's own `main`, which has moved on since that release, was replaced here on 2026-12-07 (it
was at `2e32d72`; [upstream](https://github.com/lordmauve/pgzero) still has it). Upstream's other
branches, copied when the repository was forked, are left as they were. The site runs a commit it
vendors and pins by hash, so a push here changes nothing it serves.

## Licence and changes

Pygame Zero is licensed under the GNU Lesser General Public License version 3, and so is this fork
(`COPYING`). Every file changed from Pygame Zero 1.2.1 carries a notice saying so, dated 2026-12.
The changes:

| File | Change |
|---|---|
| `pgzero/_web/` (new) | The browser backend: the parts of pygame Pygame Zero uses. |
| `pgzero/actor.py`, `loaders.py`, `runner.py`, `screen.py` | Import the backend in place of pygame. |
| `pgzero/constants.py` | Builds `keys` and `keymods` from the backend's key codes. |
| `pgzero/music.py` | Imports the backend's music object. |
| `pgzero/game.py` | Main loop split into `start()`, `step()` and `needs_ticks()`; window icon ignored. |
| `pgzero/ptext.py` | `getsurf()` lays text out for the page instead of rendering it. |
| `pgzero/rect.py` | `Rect` is built on `ZRect` with pygame's integer rules, not on `pygame.Rect`. A rect built from three numbers raises `TypeError`, where upstream's `ZRect` raised `NameError`. |
| `pgzero/tone.py` | `play()` and `create()` say tone isn't available yet; note parsing unchanged. |
| `pgzero/__init__.py` | Version `1.2.1+web.1`. |
| `setup.py` | No longer requires pygame or numpy. |
| `README.rst` | A section on this fork. |
| `.github/workflows/ci.yml` | Tests the backend in CPython and Pyodide; no PyPI publishing. |
| `test/__init__.py` | `import pygame` in the tests imports the backend. |
| `test/test_screen.py` | Checks the display list where it compared rendered images. |
| `test/test_web_*.py`, `test/web/` (new) | Tests of the backend. |
| `tools/` (new) | Generators for the pygame tables and answers; the Pyodide test runner. |
| `WEB.md` (new) | This file. |

Upstream: <https://github.com/lordmauve/pgzero>.
