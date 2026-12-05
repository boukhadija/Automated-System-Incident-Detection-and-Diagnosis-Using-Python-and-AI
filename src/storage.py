# SQLite
"""
storage.py
Saves incidents in a SQLite database (one small file: data/incidents.db).

Think of it as a notebook with one table:
each row is one incident.
"""

import sqlite3
from pathlib import Path

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def connect(db_path):
    """Open the notebook. If it doesn't exist yet, make it and draw the table."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS incidents (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            first_seen    TEXT,
            last_seen     TEXT,
            incident_type TEXT,
            severity      TEXT,
            level         TEXT,
            message       TEXT,
            explanation   TEXT,
            action        TEXT,
            count         INTEGER DEFAULT 1
        )
        """
    )
    conn.commit()
    return conn


def find_recent(conn, incident_type, since):
    """
    Is there already the same kind of incident since this time?
    Returns its id, or None.
    """
    row = conn.execute(
        "SELECT id FROM incidents WHERE incident_type = ? AND last_seen >= ? "
        "ORDER BY id DESC LIMIT 1",
        (incident_type, since.strftime(TIME_FORMAT)),
    ).fetchone()
    return row[0] if row else None


def add_incident(conn, record):
    """Write a new row. Returns the new row's id."""
    when = record["timestamp"].strftime(TIME_FORMAT)
    cursor = conn.execute(
        "INSERT INTO incidents "
        "(first_seen, last_seen, incident_type, severity, level, message, explanation, action) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            when,
            when,
            record["type"],
            record["severity"],
            record["level"],
            record["message"],
            record["explanation"],
            record["action"],
        ),
    )
    conn.commit()
    return cursor.lastrowid


def add_repeat(conn, incident_id, timestamp):
    """Same problem again: don't make a new row, just add 1 to the count."""
    conn.execute(
        # MAX = keep whichever time is later, so last_seen never goes backwards
        "UPDATE incidents SET count = count + 1, last_seen = MAX(last_seen, ?) WHERE id = ?",
        (timestamp.strftime(TIME_FORMAT), incident_id),
    )
    conn.commit()