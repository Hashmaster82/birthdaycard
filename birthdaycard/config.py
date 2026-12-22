import sys
from pathlib import Path


def data_file():
    if getattr(sys, "frozen", False):
        folder = Path(sys.executable).resolve().parent
        if (folder / "portable.ini").is_file():
            return folder / "data" / "birthdays.json"
    return Path.home() / ".birthdaycard" / "birthdays.json"


DATA_FILE = data_file()
PAGE_SIZE = 18
PREVIEW = (360, 490)
ACCENT = ("#6941C6", "#805AD5")
HOVER = ("#53389E", "#6941C6")
PANEL = ("#FFFFFF", "#232336")
CANVAS = ("#F3F1FA", "#171724")
TEXT = ("#242039", "#F2EFFC")
MUTED = ("#645F79", "#BDB6D4")
THEMES = ("Светлая", "Тёмная")
ALL = "Все месяцы"
