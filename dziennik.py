#!/usr/bin/env python3
"""Dziennik Archolos — graficzny czytnik zapisów gry."""

import os
import sys
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError:
    sys.exit("Brakuje Tkintera. Sprawdź instrukcję instalacji Tk w README.md.")

import archolos as game

INK = "#203336"
PAPER = "#fffdf7"
BG = "#f3efe6"
MUTED = "#58696a"
EDGE = "#d5d1c5"
GOLD = "#e5bd75"
ACCENT = "#85551e"
SELECT = "#d6e8e4"
SANS = "Segoe UI" if os.name == "nt" else "DejaVu Sans"
SERIF = "Georgia" if os.name == "nt" else "DejaVu Serif"
AUTO = "Auto — najnowszy"


def style_widgets(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    root.option_add("*Font", (SANS, 10))
    root.option_add("*TCombobox*Listbox.font", (SANS, 10))
    root.option_add("*TCombobox*Listbox.selectBackground", INK)
    root.option_add("*TCombobox*Listbox.selectForeground", PAPER)
    style.configure(".", font=(SANS, 10), background=BG, foreground=INK)
    style.configure("TButton", padding=(11, 6), bordercolor=EDGE, background=PAPER)
    style.map("TButton", background=[("active", SELECT)])
    style.configure("Export.TButton", background=GOLD, bordercolor=GOLD,
                    lightcolor=GOLD, darkcolor=GOLD)
    style.map("Export.TButton", background=[("active", "#f3d9a6")])
    for name in ("TEntry", "TCombobox"):
        style.configure(name, padding=6, bordercolor=EDGE, arrowsize=15)
        style.map(name, fieldbackground=[("readonly", PAPER)],
                  foreground=[("readonly", INK)])
    style.configure("Treeview", background=PAPER, fieldbackground=PAPER,
                    borderwidth=0, rowheight=root.winfo_pixels("24p"))
    style.map("Treeview", background=[("selected", SELECT)], foreground=[("selected", INK)])
    style.configure("Vertical.TScrollbar", arrowsize=11, troughcolor=PAPER,
                    background=EDGE, borderwidth=0)


class Journal:
    def __init__(self, root):
        self.root = root
        self.game = None
        self.saves = []
        self.selected = None  # None oznacza automatyczny wybór, inaczej ścieżka slotu.
        self.loaded = None
        self.topics = []
        self.displayed = None
        self.status = tk.StringVar()
        root.title("Dziennik Archolos")
        root.configure(bg=BG)
        root.geometry("1060x680")
        root.minsize(810, 490)
        style_widgets(root)
        self.header()
        self.controls()
        tk.Label(root, textvariable=self.status, anchor="w", bg=BG, fg=MUTED,
                 font=(SANS, 9)).pack(side="bottom", fill="x", padx=22, pady=10)
        self.reader()
        root.bind("<F5>", lambda _: self.refresh(force=True))
        root.bind("<Control-o>", lambda _: self.browse())
        self.set_game(game.find_game())
        root.after(4000, self.poll)

    def header(self):
        bar = tk.Frame(self.root, bg=INK, padx=22, pady=14)
        bar.pack(fill="x")
        book = tk.Canvas(bar, width=34, height=28, bg=INK, highlightthickness=0)
        book.pack(side="left")
        for x in (2, 32):
            book.create_line(17, 7, x, 3, x, 21, 17, 25, 17, 7, fill=GOLD, width=2)
        tk.Label(bar, text="Dziennik Archolos", font=(SERIF, 18, "bold"),
                 bg=INK, fg=PAPER).pack(side="left", padx=12)
        self.export = ttk.Button(bar, text="Eksportuj do TXT", command=self.save_txt,
                                 style="Export.TButton", state="disabled")
        self.export.pack(side="right")

    def controls(self):
        row = ttk.Frame(self.root)
        row.pack(fill="x", padx=22, pady=16)
        row.columnconfigure(0, weight=1, uniform="fields")
        row.columnconfigure(2, weight=1, uniform="fields")
        for col, label in ((0, "Folder gry"), (2, "Zapis gry")):
            ttk.Label(row, text=label, font=(SANS, 10, "bold")).grid(
                row=0, column=col, sticky="w", pady=(0, 5))
        self.path = tk.StringVar()
        self.location = ttk.Entry(row, textvariable=self.path, state="readonly", width=1)
        self.location.grid(row=1, column=0, sticky="ew")
        self.location.bind("<Configure>", lambda _: self.location.xview_moveto(1))
        ttk.Button(row, text="Wybierz…", command=self.browse, width=9).grid(
            row=1, column=1, padx=(6, 18))
        self.combo = ttk.Combobox(row, state="readonly", width=1, height=14)
        self.combo.grid(row=1, column=2, sticky="ew")
        self.combo.bind("<<ComboboxSelected>>", self.pick_save)
        ttk.Button(row, text="Odśwież", command=lambda: self.refresh(force=True),
                   width=9).grid(row=1, column=3, padx=(6, 0))

    def reader(self):
        body = tk.Frame(self.root, bg=EDGE, padx=1, pady=1)
        body.pack(expand=True, fill="both", padx=22)
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1, uniform="pane")
        body.columnconfigure(1, weight=2, uniform="pane")
        left = tk.Frame(body, bg=PAPER)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 1))
        self.tree = ttk.Treeview(left, show="tree", selectmode="browse", takefocus=True)
        self.tree.column("#0", width=100, minwidth=40)
        self.tree.tag_configure("group", font=(SANS, 10, "bold"), background="#eee9dc")
        self.tree.bind("<<TreeviewSelect>>", self.read_selection)
        self.tree.bind("<Button-1>", self.toggle_group)
        self.scrollable(left, self.tree)

        right = tk.Frame(body, bg=PAPER)
        right.grid(row=0, column=1, sticky="nsew")
        # Tytuł pozostaje widoczny także na końcu długiego zadania.
        self.category = tk.Label(right, anchor="w", bg=PAPER, fg=ACCENT, font=(SANS, 9, "bold"))
        self.category.pack(fill="x", padx=25, pady=(18, 2))
        self.title = tk.Label(right, anchor="w", justify="left", bg=PAPER, fg=INK,
                              font=(SERIF, 18, "bold"))
        self.title.pack(fill="x", padx=25, pady=(0, 10))
        self.title.bind("<Configure>", lambda e: self.title.configure(wraplength=e.width - 4))
        tk.Frame(right, bg=EDGE, height=1).pack(fill="x", padx=26)
        self.page = tk.Text(right, wrap="word", borderwidth=0, highlightthickness=0,
                            bg=PAPER, fg=INK, font=(SANS, 11), padx=26, pady=12,
                            cursor="arrow", spacing2=5, spacing3=14, width=1, height=1)
        self.page.tag_configure("label", font=(SANS, 9, "bold"), foreground=ACCENT, spacing3=6)
        self.page.tag_configure("previous", foreground=MUTED)
        self.scrollable(right, self.page)

    @staticmethod
    def scrollable(frame, widget):
        scroll = ttk.Scrollbar(frame, command=widget.yview)
        scroll.pack(side="right", fill="y")
        widget.configure(yscrollcommand=scroll.set)
        widget.pack(side="left", fill="both", expand=True)

    def browse(self):
        directory = filedialog.askdirectory(title="Wybierz główny folder Kronik Myrtany",
                                            initialdir=str(self.game or Path.home()))
        if not directory:
            return
        path = Path(directory)
        if not (path / game.SCRIPTS).is_file():
            messagebox.showwarning("Sprawdź folder gry",
                                   "Wskaż folder zawierający Data i System.\n"
                                   "Nie znaleziono pliku Data/KM_ScriptsPL.mod.")
            return
        self.set_game(path)
        try:
            game.remember(path)
        except OSError as err:
            messagebox.showwarning("Nie zapamiętano folderu", str(err))

    def set_game(self, path):
        self.game = path
        self.path.set(str(path) if path else "Wskaż folder gry")
        self.root.after_idle(lambda: self.location.xview_moveto(1))
        self.selected = None
        if path:
            self.refresh(force=True)
        else:
            self.combo.set(AUTO)
            self.combo.configure(state="disabled")
            self.notice("Wybierz folder gry", "Kliknij „Wybierz…” i wskaż główny folder gry "
                        "z katalogami Data i System.\n\nW Steam użyj opcji Zarządzaj → "
                        "Przeglądaj pliki lokalne.")

    def pick_save(self, _event=None):
        idx = self.combo.current()
        self.selected = self.saves[idx - 1].folder if idx > 0 else None
        self.refresh(force=True)

    def poll(self):
        try:
            if not self.combo.instate(["pressed"]):
                self.refresh()
        finally:
            self.root.after(4000, self.poll)

    def refresh(self, force=False):
        if not self.game:
            if force:
                self.set_game(game.find_game())
            return
        try:
            saves = game.list_saves(self.game)
            if self.selected and not any(s.folder == self.selected for s in saves):
                self.selected = None
            if saves != self.saves or force:
                self.saves = saves
                labels = [AUTO + ("  ·  " + saves[0].name if saves else "")]
                labels.extend(f"{s.name}  ·  {s.date:%d.%m %H:%M}  ·  {s.mode}  ·  "
                              f"{s.folder.name.replace('savegame', '#')}" for s in saves)
                self.combo.configure(values=labels, state="readonly" if saves else "disabled")
                index = next((i for i, s in enumerate(saves, 1) if s.folder == self.selected), 0)
                self.combo.current(index)
                self.combo.selection_clear()
            if not saves:
                self.notice("Brak zapisów", "Zapisz grę. Lista odświeży się automatycznie.")
                return
            active = next((s for s in saves if s.folder == self.selected), saves[0])
            if not force and active == self.loaded:
                return
            topics, missing = game.read_journal(self.game, active)
        except (ValueError, OSError) as err:
            self.notice("Nie udało się odczytać dziennika", str(err))
            return

        self.loaded = active
        self.populate(topics)
        self.export.configure(state="normal")
        info = f"{active.label}   ·   {len(topics)} tematów"
        if missing:
            info += f"   ·   Brak tłumaczeń ({len(missing)})"
        self.status.set(info)

    def notice(self, title, detail):
        self.loaded = None
        self.displayed = None
        self.topics = []
        self.tree.delete(*self.tree.get_children())
        self.export.configure(state="disabled")
        self.status.set(title)
        self.show_page(title, [detail])

    def populate(self, topics):
        selected = self.tree.selection()
        old_key = self.topics[int(selected[0])].key if selected and selected[0].isdigit() else None
        expanded = {g for g in self.tree.get_children() if self.tree.item(g, "open")}
        self.tree.delete(*self.tree.get_children())
        self.topics = topics
        target = None
        for group in game.GROUPS:
            items = [(i, t) for i, t in enumerate(topics) if t.group == group]
            if not items:
                continue
            self.tree.insert("", "end", iid=group, text=f"{group}  ({len(items)})",
                             tags=("group",), open=group in expanded or group == "Aktywne")
            for i, topic in items:
                self.tree.insert(group, "end", iid=str(i), text=topic.title)
                if target is None or topic.key == old_key:
                    target = str(i)
        if target is None:
            self.displayed = None
            self.show_page("Pusty dziennik", ["W tym zapisie nie ma jeszcze wpisów."])
        else:
            self.tree.selection_set(target)
            self.tree.focus(target)
            self.tree.see(target)
            self.read_selection()

    def toggle_group(self, event):
        item = self.tree.identify_row(event.y)
        if item in game.GROUPS:
            self.tree.item(item, open=not self.tree.item(item, "open"))
            return "break"

    def read_selection(self, _event=None):
        selection = self.tree.selection()
        if selection and selection[0].isdigit():
            topic = self.topics[int(selection[0])]
            # Odświeżenie bez zmian w czytanym zadaniu nie przesuwa tekstu.
            if topic != self.displayed:
                self.displayed = topic
                self.show_page(topic.title, topic.entries, topic.group)

    def show_page(self, title, entries, group=""):
        self.category.configure(text=group.upper())
        self.title.configure(text=title)
        self.page.configure(state="normal")
        self.page.delete("1.0", "end")
        for i, entry in enumerate(entries):
            latest = i == len(entries) - 1
            if group and latest:
                self.page.insert("end", "Najnowszy wpis\n", "label")
            self.page.insert("end", entry if latest else entry + "\n", "body" if latest else "previous")
        self.page.configure(state="disabled")
        # Po obliczeniu zawijania wierszy przewiń do ostatniej linii wpisu.
        self.page.after_idle(self.page.see, "end-1c" if group else "1.0")

    def save_txt(self):
        save, topics = self.loaded, self.topics
        if not save:
            return
        filename = filedialog.asksaveasfilename(title="Eksportuj pełny dziennik",
            defaultextension=".txt", initialfile=f"dziennik-{save.folder.name}.txt",
            filetypes=[("Plik tekstowy", "*.txt")])
        if filename:
            try:
                game.export_txt(Path(filename), save, topics)
            except (OSError, ValueError) as err:
                messagebox.showerror("Nie udało się zapisać pliku", str(err))


if __name__ == "__main__":
    window = tk.Tk()
    Journal(window)
    window.mainloop()
