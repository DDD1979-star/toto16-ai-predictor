
# =========================================
# TOTO 16 VERSION 3.7
# ROUND HISTORY DATABASE
# =========================================

import sqlite3
import json
import hashlib
from datetime import datetime, timezone

DB_NAME = "toto16_history.db"


def init_history_db():

    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS rounds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            round_number TEXT,
            match_count INTEGER,
            source TEXT,
            loaded_at TEXT,
            matches_json TEXT,
            fingerprint TEXT UNIQUE
        )
    """)

    conn.commit()
    conn.close()


def save_round(data):

    matches = data.get("matches", [])

    if not matches:
        raise ValueError("No matches to save")

    round_number = str(data.get("round") or "unknown")

    matches_json = json.dumps(
        matches,
        ensure_ascii=False,
        default=str
    )

    fingerprint = hashlib.sha256(
        (round_number + matches_json).encode("utf-8")
    ).hexdigest()

    conn = sqlite3.connect(DB_NAME)

    cursor = conn.execute("""
        INSERT OR IGNORE INTO rounds
        (round_number, match_count, source,
         loaded_at, matches_json, fingerprint)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        round_number,
        len(matches),
        data.get("source", ""),
        data.get(
            "loaded_at",
            datetime.now(timezone.utc).isoformat()
        ),
        matches_json,
        fingerprint
    ))

    saved = cursor.rowcount > 0

    conn.commit()
    conn.close()

    return saved


def get_history():

    conn = sqlite3.connect(DB_NAME)

    rows = conn.execute("""
        SELECT id, round_number, match_count,
               source, loaded_at
        FROM rounds
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return rows


def get_round_matches(round_id):

    conn = sqlite3.connect(DB_NAME)

    row = conn.execute("""
        SELECT matches_json
        FROM rounds
        WHERE id = ?
    """, (round_id,)).fetchone()

    conn.close()

    if row is None:
        return []

    return json.loads(row[0])
