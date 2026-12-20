"""Tests for the daily quote."""
import datetime as dt
import unittest

import quote


class QuoteTest(unittest.TestCase):
    """Every quote is shown once before any repeats."""

    def test_no_repeat(self) -> None:
        all_quotes = [[str(i), "a"] for i in range(686)]
        start = dt.date(2026, 12, 20)
        seen = {quote.today(start + dt.timedelta(i), all_quotes)[0] for i in range(686)}
        self.assertEqual(len(seen), 686)


if __name__ == "__main__":
    unittest.main()
