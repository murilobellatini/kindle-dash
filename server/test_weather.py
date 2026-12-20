"""Tests for the weather helpers."""
import unittest

import weather


class AdviceTest(unittest.TestCase):
    """Amounts and icon names."""

    def test_millimetres(self) -> None:
        self.assertEqual([weather.millimetres(a) for a in (0, 0.4, 0.9, 7.2)], ["0 mm", "<1 mm", "1 mm", "7 mm"])

    def test_icon_kind(self) -> None:
        self.assertEqual([weather.kind(c) for c in (0, 3, 63, 73)], ["sun", "cloud", "rain", "snow"])
        self.assertEqual(weather.kind(0, day=False), "moon")


if __name__ == "__main__":
    unittest.main()
