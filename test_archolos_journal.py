"""The tests only use small synthetic data."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import archolos_saves as game


class JournalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.game = self.root / "Gry Łódź/steamapps/common/TheChroniclesOfMyrtana"
        self.standard, self.hardcore = [self.game / mode for mode in game.MODES]
        config = patch.object(game, "SETTINGS", self.root / "config/game_folder.txt")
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

    @unittest.skipIf(os.name == "nt", "File permissions only apply to POSIX")
    def test_export_permissions(self):
        self.make_save(self.standard / "savegame1", 1)
        save, = game.list_saves(self.game)
        output = self.root / "test.txt"
        old_umask = os.umask(0o022)
        self.addCleanup(os.umask, old_umask)
        game.export_txt(output, save, [])
        self.assertEqual(output.stat().st_mode & 0o777, 0o644)
        output.chmod(0o600)
        game.export_txt(output, save, [])
        self.assertEqual(output.stat().st_mode & 0o777, 0o600)
        self.assertEqual(list(self.root.glob(".archolos-journal-*")), [])

    def test_interrupted_save(self):
        slot = self.make_save(self.standard / "savegame1", 1)
        (slot / "SAVEDAT.SAV").write_bytes(b"LOGMANAGERTOPICCOUNT=int:1")
        with self.assertRaises(ValueError):
            game.read_journal(self.game, game.list_saves(self.game)[0])

    @unittest.skipUnless(os.getenv("TEST_GUI"), "Set TEST_GUI=1 to test the window")
    def test_window(self):
        import tkinter as tk
        import archolos_journal
        window = tk.Tk()
        self.addCleanup(window.destroy)
        with patch.object(game, "find_game", return_value=None):
            app = archolos_journal.Journal(window)
            self.assertTrue(app.export.instate(["disabled"]))
        with patch.object(archolos_journal.filedialog, "askdirectory", return_value=str(self.game)):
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
        with patch.object(archolos_journal.filedialog, "asksaveasfilename", return_value=str(self.root / "a.txt")):
            app.save_txt()
        self.assertTrue((self.root / "a.txt").is_file())

    @unittest.skipUnless(os.getenv("TEST_GUI"), "Set TEST_GUI=1 to test the window")
    def test_scroll_long_topic(self):
        import tkinter as tk
        import archolos_journal
        window = tk.Tk()
        self.addCleanup(window.destroy)
        slot = self.make_save(self.standard / "savegame1", 1)
        data = slot / "SAVEDAT.SAV"
        data.write_bytes(data.read_bytes().replace(b"LOG_MISSING", b"Dawny wpis. " * 600))
        with patch.object(game, "find_game", return_value=self.game):
            app = archolos_journal.Journal(window)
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

    @unittest.skipUnless(os.getenv("TEST_GUI"), "Set TEST_GUI=1 to test the window")
    def test_failed_refresh_keeps_place(self):
        import tkinter as tk
        import archolos_journal
        window = tk.Tk()
        self.addCleanup(window.destroy)
        slot = self.make_save(self.standard / "savegame1", 1)
        data = slot / "SAVEDAT.SAV"
        topic = data.read_bytes().partition(b"\r\n")[2].partition(b"[%")[0]
        done = topic.replace(b"TOPIC_TEST", b"Drugi").replace(b"STATUS=enum:1", b"STATUS=enum:2")
        full = b"LOGMANAGERTOPICCOUNT=int:2\r\n" + topic + done + b"[% oCCSManager"
        data.write_bytes(full)
        with patch.object(game, "find_game", return_value=self.game):
            app = archolos_journal.Journal(window)
        app.tree.item("completed", open=True)
        app.tree.selection_set("1")
        window.update()

        def check_place():
            window.update()
            self.assertEqual(app.title.cget("text"), "Drugi")
            self.assertTrue(app.tree.item("completed", "open"))

        check_place()
        # Unfinished save: the view stays and the next attempt loads everything.
        data.write_bytes(full[:60])
        app.refresh()
        check_place()
        self.assertIn("poprzedni odczyt", app.status.get())
        self.assertTrue(app.export.instate(["!disabled"]))
        data.write_bytes(full)
        app.refresh()
        check_place()
        self.assertNotIn("poprzedni odczyt", app.status.get())
        # The only save disappears for a moment while being overwritten.
        data.unlink()
        app.refresh()
        self.assertIsNone(app.loaded)
        app.refresh()
        data.write_bytes(full)
        app.refresh()
        check_place()
        # A broken save picked by hand must not show the content of another one.
        broken = self.make_save(self.hardcore / "savegame2", 2) / "SAVEDAT.SAV"
        broken.write_bytes(full[:60])
        app.refresh()
        check_place()
        app.combo.current(1)
        app.pick_save()
        self.assertIsNone(app.loaded)
        self.assertTrue(app.export.instate(["disabled"]))

    @unittest.skipUnless(os.getenv("TEST_GUI"), "Set TEST_GUI=1 to test the window")
    def test_missing_icon(self):
        import tkinter as tk
        import archolos_journal
        with (patch.object(archolos_journal, "__file__", str(self.root / "archolos_journal.py")),
              patch.object(game, "find_game", return_value=None),
              patch.object(archolos_journal.sys, "argv", ["archolos_journal.py"]),
              patch.object(tk.Tk, "mainloop", lambda window, n=0: window.destroy())):
            self.assertEqual(archolos_journal.main(), 0)
