"""Cameras that do not exist, to try the app: they answer as yi-hack and as the
Dafang firmware do. The videos show the time they were recorded at.

    python3 tests/fake_cameras.py     (needs ffmpeg)

Each camera is an address of this computer, 127.0.1.1 to 127.0.1.6, port 8800.
User "root", password "fake". With FAKE_ODD=1 three of them are difficult: the clock
of the garage is one hour late and its videos have an
empty sound track, the dogs are in H.265, and the workshop has a sound
that browsers do not know. Made by AI (Claude).
"""

import asyncio
import base64
import os
import random
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from aiohttp import BasicAuth, web

ZONE = ZoneInfo(os.environ.get("TZ", "Europe/Lisbon"))
FILES = Path("/tmp/fake-cameras")
KEEP = int(os.environ.get("FAKE_HOURS", "30")) * 3600
SPEED = int(os.environ.get("FAKE_SPEED", "3000000"))  # bytes per second
CAMS = {
    "127.0.1.1": ("door", "yi", "0x355070"), "127.0.1.2": ("garage", "yi", "0x505050"),
    "127.0.1.3": ("dogs", "yi", "0x605030"), "127.0.1.4": ("workshop", "yi", "0x503050"),
    "127.0.1.5": ("garden", "yi2", "0x306030"), "127.0.1.6": ("room", "dafang", "0x603030"),
}
ODD = bool(os.environ.get("FAKE_ODD"))
# the sound track of a real Yi camera that records without sound
EMPTY = base64.b64decode(
    "AAAB4HRyYWsAAABcdGtoZAAAAAPnWszw51rM8AAAAAQAAAAAAAAAAAAAAAAAAAAAAAAAAQEAAAAAAQAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAEAAAAAAAAAA"
    "AAAAAAAAACRlZHRzAAAAHGVsc3QAAAAAAAAAAQAAAAAAAAAAAAEAAAAAAVhtZGlhAAAAIG1kaGQAAAAA51rM8OdazPAAAD6AAAAAAFXEAAAAAAAtaGRscgAAAAAAAAAA"
    "c291bgAAAAAAAAAAAAAAAFNvdW5kSGFuZGxlcgAAAAEDbWluZgAAABBzbWhkAAAAAAAAAAAAAAAkZGluZgAAABxkcmVmAAAAAAAAAAEAAAAMdXJsIAAAAAEAAADHc3Ri"
    "bAAAAGdzdHNkAAAAAAAAAAEAAABXbXA0YQAAAAAAAAABAAAAAAAAAAAAAQAQAAAAAD6AAAAAAAAzZXNkcwAAAAADgICAIgACAASAgIAUQBUAAAAAAAAAAAAAAAWAgIAC"
    "FAgGgICAAQIAAAAYc3R0cwAAAAAAAAABAAAAAAAABAAAAAAcc3RzYwAAAAAAAAABAAAAAQAAAAEAAAABAAAAFHN0c3oAAAAAAAAAAAAAAAAAAAAQc3RjbwAAAAAAAAAA")
making: dict[Path, asyncio.Lock] = {}
asked: dict[str, int] = {}


def add_empty_sound(path: Path) -> None:
    data, at = path.read_bytes(), 0
    while data[at + 4 : at + 8] != b"moov":
        at += int.from_bytes(data[at : at + 4])
    size = int.from_bytes(data[at : at + 4])
    assert at + size == len(data), "the index has to be at the end"
    path.write_bytes(data[:at] + (size + len(EMPTY)).to_bytes(4) + data[at + 4 :] + EMPTY)


def recorded(cam: str, minute: int) -> bool:
    """Without the minutes when the camera was off."""
    return random.Random(f"{cam}{minute // 1800}").random() > 0.04 and minute + 62 < time.time() and minute > time.time() - KEEP


def moved(cam: str, minute: int) -> bool:
    return random.Random(f"m{cam}{minute}").random() > 0.93


