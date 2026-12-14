"""SQLite schema and connection. Temperatures are stored in Celsius."""

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS branches (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, key TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS fridges (
    id INTEGER PRIMARY KEY, branch_id INTEGER NOT NULL REFERENCES branches,
    name TEXT NOT NULL, key TEXT NOT NULL, UNIQUE (branch_id, key)
);
CREATE TABLE IF NOT EXISTS loggers (
    id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE,
    unit TEXT NOT NULL, interval_minutes INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS imports (
    id INTEGER PRIMARY KEY, filename TEXT NOT NULL, uploaded_at TEXT NOT NULL,
    fingerprint TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS import_items (
    import_id INTEGER NOT NULL REFERENCES imports ON DELETE CASCADE,
    logger_id INTEGER NOT NULL, fridge_id INTEGER,
    first_time TEXT NOT NULL, last_time TEXT NOT NULL, row_count INTEGER NOT NULL
);
-- Move history: from `start`, the logger is in this fridge (NULL: in none).
CREATE TABLE IF NOT EXISTS assignments (
    id INTEGER PRIMARY KEY, logger_id INTEGER NOT NULL REFERENCES loggers,
    fridge_id INTEGER REFERENCES fridges, start TEXT NOT NULL,
    import_id INTEGER REFERENCES imports ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY, logger_id INTEGER NOT NULL REFERENCES loggers,
    time TEXT NOT NULL, raw TEXT NOT NULL, celsius REAL,
    import_id INTEGER NOT NULL REFERENCES imports ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS readings_by_logger ON readings (logger_id, time);
CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def connect(path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn
