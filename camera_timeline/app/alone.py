"""Running without Home Assistant: the configuration file, and who may come in.

Made by AI (Claude).
"""

import asyncio
import hashlib
import hmac
import logging
import re
import secrets
import time
from pathlib import Path

import yaml
from aiohttp import web

FILE = "config.yaml"
COOKIE = "camera_timeline"
DAYS = 90
SHORTEST = 8
NOT_THESE = {"choose a password", "escolhe uma palavra-passe"}  # the ones of the examples
EXAMPLE = Path(__file__).parent / "example.yaml"
PAGE = Path(__file__).parent / "public"
OPEN = {"/login", "/static/style.css", "/static/login.js"}
log = logging.getLogger("timeline")


class ConfigError(Exception):
    """What is wrong in the file, for whoever writes it."""


def one_line(e: Exception) -> str:
    """Where the problem is, without the line itself: it may be a password."""
    at = getattr(e, "problem_mark", None)
    return (f"line {at.line + 1}: " if at else "") + str(getattr(e, "problem", None) or type(e).__name__)


def read(data: Path) -> dict:
    """The configuration, in the same form that Home Assistant gives it."""
    file = data / FILE
    if not file.exists():
        file.write_bytes(EXAMPLE.read_bytes())  # the folder decides who may read it, as a NAS expects
        log.info("an example of the configuration was written to %s: fill it in", FILE)
    try:
        conf = yaml.safe_load(file.read_text(encoding="utf-8-sig"))
    except (yaml.YAMLError, UnicodeDecodeError) as e:
        raise ConfigError(one_line(e)) from None
    if conf is None:
        conf = {}
    if not isinstance(conf, dict):
        raise ConfigError("it has to be a list of options, such as in the example")
    for name, needed in (("cameras", ("name", "host")), ("users", ("name", "password"))):
        rows = conf[name] = conf.get(name) or []
        if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            raise ConfigError(f"{name}: each one starts with a dash, such as in the example")
        for i, row in enumerate(rows, 1):
            for field in needed:
                if row.get(field) in (None, ""):
                    raise ConfigError(f"{name}, number {i}: {field} is missing")
            # a name or a password with only digits is text too
            for field in ("name", "host", "username", "password", "live", "live_small", "motion_entity"):
                if row.get(field) is not None:
                    row[field] = str(row[field])
            if isinstance(row.get("cameras"), list):
                row["cameras"] = ", ".join(map(str, row["cameras"]))
            if name == "cameras" and not str(row.get("port") or 80).isdigit():
                raise ConfigError(f"cameras, number {i}: the port is a number")
            if name == "cameras" and row.get("copy") not in (None, "all", "movement", "none"):
                raise ConfigError(f"cameras, number {i}: copy is all, movement or none")
    for name in ("keep_free_percent", "max_days", "max_hours", "max_gb"):
        if conf.get(name) is not None and (type(conf[name]) is not int or conf[name] < 0):
            raise ConfigError(f"{name}: it has to be a whole number")
    if not isinstance(conf.get("home_assistant") or {}, dict):
        raise ConfigError("home_assistant: it has a url and a token")
    return conf


