"""Camera Timeline: an app for Home Assistant to go back in time on yi-hack cameras.

Made by AI (Claude).
"""

import asyncio
import json
import logging
import os
import re
import shutil
import signal
import sys
import tempfile
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import aiohttp
from aiohttp import web

from cameras import Camera, CameraError, HideEmpty, Hour, clock_error, mp4_length, mp4_tracks, small_video, sound_kind
from people import People
from store import Store

DATA = Path(os.environ.get("CT_DATA", "/data"))
CACHE = Path(os.environ.get("CT_CACHE", "/tmp/camera-timeline"))
MEDIA = Path(os.environ.get("CT_MEDIA", "/media"))
CORE = os.environ.get("CT_CORE", "http://supervisor/core/api")
PORT = int(os.environ.get("CT_PORT", "8099"))
# only Home Assistant may open the page: it has already asked who it is
ALLOWED = set(os.environ.get("CT_ALLOW", "172.30.32.2").split(","))
CACHE_BYTES = 500 << 20
LOOK_EVERY = int(os.environ.get("CT_LOOK_EVERY", "60"))
READY = 8  # seconds from the end of a video until the camera has it in its list
MOST_SOUND = 15  # seconds; without a card, the Yi cameras take 16
ROOM_EVERY = int(os.environ.get("CT_ROOM_EVERY", "120"))
PAGE = Path(__file__).parent / "public"
# without Home Assistant, as in a container of its own
ALONE = os.environ.get("CT_ALONE") == "1"
if ALONE:
    import alone

log = logging.getLogger("timeline")


