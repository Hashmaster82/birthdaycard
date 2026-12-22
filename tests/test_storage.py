import unittest
from unittest.mock import patch
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from openpyxl import Workbook
from PIL import Image

from birthdaycard.cards import BACKGROUNDS, Birthday, pages, render_fitting
from birthdaycard.config import THEMES, data_file
from birthdaycard.export import export_cards
from birthdaycard.storage import export_list, import_list, load_state, merge, save_state


class StorageTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.person = Birthday.parse("Иванов, Иван", "29.02")
        self.paths = sorted(BACKGROUNDS.glob("*.jpg"))

    def test_portable(self):
        with patch("sys.frozen", True, create=True), patch("sys.executable", str(self.folder / "app.exe")):
            self.assertEqual(data_file(), Path.home() / ".birthdaycard" / "birthdays.json")
            (self.folder / "portable.ini").touch()
            self.assertEqual(data_file(), self.folder / "data" / "birthdays.json")
            save_state(data_file(), [self.person], THEMES[1])
            self.assertEqual(load_state(data_file()), ([self.person], THEMES[1]))

    def test_round_trip(self):
        for ext in (".txt", ".csv"):
            path = self.folder / ("data" + ext)
            export_list(path, [self.person])
            self.assertEqual(import_list(path), [self.person])
        path = self.folder / "data.json"
        save_state(path, [self.person], THEMES[1])
        self.assertEqual(load_state(path), ([self.person], THEMES[1]))
        path.write_text("broken", encoding="utf-8")
        with self.assertRaises(ValueError):
            load_state(path)
        self.assertEqual(path.read_text(), "broken")

    def test_import_errors(self):
        path = self.folder / "data.csv"
        path.write_text("ФИО,Дата\nИван,01.02\nАнна,31.04", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Строка 3"):
            import_list(path)
        path = self.folder / "broken.xlsx"
        path.write_bytes(b"bad")
        with self.assertRaises(ValueError):
            import_list(path)

    def test_excel_and_duplicates(self):
        path = self.folder / "data.xlsx"
        book = Workbook()
        book.active.append(["ФИО", "Дата рождения"])
        book.active.append(["ИВАНОВ,  Иван", datetime(2024, 2, 29)])
        book.active.append(["Ира", "01.01"])
        book.save(path)
        people = merge([self.person], import_list(path))
        self.assertEqual(people, [Birthday.parse("Ира", "01.01"), self.person])

    def test_batch(self):
        people = [self.person] * 19 + [Birthday.parse("Маша", "01.03")]
        self.assertEqual([len(g) for g in pages(people)], [18, 2])
        groups = pages(people, True)
        self.assertEqual([len(g) for g in groups], [18, 1, 1])
        path = self.folder / "year.pdf"
        export_cards(path, groups, self.paths[0], self.paths)
        self.assertIn(b"/Count 3", path.read_bytes())
        png = path.with_suffix(".png")
        result = export_cards(png, groups, self.paths[0], self.paths)
        self.assertEqual(len(list(result.glob("*.png"))), 3)
        with Image.open(result / "003_03.png") as image:
            self.assertEqual(image.size, (849, 1200))
        with self.assertRaises(FileExistsError):
            export_cards(png, groups, self.paths[0], self.paths)

    def test_long_name_and_failed_export(self):
        person = Birthday.parse("Александра Константиновна Рождественская-Соколовская", "01.12")
        _, used = render_fitting([person], BACKGROUNDS / "balloons.jpg", self.paths)
        self.assertNotEqual(used.name, "balloons.jpg")
        path = self.folder / "keep.pdf"
        path.write_bytes(b"original")
        with self.assertRaises(ValueError):
            export_cards(path, [[person], [Birthday.parse("Ш"*100, "01.01")]], used, self.paths)
        self.assertEqual(path.read_bytes(), b"original")
