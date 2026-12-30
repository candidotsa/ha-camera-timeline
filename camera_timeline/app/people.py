"""Who may see which cameras.

Home Assistant puts the user in each request that it passes to the app. The
administrators see everything; the others, the cameras that the configuration
gives them. Who is an administrator is something only Home Assistant knows.

Made by AI (Claude).
"""

import asyncio
import logging
import os
import time
from collections.abc import Mapping

import aiohttp

from cameras import slug

SOCKET = os.environ.get("CT_SOCKET", "http://supervisor/core/websocket")
KEEP = 300
log = logging.getLogger("timeline")


def same(a: str, b: str) -> bool:
    return bool(a and b) and a.strip().casefold() == b.strip().casefold()


class People:
    def __init__(self, conf: list[dict] | None, session: aiohttp.ClientSession, cams: dict[str, str]) -> None:
        self.session = session
        self.users: dict[str, dict] = {}
        self.read = float("-inf")
        self.lock = asyncio.Lock()
        self.trouble = ""
        # name in the configuration -> the cameras; None is all of them
        self.given: list[tuple[str, set[str] | None]] = []
        for one in conf or []:
            names = [n.strip() for n in (one.get("cameras") or "").split(",") if n.strip()]
            wrong = [n for n in names if slug(n) not in cams]
            if wrong:
                log.warning("the user %s has cameras that do not exist: %s", one["name"], ", ".join(wrong))
            self.given.append((one["name"], {slug(n) for n in names} & set(cams) if names else None))

    async def ask(self) -> None:
        """The users of Home Assistant."""
        async with self.session.ws_connect(SOCKET, max_msg_size=0, timeout=aiohttp.ClientWSTimeout(ws_close=3)) as ws:
            async with asyncio.timeout(10):
                await ws.receive_json()
                await ws.send_json({"type": "auth", "access_token": os.environ.get("SUPERVISOR_TOKEN", "")})
                if (said := await ws.receive_json())["type"] != "auth_ok":
                    raise ValueError(said["type"])
                await ws.send_json({"id": 1, "type": "config/auth/list"})
                said = await ws.receive_json()
                if not said.get("success"):
                    raise ValueError((said.get("error") or {}).get("code", "no list"))
        self.users = {u["id"]: u for u in said["result"]}

    async def user(self, key: str) -> dict | None:
        async with self.lock:
            age = time.monotonic() - self.read
            if age > KEEP or (key not in self.users and age > 15):
                self.read = time.monotonic()
                try:
                    await self.ask()
                    self.trouble = ""
                except (aiohttp.ClientError, TimeoutError, OSError, ValueError, KeyError, TypeError) as e:
                    if not self.trouble:
                        log.warning("Home Assistant did not say who its administrators are: %s %s", type(e).__name__, str(e)[:100])
                    self.trouble = type(e).__name__
        return self.users.get(key)

    async def sees(self, headers: Mapping[str, str]) -> tuple[bool, set[str] | None, str]:
        """Is an administrator, the cameras (None is all), and why there are none."""
        key = headers.get("X-Remote-User-Id", "")
        if not key:
            return False, set(), "unknown"
        user = await self.user(key)
        if user:
            if not user.get("is_active", True):
                return False, set(), "no"
            if user.get("is_owner") or "system-admin" in (user.get("group_ids") or []):
                return True, None, ""
            names = [user.get("name") or "", user.get("username") or ""]
        else:
            names = [headers.get("X-Remote-User-Display-Name", ""), headers.get("X-Remote-User-Name", "")]
        found = [cams for name, cams in self.given if any(same(name, n) for n in names)]
        if not found:
            return False, set(), "no" if user else "unknown"
        if any(cams is None for cams in found):
            return False, None, ""
        cams = set().union(*found)
        return False, cams, "" if cams else "no"
