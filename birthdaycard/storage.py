"""Local data and interchange formats."""
import csv
import json
import re
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile

from .cards import Birthday
from .config import THEMES


@contextmanager
def atomic_path(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False, suffix=path.suffix) as tmp:
        pending = Path(tmp.name)
    try:
        yield pending
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def key(person):
    return " ".join(person.name.casefold().split()), person.day


def merge(existing, incoming):
    people = list(existing)
    seen = {key(p) for p in people}
    for person in incoming:
        if key(person) not in seen:
            people.append(person)
            seen.add(key(person))
    return sorted(people, key=lambda p: p.day)


def save_state(path, people, theme):
    data = {"theme": theme, "people": [[p.name, p.day.strftime("%d.%m")] for p in people]}
    with atomic_path(path) as tmp:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_state(path):
    if not path.exists():
        return [], THEMES[0]
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or data.get("theme") not in THEMES
            or not isinstance(data.get("people"), list)):
        raise ValueError("Неизвестный формат файла данных.")
    people = []
    for row in data["people"]:
        if not isinstance(row, list) or len(row) != 2 or not all(isinstance(x, str) for x in row):
            raise ValueError("Повреждена запись в файле данных.")
        people.append(Birthday.parse(*row))
    return merge([], people), data["theme"]


def export_list(path, people):
    if path.suffix.lower() not in (".csv", ".txt"):
        raise ValueError("Выберите расширение .csv или .txt.")
    with atomic_path(path) as tmp:
        if path.suffix.lower() == ".csv":
            with tmp.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream, delimiter=";")
                writer.writerow(["ФИО", "Дата"])
                for person in people:
                    writer.writerow([person.name, person.day.strftime("%d.%m")])
        else:
            tmp.write_text("".join(p.line(i, ",") + "\n" for i, p in enumerate(people, 1)),
                           encoding="utf-8")


def _parse_rows(rows):
    people = []
    for i, row in enumerate(rows, 1):
        values = [str(v).strip() if v is not None else "" for v in row]
        if not any(values):
            continue
        if len(values) < 2 or any(values[2:]):
            raise ValueError(f"Строка {i}. Нужны два столбца — ФИО и дата.")
        name, value = values[:2]
        if not people and name.casefold() in ("фио", "имя", "name") and value.casefold() in (
                "дата", "дата рождения", "date", "birthday"):
            continue
        if isinstance(row[1], date):
            value = row[1].strftime("%d.%m")
        try:
            people.append(Birthday.parse(name, value))
        except ValueError as error:
            raise ValueError(f"Строка {i}. {error}") from error
    if not people:
        raise ValueError("В файле нет записей.")
    return people


def import_list(path):
    ext = path.suffix.lower()
    if ext == ".xlsx":
        from openpyxl import load_workbook
        from openpyxl.utils.exceptions import InvalidFileException
        from xml.etree.ElementTree import ParseError
        try:
            book = load_workbook(path, read_only=True)
            try:
                return _parse_rows(book.worksheets[0].values)
            finally:
                book.close()
        except (BadZipFile, InvalidFileException, ParseError, KeyError, IndexError, TypeError) as error:
            raise ValueError("Не удалось прочитать книгу Excel.") from error
    if ext not in (".txt", ".csv"):
        raise ValueError("Выберите TXT, CSV или XLSX.")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if ext == ".txt":
            return _parse_rows(re.sub(r"^\s*\d+\.\s+", "", line).rsplit(",", 1)
                               for line in stream)
        first = next((line for line in stream if line.strip()), "")
        stream.seek(0)
        return _parse_rows(csv.reader(stream, delimiter=";" if ";" in first else ",", strict=True))
