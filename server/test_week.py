"""Tests for the week list."""
import datetime as dt
import unittest

import week

TODAY = dt.date(2026, 12, 19)


class WeekTest(unittest.TestCase):
    """Grouping, order and overflow."""

    def test_groups_by_day_all_day_first(self) -> None:
        events = [{"in": 0, "time": "19:00", "title": "b"}, {"in": 0, "title": "a"},
                  {"date": "2026-12-20", "title": "c"}, {"in": -1, "title": "past"}]
        found = week.rows(events, TODAY, 10)
        self.assertEqual([r["title"] for r in found], ["a", "b", "c"])
        self.assertEqual([r["day"] for r in found], ["Today", "", "Tomorrow"])

    def test_never_exceeds_room_and_counts_the_hidden(self) -> None:
        events = [{"in": i % 7, "title": str(i)} for i in range(30)]
        found = week.rows(events, TODAY, 9)
        self.assertLessEqual(len(found) + sum(bool(r["day"]) for r in found), 9)
        self.assertTrue(found[-1]["title"].endswith("more"))

    def test_far_event_shows_its_month(self) -> None:
        self.assertEqual(week.rows([{"in": 18, "title": "x"}], TODAY, 7)[0]["day"], "Wed 6 Jan")

    def test_part_of_a_day_is_not_counted_as_hidden(self) -> None:
        events = [{"in": 0, "title": "a"}, {"in": 1, "title": "b"}, {"in": 1, "title": "c"}, {"in": 1, "title": "d"}]
        self.assertEqual(week.rows(events, TODAY, 5)[-1]["title"], "+2 more")

    def test_crowded_day(self) -> None:
        found = week.rows([{"in": 0, "title": str(i)} for i in range(6)], TODAY, 10)
        self.assertEqual(found[-1]["title"], "+3 more")


if __name__ == "__main__":
    unittest.main()
