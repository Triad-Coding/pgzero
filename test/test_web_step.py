"""PGZeroGame.step(): one pass of the main loop, driven by the page.

The trial lesson is events only: one key press, one call to on_key_down(), one
new frame, and nothing at all between presses.
"""
import os
import types
import unittest

import pygame

import pgzero.clock
import pgzero.keyboard
from pgzero.game import PGZeroGame
from pgzero.constants import keys
from pgzero.loaders import set_root
from pgzero.screen import Screen
from pgzero import builtins
from pgzero._web import play


def key_down(key, mod=0, unicode=""):
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=mod, unicode=unicode, scancode=0)


def key_up(key, mod=0):
    return pygame.event.Event(pygame.KEYUP, key=key, mod=mod, scancode=0)


def make_game(source, **extra):
    mod = types.ModuleType("game")
    mod.__dict__.update(vars(builtins))
    mod.__dict__.update(extra)
    exec(source, mod.__dict__)
    return mod, PGZeroGame(mod)


class StepTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        set_root(__file__)

    def setUp(self):
        pgzero.clock.clock.__init__()
        pgzero.keyboard.keyboard._pressed.clear()

    def test_events_only_game(self):
        mod, game = make_game('''
WIDTH, HEIGHT = 200, 120
player = Actor("alien", topleft=(0, 0))
calls = []

def draw():
    screen.clear()
    player.draw()

def on_key_down(key):
    calls.append(key)
    if key == keys.RIGHT:
        player.x += 40
''')
        first = game.start()
        self.assertEqual(first, [
            ["mode", 200, 120],
            ["fill", 0, 0, 0],
            ["image", "alien", 0, 0, 66, 92, 0.0],
        ])
        self.assertFalse(game.needs_ticks())

        # Nothing happens without an event.
        self.assertIsNone(game.step())
        self.assertIsNone(game.step([], 0.5))

        # One key press: one call, one frame.
        frame = game.step([key_down(pygame.K_RIGHT)])
        self.assertEqual(mod.calls, [keys.RIGHT])
        self.assertEqual(frame, [["fill", 0, 0, 0], ["image", "alien", 40, 0, 66, 92, 0.0]])

        # A key-up with no on_key_up() draws nothing; the next press draws again.
        self.assertIsNone(game.step([key_up(pygame.K_RIGHT)]))
        frame = game.step([key_down(pygame.K_LEFT)])
        self.assertEqual(mod.calls, [keys.RIGHT, keys.LEFT])
        self.assertEqual(frame[1], ["image", "alien", 40, 0, 66, 92, 0.0])

    def test_two_presses_in_one_step(self):
        mod, game = make_game('''
player = Actor("alien")
def draw():
    screen.clear()
    player.draw()
def on_key_down(key):
    player.x += 40
''')
        game.start()
        frame = game.step([key_down(pygame.K_RIGHT), key_down(pygame.K_RIGHT)])
        self.assertEqual(mod.player.x, 33 + 80)
        self.assertEqual(len([op for op in frame if op[0] == "image"]), 1)

    def test_handler_arguments(self):
        mod, game = make_game('''
seen = []
def draw():
    pass
def on_key_down(key, mod, unicode):
    seen.append((key, mod, unicode))
def on_mouse_down(pos, button):
    seen.append((pos, button))
''')
        game.start()
        game.step([key_down(pygame.K_a, pygame.KMOD_LSHIFT, "A")])
        game.step([pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(5, 6), button=1)])
        self.assertEqual(mod.seen, [(keys.A, pygame.KMOD_LSHIFT, "A"), ((5, 6), mouse_left())])

    def test_keyboard_state(self):
        mod, game = make_game('''
def draw():
    pass
''')
        game.start()
        game.step([key_down(pygame.K_SPACE)])
        self.assertTrue(mod.keyboard.space)
        game.step([key_up(pygame.K_SPACE)])
        self.assertFalse(mod.keyboard.space)

    def test_update_needs_ticks(self):
        mod, game = make_game('''
ticks = []
def update(dt):
    ticks.append(dt)
def draw():
    screen.fill("red")
''')
        self.assertEqual(game.start(), [["mode", 800, 600], ["fill", 255, 0, 0]])
        self.assertTrue(game.needs_ticks())
        self.assertEqual(game.step([], 0.25), [["fill", 255, 0, 0]])
        self.assertEqual(mod.ticks, [0.0, 0.25])

    def test_clock_needs_ticks(self):
        mod, game = make_game('''
fired = []
def draw():
    pass
def ring():
    fired.append(1)
clock.schedule(ring, 1.0)
''')
        game.start()
        self.assertTrue(game.needs_ticks())
        self.assertIsNone(game.step([], 0.5))
        self.assertEqual(game.step([], 0.6), [])
        self.assertEqual(mod.fired, [1])
        self.assertFalse(game.needs_ticks())

    def test_drawing_in_a_handler_goes_out_with_the_next_frame(self):
        mod, game = make_game('''
def draw():
    screen.draw.text("hi", (0, 0))
def on_key_down():
    screen.fill("blue")
''')
        game.start()
        frame = game.step([key_down(pygame.K_x)])
        self.assertEqual(frame[0], ["fill", 0, 0, 255])
        self.assertEqual(frame[1][0], "text")

    def test_ctrl_q_quits(self):
        _, game = make_game('def draw(): pass')
        game.start()
        with self.assertRaises(SystemExit):
            game.step([key_down(pygame.K_q, pygame.KMOD_LCTRL)])

    def test_quit_event_quits(self):
        _, game = make_game('def draw(): pass')
        game.start()
        with self.assertRaises(SystemExit):
            game.step([pygame.event.Event(pygame.QUIT)])

    def test_resizing_starts_a_new_mode(self):
        mod, game = make_game('''
WIDTH = 100
def draw():
    pass
def on_key_down():
    global WIDTH
    WIDTH = 300
''')
        self.assertEqual(game.start(), [["mode", 100, 600]])
        self.assertEqual(game.step([key_down(pygame.K_x)]), [["mode", 300, 600]])
        self.assertIsInstance(mod.screen, Screen)
        self.assertEqual(mod.screen.surface.get_size(), (300, 600))


