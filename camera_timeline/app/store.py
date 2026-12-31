"""The list of videos of all the cameras: where each one is.

Made by AI (Claude).
"""

import sqlite3

from cameras import Clip

TABLES = """
create table if not exists clips (
  id integer primary key,
  cam text not null, start integer not null, length real not null,
  folder text not null, file text not null, motion integer not null, picture text not null,
  on_card integer not null default 1,  -- the camera still has it
  path text,                           -- the copy on the disk, inside copy_to
  size integer not null default 0,
  dropped integer not null default 0,  -- deleted from the disk: do not copy again
  unique (cam, start, file)
);
create index if not exists by_time on clips (cam, start);
create table if not exists shifts (cam text primary key, seconds integer not null);
create table if not exists hours (cam text, folder text, primary key (cam, folder));
"""


class Store:
    def __init__(self, path: str) -> None:
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("pragma journal_mode=wal")
        self.db.execute("pragma synchronous=normal")
        self.db.executescript(TABLES)

    def all(self, sql: str, *args) -> list[sqlite3.Row]:
        return self.db.execute(sql, args).fetchall()

    def one(self, sql: str, *args) -> sqlite3.Row | None:
        return self.db.execute(sql, args).fetchone()

    def run(self, sql: str, *args) -> None:
        self.db.execute(sql, args)

    def shift(self, cam: str) -> int:
        row = self.one("select seconds from shifts where cam=?", cam)
        return row[0] if row else 0

    def set_shift(self, cam: str, seconds: int) -> None:
        """The clock of the camera is another one: everything is read again."""
        more = seconds - self.shift(cam)
        self.run("delete from clips where cam=? and path is null", cam)
        self.run("delete from hours where cam=?", cam)
        # in two steps, because two videos cannot have the same time on the way
        self.run("update clips set start=start+? where cam=?", more + 10**10, cam)
        self.run("update clips set start=start-? where cam=?", 10**10, cam)
        self.run("insert or replace into shifts values (?,?)", cam, seconds)

    # an hour that is over never changes: it is read only once
    def is_read(self, cam: str, folder: str) -> bool:
        return self.one("select 1 from hours where cam=? and folder=?", cam, folder) is not None

    def set_hour(self, cam: str, folder: str, clips: list[Clip], over: bool) -> None:
        self.db.execute("begin")
        try:
            self.run("update clips set on_card=0 where cam=? and folder=?", cam, folder)
            for c in clips:
                # one that was found on the disk, and that the card has as well
                self.run("update or ignore clips set folder=?, file=? where cam=? and start=? and folder=''", c.folder, c.file, cam, c.start)
                self.run(
                    "insert into clips (cam,start,length,folder,file,motion,picture) values (?,?,?,?,?,?,?) "
                    "on conflict (cam,start,file) do update set on_card=1, folder=excluded.folder, "
                    "motion=max(motion,excluded.motion), picture=excluded.picture",
                    cam, c.start, c.length, c.folder, c.file, int(c.motion), c.picture,
                )
            if over:
                self.run("insert or ignore into hours values (?,?)", cam, folder)
            self._clean(cam)
            self.db.execute("commit")
        except BaseException:
            self.db.execute("rollback")
            raise

    def adopt(self, cam: str, start: int, length: float, path: str, size: int, motion: bool) -> None:
        if row := self.one("select id from clips where cam=? and start=? and path is null", cam, start):
            self.run("update clips set path=?, size=?, dropped=0 where id=?", path, size, row["id"])
        else:
            self.run("insert or ignore into clips (cam,start,length,folder,file,motion,picture,on_card,path,size) "
                     "values (?,?,?,'',?,?,'',0,?,?)", cam, start, length, path, int(motion), path, size)

    def keep_only(self, cam: str, folders: set[str]) -> None:
        """The camera deleted the other folders to make room."""
        known = {r[0] for r in self.all("select distinct folder from clips where cam=? and on_card=1", cam)}
        known |= {r[0] for r in self.all("select folder from hours where cam=?", cam)}
        for folder in known - folders:
            self.run("update clips set on_card=0 where cam=? and folder=?", cam, folder)
            self.run("delete from hours where cam=? and folder=?", cam, folder)
        self._clean(cam)

    def _clean(self, cam: str) -> None:
        self.run("delete from clips where cam=? and on_card=0 and path is null", cam)

    def gone(self, clip: int) -> None:
        self.run("update clips set on_card=0 where id=?", clip)
        self.run("delete from clips where id=? and path is null", clip)

    def between(self, cam: str, start: int, end: int) -> list[sqlite3.Row]:
        return self.all(
            "select id,start,length,motion,path is not null as copied from clips "
            "where cam=? and start<? and start+length>? order by start", cam, end, start)

    def to_copy(self, cam: str, since: int, moving: bool = False) -> sqlite3.Row | None:
        """The newest first: they are the ones that matter if the disk is small."""
        return self.one(
            "select * from clips where cam=? and path is null and dropped=0 and on_card=1 and start>=? "
            "and (motion=1 or ?=0) order by start desc limit 1", cam, since, int(moving))
