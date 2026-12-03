from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from collections import defaultdict, deque
from pathlib import Path
from threading import RLock
from datetime import datetime, timezone


class InMemoryRateLimiter:
    """Per-process sliding-window limiter. Use a shared store for multi-worker deployments."""
    def __init__(self, limit: int = 60, window_seconds: int = 60):
        self.limit = limit
        self.window_seconds = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = RLock()

    def allow(self, key: str, now: float | None = None) -> bool:
        current = time.monotonic() if now is None else now
        cutoff = current - self.window_seconds
        with self._lock:
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= self.limit:
                return False
            events.append(current)
            return True


class SecurityAuditLog:
    """Append-only application audit table with a tamper-evident SHA-256 chain."""
    def __init__(self, path: str):
        self.path = path
        self._lock = RLock()
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._memory = sqlite3.connect(":memory:", check_same_thread=False) if path == ":memory:" else None
        with self._lock, self._connect() as db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("""CREATE TABLE IF NOT EXISTS security_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT, occurred_at TEXT NOT NULL,
                event_type TEXT NOT NULL, subject TEXT NOT NULL, outcome TEXT NOT NULL,
                details_json TEXT NOT NULL, previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL
            )""")

    def _connect(self):
        return self._memory if self._memory is not None else sqlite3.connect(self.path, timeout=10)

    def append(self, event_type: str, subject: str, outcome: str, details: dict | None = None) -> str:
        occurred_at = datetime.now(timezone.utc).isoformat()
        details_json = json.dumps(details or {}, sort_keys=True, separators=(",", ":"), default=str)
        with self._lock, self._connect() as db:
            previous = db.execute("SELECT record_hash FROM security_audit ORDER BY id DESC LIMIT 1").fetchone()
            previous_hash = previous[0] if previous else "GENESIS"
            canonical = json.dumps([occurred_at, event_type, subject[:200], outcome, details_json, previous_hash], separators=(",", ":"))
            record_hash = hashlib.sha256(canonical.encode()).hexdigest()
            db.execute("""INSERT INTO security_audit
                (occurred_at,event_type,subject,outcome,details_json,previous_hash,record_hash)
                VALUES(?,?,?,?,?,?,?)""",
                (occurred_at, event_type, subject[:200], outcome, details_json, previous_hash, record_hash))
        return record_hash

    def verify_chain(self) -> bool:
        with self._lock, self._connect() as db:
            rows = db.execute("""SELECT occurred_at,event_type,subject,outcome,details_json,
                previous_hash,record_hash FROM security_audit ORDER BY id""").fetchall()
        previous_hash = "GENESIS"
        for occurred_at, event_type, subject, outcome, details_json, stored_previous, stored_hash in rows:
            if stored_previous != previous_hash:
                return False
            canonical = json.dumps([occurred_at, event_type, subject, outcome, details_json, stored_previous], separators=(",", ":"))
            if hashlib.sha256(canonical.encode()).hexdigest() != stored_hash:
                return False
            previous_hash = stored_hash
        return True
