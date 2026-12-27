"""Read Chronicles of Myrtana: Archolos saves and Polish journal texts."""

import os
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

SCRIPTS = Path("Data/KM_ScriptsPL.mod")
MODES = {
    "saves_thechroniclesofmyrtana_motd": "Standard",
    "saves_thechroniclesofmyrtana_motd_hardcore": "Hardcore",
}
# Group ids in display order with their Polish labels.
GROUPS = {
    "active": "Aktywne",
    "completed": "Ukończone",
    "failed": "Nieudane",
    "cancelled": "Anulowane",
    "notes": "Notatki",
    "other": "Pozostałe",
}
# TOPICSTATUS values used by the game.
STATUS_GROUPS = {1: "active", 2: "completed", 3: "failed", 4: "cancelled"}
CONFIG = Path(os.getenv("APPDATA") or os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
SETTINGS = CONFIG / "archolos-journal" / "game_folder.txt"


def steam_roots():
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                yield Path(winreg.QueryValueEx(key, "SteamPath")[0])
        except OSError:
            pass
        for var in ("ProgramFiles(x86)", "ProgramFiles"):
            if os.getenv(var):
                yield Path(os.environ[var]) / "Steam"
    else:
        for location in (".local/share/Steam", ".steam/steam", "SteamGames",
                         ".var/app/com.valvesoftware.Steam/.local/share/Steam"):
            yield Path.home() / location


def steam_libraries():
    for steam in steam_roots():
        yield steam
        try:
            data = (steam / "steamapps/libraryfolders.vdf").read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            continue
        for path in re.findall(r'^\s*"path"\s+"([^"]+)"', data, re.M | re.I):
            yield Path(path.replace("\\\\", "\\"))


def find_game():
    try:
        remembered = SETTINGS.read_text(encoding="utf-8").strip()
        if remembered and (Path(remembered) / SCRIPTS).is_file():
            return Path(remembered)
    except (OSError, ValueError):
        pass
    for lib in steam_libraries():
        game = lib / "steamapps/common/TheChroniclesOfMyrtana"
        if (game / SCRIPTS).is_file():
            return game
    return None


def remember(game):
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(str(game), encoding="utf-8")


@dataclass(frozen=True)
class Save:
    folder: Path
    name: str
    mode: str
    date: datetime
    modified: int
    data_modified: int

    @property
    def label(self):
        return f"{self.name}  ·  {self.mode}  ·  {self.date:%d.%m.%Y %H:%M:%S}  ·  {self.folder.name}"


def list_saves(game):
    saves = []
    for location, mode in MODES.items():
        for info in (game / location).glob("*/SAVEINFO.SAV"):
            slot = info.parent
            # The "current" folder also changes when an old save is loaded.
            if not re.fullmatch(r"savegame\d+|quicksave", slot.name, re.I):
                continue
            try:
                modified = info.stat().st_mtime_ns
                data_modified = (slot / "SAVEDAT.SAV").stat().st_mtime_ns
                text = info.read_text(encoding="cp1250", errors="replace")
            except FileNotFoundError:
                continue
            date = re.search(r"^date ([\d.]+ [\d:]+)", text, re.M)
            title = re.search(r"^\s*Title=string:(.*)", text, re.M)
            try:
                when = datetime.strptime(date[1] if date else "", "%d.%m.%Y %H:%M:%S")
            except ValueError:
                when = datetime.fromtimestamp(modified / 1e9)
            name = (title[1].strip() if title else "") or "Bez nazwy"
            saves.append(Save(slot, name, mode, when, modified, data_modified))
    return sorted(saves, key=lambda s: (s.date, s.modified, s.folder), reverse=True)


@dataclass(frozen=True)
class Topic:
    key: str
    title: str
    group: str
    entries: tuple[str, ...]


def raw_topics(slot):
    data = (slot / "SAVEDAT.SAV").read_bytes()
    _, start, block = data.partition(b"LOGMANAGERTOPICCOUNT=int:")
    block, end, _ = block.partition(b"[% oCCSManager")
    if not start or not end:
        raise ValueError("Niepełny dziennik. Zaczekaj do końca zapisu i odśwież.")
    lines = iter(block.decode("cp1250").splitlines())

    def field(prefix):
        line = next(lines, "")
        if not line.startswith(prefix):
            raise ValueError(f"W dzienniku brakuje pola {prefix}")
        return line[len(prefix):]

    count = int(next(lines, ""))
    if count < 0:
        raise ValueError("Niepoprawna liczba tematów.")
    for _ in range(count):
        title = field("TOPICDESCRIPTION=string:")
        section = int(field("TOPICSECTION=enum:"))
        status = int(field("TOPICSTATUS=enum:"))
        n = int(field("LOGTOPICENTRYCOUNT=int:"))
        if n < 0 or n != int(field("LOGMANAGERENTRYCOUNT=int:")):
            raise ValueError(f"Niezgodna liczba wpisów w {title}")
        entries = [field("ENTRYDESCRIPTION=string:") for _ in range(n)]
        group = "notes" if section == 1 else STATUS_GROUPS.get(status, "other")
        yield title, group, entries


# In the tested script version, 28 bytes of metadata follow the symbol name and LF.
SYMBOL = re.compile(rb"\x01\x00\x00\x00((?:TOPIC|LOG)_[A-Z0-9_]+)\n.{28}([^\r\n\x00]+)\r?\n", re.S)


def read_journal(game, save):
    topics = list(raw_topics(save.folder))
    keys = {s for title, _, entries in topics for s in [title, *entries]
            if re.fullmatch(r"(?:TOPIC|LOG)_[A-Z0-9_]+", s)}
    texts = {}
    if keys:
        for match in SYMBOL.finditer((game / SCRIPTS).read_bytes()):
            key = match[1].decode("ascii")
            if key in keys:
                texts[key] = match[2].decode("cp1250")

    def translate(s):
        return texts.get(s, s).replace(r"\n", "\n").strip()

    # Saves store the newest entry first. The UI and export use chronological order.
    result = [Topic(key, translate(key), group, tuple(map(translate, reversed(entries))))
              for key, group, entries in topics]
    return result, keys - texts.keys()


def export_txt(path, save, topics):
    if path.suffix.lower() != ".txt":
        raise ValueError("Wybierz nazwę pliku z rozszerzeniem .txt.")
    lines = ["KRONIKI MYRTANY — DZIENNIK", save.label, "Wpisy od najstarszego do najnowszego."]
    for group, label in GROUPS.items():
        items = [t for t in topics if t.group == group]
        if items:
            lines.extend(["", "=" * 60, f"{label.upper()} ({len(items)})", "=" * 60])
        for topic in items:
            lines.extend(["", topic.title, "─" * len(topic.title)])
            for entry in topic.entries:
                lines.extend(["", "• " + entry.replace("\n", "\n  ")])
    # Plain open() applies the default permissions, tempfile would restrict them to the owner.
    tmp = path.with_name(f".archolos-journal-{os.getpid()}.tmp")
    f = open(tmp, "x", encoding="utf-8")
    try:
        with f:
            f.write("\n".join(lines) + "\n")
        if path.exists():
            shutil.copymode(path, tmp)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
