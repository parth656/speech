"""
db.py - SQLite persistence layer for SpeechFix.

Stores sessions, individual word/phrase attempts (with phoneme-level
diff results), per-sound accuracy over time, and daily practice streaks.
"""

import sqlite3
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(__file__).parent / "data" / "speechfix.db"
DB_PATH.parent.mkdir(exist_ok=True)


SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mode TEXT NOT NULL,
    started_at TEXT NOT NULL,
    ended_at TEXT
);

CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    target_word TEXT NOT NULL,
    target_phonemes TEXT NOT NULL,
    predicted_phonemes TEXT,
    diff_json TEXT,
    accuracy REAL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);

CREATE TABLE IF NOT EXISTS sound_stats (
    phoneme TEXT NOT NULL,
    day TEXT NOT NULL,
    correct INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (phoneme, day)
);

CREATE TABLE IF NOT EXISTS streak (
    day TEXT PRIMARY KEY
);
"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)


def start_session(mode: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO sessions (mode, started_at) VALUES (?, ?)",
            (mode, datetime.now().isoformat()),
        )
        return cur.lastrowid


def end_session(session_id: int):
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET ended_at = ? WHERE id = ?",
            (datetime.now().isoformat(), session_id),
        )


def log_attempt(session_id: int, target_word: str, target_phonemes: list,
                 predicted_phonemes: list, diff: list, accuracy: float):
    """Records one word attempt AND rolls its per-phoneme results into
    sound_stats AND marks today as practiced. This is the single place
    that "counts" as practice, since a Streamlit session doesn't have a
    reliable clean end-of-session hook."""
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO attempts
               (session_id, target_word, target_phonemes, predicted_phonemes,
                diff_json, accuracy, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (session_id, target_word, json.dumps(target_phonemes),
             json.dumps(predicted_phonemes), json.dumps(diff), accuracy,
             datetime.now().isoformat()),
        )
    _update_sound_stats(diff)
    _mark_practiced_today()


def _update_sound_stats(diff: list):
    today = date.today().isoformat()
    with get_conn() as conn:
        for entry in diff:
            phoneme = entry.get("expected_arpabet")
            if not phoneme:
                continue
            correct = 1 if entry["type"] == "match" else 0
            conn.execute(
                """INSERT INTO sound_stats (phoneme, day, correct, total)
                   VALUES (?, ?, ?, 1)
                   ON CONFLICT(phoneme, day) DO UPDATE SET
                       correct = correct + excluded.correct,
                       total = total + 1""",
                (phoneme, today, correct),
            )


def _mark_practiced_today():
    with get_conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO streak (day) VALUES (?)",
            (date.today().isoformat(),),
        )


def get_weak_sounds(limit: int = 6, min_attempts: int = 3) -> list:
    """Phonemes with the lowest accuracy, most-attempted ties broken first."""
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT phoneme, SUM(correct) as correct, SUM(total) as total
               FROM sound_stats
               GROUP BY phoneme
               HAVING total >= ?
               ORDER BY (CAST(correct AS REAL) / total) ASC, total DESC
               LIMIT ?""",
            (min_attempts, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def get_all_sound_stats() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT phoneme, day, correct, total FROM sound_stats ORDER BY day ASC"
        ).fetchall()
        return [dict(r) for r in rows]


def get_streak() -> int:
    """Current consecutive-day practice streak, ending today or yesterday
    (yesterday still counts so the streak doesn't zero out mid-day)."""
    with get_conn() as conn:
        rows = conn.execute("SELECT day FROM streak ORDER BY day DESC").fetchall()
    days = {r["day"] for r in rows}
    if not days:
        return 0
    cursor = date.today()
    if cursor.isoformat() not in days:
        cursor -= timedelta(days=1)
        if cursor.isoformat() not in days:
            return 0
    streak = 0
    while cursor.isoformat() in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def get_recent_attempts(n: int = 20) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM attempts ORDER BY created_at DESC LIMIT ?", (n,)
        ).fetchall()
        return [dict(r) for r in rows]
