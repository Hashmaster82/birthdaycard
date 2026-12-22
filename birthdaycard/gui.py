import csv
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageTk

from .cards import ASSETS, BACKGROUNDS, MONTHS, Birthday, choose_background, pages, render_fitting
from .config import ACCENT, ALL, CANVAS, DATA_FILE, HOVER, MUTED, PANEL, PREVIEW, TEXT, THEMES
from .export import export_cards
from .storage import export_list, import_list, key, load_state, merge, save_state


def button(parent, text, action, primary=False, width=100):
    return ctk.CTkButton(parent, text=text, command=action, width=width, height=34,
                         font=("Segoe UI", 14), corner_radius=9,
                         fg_color=ACCENT if primary else CANVAS,
                         hover_color=HOVER if primary else ("#E6DFFC", "#393651"),
                         text_color="white" if primary else TEXT)


def label(parent, text, title=False):
    return ctk.CTkLabel(parent, text=text, text_color=TEXT if title else MUTED,
                        font=("Segoe UI", 19, "bold") if title else ("Segoe UI", 13))


class BirthdayApp:
    def __init__(self, root, data_file=DATA_FILE):
        self.root = root
        self.data_file = data_file
        self.editing = None
        self.page = 0
        self.paths = sorted(BACKGROUNDS.glob("*.jpg"))
        self.background_file = choose_background()
        self.birthdays, self.theme = load_state(data_file)
        self.saved_version = self.file_version()
        root.title("Birthday Card 2.0  •  Дни рождения")
        root.configure(fg_color=CANVAS)
        root.minsize(900, 590)
        root.geometry("1040x690")
        if sys.platform == "win32":
            root.after(250, lambda: root.iconbitmap(str(ASSETS / "icons" / "run.ico")))
        ctk.set_appearance_mode("Dark" if self.theme == THEMES[1] else "Light")

        bar = ctk.CTkFrame(root, fg_color="transparent")
        bar.pack(fill="x", padx=24, pady=(12, 8))
        label(bar, "Birthday Card  2.0", True).pack(side="left")
        button(bar, "О программе", self.show_about).pack(side="right", padx=(12, 0))
        switch = ctk.CTkSegmentedButton(bar, values=list(THEMES), command=self.set_theme,
                                        selected_color=ACCENT, selected_hover_color=HOVER)
        self.switch = switch
        switch.set(self.theme)
        switch.pack(side="right")
        body = ctk.CTkFrame(root, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=(0, 18))
        body.grid_columnconfigure(0, weight=5, uniform="pane")
        body.grid_columnconfigure(1, weight=4, uniform="pane")
        body.grid_rowconfigure(0, weight=1)
        left = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=16)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        right = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=16)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(4, weight=1)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)

        def row(parent, index, pady=5):
            frame = ctk.CTkFrame(parent, fg_color="transparent")
            frame.grid(row=index, column=0, sticky="ew", padx=18, pady=pady)
            return frame

        header = row(left, 0, (14, 4))
        label(header, "Именинники", True).pack(side="left")
        self.counter = label(header, "")
        self.counter.pack(side="right")
        form = row(left, 1)
        self.submit = button(form, "Добавить", self.add_person, True)
        self.submit.pack(side="right")
        self.date_entry = ctk.CTkEntry(form, placeholder_text="ДД.ММ", width=86, height=34)
        self.date_entry.pack(side="right", padx=8)
        self.name_entry = ctk.CTkEntry(form, placeholder_text="Фамилия и имя", height=34)
        self.name_entry.pack(side="left", fill="x", expand=True)
        for entry in (self.name_entry, self.date_entry):
            entry.bind("<Return>", lambda e: self.add_person())
            entry.bind("<Escape>", lambda e: self.reset_form())
        self.hint = label(left, "Enter — добавить   ·   Двойной щелчок — изменить")
        self.hint.grid(row=2, column=0, sticky="w", padx=18)
        filters = row(left, 3)
        self.month = ctk.CTkOptionMenu(filters, values=[ALL, *MONTHS], fg_color=ACCENT,
                                       button_color=ACCENT, button_hover_color=HOVER,
                                       command=self.filter_changed)
        self.month.pack(side="left")
        self.monthly = ctk.CTkCheckBox(filters, text="Разделять по месяцам", fg_color=ACCENT,
                                        hover_color=HOVER, command=self.filter_changed)
        self.monthly.pack(side="right")
        listing = ctk.CTkFrame(left, fg_color=CANVAS)
        listing.grid(row=4, column=0, sticky="nsew", padx=18, pady=8)
        scroll = ctk.CTkScrollbar(listing)
        scroll.pack(side="right", fill="y")
        self.listbox = tk.Listbox(listing, width=1, height=3, font=("Segoe UI", 12),
                                  relief="flat", borderwidth=0, highlightthickness=0,
                                  activestyle="none", exportselection=False,
                                  yscrollcommand=scroll.set)
        self.listbox.pack(fill="both", expand=True, padx=(10, 0), pady=10)
        scroll.configure(command=self.listbox.yview)
        self.listbox.bind("<Double-Button-1>", lambda e: self.edit_person())
        self.listbox.bind("<Delete>", lambda e: self.remove_person())
        self.listbox.bind("<<ListboxSelect>>", self.follow_selection)
        actions = row(left, 5)
        button(actions, "Изменить", self.edit_person).pack(side="left")
        button(actions, "Удалить", self.remove_person).pack(side="left", padx=8)
        self.cancel = button(actions, "Отмена", self.reset_form)
        files = row(left, 6, (6, 16))
        button(files, "Импорт списка", self.import_file, width=140).pack(side="left")
        button(files, "Экспорт списка", self.save_to_file, width=140).pack(side="right")

        pager = row(right, 0, (10, 4))
        label(pager, "Открытка", True).pack(side="left")
        button(pager, "›", lambda: self.turn(1), width=34).pack(side="right")
        self.page_label = label(pager, "")
        self.page_label.pack(side="right", padx=8)
        button(pager, "‹", lambda: self.turn(-1), width=34).pack(side="right")
        holder = tk.Frame(right)
        holder.grid(row=1, column=0, sticky="nsew", padx=12)
        self.preview_label = tk.Label(holder, borderwidth=0, wraplength=300)
        self.preview_label.place(relwidth=1, relheight=1)
        holder.bind("<Configure>", self.resize_preview)
        backgrounds = row(right, 2)
        button(backgrounds, "Галерея", self.gallery).pack(side="left")
        self.bg_label = label(backgrounds, "")
        self.bg_label.pack(side="left", expand=True)
        button(backgrounds, "Другой фон", self.generate).pack(side="right")
        saving = row(right, 3, (4, 16))
        self.format = ctk.CTkOptionMenu(saving, values=["JPG", "PNG", "PDF"], width=88,
                                        height=34, fg_color=ACCENT, button_color=ACCENT,
                                        button_hover_color=HOVER)
        self.format.pack(side="left", padx=(0, 8))
        self.save_button = button(saving, "Сохранить как…", self.save_cards, True)
        self.save_button.pack(side="right", expand=True, fill="x")
        self.colors()
        self.refresh()

    def colors(self):
        i = THEMES.index(self.theme)
        self.listbox.configure(bg=CANVAS[i], fg=TEXT[i], selectbackground=ACCENT[i],
                               selectforeground="white")
        self.preview_label.configure(bg=PANEL[i], fg=TEXT[i])
        self.preview_label.master.configure(bg=PANEL[i])

    def file_version(self):
        try:
            info = self.data_file.stat()
            return info.st_mtime_ns, info.st_size, info.st_ino
        except FileNotFoundError:
            return None

    def persist(self, people, theme):
        try:
            if self.file_version() != self.saved_version:
                messagebox.showerror("Список изменён", "Данные изменены в другом окне. "
                                     "Откройте программу заново, чтобы загрузить изменения.")
                return False
            save_state(self.data_file, people, theme)
            self.saved_version = self.file_version()
        except OSError as error:
            messagebox.showerror("Не удалось сохранить изменения", str(error))
            return False
        self.birthdays, self.theme = people, theme
        return True

    def set_theme(self, theme):
        if self.persist(self.birthdays, theme):
            ctk.set_appearance_mode("Dark" if theme == THEMES[1] else "Light")
            self.colors()
        else:
            self.switch.set(self.theme)

    def reset_form(self):
        self.editing = None
        for entry in (self.name_entry, self.date_entry):
            entry.delete(0, "end")
        self.submit.configure(text="Добавить")
        self.cancel.pack_forget()
        self.hint.configure(text="Enter — добавить   ·   Двойной щелчок — изменить")
        self.name_entry.focus_set()

    def selected(self):
        indices = self.listbox.curselection()
        return self.visible[indices[0]] if indices else None

    def edit_person(self):
        person = self.selected()
        if person:
            self.reset_form()
            self.editing = person
            self.name_entry.insert(0, person.name)
            self.date_entry.insert(0, person.day.strftime("%d.%m"))
            self.submit.configure(text="Применить")
            self.cancel.pack(side="right")
            self.hint.configure(text="Редактирование   ·   Enter — сохранить   ·   Esc — отменить")

    def add_person(self):
        try:
            person = Birthday.parse(self.name_entry.get(), self.date_entry.get().strip())
        except ValueError as error:
            messagebox.showwarning("Проверьте данные", str(error))
            return
        others = [p for p in self.birthdays if p != self.editing]
        if any(key(p) == key(person) for p in others):
            messagebox.showwarning("Повтор", "Такое имя с этой датой уже есть.")
            return
        if self.persist(merge(others, [person]), self.theme):
            self.reset_form()
            if self.month.get() != ALL:
                self.month.set(MONTHS[person.day.month - 1])
            self.refresh()
            index = self.visible.index(person)
            self.listbox.selection_set(index)
            self.listbox.see(index)
            self.follow_selection()

    def remove_person(self):
        person = self.selected()
        if person and messagebox.askyesno("Удаление", f"Удалить запись «{person.name}»?"):
            if self.persist([p for p in self.birthdays if p != person], self.theme):
                if self.editing == person:
                    self.reset_form()
                self.refresh()

    def filter_changed(self, *_):
        self.page = 0
        self.refresh()

    def refresh(self):
        month = self.month.get()
        self.visible = [p for p in self.birthdays if month == ALL or MONTHS[p.day.month - 1] == month]
        self.counter.configure(text=f"Показано {len(self.visible)} из {len(self.birthdays)}")
        self.listbox.delete(0, "end")
        for number, person in enumerate(self.visible, 1):
            self.listbox.insert("end", person.line(number))
        self.groups = pages(self.visible, self.monthly.get())
        self.page = min(self.page, max(0, len(self.groups) - 1))
        self.preview()

    def follow_selection(self, *_):
        person = self.selected()
        if person:
            for i, group in enumerate(self.groups):
                if person in group and i != self.page:
                    self.page = i
                    self.preview()
                    break

    def turn(self, delta):
        if self.groups:
            self.page = (self.page + delta) % len(self.groups)
            self.preview()

    def generate(self):
        self.background_file = choose_background(self.background_file)
        self.preview()

    def preview(self):
        count = len(self.groups)
        self.page_label.configure(text=f"{self.page + 1 if count else 0} / {count}")
        self.save_button.configure(state="normal" if count else "disabled",
                                   text=f"Сохранить все ({count})…" if count > 1 else "Сохранить как…")
        self.card = None
        self.preview_image = None
        self.preview_label.configure(image="", text="")
        try:
            if count:
                self.card, self.background_file = render_fitting(
                    self.groups[self.page], self.background_file, self.paths)
            else:
                with Image.open(self.background_file) as image:
                    self.card = image.convert("RGB")
            self.resize_preview()
        except (ValueError, OSError) as error:
            self.preview_label.configure(text=str(error))
            self.save_button.configure(state="disabled")
        self.bg_label.configure(text=f"Фон {self.paths.index(self.background_file)+1} / {len(self.paths)}")

    def resize_preview(self, event=None):
        if self.card is None:
            return
        holder = self.preview_label.master
        size = (holder.winfo_width(), holder.winfo_height())
        image = self.card.copy()
        image.thumbnail(size if min(size) > 1 else PREVIEW, Image.Resampling.LANCZOS)
        self.preview_image = ImageTk.PhotoImage(image)
        self.preview_label.configure(image=self.preview_image)

    def gallery(self):
        popup = ctk.CTkToplevel(self.root)
        popup.title("Выберите фон")
        popup.geometry("620x500")
        panel = ctk.CTkScrollableFrame(popup)
        panel.pack(fill="both", expand=True)
        def select(path):
            self.background_file = path
            popup.destroy()
            self.preview()
        for i, path in enumerate(self.paths):
            with Image.open(path) as source:
                source.thumbnail((216, 306))
                thumb = ctk.CTkImage(source.copy(), size=(108, 153))
            ctk.CTkButton(panel, text=str(i+1), image=thumb, compound="top", width=130,
                          fg_color=ACCENT if path == self.background_file else PANEL,
                          text_color="white" if path == self.background_file else TEXT,
                          hover_color=HOVER, command=lambda p=path: select(p)).grid(
                              row=i//4, column=i%4, padx=6, pady=6)
        popup.grab_set()

    def import_file(self):
        name = filedialog.askopenfilename(title="Добавить к списку", filetypes=[
            ("Списки", "*.txt *.csv *.xlsx")])
        if not name:
            return
        try:
            incoming = import_list(Path(name))
        except (OSError, ValueError, csv.Error) as error:
            messagebox.showerror("Ошибка импорта", str(error))
            return
        merged = merge(self.birthdays, incoming)
        added = len(merged) - len(self.birthdays)
        if self.persist(merged, self.theme):
            self.month.set(ALL)
            self.filter_changed()
            messagebox.showinfo("Импорт", f"Добавлено {added}. Пропущено повторов {len(incoming)-added}.")

    def save_to_file(self):
        if not self.birthdays:
            messagebox.showwarning("Экспорт", "Список пуст.")
            return
        name = filedialog.asksaveasfilename(title="Экспорт всего списка", defaultextension=".txt",
                                            filetypes=[("TXT", "*.txt"), ("CSV", "*.csv")])
        if name:
            try:
                export_list(Path(name), self.birthdays)
            except (OSError, ValueError) as error:
                messagebox.showerror("Ошибка экспорта", str(error))

    def save_cards(self):
        batch = len(self.groups) > 1
        fmt = self.format.get()
        ext = "." + fmt.lower()
        if batch and fmt != "PDF":
            folder = filedialog.askdirectory(title="Где создать папку с открытками?")
            if not folder:
                return
            base = Path(folder) / "Открытки"
            target = base
            index = 1
            while target.exists():
                index += 1
                target = base.with_name(f"Открытки ({index})")
            name = target.with_suffix(ext)
        else:
            name = filedialog.asksaveasfilename(title="Сохранить открытки", defaultextension=ext,
                                                filetypes=[(fmt, "*" + ext)])
        if name:
            try:
                result = export_cards(Path(name), self.groups, self.background_file, self.paths)
                messagebox.showinfo("Готово", f"Сохранено в {result}")
            except (OSError, ValueError) as error:
                messagebox.showerror("Ошибка сохранения", str(error))

    def show_about(self):
        messagebox.showinfo("Birthday Card 2.0", "Автор — Григорий Разин\n\n"
                            "До 18 человек на открытке. Список сохраняется автоматически.\n"
                            f"{self.data_file}")


def main():
    root = ctk.CTk()
    try:
        BirthdayApp(root)
    except (OSError, ValueError) as error:
        messagebox.showerror("Ошибка запуска", f"{error}\nПроверьте данные и ресурсы.\n{DATA_FILE}")
        root.destroy()
        return
    root.mainloop()
