"""Подготовка списка и отрисовка открыток без запуска Tkinter."""

import random
from dataclasses import dataclass
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import PAGE_SIZE

ASSETS = Path(__file__).resolve().parent.parent / "assets"
BACKGROUNDS = ASSETS / "backgrounds"
FONT = ASSETS / "fonts" / "dehinted-DarumadropOne.ttf"
SIZE = (849, 1200)
MONTHS = (
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
)
LIST_LEFT, LIST_TOP, LIST_RIGHT, LIST_BOTTOM = 130, 430, 719, 880


@dataclass(frozen=True)
class Birthday:
    name: str
    day: date

    @classmethod
    def parse(cls, name, value):
        name = " ".join(name.split())
        if not name:
            raise ValueError("Введите ФИО.")
        if len(name) > 200:
            raise ValueError("Сократите ФИО до 200 символов.")
        try:
            # Високосный год позволяет указать 29 февраля.
            day = datetime.strptime(value + ".2000", "%d.%m.%Y").date()
        except ValueError:
            raise ValueError("Введите существующую дату в формате ДД.ММ.") from None
        return cls(name, day)

    def line(self, number, separator=" — "):
        return f"{number}. {self.name}{separator}{self.day:%d.%m}"


def choose_background(previous=None, directory=BACKGROUNDS):
    paths = sorted(directory.glob("*.jpg"))
    if not paths:
        raise FileNotFoundError(f"Нет фонов в папке {directory}")
    return random.choice([p for p in paths if p != previous] or paths)


@lru_cache(maxsize=64)
def font(size):
    return ImageFont.truetype(str(FONT), size)


class TextOverflow(ValueError):
    pass


def pages(people, monthly=False):
    ordered = sorted(people, key=lambda p: p.day)
    groups = [[p for p in ordered if p.day.month == m] for m in range(1, 13)] if monthly else [ordered]
    return [group[i:i + PAGE_SIZE] for group in groups for i in range(0, len(group), PAGE_SIZE)]


def render_fitting(people, background, paths):
    try:
        return render_card(people, background), background
    except TextOverflow:
        # Only the balloons template has a narrower printable area.
        alternative = next((p for p in paths if p.name != "balloons.jpg"), None)
        if background.name != "balloons.jpg" or alternative is None:
            raise
        return render_card(people, alternative), alternative


def render_card(birthdays, background):
    if not birthdays:
        raise ValueError("Список именинников пуст.")
    people = sorted(birthdays, key=lambda person: person.day)
    step = min(50, (LIST_BOTTOM - LIST_TOP) // len(people))
    if len(people) > PAGE_SIZE:
        raise ValueError(f"На открытке помещается до {PAGE_SIZE} человек. Разделите список.")

    with Image.open(background) as source:
        if source.size != SIZE:
            raise ValueError(f"Нужен фон 849 × 1200 пикселей: {background.name}")
        card = source.convert("RGB")

    draw = ImageDraw.Draw(card)
    center = card.width // 2
    draw.text((center, 245), "Дни рождения", font=font(67), anchor="ma", fill="black")
    if people[0].day.month == people[-1].day.month:
        month = MONTHS[people[0].day.month - 1]
        draw.text((center, 325), month, font=font(67), anchor="ma", fill="black")

    # У исходной рамки конфетти выступает дальше внутрь.
    inset = 50 if background.name == "balloons.jpg" else 0
    for index, person in enumerate(people):
        line = person.line(index + 1)
        for size in range(min(30, step - 4), 15, -1):
            left, top, right, bottom = font(size).getbbox(line)
            if right - left <= LIST_RIGHT - LIST_LEFT - 2 * inset and bottom - top <= step:
                break
        else:
            raise TextOverflow(f"Сократите ФИО в строке {index + 1} ({person.name}).")
        y = LIST_TOP + index * step + min(0, step - bottom)
        draw.text((LIST_LEFT + inset - left, y), line, font=font(size), fill="black")
    return card
