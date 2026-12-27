"""Testy używają wyłącznie małych, sztucznych danych."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import archolos as game


class JournalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.game = self.root / "Gry Łódź/steamapps/common/TheChroniclesOfMyrtana"
        self.standard, self.hardcore = [self.game / mode for mode in game.MODES]
        config = patch.object(game, "SETTINGS", self.root / "config/folder.txt")
        config.start()
        self.addCleanup(config.stop)
        data = self.game / game.SCRIPTS
        data.parent.mkdir(parents=True)
        data.write_bytes(b"\x01\0\0\0TOPIC_TEST\n" + bytes(28) + "Próba żeglarza\n".encode("cp1250"))

    def make_save(self, folder, day, title="Próba"):
        folder.mkdir(parents=True, exist_ok=True)
        info = f"date {day}.1.2025 9:2:5\n\tTitle=string:{title}\n"
        (folder / "SAVEINFO.SAV").write_bytes(info.encode("cp1250"))
        data = (
            "LOGMANAGERTOPICCOUNT=int:1\nTOPICDESCRIPTION=string:TOPIC_TEST\n"
            "TOPICSECTION=enum:0\nTOPICSTATUS=enum:1\nLOGTOPICENTRYCOUNT=int:2\n"
            "LOGMANAGERENTRYCOUNT=int:2\nENTRYDESCRIPTION=string:Ślad\\nna piasku\n"
            "ENTRYDESCRIPTION=string:LOG_MISSING\n[% oCCSManager"
        )
        (folder / "SAVEDAT.SAV").write_bytes(data.replace("\n", "\r\n").encode("cp1250"))
        return folder

    def test_find_game(self):
        vdf = self.root / "steamapps/libraryfolders.vdf"
        vdf.parent.mkdir()
        path = str(self.root / "Gry Łódź").replace("\\", "\\\\")
        vdf.write_text(f'  "path"  "{path}"', encoding="utf-8")
        with patch.object(game, "steam_roots", return_value=[self.root]):
            self.assertEqual(game.find_game(), self.game)
        game.remember(self.game)
        with patch.object(game, "steam_roots", return_value=[]):
            self.assertEqual(game.find_game(), self.game)
            (self.game / game.SCRIPTS).unlink()
            self.assertIsNone(game.find_game())

    def test_latest_by_game_time_ignores_current_and_incomplete(self):
        latest = self.make_save(self.hardcore / "quicksave", 3)
        older = self.make_save(self.standard / "savegame18", 1)
        self.make_save(self.hardcore / "current", 5)
        broken = self.make_save(self.standard / "savegame2", 6)
        (broken / "SAVEDAT.SAV").unlink()
        self.assertEqual([s.folder for s in game.list_saves(self.game)], [latest, older])

    def test_translate_export(self):
        slot = self.make_save(self.standard / "savegame1", 1)
        save, = game.list_saves(self.game)
        source = slot / "SAVEDAT.SAV"
        original = source.read_bytes()
        topics, missing = game.read_journal(self.game, save)
        self.assertEqual(missing, {"LOG_MISSING"})
        self.assertEqual(topics[0].title, "Próba żeglarza")
        self.assertEqual(topics[0].entries, ("LOG_MISSING", "Ślad\nna piasku"))
        output = self.root / "test.txt"
        game.export_txt(output, save, topics)
        exported = output.read_text(encoding="utf-8")
        self.assertIn("Próba żeglarza", exported)
        self.assertLess(exported.index("LOG_MISSING"), exported.index("Ślad"))
        with self.assertRaises(ValueError):
            game.export_txt(source, save, topics)
        self.assertEqual(source.read_bytes(), original)

    def test_interrupted_save(self):
        slot = self.make_save(self.standard / "savegame1", 1)
        (slot / "SAVEDAT.SAV").write_bytes(b"LOGMANAGERTOPICCOUNT=int:1")
        with self.assertRaises(ValueError):
            game.read_journal(self.game, game.list_saves(self.game)[0])

    @unittest.skipUnless(os.getenv("TEST_GUI"), "Ustaw TEST_GUI=1, aby sprawdzić okno")
    def test_window(self):
        import tkinter as tk
        import dziennik
        window = tk.Tk()
        self.addCleanup(window.destroy)
        with patch.object(game, "find_game", return_value=None):
            app = dziennik.Journal(window)
            self.assertTrue(app.export.instate(["disabled"]))
        with patch.object(dziennik.filedialog, "askdirectory", return_value=str(self.game)):
            app.browse()
        self.assertEqual(app.game, self.game)
        self.assertIsNone(app.loaded)
        first = self.make_save(self.standard / "savegame1", 1)
        app.refresh()
        self.assertEqual(app.loaded.folder, first)
        other = self.make_save(self.hardcore / "savegame1", 2)
        app.refresh()
        self.assertEqual(app.loaded.folder, other)
        app.combo.current(2)
        app.pick_save()
        newest = self.make_save(self.standard / "savegame3", 3)
        app.refresh()
        self.assertEqual(app.loaded.folder, first)
        self.assertEqual(app.combo.current(), 3)
        app.combo.current(0)
        app.pick_save()
        self.assertEqual(app.loaded.folder, newest)
        self.assertTrue(app.combo.get().startswith("Auto"))
        window.update()
        self.assertEqual(app.title.cget("text"), "Próba żeglarza")
        text = app.page.get("1.0", "end")
        self.assertLess(text.index("LOG_MISSING"), text.index("Najnowszy wpis"))
        self.assertTrue(text.strip().endswith("Ślad\nna piasku"))
        with patch.object(dziennik.filedialog, "asksaveasfilename", return_value=str(self.root / "a.txt")):
            app.save_txt()
        self.assertTrue((self.root / "a.txt").is_file())

    @unittest.skipUnless(os.getenv("TEST_GUI"), "Ustaw TEST_GUI=1, aby sprawdzić okno")
    def test_scroll_long_topic(self):
        import tkinter as tk
        import dziennik
        window = tk.Tk()
        self.addCleanup(window.destroy)
        slot = self.make_save(self.standard / "savegame1", 1)
        data = slot / "SAVEDAT.SAV"
        data.write_bytes(data.read_bytes().replace(b"LOG_MISSING", b"Dawny wpis. " * 600))
        with patch.object(game, "find_game", return_value=self.game):
            app = dziennik.Journal(window)
        window.update()
        self.assertGreater(app.page.yview()[0], 0)
        self.assertAlmostEqual(app.page.yview()[1], 1)
        app.page.yview_moveto(0)
        app.refresh(force=True)
        window.update()
        self.assertAlmostEqual(app.page.yview()[0], 0)
        data.write_bytes(data.read_bytes().replace(b"na piasku", b"w lesie"))
        app.refresh(force=True)
        window.update()
        self.assertAlmostEqual(app.page.yview()[1], 1)
        self.assertTrue(app.page.get("1.0", "end").strip().endswith("w lesie"))