class PlayTest(unittest.TestCase):
    """pgzero._web.play: what the page calls."""

    PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "game.py")

    def test_start_and_step(self):
        game, frame = play.start('''
import pgzrun
WIDTH, HEIGHT = 120, 80
player = Actor("alien", topleft=(0, 0))

def draw():
    screen.clear()
    player.draw()

def on_key_down(key):
    if key == keys.RIGHT:
        player.x += 40

pgzrun.go()
''', self.PATH)
        self.assertEqual(frame[0], ["mode", 120, 80])
        self.assertFalse(game.needs_ticks())
        frame = game.step([play.key_down(pygame.K_RIGHT)])
        self.assertEqual(frame[-1], ["image", "alien", 40, 0, 66, 92, 0.0])
        self.assertIsNone(game.step([play.key_up(pygame.K_RIGHT)]))

    def test_mouse_events(self):
        game, _ = play.start('''
seen = []
def draw():
    pass
def on_mouse_down(pos, button):
    seen.append(("down", pos, button))
def on_mouse_move(pos, rel, buttons):
    seen.append(("move", pos, rel, buttons))
''', self.PATH)
        game.step([play.mouse_down((3.0, 4.0), 1), play.mouse_move((5, 6), (2, 2), (1, 0, 0))])
        from pgzero.constants import mouse
        self.assertEqual(game.mod.seen, [("down", (3, 4), mouse.LEFT),
                                         ("move", (5, 6), (2, 2), {mouse.LEFT})])

    def test_errors_and_exit_reach_the_page(self):
        with self.assertRaises(NameError):
            play.start("def draw():\n    pass\nundefined_name\n", self.PATH)
        game, _ = play.start("def draw():\n    pass\ndef on_key_down():\n    exit()\n", self.PATH)
        with self.assertRaises(SystemExit):
            game.step([play.key_down(pygame.K_x)])

    def test_start_forgets_the_last_program(self):
        game, _ = play.start("def draw(): pass\nclock.schedule(print, 5)\n", self.PATH)
        self.assertTrue(game.needs_ticks())
        game, _ = play.start("def draw(): pass\n", self.PATH)
        self.assertFalse(game.needs_ticks())


def mouse_left():
    from pgzero.constants import mouse
    return mouse.LEFT


if __name__ == "__main__":
    unittest.main()
