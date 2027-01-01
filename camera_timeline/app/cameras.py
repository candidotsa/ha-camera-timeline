"""Talks to the cameras: what is on the card, and the videos themselves.

Made by AI (Claude).
"""

import asyncio
import json
import logging
import os
import re
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

import aiohttp

HOUR = re.compile(r"Date: *(\d{4})-(\d\d)-(\d\d) +Time: *(\d\d)")
# 05M00S60.mp4: minute, second and length; some models put two letters before
YI_FILE = re.compile(r"^(?:[A-Za-z0-9]{2})?(\d\d)M(\d\d)S(\d\d)\.mp4$")
# 2026-12-30_11-05-00.mp4 (Dafang)
DAFANG_FILE = re.compile(r"^\d{4}-\d\d-\d\d_(\d\d)-(\d\d)-(\d\d)\.mp4$")
SAFE_DIR = re.compile(r"^(\d{4}Y\d\dM\d\dD\d\dH|\d{4}/\d\d/\d\d(/\d\d)?)$")
SAFE_FILE = re.compile(r"^[A-Za-z0-9_-]+\.(mp4|jpg)$")


class CameraError(Exception):
    """The camera did not give what was asked."""


@dataclass
class Hour:
    folder: str
    start: int


@dataclass
class Clip:
    folder: str
    file: str
    start: int
    length: float
    motion: bool
    picture: str


PACE, SLOW = (int(n) for n in os.environ.get("CT_PACE", "200000,125000").split(","))
PIECE = 512 << 10
log = logging.getLogger("timeline")


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "camera"


def loads(text: str) -> dict:
    """The cameras write JSON by hand, and leave a comma at the end now and then."""
    return json.loads(re.sub(r",(\s*[\]}])", r"\1", text))


