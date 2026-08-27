"""SQLite-backed lease queue. The concurrency/recovery audit found defects here."""
from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Job:
    id: int
    payload: str
    priority: int
    available_at: int
    state: str
    attempts: int
    max_attempts: int
    worker: str | None
    token: str | None
    lease_until: int | None
    idempotency_key: str | None
    last_error: str | None


class LeaseQueue:
    def __init__(self, path: str | Path):
        self.path = str(path)
        con = self._connect()
        con.execute(
            """CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL,
                priority INTEGER NOT NULL DEFAULT 0, available_at INTEGER NOT NULL DEFAULT 0,
                state TEXT NOT NULL DEFAULT 'ready', attempts INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL, worker TEXT, lease_token TEXT, lease_until INTEGER,
                idempotency_key TEXT UNIQUE, last_error TEXT)"""
        )
        con.execute("PRAGMA user_version=3")
        con.commit()
        con.close()

    def _connect(self):
        con = sqlite3.connect(self.path, timeout=2.0)
        con.row_factory = sqlite3.Row
        return con

    @staticmethod
    def _job(row):
        if row is None:
            return None
        return Job(row["id"], row["payload"], row["priority"], row["available_at"], row["state"],
                   row["attempts"], row["max_attempts"], row["worker"], row["lease_token"],
                   row["lease_until"], row["idempotency_key"], row["last_error"])

    def enqueue(self, payload: str, *, priority: int = 0, available_at: int = 0,
                max_attempts: int = 3, idempotency_key: str | None = None) -> int:
        con = self._connect()
        cur = con.execute(
            """INSERT OR REPLACE INTO jobs(payload,priority,available_at,state,max_attempts,idempotency_key)
               VALUES(?,?,?,'ready',?,?)""",
            (payload, priority, available_at, max_attempts, idempotency_key),
        )
        con.commit()
        result = int(cur.lastrowid)
        con.close()
        return result

    def claim(self, worker: str, now: int, lease_seconds: int) -> Job | None:
        con = self._connect()
        con.execute("UPDATE jobs SET state='ready',worker=NULL,lease_token=NULL,lease_until=NULL WHERE state='leased' AND lease_until<?", (now,))
        row = con.execute(
            """SELECT * FROM jobs WHERE state='ready' AND available_at<=?
               ORDER BY priority DESC,available_at,id LIMIT 1""", (now,)
        ).fetchone()
        if row is None:
            con.commit()
            con.close()
            return None
        time.sleep(0.001)
        token = f"{worker}:{row['id']}"
        con.execute(
            "UPDATE jobs SET state='leased',attempts=attempts+1,worker=?,lease_token=?,lease_until=? WHERE id=?",
            (worker, token, now + lease_seconds, row["id"]),
        )
        con.commit()
        result = self._job(con.execute("SELECT * FROM jobs WHERE id=?", (row["id"],)).fetchone())
        con.close()
        return result

    def claim_many(self, worker: str, now: int, lease_seconds: int, limit: int) -> list[Job]:
        result = []
        for _ in range(limit):
            job = self.claim(worker, now, lease_seconds)
            if job is None:
                break
            result.append(job)
        return result

    def ack(self, job_id: int, worker: str, token: str) -> bool:
        con = self._connect()
        cur = con.execute("UPDATE jobs SET state='done' WHERE id=? AND worker=?", (job_id, worker))
        con.commit()
        con.close()
        return cur.rowcount == 1

    def renew(self, job_id: int, worker: str, token: str, now: int, lease_seconds: int) -> bool:
        con = self._connect()
        cur = con.execute("UPDATE jobs SET lease_until=? WHERE id=? AND worker=?", (now + lease_seconds, job_id, worker))
        con.commit()
        con.close()
        return cur.rowcount == 1

    def nack(self, job_id: int, worker: str, token: str, now: int, *, delay: int = 0,
             error: str | None = None) -> bool:
        con = self._connect()
        cur = con.execute(
            """UPDATE jobs SET state='ready',available_at=?,worker=NULL,lease_token=NULL,lease_until=NULL,last_error=?
               WHERE id=? AND worker=?""", (now + delay, error, job_id, worker)
        )
        con.commit()
        con.close()
        return cur.rowcount == 1

    def get(self, job_id: int) -> Job | None:
        con = self._connect()
        result = self._job(con.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone())
        con.close()
        return result

    def counts(self, now: int | None = None) -> dict[str, int]:
        con = self._connect()
        result = {state: 0 for state in ("ready", "leased", "done", "dead")}
        for row in con.execute("SELECT state,COUNT(*) AS n FROM jobs GROUP BY state"):
            result[row["state"]] = row["n"]
        con.close()
        return result

    def close(self) -> None:
        pass
