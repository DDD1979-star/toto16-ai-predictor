
# =========================================
# TOTO 16 VERSION 3.7.2.1
# SQLITE HISTORY - SELF INITIALIZING
# =========================================

import sqlite3
import json
import hashlib
from datetime import datetime, timezone

DB_NAME = "toto16_history.db"


def get_connection():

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

    return conn


def init_history_db():

    conn = get_connection()
    conn.close()

    return True


def save_round(data):

    matches = data.get("matches", [])

    if not matches:
        raise ValueError("No matches available")

    round_number = str(
        data.get("round") or "unknown"
    )

    matches_json = json.dumps(
        matches,
        ensure_ascii=False,
        default=str
    )

    fingerprint = hashlib.sha256(
        (round_number + matches_json).encode("utf-8")
    ).hexdigest()

    conn = get_connection()

    try:

        cursor = conn.execute("""
            INSERT OR IGNORE INTO rounds (
                round_number,
                match_count,
                source,
                loaded_at,
                matches_json,
                fingerprint
            )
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

        conn.commit()

        return cursor.rowcount > 0

    finally:
        conn.close()


def get_history():

    conn = get_connection()

    try:

        rows = conn.execute("""
            SELECT
                id,
                round_number,
                match_count,
                source,
                loaded_at
            FROM rounds
            ORDER BY id DESC
        """).fetchall()

        return rows

    finally:
        conn.close()


def get_round_matches(round_id):

    conn = get_connection()

    try:

        row = conn.execute("""
            SELECT matches_json
            FROM rounds
            WHERE id = ?
        """, (round_id,)).fetchone()

        if row is None:
            return []

        return json.loads(row[0])

    finally:
        conn.close()
