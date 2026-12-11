"""SQLite-backed offline event queue for safe retry when backend is unavailable."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path


class OfflineEventQueue:
    """Durable local queue storing unsent endpoint events until backend ACK."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS queued_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                external_event_id TEXT UNIQUE NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self._conn.commit()

    def enqueue(self, events: list[dict]) -> int:
        inserted = 0
        for ev in events:
            cur = self._conn.execute(
                "INSERT OR IGNORE INTO queued_events (external_event_id, payload) VALUES (?, ?)",
                (ev["external_event_id"], json.dumps(ev)),
            )
            inserted += cur.rowcount or 0
        self._conn.commit()
        return inserted

    def peek_batch(self, limit: int = 100) -> list[tuple[int, dict]]:
        rows = self._conn.execute(
            "SELECT id, payload FROM queued_events ORDER BY id ASC LIMIT ?",
            (limit,),
        ).fetchall()
        return [(r[0], json.loads(r[1])) for r in rows]

    def ack_batch(self, row_ids: list[int]) -> None:
        if not row_ids:
            return
        placeholders = ",".join("?" for _ in row_ids)
        self._conn.execute(f"DELETE FROM queued_events WHERE id IN ({placeholders})", row_ids)
        self._conn.commit()

    def count(self) -> int:
        return int(self._conn.execute("SELECT COUNT(*) FROM queued_events").fetchone()[0])

    def close(self) -> None:
        self._conn.close()
