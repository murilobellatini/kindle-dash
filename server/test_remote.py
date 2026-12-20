"""The TV board and the phone remote talk through two small files."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import remote
import tvremote


class RemoteTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = Path(tempfile.mkdtemp())
        for name, value in (("HOME", folder), ("STATE", folder / "player.json"), ("COMMAND", folder / "cmd.json")):
            patcher = mock.patch.object(remote, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_state_is_kept_and_resumed(self) -> None:
        self.assertTrue(remote.save_state(b'{"id": "ZTNNvrLhzE8", "at": 612, "title": "Show"}', now=1000))
        self.assertEqual(remote.resume_point(now=2000)["at"], 612)

    def test_old_or_barely_started_places_are_not_resumed(self) -> None:
        remote.save_state(b'{"id": "ZTNNvrLhzE8", "at": 612}', now=1000)
        self.assertIsNone(remote.resume_point(now=1000 + 13 * 3600))
        remote.save_state(b'{"id": "ZTNNvrLhzE8", "at": 2}', now=1000)
        self.assertIsNone(remote.resume_point(now=1001))

    def test_bad_reports_are_refused(self) -> None:
        for raw in (b"nope", b'{"id": "x", "at": 5}', b'{"id": "ZTNNvrLhzE8", "at": -1}', b'{"id": "ZTNNvrLhzE8"}'):
            self.assertFalse(remote.save_state(raw), raw)

    def test_commands(self) -> None:
        self.assertTrue(remote.send("pause"))
        self.assertEqual(remote.read_command()["action"], "pause")
        self.assertFalse(remote.send("format-disk"))
        self.assertFalse(remote.send("play", "short"))

    def test_remote_only_plays_known_shows(self) -> None:
        with mock.patch.object(tvremote, "shows", return_value=[{"id": "ZTNNvrLhzE8", "artist": "A"}]):
            self.assertTrue(tvremote.act({"action": "play", "id": "ZTNNvrLhzE8"}))
            self.assertFalse(tvremote.act({"action": "play", "id": "AAAAAAAAAAA"}))

    def test_hold_pauses_the_watcher_and_the_calendar(self) -> None:
        with mock.patch.object(tvremote, "systemctl", return_value=mock.Mock(returncode=0)) as call:
            self.assertTrue(tvremote.act({"action": "hold"}))
        self.assertEqual([c.args[-1] for c in call.call_args_list], [tvremote.WATCHER, tvremote.CALENDAR])
        self.assertEqual(remote.read_command()["action"], "pause")

    def test_view_is_a_known_action(self) -> None:
        self.assertTrue(remote.send("view"))
        self.assertEqual(remote.read_command()["action"], "view")


if __name__ == "__main__":
    unittest.main()
