"""Start the packaged GUI with a synthetic save and check its exit status."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path


def check(binary):
    binary = binary.resolve(strict=True)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        game = base / "Gry Łódź"
        config = base / "archolos-journal"
        config.mkdir()
        (config / "game_folder.txt").write_text(str(game), encoding="utf-8")
        slot = game / "saves_thechroniclesofmyrtana_motd" / "savegame1"
        slot.mkdir(parents=True)
        (slot / "SAVEINFO.SAV").write_bytes(b"date 1.1.2025 1:2:3\nTitle=string:Test\n")
        (slot / "SAVEDAT.SAV").write_bytes((
            "LOGMANAGERTOPICCOUNT=int:1\nTOPICDESCRIPTION=string:TOPIC_TEST\n"
            "TOPICSECTION=enum:0\nTOPICSTATUS=enum:1\nLOGTOPICENTRYCOUNT=int:1\n"
            "LOGMANAGERENTRYCOUNT=int:1\nENTRYDESCRIPTION=string:Ślad na piasku\n"
            "[% oCCSManager"
        ).encode("cp1250"))
        (game / "Data").mkdir()
        (game / "Data/KM_ScriptsPL.mod").write_bytes(
            b"\x01\0\0\0TOPIC_TEST\n" + bytes(28) + "Próba żeglarza\n".encode("cp1250"))
        args = [binary]
        if binary.suffix == ".AppImage":
            args.append("--appimage-extract-and-run")
        env = dict(os.environ, APPDATA=tmp, XDG_CONFIG_HOME=tmp)
        subprocess.run([*args, "--smoke-test"], cwd=tmp, env=env, check=True, timeout=60)
        print(f"OK: {binary.name}")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