class Camera:
    def __init__(self, conf: dict, session: aiohttp.ClientSession, zone: ZoneInfo) -> None:
        self.name = conf["name"]
        self.key = slug(self.name)
        self.live = conf.get("live") or ""
        self.live_small = conf.get("live_small") or ""
        self.find_live = False
        # whether its videos have a small picture too; None is not known yet
        self.small: bool | None = None
        self.small_at = 0.0
        # what the camera can do, from its status page
        self.known_at = float("-inf")
        self.ptz = self.talk = False
        self.rate = 16000
        self.speaking = asyncio.Lock()
        self.quiet_at = 0.0
        self.copying = conf.get("copy") or "all"
        self.copied_at = self.slow_until = float("-inf")
        self.motion_entity = conf.get("motion_entity") or ""
        host = conf["host"].strip().removeprefix("http://").rstrip("/")
        self.base = f"http://{host}:{conf.get('port') or 80}"
        self.auth = None
        if conf.get("username") or conf.get("password"):
            self.auth = aiohttp.BasicAuth(conf.get("username") or "", conf.get("password") or "")
        self.session = session
        self.zone = zone
        self.error = ""
        # these cameras are slow: one list, or two videos, at a time
        self.lists = asyncio.Lock()
        self.videos = asyncio.Semaphore(2)
        self.watching = 0.0
        self.no_pieces = False
        # seconds between the hours in the list of the camera and the real ones
        self.shift = 0
        self.newest = (0, 0.0)

    async def _json(self, path: str) -> dict:
        async with self.lists:
            try:
                async with self.session.get(
                    self.base + path, auth=self.auth, timeout=aiohttp.ClientTimeout(total=60, sock_connect=8)
                ) as r:
                    if r.status in (401, 403):
                        raise CameraError("password")
                    if r.status != 200:
                        raise CameraError(f"HTTP {r.status}")
                    data = loads(await r.text(errors="replace"))
            except (aiohttp.ClientError, TimeoutError) as e:
                raise CameraError("unreachable") from e
            except ValueError as e:
                raise CameraError("answer") from e
        if not isinstance(data, dict) or not isinstance(data.get("records"), list):
            raise CameraError("answer")
        return data

    async def _ask(self, path: str, data: bytes | None = None, wait: float = 15) -> dict:
        try:
            async with self.session.request(
                "GET" if data is None else "POST", self.base + path, data=data, auth=self.auth,
                timeout=aiohttp.ClientTimeout(total=wait, sock_connect=8),
            ) as r:
                if r.status == 401:
                    raise CameraError("password")
                said = loads(await r.text(errors="replace"))
        except (aiohttp.ClientError, TimeoutError) as e:
            raise CameraError("unreachable") from e
        except ValueError as e:
            raise CameraError("answer") from e
        if not isinstance(said, dict):
            raise CameraError("answer")
        return said

    async def know(self) -> None:
        said = await self._ask("/cgi-bin/status.json", wait=30)
        self.ptz = said.get("ptz") == "yes"
        self.talk = True
        # the Dafang plays 8000 samples per second, and the Yi cameras 16000
        self.rate = 8000 if "dafang" in str(said.get("model_suffix")).lower() else 16000
        if self.find_live:
            await self.links()
        self.known_at = time.monotonic()

    async def links(self) -> None:
        """Where the camera says that its live picture is."""
        said = await self._ask("/cgi-bin/links.sh", wait=30)
        host, login = self.base.removeprefix("http://").rsplit(":", 1)[0], ""
        if self.auth:
            login = f"{quote(self.auth.login, safe='')}:{quote(self.auth.password, safe='')}@"
        for name, field in (("live", "high_res_stream"), ("live_small", "low_res_stream")):
            # the address in it may be missing, or another one
            m = re.fullmatch(r"rtsp://[^/:]*(:\d{1,5})?(/[\w./-]+)", str(said.get(field, "")))
            setattr(self, name, f"rtsp://{login}{host}{m[1] or ''}{m[2]}" if m else "")
        if not self.live:
            self.live, self.live_small = self.live_small, ""  # it only gives the small one

    async def move(self, where: str) -> None:
        said = await self._ask(f"/cgi-bin/ptz.sh?dir={where}&time=0.3")
        if said.get("error") == "true":
            raise CameraError("move")

    async def speak(self, sound: bytes) -> None:
        """Plays sound: 16 bit, one channel, with the rate of the camera."""
        path, before = "/cgi-bin/speaker.sh", b""
        if self.rate == 16000:
            # the script of the Yi cameras takes the first line for the start of a
            # form and cuts it, unless it is empty; the two bytes are one sample
            path, before = path + "?vol=1", b"\n\0"
        said = await self._ask(path, before + sound, wait=60)
        if said.get("error") == "true":
            why = str(said.get("description", ""))
            raise CameraError("busy" if "busy" in why else "speaker")

    async def hours(self) -> list[Hour]:
        found = []
        for r in (await self._json("/cgi-bin/eventsdir.sh"))["records"]:
            when = HOUR.search(str(r.get("datetime", "")))
            folder = str(r.get("dirname", ""))
            if when and SAFE_DIR.match(folder):
                y, mo, d, h = map(int, when.groups())
                try:
                    found.append(Hour(folder, int(datetime(y, mo, d, h, tzinfo=self.zone).timestamp()) + self.shift))
                except ValueError:
                    continue
        return found

    async def clips(self, hour: Hour) -> list[Clip]:
        found = []
        for r in (await self._json(f"/cgi-bin/eventsfile.sh?dirname={hour.folder}"))["records"]:
            file, picture = str(r.get("filename", "")), str(r.get("thumbfilename", ""))
            if not SAFE_FILE.match(picture):
                picture = ""
            if m := YI_FILE.match(file):
                minute, second, length = map(int, m.groups())
                # the Yi cameras have pictures of all the videos
                found.append(Clip(hour.folder, file, hour.start + minute * 60 + second, length or 60, False, picture))
            elif m := DAFANG_FILE.match(file):
                h, minute, second = map(int, m.groups())
                start = hour.start + minute * 60 + second
                # a folder of the whole day
                if hour.folder.count("/") == 2:
                    start += h * 3600
                found.append(Clip(hour.folder, file, start, 60, bool(picture), picture))
        return sorted(found, key=lambda c: c.start)

    def address(self, folder: str, file: str) -> str:
        if not SAFE_DIR.match(folder) or not SAFE_FILE.match(file):
            raise CameraError("answer")
        return f"{self.base}/{'alarm_record' if '/' in folder else 'record'}/{folder}/{file}"

    @property
    def pace(self) -> int:
        """Bytes per second for the copies. A minute of video has about 6 MB, so even
        the slow one keeps up with the camera. At full speed some cameras are too
        busy to answer anything else."""
        return SLOW if time.monotonic() < self.slow_until else PACE

    def busy(self) -> None:
        """The camera has stopped answering, perhaps because of the copies."""
        if time.monotonic() - self.copied_at < 180:
            if time.monotonic() >= self.slow_until:
                log.info("%s: slower copies for an hour", self.name)
            self.slow_until = time.monotonic() + 3600

    async def rest(self, seconds: float) -> None:
        """Between two pieces of a copy, unless somebody wants to see this camera."""
        end = time.monotonic() + seconds
        while True:
            self.copied_at = time.monotonic()
            if self.copied_at - self.watching < 5:
                raise CameraError("paused")
            if self.copied_at >= end:
                return
            await asyncio.sleep(min(0.25, end - self.copied_at))

    async def download(self, folder: str, file: str, to: Path, gently: bool = False) -> int:
        """The whole file, or nothing. Gently: a piece at a time, with a rest longer than
        the time that the camera needed for it, and only while nobody watches."""
        address = self.address(folder, file)
        part = to.with_name(to.name + ".part")
        size, total, hide = 0, None, HideEmpty()
        async with self.videos:
            try:
                with part.open("wb") as f:
                    while total is None or size < total:
                        began, before = time.monotonic(), size
                        async with self.session.get(
                            address, auth=self.auth, headers={"Range": f"bytes={size}-{size + PIECE - 1}"} if gently else {},
                            timeout=aiohttp.ClientTimeout(total=300, sock_connect=8, sock_read=20),
                        ) as r:
                            if r.status == 404:
                                raise CameraError("gone")
                            whole = re.fullmatch(r"bytes (\d+)-\d+/(\d+)", r.headers.get("Content-Range", ""))
                            if r.status == 206 and whole and int(whole[1]) == size and total in (None, int(whole[2])):
                                total = int(whole[2])
                            elif r.status == 200 and not size:
                                total = r.content_length or 0  # it gives only all of it
                            else:
                                raise CameraError(f"HTTP {r.status}")
                            async for chunk in r.content.iter_chunked(1 << 16):
                                if not size and file.endswith(".mp4") and chunk[4:8] != b"ftyp":
                                    raise CameraError("answer")
                                size += len(chunk)
                                for ready in hide.pass_on(chunk):
                                    f.write(ready)
                                if gently:
                                    # only a camera that does not give pieces goes on for longer
                                    late = began + (size - before) / self.pace - time.monotonic()
                                    await self.rest(late if size - before > PIECE else 0)
                            if size == before or (total and size > total):
                                raise CameraError("incomplete")
                        if not total:
                            break
                        if gently and size < total:
                            took = time.monotonic() - began
                            await self.rest(max(took * 1.5, (size - before) / self.pace - took))
                    f.write(hide.rest())
                part.replace(to)
                return size
            except (aiohttp.ClientError, TimeoutError) as e:
                raise CameraError("unreachable") from e
            finally:
                part.unlink(missing_ok=True)


