"""Run with the build venv after build.bat."""
import sys
from importlib.metadata import distribution
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

NAME = "BirthdayCard-2.0.0-Windows-x64-Portable"


def package():
    if sys.platform != "win32" or sys.maxsize <= 2**32:
        raise RuntimeError("Build the portable package on Windows x64.")
    output = Path("dist") / f"{NAME}.zip"
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        archive.write("dist/birthday_app.exe", f"{NAME}/birthday_app.exe")
        archive.write("LICENSE", f"{NAME}/LICENSE.txt")
        archive.writestr(f"{NAME}/portable.ini", "[Portable]\n")
        archive.writestr(f"{NAME}/README.txt", """Birthday Card 2.0.0 для Windows x64

Распакуйте архив целиком в папку с правом записи и запустите birthday_app.exe.
Python устанавливать не нужно. Оставьте portable.ini рядом с программой.

Добавьте имя и дату ДД.ММ или импортируйте список TXT, CSV или XLSX.
В Excel укажите имя и дату в первых двух столбцах первого листа.
Выберите месяц, фон и формат JPG, PNG или PDF. Нажмите «Сохранить как».

Список и тема хранятся в data/birthdays.json. Для переноса копируйте всю
папку программы. При обновлении сохраните папку data. Не передавайте
её другим людям вместе с программой, если там есть личные данные.

https://github.com/Hashmaster82/birthdaycard
""".encode("utf-8-sig"))
        for path in Path("assets/fonts").glob("*.txt"):
            archive.write(path, f"{NAME}/licenses/DarumadropOne/{path.name}")
        archive.write(Path(sys.base_prefix) / "LICENSE.txt", f"{NAME}/licenses/Python.txt")
        for lib in ("customtkinter", "darkdetect", "defusedxml", "packaging", "pillow",
                    "openpyxl", "et-xmlfile"):
            dist = distribution(lib)
            licenses = [p for p in dist.files if p.name.lower().startswith("license")]
            if not licenses:
                archive.writestr(f"{NAME}/licenses/{lib}.txt", dist.metadata.get("License", ""))
            for path in licenses:
                archive.write(path.locate(), f"{NAME}/licenses/{lib}/{path.name}")
    print(output)


if __name__ == "__main__":
    package()
