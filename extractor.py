"""Extract conversation pairs and standalone messages from stored data."""

import re
import sqlite3
from typing import Optional


def extract_mentioned_qq(message: str) -> Optional[str]:
    """Extract QQ number from @mention format like @Name(123456)."""
    match = re.search(r'@.*?\((\d+)\)', message)
    return match.group(1) if match else None


def is_boring(message: str) -> bool:
    """Check if a message is too boring to include in persona."""
    patterns = [
        r'^[\d\s]+$',
        r'^[a-zA-Z\s]+$',
        r'^(好的|收到|ok|嗯|哦|对|是|行|没问题|谢谢|thx|ty)$',
    ]
    return any(re.match(p, message.strip(), re.IGNORECASE) for p in patterns)


def extract_conversation_pairs(
    plugin_db_path: str,
    sender_id: str,
    days: int = 30,
    max_pairs: int = 60,
    time_window: int = 120,
    self_learning_db_path: Optional[str] = None,
) -> list[dict]:
    """Extract conversation pairs where target user replies to others via @mention."""
    pairs = []
    seen = set()

    for db_path in _get_db_paths(plugin_db_path, self_learning_db_path):
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cutoff = int(__import__('time').time()) - days * 86400

        # Method 1: Target user @someone (active reply)
        rows = conn.execute(
            """SELECT timestamp, sender_name, message, group_id
               FROM raw_messages
               WHERE sender_id = ? AND message LIKE '%@%'
               AND length(message) >= 2 AND length(message) <= 500
               AND timestamp > ?
               ORDER BY timestamp DESC""",
            (sender_id, cutoff),
        ).fetchall()

        for row in rows:
            mentioned_qq = extract_mentioned_qq(row['message'])
            if not mentioned_qq:
                continue
            prev_msgs = _get_messages_before(
                conn, row['group_id'], mentioned_qq, row['timestamp'], time_window
            )
            if prev_msgs:
                key = f"{prev_msgs[0]['message'][:30]}_{row['message'][:30]}"
                if key not in seen:
                    seen.add(key)
                    pairs.append({
                        'other': prev_msgs[0]['sender_name'],
                        'other_msg': prev_msgs[0]['message'],
                        'reply': row['message'],
                    })

        # Method 2: Someone @target, target replies (passive reply)
        rows = conn.execute(
            """SELECT timestamp, sender_name, message, group_id, sender_id
               FROM raw_messages
               WHERE message LIKE ? AND length(message) >= 2 AND length(message) <= 500
               AND timestamp > ?
               ORDER BY timestamp DESC""",
            (f'%@%({sender_id})%', cutoff),
        ).fetchall()

        for row in rows:
            replies = _get_messages_after(
                conn, row['group_id'], sender_id, row['timestamp'], time_window
            )
            if replies:
                key = f"{row['message'][:30]}_{replies[0]['message'][:30]}"
                if key not in seen:
                    seen.add(key)
                    pairs.append({
                        'other': row['sender_name'],
                        'other_msg': row['message'],
                        'reply': replies[0]['message'],
                    })

        conn.close()

    return pairs[:max_pairs]


def extract_standalone_messages(
    plugin_db_path: str,
    sender_id: str,
    days: int = 30,
    max_standalone: int = 40,
    min_length: int = 3,
    max_length: int = 100,
    self_learning_db_path: Optional[str] = None,
) -> list[str]:
    """Extract standalone (non-@mention) messages showing speaking style."""
    messages = []
    seen = set()

    for db_path in _get_db_paths(plugin_db_path, self_learning_db_path):
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cutoff = int(__import__('time').time()) - days * 86400

        rows = conn.execute(
            """SELECT message FROM raw_messages
               WHERE sender_id = ? AND message NOT LIKE '%@%'
               AND length(message) >= ? AND length(message) <= ?
               AND timestamp > ?
               ORDER BY timestamp DESC""",
            (sender_id, min_length, max_length, cutoff),
        ).fetchall()

        for row in rows:
            msg = row['message']
            if msg not in seen and not is_boring(msg):
                seen.add(msg)
                messages.append(msg)
                if len(messages) >= max_standalone:
                    break

        conn.close()

    return messages


def get_sender_name(plugin_db_path: str, sender_id: str, self_learning_db_path: Optional[str] = None) -> str:
    """Look up the sender's display name."""
    for db_path in _get_db_paths(plugin_db_path, self_learning_db_path):
        conn = sqlite3.connect(db_path)
        row = conn.execute(
            "SELECT DISTINCT sender_name FROM raw_messages WHERE sender_id = ? LIMIT 1",
            (sender_id,),
        ).fetchone()
        conn.close()
        if row:
            return row[0]
    return f"User_{sender_id}"


def get_total_messages(plugin_db_path: str, sender_id: str, self_learning_db_path: Optional[str] = None) -> int:
    """Count total messages from a sender across all data sources."""
    total = 0
    for db_path in _get_db_paths(plugin_db_path, self_learning_db_path):
        conn = sqlite3.connect(db_path)
        count = conn.execute("SELECT COUNT(*) FROM raw_messages WHERE sender_id = ?", (sender_id,)).fetchone()[0]
        total += count
        conn.close()
    return total


def _get_db_paths(plugin_db_path: str, self_learning_db_path: Optional[str] = None) -> list[str]:
    """Return list of DB paths to read from, avoiding duplicates."""
    paths = [plugin_db_path]
    if self_learning_db_path and self_learning_db_path != plugin_db_path:
        try:
            conn = sqlite3.connect(self_learning_db_path)
            conn.execute("SELECT 1 FROM raw_messages LIMIT 1")
            conn.close()
            paths.append(self_learning_db_path)
        except Exception:
            pass
    return paths


def _get_messages_before(conn, group_id, sender_id, before_ts, within_seconds):
    return conn.execute(
        """SELECT sender_name, message FROM raw_messages
           WHERE group_id = ? AND sender_id = ? AND timestamp < ? AND timestamp >= ?
           ORDER BY timestamp DESC LIMIT 1""",
        (group_id, sender_id, before_ts, before_ts - within_seconds),
    ).fetchall()


def _get_messages_after(conn, group_id, sender_id, after_ts, within_seconds):
    return conn.execute(
        """SELECT sender_name, message FROM raw_messages
           WHERE group_id = ? AND sender_id = ? AND timestamp > ? AND timestamp <= ?
           ORDER BY timestamp ASC LIMIT 1""",
        (group_id, sender_id, after_ts, after_ts + within_seconds),
    ).fetchall()
