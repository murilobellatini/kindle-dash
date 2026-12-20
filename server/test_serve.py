"""Tests for who may fetch the picture."""
import unittest

import serve


class AllowedTest(unittest.TestCase):
    """Secret path and home network only."""

    def test_allowed(self) -> None:
        self.assertTrue(serve.allowed("/abc/dash.png", "192.168.178.20", "abc"))
        self.assertTrue(serve.allowed("/abc/tv.html", "192.168.178.20", "abc"))
        self.assertTrue(serve.allowed("/abc/cmd", "192.168.178.20", "abc"))
        self.assertFalse(serve.allowed("/abc/dash.png", "8.8.8.8", "abc"))
        self.assertFalse(serve.allowed("/wrong/dash.png", "192.168.178.20", "abc"))
        self.assertFalse(serve.allowed("/abc/../token", "192.168.178.20", "abc"))

    def test_battery_level(self) -> None:
        self.assertEqual(serve.battery_level("88%"), "88")
        for odd in (None, "", "200", "8; rm", "-1"):
            self.assertEqual(serve.battery_level(odd), "")


if __name__ == "__main__":
    unittest.main()
