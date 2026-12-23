"""The wall state: peeks fall back to Home, messages and to-dos are cleaned, settings are checked."""
import json
import tempfile
import time
import unittest
from pathlib import Path

import kindle_link
import wall
import wallroutes


class WallTest(unittest.TestCase):
    def setUp(self) -> None:
        self.saved = (kindle_link.HOME, kindle_link.COMMAND, wall.FILE)
        folder = Path(tempfile.mkdtemp())
        kindle_link.HOME, kindle_link.COMMAND, wall.FILE = folder, folder / "c.json", folder / "wall.json"

    def tearDown(self) -> None:
        kindle_link.HOME, kindle_link.COMMAND, wall.FILE = self.saved

    def test_a_peek_goes_back_to_home_and_asks_the_kindle_to_redraw(self) -> None:
        self.assertTrue(wall.show("weather", back=True))
        self.assertEqual(wall.current()["view"], "weather")
        state = wall.load()
        state["until"] = time.time() - 1
        wall.save(state)
        before = kindle_link.read_command()["seq"]
        self.assertEqual(wall.current()["view"], "home")
        self.assertGreater(kindle_link.read_command()["seq"], before)

    def test_a_view_stays_unless_back_to_home_is_on(self) -> None:
        wall.show("weather")
        self.assertEqual(wall.load()["until"], 0)
        wall.show("weather", back=True)
        self.assertGreater(wall.load()["until"], time.time())

    def test_kept_view_stays_and_unknown_or_hidden_views_are_refused(self) -> None:
        self.assertTrue(wall.show("us"))
        self.assertEqual(wall.load()["until"], 0)
        self.assertFalse(wall.show("nope"))
        wall.settings(hidden=["todo", "home"])
        self.assertEqual(wall.load()["hidden"], ["todo"])
        self.assertFalse(wall.show("todo"))

    def test_message_is_trimmed_and_needs_text(self) -> None:
        self.assertFalse(wall.set_note("   ", "Bruna"))
        self.assertTrue(wall.set_note("  call   the midwife " + "x" * 300, "Bruna"))
        note = wall.load()["note"]
        self.assertEqual(note["from"], "Bruna")
        self.assertLessEqual(len(note["text"]), 140)
        self.assertEqual(wall.load()["view"], "note")
        self.assertTrue(wall.clear_note())
        self.assertEqual((wall.load()["note"]["text"], wall.load()["view"]), ("", "home"))

    def test_todos_add_toggle_and_clear(self) -> None:
        wall.change_todos("add", "Pay the invoice", "Murilo")
        wall.change_todos("add", "Book taxi", "stranger")
        self.assertEqual(wall.load()["todos"][1]["o"], "Murilo")
        wall.change_todos("toggle", 0)
        self.assertFalse(wall.change_todos("toggle", 9))
        wall.change_todos("clear")
        self.assertEqual([t["t"] for t in wall.load()["todos"]], ["Book taxi"])

    def test_settings_accept_only_known_values(self) -> None:
        wall.settings(peek=7)
        self.assertEqual(wall.load()["peek"], 10)
        wall.settings(peek=30, count={"label": "Lisbon", "date": "2026-12-24"})
        self.assertEqual((wall.load()["peek"], wall.load()["count"]["label"]), (30, "Lisbon"))

    def test_phone_actions_accept_only_known_words(self) -> None:
        self.assertTrue(wallroutes.act({"action": "refresh"}))
        self.assertFalse(wallroutes.act({"action": "rm -rf"}))
        self.assertTrue(wallroutes.act({"action": "exit"}))
        self.assertEqual(json.loads(kindle_link.COMMAND.read_text())["action"], "exit")


if __name__ == "__main__":
    unittest.main()
