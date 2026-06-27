"""SQLite storage for collected group messages."""

import sqlite3
import time
from pathlib import Path


class MessageStorage:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS raw_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id TEXT NOT NULL,
                sender_id TEXT NOT NULL,
                sender_name TEXT NOT NULL,
                message TEXT NOT NULL,
                timestamp INTEGER NOT NULL,
                collected_at INTEGER NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_sender ON raw_messages(sender_id, group_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON raw_messages(timestamp)")
        conn.commit()
        conn.close()

    def insert_message(self, group_id: str, sender_id: str, sender_name: str, message: str, timestamp: int):
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "INSERT INTO raw_messages (group_id, sender_id, sender_name, message, timestamp, collected_at) VALUES (?, ?, ?, ?, ?, ?)",
            (group_id, sender_id, sender_name, message, timestamp, int(time.time())),
        )
        conn.commit()
        conn.close()

    def get_messages(self, sender_id: str, days: int = 30, limit: int = 5000) -> list[dict]:
        cutoff = int(time.time()) - days * 86400
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM raw_messages WHERE sender_id = ? AND timestamp > ? ORDER BY timestamp DESC LIMIT ?",
            (sender_id, cutoff, limit),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def get_message_count(self, sender_id: str) -> int:
        conn = sqlite3.connect(self.db_path)
        count = conn.execute("SELECT COUNT(*) FROM raw_messages WHERE sender_id = ?", (sender_id,)).fetchone()[0]
        conn.close()
        return count

    def get_recent_messages(self, group_id: str, before_ts: int, sender_id: str, within_seconds: int = 120) -> list[dict]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM raw_messages WHERE group_id = ? AND sender_id = ? AND timestamp < ? AND timestamp >= ? ORDER BY timestamp DESC LIMIT 1",
            (group_id, sender_id, before_ts, before_ts - within_seconds),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def get_reply_after(self, group_id: str, sender_id: str, after_ts: int, within_seconds: int = 120) -> list[dict]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM raw_messages WHERE group_id = ? AND sender_id = ? AND timestamp > ? AND timestamp <= ? ORDER BY timestamp ASC LIMIT 1",
            (group_id, sender_id, after_ts, after_ts + within_seconds),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def evict_old_messages(self, max_per_user: int = 5000):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            DELETE FROM raw_messages WHERE id NOT IN (
                SELECT id FROM raw_messages ORDER BY timestamp DESC LIMIT ?
            )
        """, (max_per_user,))
        conn.commit()
        conn.close()

    def get_all_sender_ids(self) -> list[str]:
        conn = sqlite3.connect(self.db_path)
        rows = conn.execute("SELECT DISTINCT sender_id FROM raw_messages").fetchall()
        conn.close()
        return [r[0] for r in rows]
