"""The browser backend against answers recorded from pygame 2.6.1.

test/web/pygame_reference.json is written by tools/gen_web_reference.py from a
real pygame, so these tests need none.
"""
import json
import os
import unittest

import pygame

from pgzero.constants import keys
from pgzero.loaders import set_root, sounds, UnsupportedFormat
from pgzero.rect import Rect
from pgzero._web.surface import ImageSurface
from pgzero._web import transform

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "web", "pygame_reference.json")) as f:
    REF = json.load(f)

PAIRS = {"topleft", "topright", "bottomleft", "bottomright", "midtop", "midleft",
         "midbottom", "midright", "center", "size"}


class RectParityTest(unittest.TestCase):
    def test_rect_cases(self):
        for case in REF["rect"]:
            with self.subTest(case=case):
                r = Rect(*case["args"])
                self.assertEqual(list(r), case["built"])
                attr, value = case["set"]
                setattr(r, attr, tuple(value) if attr in PAIRS else value)
                self.assertEqual(list(r), case["after"])
                for name, expected in case["read"].items():
                    got = getattr(r, name)
                    self.assertEqual(list(got) if name in PAIRS else got, expected, name)
                self.assertEqual(list(r.inflate(*case["inflate"])), case["inflated"])

    def test_wrong_number_of_arguments(self):
        # Upstream ZRect raised NameError here (it named `cls`, which isn't defined).
        with self.assertRaisesRegex(TypeError, "Rect should be called with one, two or four"):
            Rect(1, 2, 3)

    def test_misspelt_attribute(self):
        r = Rect(0, 0, 1, 1)
        with self.assertRaisesRegex(AttributeError, "did you mean 'center'"):
            r.centre = (1, 1)


class RotationParityTest(unittest.TestCase):
    def setUp(self):
        self.alien = ImageSurface("alien", tuple(REF["alien_size"]))

    def test_rotate(self):
        for angle, size in REF["rotate"]:
            with self.subTest(angle=angle):
                self.assertEqual(transform.rotate(self.alien, angle).get_size(), tuple(size))

    def test_rotozoom(self):
        for angle, size in REF["rotozoom"]:
            with self.subTest(angle=angle):
                self.assertEqual(transform.rotozoom(self.alien, angle, 1.0).get_size(), tuple(size))

    def test_rotated_image_keeps_its_name_and_angle(self):
        turned = transform.rotate(transform.rotate(self.alien, 30), 15)
        self.assertEqual((turned.name, turned.angle, turned.natural_size), ("alien", 45, (66, 92)))


class SoundParityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        set_root(__file__)

    def test_lengths(self):
        # pygame resamples to the mixer's rate, which moves a length by a few
        # samples; the file's own length is within a millisecond of it.
        for filename, length in REF["sound_length"].items():
            name = os.path.splitext(filename)[0]
            with self.subTest(sound=filename):
                if length is None:
                    with self.assertRaises(UnsupportedFormat):
                        sounds.load(name)
                else:
                    self.assertAlmostEqual(sounds.load(name).get_length(), length, delta=0.001)


class ConstantsParityTest(unittest.TestCase):
    def test_keys_and_events(self):
        for name, value in REF["keys"].items():
            self.assertEqual(getattr(pygame, name), value, name)
        self.assertEqual(keys.RIGHT, REF["keys"]["K_RIGHT"])
        self.assertEqual(keys.SPACE, REF["keys"]["K_SPACE"])

    def test_colours(self):
        for spec, rgba in REF["colors"].items():
            self.assertEqual(list(pygame.Color(spec)), rgba, spec)


if __name__ == "__main__":
    unittest.main()
