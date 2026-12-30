"""python3 -m pytest tests     Made by AI (Claude)."""

import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path[:0] = [str(Path(__file__).parents[1] / "app"), str(Path(__file__).parent)]
from cameras import SAFE_DIR, SAFE_FILE, Camera, Clip, HideEmpty, Hour, clock_error, loads, mp4_length, slug  # noqa: E402
from store import Store  # noqa: E402

import asyncio  # noqa: E402

ZONE = ZoneInfo("Europe/Lisbon")


def camera(answer: dict) -> Camera:
    cam = Camera({"name": "Porta nº 1", "host": "http://10.0.0.5/"}, None, ZONE)

    async def fake(path: str) -> dict:
        return answer

    cam._json = fake
    return cam


def test_names():
    assert slug("Porta nº 1") == "porta_n_1"
    assert slug("???") == "camera"
    assert camera({}).base == "http://10.0.0.5:80"


def test_comma_at_the_end():
    assert loads('{"records":[{"a":"1"},\n]}') == {"records": [{"a": "1"}]}


def test_hours_use_the_time_that_the_camera_says():
    """The folders of the Yi cameras are in UTC, the list says the local time."""
    cam = camera({"records": [
        {"datetime": "Date: 2026-07-01 Time: 11:00", "dirname": "2026Y07M01D10H"},
        {"datetime": "Date: 2026-12-30 Time: 11:00", "dirname": "2026/12/30/11"},
        {"datetime": "Date: 2026-12-30 Time: 11:00", "dirname": "../../etc"},
        {"datetime": "", "dirname": "2026Y07M01D10H"}]})
    assert asyncio.run(cam.hours()) == [Hour("2026Y07M01D10H", 1782900000), Hour("2026/12/30/11", 1798628400)]


def test_files_of_each_kind():
    cam = camera({"records": [
        {"filename": "05M00S60.mp4", "thumbfilename": "05M00S60.jpg"}, {"filename": "E107M30S25.mp4", "thumbfilename": ""},
        {"filename": "2026-12-30_11-09-10.mp4", "thumbfilename": "2026-12-30_11-09-10.jpg"},
        {"filename": "../x.mp4"}, {"filename": "tmp.mp4.tmp"}]})
    got = [(c.start, c.length, c.motion) for c in asyncio.run(cam.clips(Hour("2026Y07M01D10H", 1000000)))]
    assert got == [(1000300, 60, False), (1000450, 25, False), (1000550, 60, True)]


def test_paths_cannot_leave_the_card():
    for bad in ("..", "2026/12/30/..", "2026/12/30/11/", "/etc", "2026Y07M01D10H/.."):
        assert not SAFE_DIR.match(bad)
    for bad in ("../a.mp4", "a.mp4/..", "a.sh", ".mp4", "a b.mp4"):
        assert not SAFE_FILE.match(bad)


def clip(start: int, folder: str = "2026/12/30/11") -> Clip:
    return Clip(folder, f"{start}.mp4", start, 60, False, "")


def test_what_the_card_deletes(tmp_path):
    s = Store(str(tmp_path / "x.db"))
    s.set_hour("a", "2026/12/30/11", [clip(60), clip(120)], True)
    s.set_hour("a", "2026/12/30/12", [clip(3660, "2026/12/30/12")], False)
    assert s.is_read("a", "2026/12/30/11") and not s.is_read("a", "2026/12/30/12")
    s.run("update clips set path='a/x.mp4' where start=60")
    s.keep_only("a", {"2026/12/30/12"})
    # the one that was copied stays
    assert [(r["start"], r["copied"]) for r in s.between("a", 0, 9999)] == [(60, 1), (3660, 0)]
    s.set_hour("a", "2026/12/30/12", [clip(3720, "2026/12/30/12")], False)
    assert [r["start"] for r in s.between("a", 0, 9999)] == [60, 3720]


def test_clock_of_the_camera():
    now = 1_000_000
    assert clock_error(now - 40, now - 100, 60, now) == 0
    assert clock_error(now - 3640, now - 3700, 60, now) == 3600
    assert clock_error(now + 3600 - 90, now + 3440, 60, now) == -3600
    # not a new video: the camera stopped one hour ago
    assert clock_error(now - 3640, now - 3640, 60, now) == 0
    assert clock_error(now - 3640, 0, 60, now) == 0
    # the app was asleep, or the camera was
    assert clock_error(now - 3640, now - 9999, 900, now) == 0
    assert clock_error(now - 900, now - 960, 60, now) == 0


def test_another_time_zone(tmp_path):
    s = Store(str(tmp_path / "x.db"))
    s.set_hour("a", "2026/12/30/11", [clip(0), clip(3600), clip(7200)], True)
    s.run("update clips set path='p'||start where start<7200")
    s.set_shift("a", 3600)
    assert s.shift("a") == 3600 and not s.is_read("a", "2026/12/30/11")
    assert [r["start"] for r in s.between("a", 0, 99999)] == [3600, 7200]
    s.set_shift("a", 0)
    assert [r["start"] for r in s.between("a", 0, 99999)] == [0, 3600]


def test_copies(tmp_path):
    s = Store(str(tmp_path / "x.db"))
    s.set_hour("a", "2026/12/30/11", [clip(60), clip(120)], True)
    assert s.to_copy("a", 0)["start"] == 120
    s.run("update clips set dropped=1 where start=120")
    assert s.to_copy("a", 0)["start"] == 60
    assert s.to_copy("a", 100) is None


def test_videos_found_on_the_disk(tmp_path):
    s = Store(str(tmp_path / "x.db"))
    s.adopt("a", 60, 60, "a/1.mp4", 5, True)
    s.adopt("a", 60, 60, "a/1.mp4", 5, True)
    s.set_hour("a", "2026/12/30/11", [clip(60), clip(120)], True)
    s.adopt("a", 120, 60, "a/2.mp4", 5, False)
    assert [(r["start"], r["motion"], r["copied"]) for r in s.between("a", 0, 9999)] == [(60, 1, 1), (120, 0, 1)]


def test_length_of_a_video(tmp_path):
    def box(kind: bytes, data: bytes) -> bytes:
        return (len(data) + 8).to_bytes(4) + kind + data

    f = tmp_path / "x.mp4"
    f.write_bytes(box(b"ftyp", b"isom") + box(b"mdat", b"0" * 99) + box(b"moov", box(b"mvhd", bytes(12) + (1000).to_bytes(4) + (59500).to_bytes(4) + bytes(80))))
    assert mp4_length(f) == 59.5
    f.write_bytes(box(b"ftyp", b"isom") + b"\0\0\0\1cut")
    assert mp4_length(f) is None
    assert mp4_length(tmp_path / "nothing") is None


def test_empty_sound_track():
    from fake_cameras import EMPTY

    index = b"trak" + EMPTY[:200] + b"\0\0\0\x1cfree" + bytes(20)  # a cut track, and others that stay
    full = EMPTY.replace(b"stsz" + bytes(12), b"stsz" + bytes(8) + b"\0\0\0\1")
    video = os.urandom(150_000) + index + full + EMPTY
    for step in (1000, 4096, 65536, 65536 * 9):
        for cut in (0, 100, 300):
            h, out = HideEmpty(), b""
            data = video + bytes(cut)
            for i in range(0, len(data), step):
                out += b"".join(h.pass_on(data[i : i + step]))
            out += h.rest()
            at = len(video) - len(EMPTY)
            assert out == video[: at + 4] + b"free" + video[at + 8 :] + bytes(cut)
