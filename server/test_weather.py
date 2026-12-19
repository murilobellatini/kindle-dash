"""Tests for the advice rules."""
import unittest

import weather


class AdviceTest(unittest.TestCase):
    """Thresholds behind the two advice lines."""

    def test_clothing(self) -> None:
        self.assertEqual(weather.clothing(2), "Warm coat")
        self.assertEqual(weather.clothing(3), "Jacket")
        self.assertEqual(weather.clothing(17), "Sweater")
        self.assertEqual(weather.clothing(18), "T-shirt")

    def test_icon_kind(self) -> None:
        self.assertEqual([weather.kind(c) for c in (0, 3, 63, 73)], ["sun", "cloud", "rain", "snow"])
        self.assertEqual(weather.kind(0, day=False), "moon")


if __name__ == "__main__":
    unittest.main()
