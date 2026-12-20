"""Tests for the forecast lines."""
import unittest

import render


class RainLinesTest(unittest.TestCase):
    """Amount first, one word when dry."""

    def test_amount_then_chance(self) -> None:
        self.assertEqual(render.rain_lines(38, 1), "<small>1 mm</small><small>38%</small>")

    def test_dry(self) -> None:
        self.assertEqual(render.rain_lines(0, 0), '<small class="dry">dry</small>')


if __name__ == "__main__":
    unittest.main()
