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

    def test_gear(self) -> None:
        def words(feels: float, wind: float = 0, rain: int = 0, wet: str = "rain") -> list[str]:
            forecast = weather.Forecast(now=feels, feels=feels, code=0, feels_low=feels, rain_chance=rain,
                                        rain_from="", amount=0, wet_kind=wet, days=[], wind=wind)
            return [word for _, word in weather.gear(forecast)]

        self.assertEqual(words(20), ["T-shirt"])
        self.assertEqual(words(8, wind=30), ["Jacket", "Hat", "Scarf"])
        self.assertEqual(words(4), ["Jacket", "Scarf"])
        self.assertEqual(words(-5, rain=90, wet="snow"), ["Warm coat", "Hat", "Scarf", "Gloves", "Boots"])
        self.assertEqual(words(12, rain=50), ["Sweater", "Umbrella"])

    def test_millimetres(self) -> None:
        self.assertEqual([weather.millimetres(a) for a in (0, 0.4, 0.9, 7.2)], ["0 mm", "<1 mm", "1 mm", "7 mm"])

    def test_icon_kind(self) -> None:
        self.assertEqual([weather.kind(c) for c in (0, 3, 63, 73)], ["sun", "cloud", "rain", "snow"])
        self.assertEqual(weather.kind(0, day=False), "moon")


if __name__ == "__main__":
    unittest.main()
