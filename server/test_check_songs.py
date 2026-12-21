"""Songs that refuse to play are left out; new songs are found for checking."""
import json
import tempfile
import unittest
from pathlib import Path

import check_songs


class SongListTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = Path(tempfile.mkdtemp())
        self.paths = (check_songs.MUSIC, check_songs.GOOD, check_songs.BAD)
        check_songs.MUSIC, check_songs.GOOD, check_songs.BAD = folder / "m.json", folder / "g.json", folder / "b.json"
        check_songs.MUSIC.write_text(json.dumps([{"id": "aaaaaaaaaaa"}, {"id": "bbbbbbbbbbb"}, {"id": "ccccccccccc"}]))
        check_songs.GOOD.write_text(json.dumps(["aaaaaaaaaaa"]))
        check_songs.BAD.write_text(json.dumps(["bbbbbbbbbbb"]))

    def tearDown(self) -> None:
        check_songs.MUSIC, check_songs.GOOD, check_songs.BAD = self.paths

    def test_blocked_song_is_left_out(self) -> None:
        ids = [song["id"] for song in check_songs.playable(json.loads(check_songs.MUSIC.read_text()))]
        self.assertEqual(ids, ["aaaaaaaaaaa", "ccccccccccc"])

    def test_only_new_songs_are_unchecked(self) -> None:
        self.assertEqual(check_songs.unchecked(), ["ccccccccccc"])

    def test_no_answer_is_not_blocked_but_checked_again(self) -> None:
        check_songs.record({}, ["ccccccccccc"])
        self.assertNotIn("ccccccccccc", json.loads(check_songs.BAD.read_text()))
        self.assertIn("ccccccccccc", check_songs.unchecked())

    def test_refused_song_is_blocked(self) -> None:
        check_songs.record({"ccccccccccc": "error 150"}, ["ccccccccccc"])
        self.assertIn("ccccccccccc", json.loads(check_songs.BAD.read_text()))


if __name__ == "__main__":
    unittest.main()
