"""Build the native x86-64 application. Run with the target platform's Python."""

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "packaging"
BUILD = ROOT / "build"
DIST = ROOT / "dist"
NAME = "ArcholosJournal"
APPIMAGE_TOOL = "appimagetool-x86_64.AppImage"
RUNTIME = "runtime-x86_64"
DOWNLOADS = {
    APPIMAGE_TOOL: (
        "https://github.com/AppImage/appimagetool/releases/download/1.9.1/" + APPIMAGE_TOOL,
        "ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0",
    ),
    RUNTIME: (
        "https://github.com/AppImage/type2-runtime/releases/download/20251108/" + RUNTIME,
        "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d",
    ),
}


def get_tool(name):
    target = BUILD / "cache" / name
    url, digest = DOWNLOADS[name]
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=90) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit(f"SHA-256 mismatch in downloaded file {name}")
        target.write_bytes(data)
    if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"SHA-256 mismatch in {target}")
    target.chmod(0o755)
    return target


def make_appimage(bundle, work):
    appdir = work / "ArcholosJournal.AppDir"
    appdir.mkdir()
    shutil.copy2(ASSETS / "archolos-journal.desktop", appdir)
    shutil.copy2(ASSETS / "archolos-journal.png", appdir)
    (appdir / "usr").mkdir()
    bundle.rename(appdir / "usr/bin")
    (appdir / "AppRun").symlink_to("usr/bin/" + NAME)
    out = work / (NAME + ".AppImage")
    subprocess.run([
        get_tool(APPIMAGE_TOOL), "--appimage-extract-and-run",
        "--runtime-file", get_tool(RUNTIME), "--no-appstream",
        "--mksquashfs-opt=-processors", "--mksquashfs-opt=2", appdir, out,
    ], check=True, env={**os.environ, "ARCH": "x86_64"})
    out.chmod(0o755)
    return out


def build():
    if (sys.platform not in ("linux", "win32") or sys.maxsize < 2**32
            or platform.machine().lower() not in ("amd64", "x86_64")):
        raise SystemExit("Supported platforms are Windows x64 and Linux x86_64.")
    import tkinter  # noqa: F401 - do not build without GUI support

    BUILD.mkdir(exist_ok=True)
    DIST.mkdir(exist_ok=True)
    windows = sys.platform == "win32"
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        work = Path(tmp)
        args = [
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--noupx",
            "--name", NAME, "--specpath", work, "--workpath", work / "work",
            "--distpath", work / "out", "--windowed",
            "--add-data", f"{ROOT / 'LICENSE'}:.",
            "--add-data", f"{ASSETS / 'archolos-journal.png'}:packaging",
            "--hidden-import", "encodings.cp1250",
        ]
        if windows:
            args.extend(["--onefile", "--icon", ASSETS / "archolos-journal.ico"])
        else:
            args.append("--onedir")
        subprocess.run([*args, ROOT / "archolos_journal.py"], cwd=ROOT, check=True)
        if windows:
            result = work / "out" / (NAME + ".exe")
        else:
            result = make_appimage(work / "out" / NAME, work)
        dest = DIST / result.name
        result.replace(dest)
        print(dest)


if __name__ == "__main__":
    build()
