import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image


@unittest.skipUnless(sys.platform == "win32", "Проверка оконного интерфейса Windows")
class GuiTests(unittest.TestCase):
    def test_workflow(self):
        import customtkinter as ctk
        from birthdaycard.gui import BirthdayApp, MONTHS, THEMES
        from birthdaycard.storage import load_state

        root = ctk.CTk()
        self.addCleanup(root.destroy)
        root.withdraw()
        with TemporaryDirectory() as folder, patch("birthdaycard.gui.messagebox") as dialogs, \
                patch("birthdaycard.gui.filedialog") as files:
            path = Path(folder)
            app = BirthdayApp(root, path / "state.json")

            def add(name, value):
                app.name_entry.insert(0, name)
                app.date_entry.insert(0, value)
                app.add_person()

            add("Иван", "01.05")
            previous = app.background_file
            app.generate()
            self.assertNotEqual(previous, app.background_file)
            self.assertIsNotNone(app.preview_image)
            files.asksaveasfilename.return_value = str(path / "card.jpg")
            app.save_cards()
            with Image.open(path / "card.jpg") as image:
                self.assertEqual(image.size, (849, 1200))
            files.asksaveasfilename.return_value = str(path / "birthdays.txt")
            app.save_to_file()
            self.assertEqual((path / "birthdays.txt").read_text(encoding="utf-8"), "1. Иван,01.05\n")
            app.edit_person()
            app.date_entry.delete(0, "end")
            app.date_entry.insert(0, "29.02")
            app.add_person()
            self.assertEqual(len(app.birthdays), 1)
            self.assertEqual(app.birthdays[0].day.month, 2)
            add("иван", "29.02")
            dialogs.showwarning.assert_called_once()
            self.assertEqual(len(app.birthdays), 1)
            files.askopenfilename.return_value = str(path / "birthdays.txt")
            app.import_file()
            app.monthly.select()
            app.filter_changed()
            self.assertEqual(len(app.groups), 2)
            files.askdirectory.return_value = str(path)
            app.format.set("PNG")
            app.save_cards()
            app.save_cards()
            self.assertEqual(len(list(path.glob("Открытки*/*.png"))), 4)
            app.format.set("PDF")
            files.asksaveasfilename.return_value = str(path / "year.pdf")
            app.save_cards()
            self.assertIn(b"/Count 2", (path / "year.pdf").read_bytes())
            app.turn(1)
            self.assertEqual(app.page, 1)
            app.set_theme(THEMES[1])
            self.assertEqual(load_state(app.data_file), (app.birthdays, THEMES[1]))
            app.month.set(MONTHS[4])
            app.filter_changed()
            self.assertEqual(len(app.visible), 1)
            app.listbox.selection_set(0)
            before = app.card.tobytes()
            app.remove_person()
            self.assertFalse(app.visible)
            self.assertNotEqual(before, app.card.tobytes())
            self.assertEqual(len(app.birthdays), 1)
            dialogs.showerror.assert_not_called()
            with patch("birthdaycard.gui.save_state", side_effect=PermissionError):
                app.reset_form()
                add("Борис", "02.02")
                self.assertEqual(len(app.birthdays), 1)
                dialogs.showerror.assert_called_once()