class HideEmpty:
    """A camera that records without sound can leave a sound track with nothing in
    it, and then neither the browsers nor ffmpeg open the video. This renames that
    track to "free", which players skip; nothing else changes, nor does the size."""

    MOST = 4096  # an empty track has about 500 bytes

    def __init__(self) -> None:
        self.held = bytearray()

    def pass_on(self, chunk: bytes) -> list[bytes]:
        self.held += chunk
        self.hide()
        if len(self.held) <= self.MOST:
            return []
        ready = bytes(self.held[: -self.MOST])
        del self.held[: -self.MOST]
        return [ready]

    def rest(self) -> bytes:
        self.hide()
        return bytes(self.held)

    def hide(self) -> None:
        at = -1
        while (at := self.held.find(b"trak", at + 1)) >= 0:
            size = int.from_bytes(self.held[max(0, at - 4) : at])
            track = self.held[at - 4 : at - 4 + size]
            if at < 4 or not 200 < size <= self.MOST or len(track) != size or track[12:16] != b"tkhd" or b"soun" not in track:
                continue
            sizes = track.find(b"stsz")
            if sizes > 0 and track[sizes + 4 : sizes + 16] == bytes(12):
                self.held[at : at + 4] = b"free"


def clock_error(end: int, before: int, waited: float, now: float) -> int:
    """How much to add to the times of a camera.

    A video that has just appeared ended a moment ago. If its time says one hour
    ago, or one hour from now, the time zone of the camera is another one."""
    if not before or end <= before or waited > 200:
        return 0
    behind = now - end
    error = round(behind / 1800) * 1800
    return error if -60 < behind - error < 400 and abs(error) <= 14 * 3600 else 0


