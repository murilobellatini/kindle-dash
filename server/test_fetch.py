import unittest

import fetch


class FetchTest(unittest.TestCase):
    def test_emoji_are_dropped(self) -> None:
        self.assertEqual(fetch.plain("Ei 🥚"), "Ei")
        self.assertEqual(fetch.plain("✈️ TP553 → Lisbon"), "TP553 → Lisbon")

    def test_failed_read_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            fetch.checked({"ok": False, "events": [], "groceries": []})


if __name__ == "__main__":
    unittest.main()
