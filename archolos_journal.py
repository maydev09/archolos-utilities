#!/usr/bin/env python3
"""Archolos Journal: a graphical journal reader for game saves."""

import os
import sys
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import filedialog, font, messagebox, ttk
except ImportError:
    sys.exit("Brakuje Tkintera. Sprawdź instrukcję instalacji Tk w README.md.")

import archolos_saves as game

BG = "#100f0e"
PANEL = "#1c1916"
WELL = "#141311"
BRONZE = "#30261b"
EDGE = "#725637"
SHADOW = "#382d20"
GOLD = "#e9bd70"
BRIGHT = "#ffe4a0"
TEXT = "#f3d9a1"
FADED = "#cbb78f"
MUTED = "#b39b74"
SELECT = "#60411e"
SANS = "Segoe UI" if os.name == "nt" else "DejaVu Sans"
SERIF = "Georgia" if os.name == "nt" else "DejaVu Serif"
AUTO = "Auto — najnowszy"


def style_widgets(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    root.option_add("*Font", (SANS, 10))
    for prop, value in {"font": (SANS, 10), "background": PANEL, "foreground": TEXT,
                        "selectBackground": SELECT, "selectForeground": BRIGHT,
                        "highlightThickness": 0, "selectBorderWidth": 0}.items():
        root.option_add("*TCombobox*Listbox." + prop, value)
    style.configure(".", font=(SANS, 10), background=BG, foreground=GOLD,
                    bordercolor=EDGE, lightcolor=SHADOW, darkcolor=BG,
                    selectbackground=SELECT, selectforeground=BRIGHT, focuscolor=GOLD)
    style.configure("TButton", font=(SERIF, 10, "bold"), padding=(9, 6),
                    background=BRONZE, lightcolor="#57432a")
    style.map("TButton", background=[("pressed", WELL), ("active", SELECT)],
              foreground=[("disabled", MUTED), ("active", BRIGHT)],
              bordercolor=[("active", GOLD), ("focus", GOLD)])
    for name in ("TEntry", "TCombobox"):
        style.configure(name, padding=6, arrowsize=15, arrowcolor=GOLD, background=BRONZE)
        style.map(name, fieldbackground=[("readonly", WELL), ("disabled", WELL)],
                  foreground=[("disabled", MUTED), ("readonly", TEXT)],
                  background=[("active", SELECT), ("readonly", BRONZE)],
                  bordercolor=[("focus", GOLD), ("active", GOLD)],
                  lightcolor=[("focus", SHADOW)], darkcolor=[("focus", SHADOW)])
    style.configure("Treeview", background=WELL, fieldbackground=WELL,
                    foreground=TEXT, font=(SERIF, 11), borderwidth=0,
                    rowheight=root.winfo_pixels("27p"))
    style.map("Treeview", background=[("selected", SELECT)], foreground=[("selected", BRIGHT)])
    style.configure("Vertical.TScrollbar", arrowsize=12, troughcolor=WELL, gripcount=0,
                    background=EDGE, arrowcolor=GOLD, borderwidth=0)
    style.map("Vertical.TScrollbar", background=[("active", "#977248"), ("pressed", GOLD)])


def ornament(parent, color, height=15):
    """Draw a symmetrical rule with a diamond, fitted to the panel width."""
    rule = tk.Canvas(parent, height=height, width=1, bg=color, highlightthickness=0)

    def draw(event):
        rule.delete("all")
        x, y = event.width // 2, height // 2
        for sign in (-1, 1):
            rule.create_line(x + sign * 11, y, x + sign * x, y, fill=EDGE)
            rule.create_line(x + sign * 15, y + 3, x + sign * 44, y + 3, fill=SHADOW)
            cx = x + sign * 12
            rule.create_polygon(cx - 3, y, cx, y - 2, cx + 3, y, cx, y + 2, fill=GOLD)
        rule.create_polygon(x - 7, y, x, y - 5, x + 7, y, x, y + 5, fill=BRONZE, outline=GOLD)
        rule.create_line(x - 2, y, x + 2, y, fill=GOLD)

    rule.bind("<Configure>", draw)
    return rule


def panel(parent, column, color):
    frame = tk.Frame(parent, bg=BG, highlightbackground=EDGE, highlightthickness=1)
    frame.grid(row=0, column=column, sticky="nsew", padx=(0, 5) if column == 0 else (5, 0))
    inner = tk.Frame(frame, bg=color, highlightbackground=SHADOW, highlightthickness=1)
    inner.pack(fill="both", expand=True, padx=3, pady=3)
    for x in (0, 1):
        for y in (0, 1):
            corner = tk.Canvas(frame, width=12, height=12, bg=BG, highlightthickness=0)
            corner.place(relx=x, rely=y, anchor=("s" if y else "n") + ("e" if x else "w"))
            points = [(abs(11 * x - i), abs(11 * y - j)) for i, j in ((0, 0), (11, 0), (0, 11))]
            corner.create_polygon(points, fill=EDGE, outline=GOLD)
    return inner


class Journal:
    def __init__(self, root):
        self.root = root
        self.game = None
        self.saves = []
        self.selected = None  # None means automatic choice, otherwise the slot path.
        self.loaded = None
        self.stale = False  # The last read failed and the window shows the previous one.
        self.topics = []
        self.displayed = None
        self.place = (None, set())  # Topic and expanded groups from before a notice.
        self.status = tk.StringVar()
        root.title("Dziennik Archolos")
        root.configure(bg=BG)
        root.geometry("1060x680")
        root.minsize(810, 490)
        style_widgets(root)
        self.header()
        self.controls()
        footer = tk.Frame(root, bg=BG)
        footer.pack(side="bottom", fill="x", padx=22, pady=12)
        self.export = ttk.Button(footer, text="Eksportuj do TXT", command=self.save_txt,
                                 state="disabled")
        self.export.pack(side="right")
        tk.Label(footer, textvariable=self.status, anchor="w", bg=BG, fg=MUTED,
                 font=(SANS, 9)).pack(side="left", fill="x", expand=True)
        self.reader()
        root.bind("<F5>", lambda _: self.refresh(force=True))
        root.bind("<Control-o>", lambda _: self.browse())
        self.set_game(game.find_game())
        root.after(4000, self.poll)

    def header(self):
        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill="x", padx=22, pady=(13, 0))
        bar.columnconfigure((0, 2), weight=1, uniform="wings")
        for column in (0, 2):
            ornament(bar, BG).grid(row=0, column=column, sticky="ew")
        tk.Label(bar, text="Dziennik Archolos", font=(SERIF, 21, "bold"),
                 bg=BG, fg=GOLD).grid(row=0, column=1, padx=20)

    def controls(self):
        row = ttk.Frame(self.root)
        row.pack(fill="x", padx=22, pady=(10, 16))
        row.columnconfigure(0, weight=1, uniform="fields")
        row.columnconfigure(2, weight=1, uniform="fields")
        for col, label in ((0, "Folder gry"), (2, "Zapis gry")):
            ttk.Label(row, text=label, font=(SERIF, 10, "bold")).grid(
                row=0, column=col, sticky="w", pady=(0, 5))
        self.path = tk.StringVar()
        self.location = ttk.Entry(row, textvariable=self.path, state="readonly", width=1)
        self.location.grid(row=1, column=0, sticky="ew")
        self.path_font = font.Font(root=self.root, font=self.location.cget("font"))
        for event in ("<Configure>", "<FocusIn>", "<FocusOut>"):
            self.location.bind(event, self.show_path)
        ttk.Button(row, text="Wybierz…", command=self.browse, width=9).grid(
            row=1, column=1, padx=(6, 18))
        self.combo = ttk.Combobox(row, state="readonly", width=1, height=14)
        self.combo.grid(row=1, column=2, sticky="ew")
        self.combo.bind("<<ComboboxSelected>>", self.pick_save)
        ttk.Button(row, text="Odśwież", command=lambda: self.refresh(force=True),
                   width=9).grid(row=1, column=3, padx=(6, 0))

    def show_path(self, _event=None):
        if not self.game:
            self.path.set("Wskaż folder gry")
            return
        # The full path can be copied after a click.
        text = str(self.game)
        if self.root.focus_get() != self.location:
            parts = self.game.parts
            width = self.location.winfo_width() - 18
            while len(parts) > 1 and self.path_font.measure(text) > width:
                parts = parts[1:]
                text = "…" + os.sep + os.sep.join(parts)
        self.path.set(text)

    def reader(self):
        body = tk.Frame(self.root, bg=BG)
        body.pack(expand=True, fill="both", padx=22)
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1, uniform="pane")
        body.columnconfigure(1, weight=2, uniform="pane")
        left = panel(body, 0, WELL)
        self.tree = ttk.Treeview(left, show="tree", selectmode="browse", takefocus=True)
        self.tree.column("#0", width=100, minwidth=40)
        self.tree.tag_configure("group", font=(SERIF, 11, "bold"), background=BRONZE,
                                foreground=GOLD)
        self.tree.bind("<<TreeviewSelect>>", self.read_selection)
        self.tree.bind("<Button-1>", self.toggle_group)
        self.scrollable(left, self.tree)

        right = panel(body, 1, PANEL)
        # The title stays visible at the end of a long quest too.
        self.category = tk.Label(right, bg=PANEL, fg=MUTED, font=(SANS, 9, "bold"))
        self.category.pack(fill="x", padx=25, pady=(18, 2))
        self.title = tk.Label(right, bg=PANEL, fg=BRIGHT,
                              font=(SERIF, 18, "bold"))
        self.title.pack(fill="x", padx=25, pady=(0, 4))
        self.title.bind("<Configure>", lambda e: self.title.configure(wraplength=e.width - 4))
        ornament(right, PANEL).pack(fill="x", padx=26)
        self.page = tk.Text(right, wrap="word", borderwidth=0, highlightthickness=0,
                            bg=PANEL, fg=TEXT, font=(SERIF, 12), padx=26, pady=12,
                            selectbackground=SELECT, selectforeground=BRIGHT,
                            cursor="arrow", spacing2=5, spacing3=14, width=1, height=1)
        self.page.tag_configure("label", font=(SERIF, 11, "bold"), foreground=GOLD, spacing3=7)
        self.page.tag_configure("previous", foreground=FADED)
        self.scrollable(right, self.page)

    @staticmethod
    def scrollable(frame, widget):
        scroll = ttk.Scrollbar(frame, command=widget.yview)

        def update_scrollbar(first, last):
            if float(first) <= 0 and float(last) >= 1:
                scroll.pack_forget()
            elif not scroll.winfo_manager():
                scroll.pack(side="right", fill="y", before=widget, pady=8)
            scroll.set(first, last)

        widget.configure(yscrollcommand=update_scrollbar)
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
        self.show_path()
        self.selected = None
        self.loaded = None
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
        self.loaded = None  # On error, do not show another save instead of the chosen one.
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
            if not force and not self.stale and active == self.loaded:
                return
            topics, missing = game.read_journal(self.game, active)
        except (ValueError, OSError) as err:
            if self.loaded:
                # The game may be mid-save. Keep the view, poll will retry.
                self.stale = True
                self.status.set(f"Zapis jest niedostępny, widzisz poprzedni odczyt. Ponawiam…   ·   {err}")
            else:
                self.notice("Nie udało się odczytać dziennika", str(err))
            return

        self.loaded = active
        self.stale = False
        self.populate(topics)
        self.export.configure(state="normal")
        info = f"{active.label}   ·   Tematy: {len(topics)}"
        if missing:
            info += f"   ·   Brak tłumaczeń ({len(missing)})"
        self.status.set(info)

    def current_place(self):
        """Return the open topic key and expanded groups, also from before a notice."""
        if not self.topics:
            return self.place
        selected = self.tree.selection()
        key = self.topics[int(selected[0])].key if selected and selected[0].isdigit() else None
        return key, {g for g in self.tree.get_children() if self.tree.item(g, "open")}

    def notice(self, title, detail):
        self.place = self.current_place()
        self.loaded = None
        self.stale = False
        self.displayed = None
        self.topics = []
        self.tree.delete(*self.tree.get_children())
        self.export.configure(state="disabled")
        self.status.set(title)
        self.show_page(title, [detail])

    def populate(self, topics):
        old_key, expanded = self.current_place()
        self.tree.delete(*self.tree.get_children())
        self.topics = topics
        target = None
        for group, label in game.GROUPS.items():
            items = [(i, t) for i, t in enumerate(topics) if t.group == group]
            if not items:
                continue
            self.tree.insert("", "end", iid=group, text=f"{label}  ({len(items)})",
                             tags=("group",), open=group in expanded or group == "active")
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
            # Refreshing an unchanged topic does not move the text.
            if topic != self.displayed:
                self.displayed = topic
                self.show_page(topic.title, topic.entries, topic.group)

    def show_page(self, title, entries, group=""):
        self.category.configure(text=game.GROUPS.get(group, "").upper())
        self.title.configure(text=title)
        self.page.configure(state="normal")
        self.page.delete("1.0", "end")
        for i, entry in enumerate(entries):
            latest = i == len(entries) - 1
            if group and latest:
                self.page.insert("end", "Najnowszy wpis\n", "label")
            self.page.insert("end", entry if latest else entry + "\n", "body" if latest else "previous")
        self.page.configure(state="disabled")
        # A scrollbar appearing changes the text width and line wrapping.
        self.page.update_idletasks()
        self.page.see("end-1c" if group else "1.0")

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


def main():
    window = tk.Tk(className="ArcholosJournal")
    try:
        icon = tk.PhotoImage(file=Path(__file__).parent / "packaging" / "archolos-journal.png")
        window.iconphoto(True, icon)
    except tk.TclError:
        pass  # The reader works fine without the icon.
    app = Journal(window)
    if sys.argv[1:] == ["--smoke-test"]:
        # tools/smoke_test.py points to a temporary save through the settings file.
        window.update()
        ok = (app.loaded is not None and app.title.cget("text") == "Próba żeglarza"
              and "Ślad na piasku" in app.page.get("1.0", "end"))
        window.destroy()
        return 0 if ok else 1
    window.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