def mp4_tracks(path: Path) -> str:
    """What is inside, to explain why a browser does not play it: "hvc1 mp4a"."""
    try:
        with path.open("rb") as f:
            data = f.read(64)
            at = 0
            end = path.stat().st_size
            while at + 8 <= end:
                f.seek(at)
                head = f.read(8)
                size = int.from_bytes(head[:4])
                if head[4:8] == b"moov":
                    data = f.read(min(size, 8 << 20))
                    found = [data[m.end() + 12 : m.end() + 16].decode("ascii", "replace") for m in re.finditer(b"stsd", data)]
                    return " ".join(found) or "no tracks"
                if size < 8:
                    break
                at += size
    except OSError:
        pass
    return "no index"


def sound_kind(data: bytes) -> str:
    """What a browser has recorded, as ffmpeg calls it, or nothing."""
    if data[:4] == b"\x1aE\xdf\xa3":
        return "matroska"
    if data[4:8] == b"ftyp":
        return "mov"
    return "ogg" if data[:4] == b"OggS" else ""


def boxes(data: bytes, at: int, end: int):
    """The boxes of an MP4 between two places: kind, start and end of the content."""
    while at + 8 <= end:
        size = int.from_bytes(data[at : at + 4])
        if size < 8 or at + size > end:
            return
        yield data[at + 4 : at + 8], at + 8, at + size
        at += size


def small_video(path: Path) -> int | None:
    """Yi cameras put the same picture in the file in more than one size: the number
    of the track that is smaller than the main one, if there is one."""
    try:
        with path.open("rb") as f:
            at, end = 0, path.stat().st_size
            while True:
                f.seek(at)
                head = f.read(8)
                size = int.from_bytes(head[:4])
                if size < 8 or at + size > end:
                    return None
                if head[4:8] == b"moov":
                    data = f.read(min(size - 8, 8 << 20))
                    break
                at += size
    except OSError:
        return None
    videos = []  # track, height, pictures
    tracks = [(a, b) for kind, a, b in boxes(data, 0, len(data)) if kind == b"trak"]
    for number, (a, b) in enumerate(tracks):
        track = data[a:b]
        stsd, stsz = track.find(b"stsd"), track.find(b"stsz")
        if b"vide" not in track or stsd < 0 or stsz < 0:
            continue
        videos.append((number, int.from_bytes(track[stsd + 46 : stsd + 48]), int.from_bytes(track[stsz + 12 : stsz + 16])))
    if not videos:
        return None
    _, height, pictures = videos[0]
    small = [v for v in videos[1:] if 0 < v[1] < height and v[2] > 1]
    if not small:
        return None
    # one may have fewer pictures per second: the complete one is better
    return max(small, key=lambda v: (v[2] > pictures * 0.8, v[2], -v[1]))[0]


def mp4_length(path: Path) -> float | None:
    """Seconds of video, from the index of the file."""
    try:
        with path.open("rb") as f:
            end = path.stat().st_size
            at = 0
            while at + 8 <= end:
                f.seek(at)
                head = f.read(16)
                size, kind = int.from_bytes(head[:4]), head[4:8]
                if size == 1:
                    size = int.from_bytes(head[8:16])
                elif size == 0:
                    size = end - at
                if size < 8:
                    return None
                if kind == b"moov":
                    f.seek(at + 8)
                    box = f.read(40)
                    if box[4:8] != b"mvhd":
                        return None
                    if box[8] == 1:
                        scale, units = int.from_bytes(box[28:32]), int.from_bytes(box[32:40])
                    else:
                        scale, units = int.from_bytes(box[20:24]), int.from_bytes(box[24:28])
                    return units / scale if scale and 0 < units / scale < 7200 else None
                at += size
    except OSError:
        pass
    return None
