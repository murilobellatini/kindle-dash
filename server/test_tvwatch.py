"""The watcher only acts when the Chromecast is idle."""
import unittest

import tvwatch


class ShouldShowTest(unittest.TestCase):
    def test_idle_chromecast_gets_the_board(self) -> None:
        self.assertTrue(tvwatch.should_show(None))
        self.assertTrue(tvwatch.should_show("E8C28D3C"))

    def test_running_apps_are_left_alone(self) -> None:
        self.assertFalse(tvwatch.should_show("CA5E8412"))  # Netflix
        self.assertFalse(tvwatch.should_show("84912283"))  # the board itself

    def test_sleeping_or_other_input_is_not_woken(self) -> None:
        self.assertFalse(tvwatch.should_show(None, stand_by=True))
        self.assertFalse(tvwatch.should_show("E8C28D3C", tv_here=False))


if __name__ == "__main__":
    unittest.main()
