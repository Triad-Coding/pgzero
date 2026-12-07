"""What the browser backend puts in the display list, and what it says it can't do.

Text sizes here come from DefaultHost (pgzero/_web/host.py): a character is
round(px * 0.51) wide, a line px tall, line spacing round(px * 1.1).
"""
import os
import tempfile
import unittest

import pygame

from pgzero import ptext
from pgzero.actor import Actor
from pgzero.loaders import set_root, sounds
from pgzero.screen import Screen
from pgzero._web import host, image, surface, transform


class Recorder(host.DefaultHost):
    pass


class TextLayoutTest(unittest.TestCase):
    def setUp(self):
        self.surf = pygame.display.set_mode((200, 100))
        self.screen = Screen(self.surf)
        self.surf.take_ops()
        ptext._surf_cache.clear()

    def text_op(self, *args, **kwargs):
        self.screen.draw.text(*args, **kwargs)
        ops = self.surf.take_ops()
        self.assertEqual(len(ops), 1)
        self.assertEqual(ops[0][0], "text")
        keys = ["x", "y", "w", "h", "angle", "uw", "uh", "alpha", "px", "bold", "italic",
                "color", "background", "gcolor", "outline", "shadow", "lines"]
        return dict(zip(keys, ops[0][1:]))

    def test_default_font_is_scaled_as_in_pygame(self):
        op = self.text_op("Hello", (10, 20))
        self.assertEqual(op["px"], 16)  # fontsize 24 * 0.6875
        self.assertEqual((op["x"], op["y"], op["w"], op["h"]), (10, 20, 41, 16))
        self.assertEqual(op["color"], [255, 255, 255])
        self.assertEqual(op["lines"], [["Hello", 0, 0]])

    def test_lines_and_alignment(self):
        op = self.text_op("a\nbbb", (0, 0), align="center", fontsize=24)
        self.assertEqual((op["w"], op["h"]), (24, 18 + 16))
        self.assertEqual(op["lines"], [["a", 8, 0], ["bbb", 0, 18]])

    def test_lineheight(self):
        op = self.text_op("a\nb\nc", (0, 0), lineheight=1.5)
        # Line spacing is the font's (18) times lineheight, rounded per line.
        self.assertEqual([line[2] for line in op["lines"]], [0, 27, 54])
        self.assertEqual(op["h"], 54 + 16)

    def test_wrapping(self):
        op = self.text_op("one two three", (0, 0), width=60)
        self.assertEqual([line[0] for line in op["lines"]], ["one two", "three"])

    def test_anchor_positions(self):
        op = self.text_op("Hello", center=(100, 50))
        self.assertEqual((op["x"], op["y"]), (80, 42))
        op = self.text_op("Hello", bottomright=(200, 100))
        self.assertEqual((op["x"], op["y"]), (159, 84))

    def test_outline_grows_the_block(self):
        op = self.text_op("Hi", (0, 0), owidth=1.5, ocolor="red")
        self.assertEqual(op["outline"], [2, [255, 0, 0]])
        self.assertEqual((op["w"], op["h"]), (16 + 4, 16 + 4))
        self.assertEqual(op["lines"], [["Hi", 2, 2]])

    def test_shadow_grows_the_block_and_beats_an_outline(self):
        op = self.text_op("Hi", (0, 0), shadow=(-1, 1), owidth=1)
        self.assertIsNone(op["outline"])
        self.assertEqual(op["shadow"], [-1, 2, [0, 0, 0]])
        self.assertEqual((op["w"], op["h"]), (17, 18))
        self.assertEqual(op["lines"], [["Hi", 1, 0]])

    def test_colours_alpha_and_style(self):
        op = self.text_op("Hi", (0, 0), color="orange", background="navy", gcolor="red",
                          alpha=0.33, bold=True, italic=True)
        self.assertEqual(op["color"], [255, 165, 0])
        self.assertEqual(op["background"], [0, 0, 128, 255])
        self.assertEqual(op["gcolor"], [255, 0, 0])
        self.assertEqual(op["alpha"], 5 / 16)
        self.assertEqual((op["bold"], op["italic"]), (True, True))

    def test_rotated_text(self):
        op = self.text_op("Hello", (0, 0), angle=90)
        self.assertEqual((op["w"], op["h"], op["uw"], op["uh"]), (16, 41, 41, 16))
        op = self.text_op("Hello", center=(100, 50), angle=45)
        self.assertEqual((op["w"], op["h"]), transform.rotozoomed_size(41, 16, 45, 1.0))
        self.assertEqual((op["uw"], op["uh"], op["angle"]), (41, 16, 45))
        self.assertEqual((op["x"] + op["w"] // 2, op["y"] + op["h"] // 2), (100, 50))

    def test_textbox_fits_the_box(self):
        self.screen.draw.textbox("Fit me in", (0, 0, 100, 40))
        (op,) = self.surf.take_ops()
        self.assertLessEqual(op[3], 100)
        self.assertLessEqual(op[4], 40)

    def test_layout_is_cached(self):
        a = ptext.getsurf("same", fontsize=30)
        self.assertIs(ptext.getsurf("same", fontsize=30), a)

    def test_host_measures_text(self):
        class Wide(host.DefaultHost):
            def measure_text(self, text, px, bold=False, italic=False):
                return 100 * len(text)

            def font_metrics(self, px):
                return 20, 30, 15
        previous = host.install(Wide())
        try:
            op = self.text_op("ab\nc", (0, 0))
        finally:
            host.install(previous)
        self.assertEqual((op["w"], op["h"]), (200, 30 + 20))

    def test_font_from_file_says_so(self):
        with self.assertRaisesRegex(NotImplementedError, "leave out fontname"):
            pygame.font.Font("x.ttf", 12)


class ImageOpsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        set_root(__file__)

    def setUp(self):
        import pgzero.game
        self.surf = pygame.display.set_mode((200, 200))
        self.surf.take_ops()
        pgzero.game.screen = self.surf  # where Actor.draw() blits, as PGZeroGame sets it

    def test_actor_draw_and_rotate(self):
        a = Actor("alien", center=(100, 100))
        a.draw()
        a.angle = 90
        a.draw()
        self.assertEqual(self.surf.take_ops(), [
            ["image", "alien", 67, 54, 66, 92, 0.0],
            ["image", "alien", 54, 67, 92, 66, 90.0],
        ])

    def test_image_sizes_from_headers(self):
        gif = b"GIF89a" + (12).to_bytes(2, "little") + (34).to_bytes(2, "little")
        bmp = b"BM" + bytes(16) + (5).to_bytes(4, "little") + (-6).to_bytes(4, "little", signed=True)
        jpeg = (b"\xff\xd8" + b"\xff\xe0\x00\x04\x00\x00"
                + b"\xff\xc0\x00\x11\x08" + (7).to_bytes(2, "big") + (8).to_bytes(2, "big") + bytes(12))
        self.assertEqual(image.image_size(gif), (12, 34))
        self.assertEqual(image.image_size(bmp), (5, 6))
        self.assertEqual(image.image_size(jpeg), (8, 7))
        self.assertIsNone(image.image_size(b"not an image"))

    def test_unsupported_image(self):
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            f.write(b"not an image")
        try:
            with self.assertRaisesRegex(pygame.error, "Unsupported image format"):
                image.load(f.name)
        finally:
            os.unlink(f.name)

    def test_area_blit_says_so(self):
        with self.assertRaisesRegex(NotImplementedError, "area="):
            self.surf.blit(image.load(os.path.join(os.path.dirname(__file__), "images", "alien.png")),
                           (0, 0), (0, 0, 5, 5))

    def test_ops_per_frame_are_capped(self):
        for _ in range(surface.MAX_OPS_PER_FRAME + 5):
            self.surf.fill((1, 2, 3))
        self.assertTrue(self.surf.truncated)
        self.assertEqual(len(self.surf.take_ops()), surface.MAX_OPS_PER_FRAME)
        self.assertFalse(self.surf.truncated)


class SoundTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        set_root(__file__)

    def test_play_goes_to_the_host(self):
        recorder = Recorder()
        previous = host.install(recorder)
        try:
            sounds.powerup.play()
            sounds.load("vorbis1").play()
        finally:
            host.install(previous)
        self.assertEqual(recorder.sounds_played, ["powerup", "vorbis1"])

    def test_host_lengths_for_the_pages_own_sounds(self):
        class Catalogue(host.DefaultHost):
            def sound_length(self, name):
                return {"beep": 0.25}.get(name)
        root = tempfile.mkdtemp()
        os.mkdir(os.path.join(root, "sounds"))
        open(os.path.join(root, "sounds", "beep.wav"), "wb").close()  # a placeholder
        previous = host.install(Catalogue())
        try:
            set_root(os.path.join(root, "game.py"))
            sounds.cache.clear()
            self.assertEqual(sounds.beep.get_length(), 0.25)
        finally:
            host.install(previous)
            set_root(__file__)
            sounds.cache.clear()

    def test_music_and_tone_say_so(self):
        from pgzero import tone
        with self.assertRaisesRegex(NotImplementedError, "Music isn't available"):
            pygame.mixer.music.load("theme")
        with self.assertRaisesRegex(NotImplementedError, "tone isn't available"):
            tone.play("A4", 0.5)


if __name__ == "__main__":
    unittest.main()
