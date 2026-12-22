"""The Kindle counts as stuck only after a long silence."""
import unittest

import kindle_stale


class StaleTest(unittest.TestCase):
    def test_recent_ask_is_fine(self) -> None:
        self.assertFalse(kindle_stale.is_stale(1000, 1000 + 40 * 60))

    def test_long_silence_is_stuck(self) -> None:
        self.assertTrue(kindle_stale.is_stale(1000, 1000 + 80 * 60))


if __name__ == "__main__":
    unittest.main()