class Login:
    """Names and passwords of the configuration, and a cookie for each browser."""

    def __init__(self, users: list[dict], store, cams: dict[str, str]) -> None:
        from people import People

        self.store = store
        store.run("create table if not exists sessions (token text primary key, name text not null, proof text not null, seen integer not null)")
        self.users: dict[str, str] = {}
        good = []
        for u in users:
            name, password = u["name"].strip(), u["password"]
            if len(password) < SHORTEST or password in NOT_THESE:
                log.error("the user %s cannot come in: choose a password with at least %d characters", name, SHORTEST)
            elif name.casefold() in self.users:
                log.error("two users are called %s: only the first one is used", name)
            else:
                self.users[name.casefold()] = password
                good.append(u)
        if not good:
            log.error("nobody can come in yet: add yourself to the users, in %s", FILE)
        self.names = {u["name"].strip().casefold(): u["name"].strip() for u in good}
        # the same rules as in Home Assistant: without cameras, all of them
        self.given = {name.strip().casefold(): cams for name, cams in People(good, None, cams).given}
        self.failed: dict[str, tuple[int, float]] = {}
        self.turn = asyncio.Lock()
        store.run("delete from sessions where seen<?", int(time.time()) - DAYS * 86400)

    @staticmethod
    def mark(*what: str) -> str:
        return hashlib.sha256("\0".join(what).encode()).hexdigest()

    def who(self, request: web.Request) -> str:
        """The name of whoever has a good cookie, or nothing."""
        token = request.cookies.get(COOKIE, "")
        if not re.fullmatch(r"[\w-]{43}", token):
            return ""
        row = self.store.one("select name,proof,seen from sessions where token=?", self.mark(token))
        # another password, or a user that is no longer there, ends the session
        if row is None or row["name"] not in self.users or not hmac.compare_digest(row["proof"], self.mark(token, self.users[row["name"]])):
            return ""
        now = int(time.time())
        if row["seen"] < now - DAYS * 86400:
            return ""
        if row["seen"] < now - 3600:
            self.store.run("update sessions set seen=? where token=?", now, self.mark(token))
        return row["name"]

    def sees(self, name: str) -> tuple[bool, set[str] | None, str]:
        """Is an administrator, the cameras (None is all), and why there are none."""
        cams = self.given.get(name, set())
        return cams is None, cams, "" if cams is None or cams else "no"

    def wait(self, where: str) -> float:
        """Seconds until this address may try again."""
        times, last = self.failed.get(where, (0, 0.0))
        return max(0.0, last + min(300, 2 ** (times - 3)) - time.monotonic()) if times > 3 else 0.0

    async def enter(self, request: web.Request) -> web.Response:
        said = await request.post()
        name, password = str(said.get("name", "")).strip().casefold()[:100], str(said.get("password", ""))[:200]
        where = request.remote or ""
        async with self.turn:  # many at the same time do not count as one
            if (wait := self.wait(where)) > 0:
                return web.json_response({"error": "wait", "seconds": int(wait) + 1}, status=429)
            right = hmac.compare_digest(self.mark(password), self.mark(self.users.get(name, secrets.token_hex())))
            if not right:
                if len(self.failed) > 1000:
                    self.failed.clear()
                self.failed[where] = (self.failed.get(where, (0, 0.0))[0] + 1, time.monotonic())
                log.warning("somebody at %s could not come in: wrong name or password", where)
                await asyncio.sleep(0.5)
                return web.json_response({"error": "nobody" if not self.users else "wrong"}, status=403)
            self.failed.pop(where, None)
        token = secrets.token_urlsafe(32)
        self.store.run("insert into sessions values (?,?,?,?)", self.mark(token), name, self.mark(token, password), int(time.time()))
        out = web.json_response({"error": ""})
        out.set_cookie(COOKIE, token, max_age=DAYS * 86400, httponly=True, samesite="Strict",
                       secure=request.headers.get("X-Forwarded-Proto", request.scheme) == "https")
        return out

    async def leave(self, request: web.Request) -> web.Response:
        self.store.run("delete from sessions where token=?", self.mark(request.cookies.get(COOKIE, "")))
        out = web.json_response({"error": ""})
        out.del_cookie(COOKIE)
        return out

    async def page(self, _request: web.Request) -> web.FileResponse:
        return web.FileResponse(PAGE / "login.html")

    @web.middleware
    async def door(self, request: web.Request, handler):
        # another site may not use the cookie of this one
        if request.headers.get("Sec-Fetch-Site") == "cross-site" and (request.method != "GET" or request.path.startswith("/api/")):
            raise web.HTTPForbidden
        if request.path in OPEN:
            return await handler(request)
        name = self.who(request)
        if not name:
            if request.path == "/":
                raise web.HTTPFound("login")
            return web.json_response({"error": "login"}, status=401)
        request["name"] = self.names[name]
        request["admin"], request["cams"], request["why"] = self.sees(name)
        return await handler(request)


async def watch(data: Path, again) -> None:
    """When the file changes, and is good, the app starts again with it."""
    file = data / FILE

    def state() -> tuple:
        try:
            s = file.stat()
            return s.st_mtime_ns, s.st_size
        except OSError:
            return ()

    seen = state()
    while True:
        await asyncio.sleep(3)
        now = state()
        if now == seen or not now:
            continue
        await asyncio.sleep(1)
        if state() != now:
            continue  # it is still being written
        seen = now
        try:
            read(data)
        except (ConfigError, OSError) as e:
            log.error("%s was changed, but it has a problem, so the old one goes on: %s", FILE, e)
            continue
        log.info("%s was changed: starting again", FILE)
        again()
        return