class App:
    def __init__(self) -> None:
        self.token, self.core = os.environ.get("SUPERVISOR_TOKEN"), CORE
        if ALONE:
            self.conf = self.read_alone()
        else:
            self.conf = json.loads((DATA / "options.json").read_text())
        try:
            self.zone = ZoneInfo(os.environ.get("TZ") or "UTC")
        except (ZoneInfoNotFoundError, ValueError):
            self.zone = ZoneInfo("UTC")
        self.store = Store(str(DATA / "timeline.db"))
        self.cams: dict[str, Camera] = {}
        self.getting: dict[int, asyncio.Task] = {}
        self.making: dict[str, asyncio.Task] = {}
        self.history: dict[tuple, tuple[float, list]] = {}
        self.disk_error = ""
        self.system_disk = False
        self.tasks: list[asyncio.Task] = []
        self.door: list = []  # who decides who comes in, without Home Assistant
        CACHE.mkdir(parents=True, exist_ok=True)
        for f in CACHE.iterdir():
            f.unlink()

    def read_alone(self) -> dict:
        try:
            conf = alone.read(DATA)
        except alone.ConfigError as e:
            log.error("%s has a problem: %s", alone.FILE, e)
            conf = {}
        home = conf.get("home_assistant") or {}
        self.token, self.core = home.get("token"), str(home.get("url") or "").rstrip("/") + "/api"
        conf.setdefault("go2rtc_url", os.environ.get("CT_GO2RTC", ""))
        conf["allow_system_disk"] = True  # everything may be on the same disk of a NAS
        return conf

    async def start(self, _app: web.Application) -> None:
        self.session = aiohttp.ClientSession()
        for conf in self.conf.get("cameras") or []:
            cam = Camera(conf, self.session, self.zone)
            if cam.key in self.cams:
                log.warning("two cameras are called %s: only the first one is used", cam.name)
                continue
            cam.shift = self.store.shift(cam.key)
            # the camera says where its live picture is
            cam.find_live = ALONE and not cam.live and bool(self.conf.get("go2rtc_url"))
            self.cams[cam.key] = cam
            self.tasks.append(asyncio.create_task(self.for_ever(self.look, cam)))
            if self.copy_to:
                self.tasks.append(asyncio.create_task(self.for_ever(self.copy, cam)))
        names = {k: c.name for k, c in self.cams.items()}
        if ALONE:
            self.door.append(alone.Login(self.conf.get("users") or [], self.store, names))
        else:
            self.people = People(self.conf.get("users"), self.session, names)
        if self.copy_to:
            self.check_disk()
            self.tasks.append(asyncio.create_task(self.for_ever(self.adopt)))
            self.tasks.append(asyncio.create_task(self.for_ever(self.make_room)))
        else:
            # the files stay where they are, and are found again if the copies come back
            self.store.run("update clips set path=null where path is not null")
            self.store.run("delete from clips where on_card=0")
        log.info("%d cameras, %s", len(self.cams), f"copies to {self.copy_to}" if self.copy_to else "no copies")

    async def stop(self, _app: web.Application) -> None:
        for t in [*self.tasks, *self.getting.values(), *self.making.values()]:
            t.cancel()
        await asyncio.gather(*self.tasks, *self.getting.values(), *self.making.values(), return_exceptions=True)
        await self.session.close()

    async def for_ever(self, what, *args) -> None:
        while True:
            try:
                pause = await what(*args)
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("unexpected error")
                pause = 60
            await asyncio.sleep(pause)

    # ---- what the cameras have ------------------------------------------------

    async def look(self, cam: Camera) -> float:
        try:
            hours = await cam.hours()
            self.store.keep_only(cam.key, {h.folder for h in hours})
            for i, hour in enumerate(sorted(hours, key=lambda h: -h.start)):
                # the newest one always: the clock of the camera may be another one
                if not i or not self.store.is_read(cam.key, hour.folder):
                    await self.read_hour(cam, hour)
                    if not i and self.check_clock(cam):
                        return 0
                    await asyncio.sleep(0.2)  # the camera has other things to do
        except CameraError as e:
            if cam.error != str(e):
                log.warning("%s: %s", cam.name, e)
            cam.error = str(e)
            if cam.error == "unreachable":
                cam.busy()
            return 60
        if time.monotonic() - cam.known_at > 6 * 3600:
            try:
                await cam.know()
            except CameraError:
                cam.known_at = time.monotonic() - 6 * 3600 + 300  # not now: it is not important
        if cam.error:
            log.info("%s: working again", cam.name)
        cam.error = ""
        return self.next_look(cam)

    def next_look(self, cam: Camera) -> float:
        """Just after the next video is ready: it is seen sooner, and the camera is not
        asked more often. A camera that is not recording is asked once a minute."""
        end = self.store.one("select max(start+length) from clips where cam=? and on_card=1", cam.key)[0] or 0
        behind = time.time() - end
        if not 0 <= behind < 180:
            return LOOK_EVERY
        return min(LOOK_EVERY, max(15, 60 + READY - behind))

    def check_clock(self, cam: Camera) -> bool:
        end = self.store.one("select max(start+length) from clips where cam=? and on_card=1", cam.key)[0] or 0
        (before, when), cam.newest = cam.newest, (end, time.monotonic())
        error = clock_error(end, before, time.monotonic() - when, time.time())
        if not error:
            return False
        cam.shift += error
        log.info("%s: its list is %+d minutes from the real time, corrected", cam.name, -error // 60)
        self.store.set_shift(cam.key, cam.shift)
        cam.newest = (0, 0.0)
        return True

    async def read_hour(self, cam: Camera, hour: Hour) -> None:
        clips = await cam.clips(hour)
        length = 86400 if hour.folder.count("/") == 2 else 3600
        self.store.set_hour(cam.key, hour.folder, clips, time.time() > hour.start + length + 300)

    # ---- the videos -----------------------------------------------------------

    async def video(self, clip: int) -> Path:
        """The file of a video, which is brought from the camera if needed."""
        row = self.store.one("select * from clips where id=?", clip)
        if row is None:
            raise CameraError("gone")
        if row["path"] and self.copy_to:
            path = self.copy_to / row["path"]
            if path.is_file():
                return path
            if self.check_disk():
                # deleted by somebody else
                self.store.run("update clips set path=null, dropped=1 where id=?", clip)
        cached = CACHE / f"{clip}.mp4"
        if cached.is_file():
            os.utime(cached)
            return cached
        cam = self.cams.get(row["cam"])
        if cam is None or not row["on_card"]:
            raise CameraError("gone")
        task = self.getting.get(clip)
        if task is None:
            task = asyncio.create_task(self.bring(cam, row, cached))
            self.getting[clip] = task
            task.add_done_callback(lambda _: self.getting.pop(clip, None))
        # two pages may want the same video: one that leaves must not stop it
        await asyncio.shield(task)
        return cached

    async def piece(self, clip: int, request: web.Request) -> web.StreamResponse | None:
        """Only the part of a video that the browser asks for, straight from the
        camera: the picture appears much sooner than after bringing it all."""
        row = self.store.one("select * from clips where id=?", clip)
        wanted = request.headers.get("Range", "")
        if row is None or row["path"] or not row["on_card"] or not re.fullmatch(r"bytes=\d{1,12}-\d{0,12}", wanted):
            return None
        cam = self.cams.get(row["cam"])
        if cam is None or clip in self.getting or (CACHE / f"{clip}.mp4").is_file() or cam.no_pieces:
            return None
        cam.watching = time.monotonic()
        try:
            async with self.session.get(
                cam.address(row["folder"], row["file"]), auth=cam.auth, headers={"Range": wanted},
                timeout=aiohttp.ClientTimeout(total=None, sock_connect=8, sock_read=20),
            ) as r:
                if r.status == 404:
                    self.store.gone(clip)
                    raise CameraError("gone")
                if r.status != 206 or "Content-Range" not in r.headers or r.content_length is None:
                    log.info("%s: does not give parts of a video, only all of it", cam.name)
                    cam.no_pieces = True
                    return None
                out = web.StreamResponse(status=206, headers={
                    "Content-Type": "video/mp4", "Accept-Ranges": "bytes", "Cache-Control": "private, max-age=3600",
                    "Content-Range": r.headers["Content-Range"], "Content-Length": str(r.content_length)})
                await out.prepare(request)
                hide = HideEmpty()
                async for chunk in r.content.iter_chunked(1 << 16):
                    for ready in hide.pass_on(chunk):
                        await out.write(ready)
                    cam.watching = time.monotonic()
                await out.write_eof(hide.rest())
                return out
        except (aiohttp.ClientError, TimeoutError, ConnectionError) as e:
            if request.transport is None or request.transport.is_closing():
                return web.Response(status=499)  # the browser has what it wanted
            raise CameraError("unreachable") from e

    async def bring(self, cam: Camera, row, to: Path) -> None:
        cam.watching = time.monotonic()
        try:
            await cam.download(row["folder"], row["file"], to)
        except CameraError as e:
            if str(e) == "gone":
                self.store.gone(row["id"])
            raise
        self.measure(row["id"], to)
        files = sorted(CACHE.glob("*.mp4"), key=lambda f: f.stat().st_mtime)
        total = sum(f.stat().st_size for f in files)
        while total > CACHE_BYTES and len(files) > 2:
            total -= files[0].stat().st_size
            files.pop(0).unlink(missing_ok=True)

    def measure(self, clip: int, path: Path) -> None:
        if length := mp4_length(path):
            self.store.run("update clips set length=? where id=?", length, clip)

    # ---- the copies on the disk -----------------------------------------------

    @property
    def copy_to(self) -> Path | None:
        name = (self.conf.get("copy_to") or "").strip().strip("/").removeprefix("media/").strip("/")
        return MEDIA / name if name and ".." not in name.split("/") else None

    def check_disk(self) -> bool:
        """The disk is there. Without this, a disk that is not connected would mean
        filling the one of Home Assistant."""
        why = ""
        root = self.copy_to
        try:
            if not root.is_dir() and self.conf.get("allow_system_disk") and self.horizon():
                root.mkdir(parents=True)  # a folder of Home Assistant, with a limit: there is no disk to wait for
            if not root.is_dir():
                why = "missing"
            else:
                self.system_disk = root.stat().st_dev == DATA.stat().st_dev
                if self.system_disk and not self.conf.get("allow_system_disk"):
                    why = "system"
        except OSError:
            why = "missing"
        if why != self.disk_error:
            log.warning("disk %s: %s", root, why or "working again")
        self.disk_error = why
        return not why

    def horizon(self) -> int:
        """The oldest time that is kept, or 0 for everything that fits."""
        limits = [n * s for n, s in ((self.conf.get("max_days"), 86400), (self.conf.get("max_hours"), 3600)) if n]
        return int(time.time() - min(limits)) if limits else 0

    def is_full(self) -> bool:
        if most := self.conf.get("max_gb"):
            if self.store.one("select coalesce(sum(size),0) from clips where path is not null")[0] > most * 1e9:
                return True
        space = shutil.disk_usage(self.copy_to)
        keep = space.total * (self.conf.get("keep_free_percent") or 10) / 100
        # Home Assistant itself stops working on a full disk
        return space.free < (max(keep, 5 << 30) if self.system_disk else keep)

    async def adopt(self) -> float:
        """The videos that are on the disk but not in the list: the app was
        installed again, or the disk comes from another Home Assistant."""
        if not self.check_disk():
            return 60
        root, known = self.copy_to, {r[0] for r in self.store.all("select path from clips where path is not null")}

        def search() -> list[tuple]:
            found = []
            for cam in self.cams:
                for f in (root / cam).glob("????-??-??/??-??-??.mp4"):
                    if (name := str(f.relative_to(root))) in known:
                        continue
                    try:
                        when = datetime.strptime(f"{f.parent.name} {f.stem}", "%Y-%m-%d %H-%M-%S").replace(tzinfo=self.zone)
                        found.append((cam, int(when.timestamp()), mp4_length(f) or 60, name, f.stat().st_size, f.with_suffix(".jpg").exists()))
                    except (ValueError, OSError):
                        continue
            return found

        found = await asyncio.to_thread(search)
        for f in found:
            self.store.adopt(*f)
        if found:
            log.info("%d videos found on the disk", len(found))
        return 86400

    async def copy(self, cam: Camera) -> float:
        if cam.copying == "none":
            return 3600
        if not self.check_disk():
            return 60
        # whoever is watching goes first
        if time.monotonic() - cam.watching < 20:
            return 5
        if cam.error == "unreachable":
            return 20  # let it recover
        row = self.store.to_copy(cam.key, self.horizon(), cam.copying == "movement")
        if row is None:
            return 20
        if self.is_full() and row["start"] < (self.store.one("select min(start) from clips where path is not null")[0] or 0):
            return 60  # it would be the first one to be deleted
        when = datetime.fromtimestamp(row["start"], self.zone)
        name = Path(cam.key, when.strftime("%Y-%m-%d"), when.strftime("%H-%M-%S") + ".mp4")
        to = self.copy_to / name
        try:
            to.parent.mkdir(parents=True, exist_ok=True)
            cached = CACHE / f"{row['id']}.mp4"
            if cached.is_file():
                await asyncio.to_thread(shutil.copyfile, cached, to)
                size = to.stat().st_size
            else:
                size = await cam.download(row["folder"], row["file"], to, gently=True)
            if row["picture"] and row["motion"]:
                await cam.download(row["folder"], row["picture"], to.with_suffix(".jpg"))
        except CameraError as e:
            if str(e) == "gone" and not to.is_file():
                self.store.gone(row["id"])
                return 0.2
            if str(e) == "paused":
                return 5
            if str(e) == "unreachable":
                cam.busy()
            if not to.is_file():
                return 60
            size = to.stat().st_size
        except OSError as e:
            log.warning("could not write to the disk: %s", e.strerror)
            await self.make_room()
            return 60
        self.store.run("update clips set path=?, size=? where id=?", str(name), size, row["id"])
        self.measure(row["id"], to)
        return 3

    async def make_room(self) -> float:
        if not self.check_disk():
            return 60
        if limit := self.horizon():
            for row in self.store.all("select id,path from clips where path is not null and start<?", limit):
                self.delete_copy(row)
        for _ in range(2000):
            if not self.is_full():
                break
            row = self.store.one("select id,path from clips where path is not null order by start limit 1")
            if row is None:
                break
            self.delete_copy(row)
            await asyncio.sleep(0)
        return ROOM_EVERY

    def delete_copy(self, row) -> None:
        path = self.copy_to / row["path"]
        path.unlink(missing_ok=True)
        path.with_suffix(".jpg").unlink(missing_ok=True)
        try:
            path.parent.rmdir()
        except OSError:
            pass
        self.store.run("update clips set path=null, dropped=1 where id=?", row["id"])
        self.store.run("delete from clips where id=? and on_card=0", row["id"])

    # ---- movement, from Home Assistant ----------------------------------------

    async def movement(self, cam: Camera, start: int, end: int) -> list[list[int]]:
        if not cam.motion_entity or not self.token:
            return []
        key = (cam.key, start)
        known = self.history.get(key)
        if known and time.monotonic() - known[0] < 60:
            return known[1]
        found: list[list[int]] = []
        try:
            async with self.session.get(
                f"{self.core}/history/period/{datetime.fromtimestamp(start, self.zone).isoformat()}",
                params={
                    "filter_entity_id": cam.motion_entity,
                    "end_time": datetime.fromtimestamp(end, self.zone).isoformat(),
                    "minimal_response": "1",
                    "no_attributes": "1",
                },
                headers={"Authorization": f"Bearer {self.token}"},
                timeout=aiohttp.ClientTimeout(total=15),
            ) as r:
                r.raise_for_status()
                since = None
                for state in ((await r.json()) or [[]])[0]:
                    at = int(datetime.fromisoformat(state["last_changed"]).timestamp())
                    if state["state"] == "on":
                        since = since or at
                    elif since:
                        found.append([max(since, start), at])
                        since = None
                if since:
                    found.append([max(since, start), min(end, int(time.time()))])
        except (aiohttp.ClientError, TimeoutError, KeyError, ValueError, TypeError) as e:
            log.warning("no movement of %s from Home Assistant: %s", cam.name, type(e).__name__)
        if len(self.history) > 200:
            self.history.clear()
        self.history[key] = (time.monotonic(), found)
        return found

    # ---- the page -------------------------------------------------------------

    def cam(self, request: web.Request) -> Camera:
        cam = self.cams.get(request.query.get("cam", ""))
        if cam is None or not self.may(request, cam.key):
            raise web.HTTPNotFound
        return cam

    @staticmethod
    def may(request: web.Request, cam: str) -> bool:
        return request["cams"] is None or cam in request["cams"]

    def clip(self, request: web.Request) -> int:
        """The video that is asked for, if this person may see its camera."""
        clip = int(request.match_info["id"])
        row = self.store.one("select cam from clips where id=?", clip)
        if row is None or not self.may(request, row["cam"]):
            raise web.HTTPNotFound
        return clip

    async def know(self, request: web.Request) -> None:
        """Who asks, and which cameras they may see."""
        if ALONE:
            return  # the door has already seen who it is
        if "*" in ALLOWED and "X-Remote-User-Id" not in request.headers:  # only for the tests
            request["admin"], request["cams"], request["why"] = True, None, ""
        else:
            request["admin"], request["cams"], request["why"] = await self.people.sees(request.headers)

    async def api_state(self, request: web.Request) -> web.Response:
        disk = None
        if self.copy_to and request["admin"]:
            disk = {"error": self.disk_error}
            if self.check_disk():
                space = shutil.disk_usage(self.copy_to)
                used = self.store.one("select coalesce(sum(size),0) from clips where path is not null")[0]
                disk = {"error": "", "total": space.total, "free": space.free, "videos": used}
        cams = []
        for c in self.cams.values():
            if not self.may(request, c.key):
                continue
            first = self.store.one("select min(start), max(start+length) from clips where cam=?", c.key)
            cams.append({"key": c.key, "name": c.name, "live": bool(c.live), "error": c.error, "small": c.small, "ptz": c.ptz, "talk": c.talk,
                         "first": first[0], "last": first[1]})
        return web.json_response({"cameras": cams, "why": request["why"], **({"name": request["name"]} if ALONE else {}), "disk": disk, "zone": str(self.zone), "now": int(time.time())})

    async def api_day(self, request: web.Request) -> web.Response:
        cam = self.cam(request)
        try:
            day = date.fromisoformat(request.query.get("date", ""))
            start = int(datetime(day.year, day.month, day.day, tzinfo=self.zone).timestamp())
            after = day + timedelta(days=1)
            end = int(datetime(after.year, after.month, after.day, tzinfo=self.zone).timestamp())
        except (ValueError, OverflowError):
            raise web.HTTPBadRequest from None
        rows = self.store.between(cam.key, start, end)
        return web.json_response({
            "start": start, "end": end,
            "clips": [[r["id"], r["start"], round(r["length"], 2), r["motion"], r["copied"]] for r in rows],
            "movement": await self.movement(cam, start, end),
        })

    async def made(self, clip: int, small: bool = False) -> Path | None:
        """The same video in a new file, with sound that all the browsers have. The
        small one takes the small picture that the camera has put in the file: there
        is nothing to convert, but not all the cameras do it."""
        path = await self.video(clip)
        to = CACHE / f"{clip}{'s' if small else 'r'}.mp4"
        if to.is_file():
            os.utime(to)
            return to
        track = "v:0"
        if small:
            row = self.store.one("select cam from clips where id=?", clip)
            track = small_video(path)
            if cam := self.cams.get(row["cam"]):
                cam.small, cam.small_at = track is not None, time.monotonic()
            if track is None:
                return None
        task = self.making.get(to.name)
        if task is None:
            task = asyncio.create_task(self.make(path, to, f"0:{track}"))
            self.making[to.name] = task
            task.add_done_callback(lambda _: self.making.pop(to.name, None))
        await asyncio.shield(task)
        return to

    async def make(self, path: Path, to: Path, track: str) -> None:
        part = to.with_suffix(".part")
        p = await asyncio.create_subprocess_exec(
            "ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(path), "-map", track, "-map", "0:a:0?", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "32k", "-movflags", "+faststart", "-f", "mp4", str(part),
            stdin=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE)
        try:
            _, said = await asyncio.wait_for(p.communicate(), 60)
        except TimeoutError:
            said = b"too slow"
        finally:
            if p.returncode is None:
                p.kill()
        if p.returncode or not part.is_file():
            part.unlink(missing_ok=True)
            log.warning("video %s could not be repaired: %s", to.stem, " / ".join(said.decode(errors="replace").splitlines()[:3])[:400])
            raise CameraError("damaged")
        part.replace(to)

    async def api_why(self, request: web.Request) -> web.Response:
        """A browser could not play it: say what it is, here and in the log."""
        clip = self.clip(request)
        row = self.store.one("select cam,file from clips where id=?", clip)
        try:
            path = await self.video(clip)
        except CameraError as e:
            return web.json_response({"error": str(e)})
        tracks = mp4_tracks(path)
        said = re.sub(r"[^ -~]", "", request.query.get("said", ""))[:150]
        log.warning("%s: a browser did not play %s (%s, %d KB): %s", row["cam"], row["file"], tracks, path.stat().st_size >> 10, said)
        return web.json_response({"error": "", "tracks": tracks})

    def may_be_small(self, clip: int) -> bool:
        """Without this, the videos of a camera that has only one picture would come
        whole to the app before each one plays."""
        cam = self.cams.get(self.store.one("select cam from clips where id=?", clip)["cam"])
        return cam is None or cam.small is not False or time.monotonic() - cam.small_at > 3600

    async def api_clip(self, request: web.Request) -> web.StreamResponse:
        clip = self.clip(request)
        try:
            new = None
            if "small" in request.query and self.may_be_small(clip):
                new = await self.made(clip, small=True)
            elif "repaired" in request.query:
                new = await self.made(clip)
            if new:
                return web.FileResponse(new, headers={"Content-Type": "video/mp4", "Cache-Control": "private, max-age=3600"})
            if "download" not in request.query and (piece := await self.piece(clip, request)):
                return piece
            path = await self.video(clip)
        except CameraError as e:
            status = 404 if str(e) == "gone" else 502
            return web.json_response({"error": str(e)}, status=status)
        headers = {"Content-Type": "video/mp4", "Cache-Control": "private, max-age=3600"}
        if "download" in request.query:
            row = self.store.one("select cam,start from clips where id=?", clip)
            when = datetime.fromtimestamp(row["start"], self.zone).strftime("%Y-%m-%d_%H-%M-%S")
            headers["Content-Disposition"] = f'attachment; filename="{row["cam"]}_{when}.mp4"'
        return web.FileResponse(path, headers=headers)

    async def api_move(self, request: web.Request) -> web.Response:
        cam, where = self.cam(request), request.query.get("dir")
        if not cam.ptz or where not in ("up", "down", "left", "right"):
            raise web.HTTPBadRequest
        try:
            await cam.move(where)
        except CameraError as e:
            log.warning("%s: could not be moved: %s", cam.name, e)
            return web.json_response({"error": str(e)})
        return web.json_response({"error": ""})

    async def api_talk(self, request: web.Request) -> web.Response:
        """Plays on the camera what somebody has said to the browser."""
        cam = self.cam(request)
        said = await request.read()
        if cam.speaking.locked() or time.monotonic() < cam.quiet_at:
            return web.json_response({"error": "busy"})
        async with cam.speaking:
            try:
                sound = await self.sound(said, cam.rate)
                await cam.speak(sound)
            except CameraError as e:
                log.warning("%s: could not play the voice: %s", cam.name, e)
                return web.json_response({"error": str(e)})
            # most cameras answer when they begin to play
            length = len(sound) / 2 / cam.rate
            cam.quiet_at = time.monotonic() + length + 0.5
        return web.json_response({"error": "", "seconds": round(length, 1)})

    async def sound(self, said: bytes, rate: int) -> bytes:
        kind = sound_kind(said)
        if not kind:
            raise CameraError("voice")
        with tempfile.NamedTemporaryFile(dir=CACHE, prefix="voice-") as f:
            f.write(said)
            f.flush()
            p = await asyncio.create_subprocess_exec(
                "ffmpeg", "-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe", "-f", kind, "-i", f.name, "-t", str(MOST_SOUND),
                "-vn", "-af", "highpass=f=120,dynaudnorm=f=250:g=5:p=0.9,adelay=200,apad=pad_dur=0.3", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-",
                stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            try:
                sound, trouble = await asyncio.wait_for(p.communicate(), 20)
            except TimeoutError:
                raise CameraError("voice") from None
            finally:
                if p.returncode is None:
                    p.kill()
        if p.returncode or len(sound) < rate:
            log.warning("the voice could not be converted: %s", " / ".join(trouble.decode(errors="replace").splitlines()[:3])[:300])
            raise CameraError("voice")
        return sound

    async def streams(self, base: str, auth: aiohttp.BasicAuth | None) -> str:
        """The names that go2rtc has. Only the names: the rest has passwords."""
        try:
            async with self.session.get(base + "/api/streams", auth=auth, timeout=aiohttp.ClientTimeout(total=5)) as r:
                return ", ".join(sorted(await r.json(content_type=None))) if r.status == 200 else ""
        except (aiohttp.ClientError, TimeoutError, ValueError, TypeError):
            return ""

    async def api_live(self, request: web.Request) -> web.WebSocketResponse:
        """Live picture, from go2rtc. Only the streams of the configuration."""
        cam = self.cam(request)
        base = (self.conf.get("go2rtc_url") or "").rstrip("/")
        if not cam.live or not base:
            raise web.HTTPNotFound
        field = "live_small" if "small" in request.query and cam.live_small else "live"
        stream = getattr(cam, field)
        auth = None
        if self.conf.get("go2rtc_username"):
            auth = aiohttp.BasicAuth(self.conf["go2rtc_username"], self.conf.get("go2rtc_password") or "", "utf-8")
        page = web.WebSocketResponse(heartbeat=30)
        await page.prepare(request)
        try:
            # an address instead of a name: go2rtc opens it under the name of the camera
            source = {"src": stream, "name": f"camera_timeline_{cam.key}{'_small' if field != 'live' else ''}"} if stream.startswith("rtsp://") else {"src": stream}
            async with self.session.ws_connect(
                base + "/api/ws", params=source, auth=auth, max_msg_size=0, timeout=aiohttp.ClientWSTimeout(ws_close=3)
            ) as rtc:
                async def pass_on(a, b) -> None:
                    async for m in a:
                        if m.type is aiohttp.WSMsgType.TEXT:
                            if a is rtc and '"error"' in m.data:
                                log.warning("%s: go2rtc says: %s", cam.name, re.sub(r"//[^/@\s]*@", "//", m.data)[:300])
                                if "stream not found" in m.data and request["admin"] and (names := await self.streams(base, auth)):
                                    log.warning("%s: go2rtc has no \"%s\"; it has: %s", cam.name, stream, names)
                                    await b.send_json({"type": "error", "value": "name", "live": stream, "field": field, "names": names})
                                    continue
                            await b.send_str(m.data)
                        elif m.type is aiohttp.WSMsgType.BINARY:
                            await b.send_bytes(m.data)

                both = [asyncio.create_task(pass_on(page, rtc)), asyncio.create_task(pass_on(rtc, page))]
                await asyncio.wait(both, return_when=asyncio.FIRST_COMPLETED)
                for t in both:
                    t.cancel()
                await asyncio.gather(*both, return_exceptions=True)
        except (aiohttp.ClientError, TimeoutError, ConnectionError) as e:
            login = getattr(e, "status", 0) == 401
            log.warning("no live picture of %s: %s", cam.name, "go2rtc refused the user name or the password (go2rtc_username, go2rtc_password)"
                        if login else f"{type(e).__name__} {getattr(e, 'status', '')}")
            if not page.closed:
                await page.send_json({"type": "error", "value": "login" if login else "go2rtc"})
        await page.close()
        return page


@web.middleware
async def guard(request: web.Request, handler):
    if not ALONE and "*" not in ALLOWED and request.remote not in ALLOWED:
        raise web.HTTPForbidden
    response = await handler(request)
    if not response.prepared:
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Cache-Control", "no-cache")
        response.headers.setdefault(
            "Content-Security-Policy", "default-src 'self'; media-src 'self' blob:; img-src 'self' data:; object-src 'none'")
    return response


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)
    app = App()

    @web.middleware
    async def person(request: web.Request, handler):
        if request.path.startswith("/api/"):
            await app.know(request)
        return await handler(request)

    between = [guard, person]
    if ALONE:
        @web.middleware
        async def door(request: web.Request, handler):
            return await app.door[0].door(request, handler)

        between = [guard, door]
    site = web.Application(middlewares=between, client_max_size=4 << 20)
    site.on_startup.append(app.start)
    site.on_cleanup.append(app.stop)

    async def index(_request: web.Request) -> web.FileResponse:
        return web.FileResponse(PAGE / "index.html")

    site.add_routes([
        web.get("/", index),
        web.get("/api/state", app.api_state),
        web.get("/api/day", app.api_day),
        web.get(r"/api/clip/{id:\d{1,15}}.mp4", app.api_clip),
        web.get(r"/api/why/{id:\d{1,15}}", app.api_why),
        web.get("/api/live", app.api_live),
        web.post("/api/move", app.api_move),
        web.post("/api/talk", app.api_talk),
        web.static("/static", PAGE),
    ])
    if not ALONE:
        web.run_app(site, port=PORT, print=None)
        return
    site.add_routes([
        web.get("/login", lambda r: app.door[0].page(r)),
        web.post("/login", lambda r: app.door[0].enter(r)),
        web.post("/leave", lambda r: app.door[0].leave(r)),
    ])
    changed = []

    def again() -> None:
        changed.append(True)
        signal.raise_signal(signal.SIGTERM)

    async def look(_app: web.Application) -> None:
        app.tasks.append(asyncio.create_task(alone.watch(DATA, again)))

    site.on_startup.append(look)
    web.run_app(site, port=PORT, print=None, shutdown_timeout=3)
    if changed:
        os.execv(sys.executable, [sys.executable, "-m", "server"])


if __name__ == "__main__":
    main()
