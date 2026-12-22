"""Save a preview, a sequence of images or a multi-page PDF."""
from pathlib import Path
from tempfile import TemporaryDirectory

from .cards import render_fitting
from .storage import atomic_path


def export_cards(path, groups, background, paths):
    path = Path(path)
    ext = path.suffix.lower()
    if not groups or ext not in (".jpg", ".jpeg", ".png", ".pdf"):
        raise ValueError("Проверьте список и формат файла (JPG, PNG, PDF).")

    def render(group):
        return render_fitting(group, background, paths)[0]

    if len(groups) == 1:
        with atomic_path(path) as tmp:
            render(groups[0]).save(tmp, quality=95, resolution=103)
    elif ext == ".pdf":
        with atomic_path(path) as tmp:
            for i, group in enumerate(groups):
                render(group).save(tmp, append=bool(i), quality=95, resolution=103)
    else:
        folder = path.with_suffix("")
        if folder.exists():
            raise FileExistsError(f"Папка уже существует. Выберите другое имя.\n{folder}")
        with TemporaryDirectory(dir=path.parent) as staging:
            ready = Path(staging) / "cards"
            ready.mkdir()
            for i, group in enumerate(groups, 1):
                name = f"{i:03d}_{group[0].day.month:02d}{ext}"
                render(group).save(ready / name, quality=95)
            ready.rename(folder)
        return folder
    return path
