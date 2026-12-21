"""Check that songs really play inside the TV board; remembers what it learned.

Run: python check_songs.py          (checks songs not checked yet, removes none)
     python check_songs.py ID ...   (checks just these)
A song that refuses to play (YouTube error 150 and friends) is listed in music_bad.json,
and the board leaves it out."""
import json
import sys
from pathlib import Path

HOME = Path.home() / ".config" / "kindle-wall"
MUSIC, GOOD, BAD = HOME / "music.json", HOME / "music_ok.json", HOME / "music_bad.json"
BATCH, WAIT_MS = 8, 14000

PROBE = """(ids, wait) => new Promise(done => { window.onYouTubeIframeAPIReady = () => { const res = {};
  ids.forEach(id => { const d = document.createElement('div'); document.body.appendChild(d);
    new YT.Player(d, {videoId: id, width: 320, height: 200, playerVars: {autoplay: 1, mute: 1},
      events: {onReady: e => e.target.playVideo(), onError: e => { res[id] = 'error ' + e.data; },
               onStateChange: e => { if (e.data === 1) res[id] = 'ok'; }}}); });
  setTimeout(() => done(res), wait); };
  const s = document.createElement('script'); s.src = 'https://www.youtube.com/iframe_api'; document.body.appendChild(s); })"""


def load(path: Path) -> list:
    """A list from a small json file, empty if missing."""
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return []


def unchecked() -> list[str]:
    """Ids in the song list that were never checked."""
    known = set(load(GOOD)) | set(load(BAD))
    return [song["id"] for song in load(MUSIC) if song["id"] not in known]


def probe(ids: list[str]) -> dict[str, str]:
    """Play each id muted in a real browser page; 'ok' or the error."""
    from playwright.sync_api import sync_playwright
    token = (HOME / "token").read_text().strip()
    results: dict[str, str] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        for start in range(0, len(ids), BATCH):
            page = browser.new_page()
            page.route("**/tv.json", lambda route: route.abort())
            page.goto(f"http://192.168.178.43:3987/{token}/tv.html")
            results.update(page.evaluate(PROBE, [ids[start:start + BATCH], WAIT_MS]))
            page.close()
        browser.close()
    return results


def record(results: dict[str, str], ids: list[str]) -> None:
    """Save which ids play and which do not (no answer counts as not playing)."""
    good, bad = set(load(GOOD)), set(load(BAD))
    for video in ids:
        playing = results.get(video) == "ok"
        (good if playing else bad).add(video)
        (bad if playing else good).discard(video)
        print(f"{video} {results.get(video, 'no answer')}")
    GOOD.write_text(json.dumps(sorted(good)))
    BAD.write_text(json.dumps(sorted(bad)))


def main() -> int:
    """Check the given ids, or the new ones; exit 1 if any does not play."""
    ids = sys.argv[1:] or unchecked()
    if ids:
        record(probe(ids), ids)
    print(f"{len(ids)} checked, {len(load(BAD))} blocked in total")
    return 1 if set(ids) & set(load(BAD)) else 0


if __name__ == "__main__":
    sys.exit(main())