async def dirs(request: web.Request) -> web.Response:
    cam, kind, _ = CAMS[request.host.split(":")[0]]
    out = []
    for h in range(int(time.time()) // 3600 * 3600, int(time.time()) - KEEP - 3600, -3600):
        if any(recorded(cam, m) for m in range(h, h + 3600, 60)):
            local, utc = datetime.fromtimestamp(h, ZONE), datetime.fromtimestamp(h, timezone.utc)
            if ODD and cam == "garage":
                local = datetime.fromtimestamp(h - 3600, ZONE)
            name = local.strftime("%Y/%m/%d/%H") if kind == "dafang" else utc.strftime("%YY%mM%dD%HH")
            out.append(f'{{\n"datetime":"Date: {local:%Y-%m-%d} Time: {local:%H}:00",\n"dirname":"{name}"\n}}')
    return web.Response(text='{"records":[\n' + ",\n".join(out) + "\n]}\n", content_type="application/json")


def start_of(folder: str) -> int:
    n = list(map(int, re.findall(r"\d+", folder)))
    return int(datetime(*n, tzinfo=ZONE if "/" in folder else timezone.utc).timestamp())


async def files(request: web.Request) -> web.Response:
    cam, kind, _ = CAMS[request.host.split(":")[0]]
    asked[request.query["dirname"] + cam] = asked.get(request.query["dirname"] + cam, 0) + 1
    h, out = start_of(request.query["dirname"]), []
    for m in range(h + 3540, h - 1, -60):
        if recorded(cam, m):
            local = datetime.fromtimestamp(m, ZONE)
            base = local.strftime("%Y-%m-%d_%H-%M-%S") if kind == "dafang" else ("E1" if kind == "yi2" else "") + local.strftime("%MM%SS60")
            thumb = base + ".jpg" if kind != "dafang" or moved(cam, m) else ""
            out.append(f'{{\n"time":"Time: {local:%H:%M}",\n"filename":"{base}.mp4",\n"thumbfilename":"{thumb}"\n}}')
    # the real ones leave a comma at the end when a file is being written
    tail = ",\n" if kind == "yi" and out else "\n"
    return web.Response(text='{"error":"false",\n"records":[\n' + ",\n".join(out) + tail + "]}\n", content_type="application/json")


async def video(request: web.Request) -> web.StreamResponse:
    cam, kind, colour = CAMS[request.host.split(":")[0]]
    folder, file = request.match_info["path"].rsplit("/", 1)
    if (kind == "dafang") != (request.path.startswith("/alarm_record/")):
        raise web.HTTPNotFound
    h = start_of(folder)
    n = re.findall(r"\d\d", file)
    m = h + int(n[5 if kind == "dafang" else 0 if kind == "yi" else 0]) * 60 if kind != "dafang" else h + int(re.search(r"_\d\d-(\d\d)", file)[1]) * 60
    if kind == "yi2":
        m = h + int(re.match(r"E1(\d\d)M", file)[1]) * 60
    if not recorded(cam, m):
        raise web.HTTPNotFound
    if file.endswith(".jpg"):
        return web.Response(body=b"\xff\xd8\xff\xd9", content_type="image/jpeg")
    path = FILES / cam / f"{m}.mp4"
    path.parent.mkdir(parents=True, exist_ok=True)
    async with making.setdefault(path, asyncio.Lock()):
        if not path.exists():
            # as the real Yi cameras, which put the same picture in two sizes
            text = f"drawtext=text='{cam}  %{{pts\\:localtime\\:{m}\\:%H\\\\\\:%M\\\\\\:%S}}':fontsize=44:fontcolor=white:x=(w-tw)/2:y=(h-th)/2"
            p = await asyncio.create_subprocess_exec(
                "ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s=1280x720:r=10:d=60", "-f", "lavfi", "-i", "sine=f=300:d=60:r=16000",
                "-filter_complex", f"[0:v]{text},noise=alls=6:allf=t" + ("[a]" if kind == "dafang" else ",split[a][b];[b]scale=640:360[c]"),
                "-map", "[a]", *([] if kind == "dafang" else ["-map", "[c]"]), "-map", "1:a", "-c:v", "libx265" if ODD and cam == "dogs" else "libx264", "-preset", "ultrafast", "-b:v:0", "900k", "-b:v:1", "200k", "-g", "20", "-pix_fmt", "yuv420p",
                *(["-an"] if ODD and cam == "garage" else []), "-c:a", *(["pcm_alaw", "-f", "mov"] if ODD and cam == "workshop" else ["aac", "-b:a", "24k"]), str(path) + ".tmp.mp4",
                env={**os.environ, "TZ": str(ZONE)})
            if await p.wait():
                raise web.HTTPInternalServerError
            if ODD and cam == "garage":
                add_empty_sound(Path(str(path) + ".tmp.mp4"))
            Path(str(path) + ".tmp.mp4").rename(path)
    size = path.stat().st_size
    r = web.StreamResponse(headers={"Content-Type": "video/mp4"})
    first, last = 0, size - 1
    if ask := re.fullmatch(r"bytes=(\d+)-(\d*)", request.headers.get("Range", "")):
        first, last = int(ask[1]), min(int(ask[2] or last), last)
        r.set_status(206)
        r.headers["Content-Range"] = f"bytes {first}-{last}/{size}"
    r.content_length = last - first + 1
    await r.prepare(request)
    with path.open("rb") as f:
        f.seek(first)
        while chunk := f.read(min(65536, last + 1 - f.tell())):
            await r.write(chunk)
            await asyncio.sleep(len(chunk) / SPEED)
    return r


@web.middleware
async def login(request: web.Request, handler):
    if request.headers.get("Authorization") != BasicAuth("root", "fake").encode():
        raise web.HTTPUnauthorized(headers={"WWW-Authenticate": "Basic"})
    return await handler(request)


async def main() -> None:
    app = web.Application(middlewares=[login])
    said = Path(os.environ.get("FAKE_SAID", "/tmp/fake-said"))
    said.mkdir(exist_ok=True)

    async def status(request: web.Request) -> web.Response:
        cam, kind, _ = CAMS[request.host.split(":")[0]]
        return web.json_response({"name": "yi-hack", "model_suffix": "xiaomi_dafang" if kind == "dafang" else "y25ga", "ptz": "yes" if kind != "yi" else "no"})

    async def links(_request: web.Request) -> web.Response:
        # with the address missing, as some do while they start
        return web.json_response({"high_res_stream": f"rtsp://:{os.environ.get('FAKE_RTSP', '8554')}/ch0_0.h264", "high_res_snapshot": "http:///x"})

    async def ptz(request: web.Request) -> web.Response:
        await asyncio.sleep(float(request.query["time"]))
        with (said / "moves.txt").open("a") as f:
            f.write(f"{CAMS[request.host.split(':')[0]][0]} {request.query['dir']}\n")
        return web.json_response({"error": "false"})

    async def speaker(request: web.Request) -> web.Response:
        cam, _, _ = CAMS[request.host.split(":")[0]]
        if ODD and cam == "workshop":
            return web.json_response({"error": "true", "description": "Audio input is not available"})
        (said / f"{cam}.pcm").write_bytes(await request.read())
        return web.json_response({"error": "false", "description": ""})

    app.add_routes([web.get("/cgi-bin/status.json", status), web.get("/cgi-bin/links.sh", links), web.get("/cgi-bin/ptz.sh", ptz), web.post("/cgi-bin/speaker.sh", speaker),
                    web.get("/cgi-bin/eventsdir.sh", dirs), web.get("/cgi-bin/eventsfile.sh", files),
                    web.get("/record/{path:.+}", video), web.get("/alarm_record/{path:.+}", video)])
    runner = web.AppRunner(app)
    await runner.setup()
    for address in CAMS:
        await web.TCPSite(runner, address, 8800).start()
    print("cameras ready", file=sys.stderr)
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
