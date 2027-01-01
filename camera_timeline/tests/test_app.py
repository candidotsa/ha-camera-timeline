"""python3 -m pytest tests     Made by AI (Claude)."""

import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path[:0] = [str(Path(__file__).parents[1] / "app"), str(Path(__file__).parent)]
from cameras import SAFE_DIR, SAFE_FILE, Camera, Clip, HideEmpty, Hour, clock_error, loads, mp4_length, slug, small_video, sound_kind  # noqa: E402
from people import People  # noqa: E402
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
    assert s.to_copy("a", 0, moving=True) is None or s.to_copy("a", 0, moving=True)["motion"]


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


def test_small_picture(tmp_path):
    def box(kind: bytes, data: bytes) -> bytes:
        return (len(data) + 8).to_bytes(4) + kind + data

    def track(kind: bytes, height: int, pictures: int) -> bytes:
        entry = box(b"avc1", bytes(24) + (height * 16 // 9).to_bytes(2) + height.to_bytes(2) + bytes(50))
        return box(b"trak", kind + box(b"stsd", bytes(4) + (1).to_bytes(4) + entry) + box(b"stsz", bytes(8) + pictures.to_bytes(4)))

    def file(*tracks: bytes):
        f = tmp_path / "x.mp4"
        f.write_bytes(box(b"ftyp", b"isom") + box(b"mdat", b"trak" * 9) + box(b"moov", box(b"mvhd", bytes(100)) + b"".join(tracks)))
        return f

    big, small, slow, sound = track(b"vide", 1080, 1199), track(b"vide", 360, 1199), track(b"vide", 360, 300), track(b"soun", 0, 900)
    assert small_video(file(big, small, slow, sound)) == 1  # as the real camera
    assert small_video(file(big, sound, slow)) == 2
    assert small_video(file(big, sound)) is None
    assert small_video(file(big, big)) is None
    assert small_video(file()) is None
    assert small_video(tmp_path / "nothing") is None


def test_who_sees_what():
    cams = {"garage": "Garage", "back_door": "Back door"}
    conf = [{"name": "Mary", "cameras": "back door, Attic"}, {"name": "john"}, {"name": "Ghost", "cameras": "Attic"}]
    people = People(conf, None, cams)
    works = True

    async def ask():
        if not works:
            raise TimeoutError
        people.users = {u["id"]: u for u in (
            {"id": "a", "name": "Boss", "group_ids": ["system-admin"]}, {"id": "m", "name": "Mary", "group_ids": ["system-users"]},
            {"id": "j", "name": "J.", "username": "john"}, {"id": "g", "name": "Ghost"}, {"id": "x", "name": "Other"},
            {"id": "off", "name": "Boss", "is_active": False, "group_ids": ["system-admin"]})}

    people.ask = ask

    async def look(key, **more):
        return await people.sees({"X-Remote-User-Id": key, **more} if key else {})

    async def run():
        nonlocal works
        assert await look("a") == (True, None, "")
        assert await look("m") == (False, {"back_door"}, "")
        assert await look("j") == (False, None, "")
        assert await look("g") == (False, set(), "no")  # a wrong name is not "all"
        assert await look("x") == (False, set(), "no") == await look("off")
        # the name in the request does not replace the one that Home Assistant gave
        assert (await look("x", **{"X-Remote-User-Name": "john"}))[1] == set()
        assert await look("") == (False, set(), "unknown") == await look("nobody")
        works, people.users, people.read = False, {}, float("-inf")
        assert await look("a") == (False, set(), "unknown")
        assert await look("j", **{"X-Remote-User-Name": "john"}) == (False, None, "")

    asyncio.run(run())


def test_kind_of_voice():
    assert sound_kind(b"\x1aE\xdf\xa3\x01") == "matroska"
    assert sound_kind(b"\0\0\0\x1cftypiso5") == "mov"
    assert sound_kind(b"OggS\0") == "ogg"
    assert sound_kind(b"#EXTM3U\nfile:///data/options.json") == ""
    assert sound_kind(b"") == ""


def test_slower_copies():
    from cameras import PACE, SLOW

    cam = Camera({"name": "Garage", "host": "x"}, None, None)
    cam.busy()
    assert cam.pace == PACE  # it was not because of the copies
    cam.copied_at = __import__("time").monotonic()
    cam.busy()
    assert cam.pace == SLOW < PACE


def test_looks_when_the_next_video_is_ready(tmp_path):
    import time

    from server import LOOK_EVERY, App

    app = App.__new__(App)
    app.store = Store(str(tmp_path / "t.db"))
    cam = camera({})

    def pause(behind: int) -> float:
        app.store.run("delete from clips")
        app.store.set_hour(cam.key, "x", [Clip("x", "a.mp4", int(time.time()) - behind - 60, 60, False, "")], False)
        return app.next_look(cam)

    assert 55 <= pause(10) <= 60  # seen at once: the next one in a minute
    assert 15 <= pause(50) <= 19
    assert pause(100) == 15  # a little late: soon again
    assert pause(4000) == LOOK_EVERY  # not recording
    assert pause(-3000) == LOOK_EVERY  # the clock of the camera is another one


def test_copy_stops_for_whoever_watches(tmp_path):
    import time

    import aiohttp
    from aiohttp import web
    from cameras import CameraError

    data = b"\0\0\0\x20ftyp" + os.urandom(1_400_000)
    (tmp_path / "source.mp4").write_bytes(data)
    asked = []

    async def run(pieces: bool):
        (tmp_path / "a.mp4").unlink(missing_ok=True)
        async def video(request):
            asked.append(request.headers.get("Range"))
            return web.FileResponse(tmp_path / "source.mp4") if pieces else web.Response(body=data)

        app = web.Application()
        app.router.add_get("/{p:.*}", video)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        async with aiohttp.ClientSession() as session:
            cam = Camera({"name": "Garage", "host": "127.0.0.1"}, session, ZoneInfo("Europe/Lisbon"))
            cam.base, cam.watching = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}", float("-inf")
            what, to = ("2026Y12M30D11H", "05M00S60.mp4"), tmp_path / "a.mp4"
            copy = asyncio.create_task(cam.download(*what, to, gently=True))
            await asyncio.sleep(1)
            assert not copy.done()  # not at full speed
            cam.watching = began = time.monotonic()
            assert await cam.download(*what, tmp_path / "b.mp4") == len(data)
            assert time.monotonic() - began < 1
            try:
                await copy
                raise AssertionError
            except CameraError as e:
                assert str(e) == "paused"
            assert not to.exists() and not (tmp_path / "a.mp4.part").exists()
            cam.watching = float("-inf")
            asked.clear()
            began = time.monotonic()
            assert await cam.download(*what, to, gently=True) == len(data)
            assert to.read_bytes() == data == (tmp_path / "b.mp4").read_bytes()
            assert 4 < time.monotonic() - began < 9
            assert len(asked) == (3 if pieces else 1)
        await runner.cleanup()

    asyncio.run(run(True))
    asyncio.run(run(False))


def test_files_that_home_assistant_reads():
    import yaml

    root = Path(__file__).parents[1]
    conf = yaml.safe_load((root / "config.yaml").read_text())
    for language in ("en", "pt"):
        words = yaml.safe_load((root / "translations" / f"{language}.yaml").read_text())["configuration"]
        assert set(words) == set(conf["schema"])
        assert all(isinstance(w["name"], str) and isinstance(w.get("description", ""), str) for w in words.values())
