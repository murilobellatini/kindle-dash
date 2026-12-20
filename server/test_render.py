"""Tests for the forecast lines."""
import unittest

import render


class RainLinesTest(unittest.TestCase):
    """Amount only, 0 mm when dry."""

    def test_amount_only(self) -> None:
        self.assertEqual(render.rain_lines(38, 1), "<small>1 mm</small>")

    def test_dry(self) -> None:
        self.assertEqual(render.rain_lines(0, 0), "<small>0 mm</small>")


if __name__ == "__main__":
    unittest.main()
