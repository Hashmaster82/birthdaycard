import os
import sys

# Windowed PyInstaller builds have no stderr for CustomTkinter font warnings.
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from birthdaycard.gui import main


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        from pathlib import Path
        from tempfile import TemporaryDirectory

        import customtkinter as ctk
        from openpyxl import Workbook

        from birthdaycard.gui import BirthdayApp
        from birthdaycard.storage import import_list
        from birthdaycard.export import export_cards

        with TemporaryDirectory() as directory:
            folder = Path(directory)
            root = ctk.CTk()
            root.withdraw()
            app = BirthdayApp(root, folder / "test.json")
            book = Workbook()
            book.active.append(["Анна", "29.02"])
            book.save(folder / "test.xlsx")
            app.birthdays = import_list(folder / "test.xlsx")
            app.refresh()
            export_cards(folder / "test.pdf", app.groups, app.background_file, app.paths)
            root.destroy()
    else:
        main()
