# Modified by Triad Coding, 2026-12: the browser backend draws no pixels, so
# where upstream compared a rendered image, these tests check the display list
# the page draws from. See WEB.md.
import unittest

import pygame

from pgzero.screen import Screen
from pgzero.loaders import set_root, images
from pgzero.rect import Rect


class ScreenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Initialise the display and set loaders to target the current dir."""
        pygame.init()
        set_root(__file__)

    def setUp(self):
        self.surf = pygame.display.set_mode((200, 100))
        self.screen = Screen(self.surf)
        self.surf.take_ops()

    def ops(self):
        return self.surf.take_ops()

    def test_blit_surf(self):
        """We can blit a surface to the screen."""
        self.screen.blit(images.alien, (0, 0))
        self.assertEqual(self.ops(), [["image", "alien", 0, 0, 66, 92, 0.0]])

    def test_blit_name(self):
        """screen.blit() accepts an image name instead of a Surface."""
        self.screen.blit('alien', (3, 4))
        self.assertEqual(self.ops(), [["image", "alien", 3, 4, 66, 92, 0.0]])

    def test_blit_truncates_position(self):
        """Like pygame, a float position is truncated toward zero."""
        self.screen.blit('alien', (3.9, -4.9))
        self.assertEqual(self.ops()[0][2:4], [3, -4])

    def test_clear_and_fill(self):
        self.screen.clear()
        self.screen.fill("slateblue")
        self.screen.fill((1, 2, 3))
        self.assertEqual(self.ops(), [
            ["fill", 0, 0, 0], ["fill", 106, 90, 205], ["fill", 1, 2, 3],
        ])

    def test_shapes(self):
        self.screen.draw.line((0, 0), (10.7, 5), "red")
        self.screen.draw.circle((50, 50), 10, (0, 255, 0))
        self.screen.draw.filled_circle((50, 50), 10, "blue")
        self.screen.draw.rect(Rect(1, 2, 3, 4), "white")
        self.screen.draw.filled_rect(Rect(1, 2, 3, 4), "white")
        self.assertEqual(self.ops(), [
            ["line", 255, 0, 0, 0, 0, 11, 5, 1],
            ["circle", 0, 255, 0, 50, 50, 10, 1],
            ["circle", 0, 0, 255, 50, 50, 10, 0],
            ["rect", 255, 255, 255, 1, 2, 3, 4, 1],
            ["rect", 255, 255, 255, 1, 2, 3, 4, 0],
        ])

    def test_unknown_colour_name(self):
        with self.assertRaisesRegex(ValueError, "invalid color name 'redd'"):
            self.screen.fill("redd")

    def test_size(self):
        self.assertEqual((self.screen.width, self.screen.height), (200, 100))

    def test_draw_on_image_says_so(self):
        with self.assertRaisesRegex(NotImplementedError, "only on the screen"):
            images.alien.blit(images.alien, (0, 0))


if __name__ == '__main__':
    unittest.main()
