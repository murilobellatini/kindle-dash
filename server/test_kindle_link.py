"""The Kindle link accepts only three words and keeps a trimmed log."""
import tempfile
import unittest
from pathlib import Path

import kindle_link


class LinkTest(unittest.TestCase):
    def setUp(self) -> None:
        self.saved = (kindle_link.HOME, kindle_link.LOG, kindle_link.COMMAND)
        folder = Path(tempfile.mkdtemp())
        kindle_link.HOME, kindle_link.LOG, kindle_link.COMMAND = folder, folder / "k.log", folder / "c.json"

    def tearDown(self) -> None:
        kindle_link.HOME, kindle_link.LOG, kindle_link.COMMAND = self.saved

    def test_only_three_words_are_accepted(self) -> None:
        self.assertTrue(kindle_link.send("restart"))
        self.assertFalse(kindle_link.send("anything else"))
        self.assertEqual(kindle_link.read_command()["action"], "restart")

    def test_each_command_has_a_new_number(self) -> None:
        kindle_link.send("refresh")
        first = kindle_link.read_command()["seq"]
        kindle_link.send("refresh")
        self.assertGreater(kindle_link.read_command()["seq"], first)

    def test_history_keeps_only_new_lines_and_two_days(self) -> None:
        self.assertEqual(kindle_link.new_lines("a\nb", "a\nb\nc\nd"), "c\nd")
        self.assertEqual(kindle_link.new_lines("x", "a\nb"), "a\nb")
        folder = kindle_link.HOME / "kindle-history"
        folder.mkdir()
        for day in ("20260101", "20260102", "20260103"):
            (folder / f"{day}.log").write_text("old")
        kindle_link.save_log(b"one\ntwo")
        kindle_link.save_log(b"one\ntwo\nthree")
        days = sorted(p.name for p in folder.glob("*.log"))
        self.assertEqual(len(days), 2)
        self.assertNotIn("20260101.log", days)
        self.assertEqual(kindle_link.new_lines("two", "one\ntwo\nthree"), "three")

    def test_log_is_trimmed_and_empty_is_refused(self) -> None:
        self.assertFalse(kindle_link.save_log(b"  \n"))
        self.assertTrue(kindle_link.save_log(b"x" * 50000))
        self.assertLess(len(kindle_link.LOG.read_text()), 31000)


if __name__ == "__main__":
    unittest.main()
