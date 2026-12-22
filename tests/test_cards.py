import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from PIL import Image, ImageChops

from birthdaycard.cards import BACKGROUNDS, SIZE, Birthday, choose_background, render_card


class CardTests(unittest.TestCase):
    def setUp(self):
        self.person = Birthday.parse("Анна Петрова", "29.02")
        self.paths = sorted(BACKGROUNDS.glob("*.jpg"))

    def test_calendar(self):
        self.assertEqual(self.person.line(1), "1. Анна Петрова — 29.02")
        for value in ["31.04", "30.02", "00.11", "01.13", ""]:
            with self.assertRaises(ValueError):
                Birthday.parse("Анна", value)

    def test_background_selection(self):
        for previous in self.paths:
            selected = choose_background(previous)
            self.assertIn(selected, self.paths)
            self.assertNotEqual(previous, selected)
        with TemporaryDirectory() as folder:
            with self.assertRaises(FileNotFoundError):
                choose_background(directory=Path(folder))
            only = Path(folder) / "only.jpg"
            only.touch()
            self.assertEqual(choose_background(only, Path(folder)), only)

    def test_all_templates(self):
        self.assertGreaterEqual(len(self.paths), 22)
        for path in self.paths:
            with self.subTest(path=path.name), Image.open(path) as source:
                self.assertEqual(source.size, SIZE)
                if path.name != "balloons.jpg":
                    center = source.crop((130, 245, 719, 880)).convert("L")
                    self.assertGreater(center.getextrema()[0], 170)
                card = render_card([self.person] * 18, path)
                changes = ImageChops.difference(source.convert("RGB"), card)
                x0, y0, x1, y1 = changes.getbbox()
                self.assertGreaterEqual(x0, 130)
                self.assertGreaterEqual(y0, 245)
                self.assertLessEqual(x1, 719)
                self.assertLessEqual(y1, 880)
                for y in (245, 325, 430, 855):
                    self.assertIsNotNone(changes.crop((130, y, 719, y + 70)).getbbox())

    def test_chronological_order(self):
        first = Birthday.parse("Борис", "01.02")
        a = render_card([first, self.person], self.paths[0])
        b = render_card([self.person, first], self.paths[0])
        self.assertIsNone(ImageChops.difference(a, b).getbbox())

    def test_overflow(self):
        for people in ([], [self.person] * 19, [Birthday.parse("Ш" * 100, "01.12")]):
            with self.assertRaises(ValueError):
                render_card(people, self.paths[0])


if __name__ == "__main__":
    unittest.main()
