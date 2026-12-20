"""Tests for the TV board's lists."""
import datetime as dt
import unittest

import tvdata

TODAY = dt.date(2026, 12, 20)


class TvDataTest(unittest.TestCase):
    """Order, naming and the countdown."""

    def test_upcoming_skips_past_and_names_days(self) -> None:
        events = [{"date": "2026-12-24", "title": "c"}, {"date": "2026-12-19", "title": "old"},
                  {"date": "2026-12-20", "title": "a"}]
        self.assertEqual([(e["day"], e["title"]) for e in tvdata.upcoming(events, TODAY)],
                         [("Today", "a"), ("Thu 24 Dec", "c")])

    def test_week(self) -> None:
        daily = {"time": ["2026-12-20", "2026-12-21"], "weather_code": [0, 63], "temperature_2m_max": [5, 7],
                 "temperature_2m_min": [1, 2], "precipitation_sum": [0, 3.04]}
        self.assertEqual([(d["name"], d["mm"]) for d in tvdata.week_days(daily)], [("Today", 0), ("Mon", 3.0)])

    def test_rss_titles(self) -> None:
        feed = b"<rss><channel><title>Feed</title><item><title>a </title></item><item><title>b</title></item></channel></rss>"
        self.assertEqual(tvdata.rss_titles(feed, 1), ["a"])

    def test_daily_summary_is_not_news(self) -> None:
        self.assertEqual(tvdata.real_news(["News-Überblick: heute", "Bäume"]), ["Bäume"])

    def test_city_events_skip_the_past(self) -> None:
        page = ('<script type="application/ld+json">{"@type": "ItemList", "itemListElement": ['
                '{"name": "Later", "startDate": "2027-01-06 16:00"}, {"name": "Gone", "startDate": "2026-01-01 10:00"},'
                '{"name": "Now", "startDate": "2026-12-18 20:00", "endDate": "2026-12-22 18:00"}]}</script>')
        found = tvdata.city_events(page, dt.date(2026, 12, 20))
        self.assertEqual([(e["day"], e["title"]) for e in found], [("Today", "Now"), ("Wed 6 Jan", "Later")])

    def test_countdown(self) -> None:
        self.assertEqual(tvdata.countdown([{"date": "2026-12-23", "title": "Checkin Flight"}], TODAY)["days"], 3)
        self.assertIsNone(tvdata.countdown([], TODAY))

    def test_bad_news_is_dropped(self) -> None:
        titles = ["Man killed in crash on A9", "Neue Parkanlage eröffnet", "Polizei sucht Zeugen", "Cidade inaugura biblioteca"]
        self.assertEqual(tvdata.real_news(titles), ["Neue Parkanlage eröffnet", "Cidade inaugura biblioteca"])


if __name__ == "__main__":
    unittest.main()
