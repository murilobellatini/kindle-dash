"""Tests for who may fetch the picture."""
import unittest

import serve


class AllowedTest(unittest.TestCase):
    """Secret path and home network only."""

    def test_allowed(self) -> None:
        self.assertTrue(serve.allowed("/abc/dash.png", "192.168.178.20", "abc"))
        self.assertFalse(serve.allowed("/abc/dash.png", "8.8.8.8", "abc"))
        self.assertFalse(serve.allowed("/wrong/dash.png", "192.168.178.20", "abc"))
        self.assertFalse(serve.allowed("/abc/../token", "192.168.178.20", "abc"))


if __name__ == "__main__":
    unittest.main()
