"""Saving an uploaded file, and taking a wrong upload back out."""

import hashlib
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import groupby

from app.domain.cleaning import logger_key, name_key, suggest_units, to_celsius
from app.domain.incidents import detect_interval
from app.domain.parsing import ParsedRow, parse_file
from app.storage import repository as repo


class AlreadyUploaded(ValueError):
    def __init__(self, uploaded_at: datetime):
        super().__init__(f"This file was already uploaded on {uploaded_at:%d/%m/%Y %H:%M}.")


@dataclass(frozen=True)
class ImportItem:
    logger: str
    branch: str | None
    fridge: str | None
    first_time: datetime
    last_time: datetime
    rows: int


@dataclass(frozen=True)
class ImportRecord:
    id: int
    filename: str
    uploaded_at: datetime
    items: list[ImportItem]


@dataclass(frozen=True)
class _Run:
    """Consecutive readings of one logger in one fridge."""

    logger_id: int
    fridge_id: int
    first: datetime
    last: datetime


def logger_in_filename(conn: sqlite3.Connection, filename: str) -> str | None:
    match = re.search(r"TL[-_ ]?(\d+)", filename, re.I)
    if match:
        return f"TL-{match[1]}"
    compact = logger_key(filename)
    return next((r["number"] for r in repo.list_loggers(conn) if r["number"] in compact), None)


def preview_file(
    conn: sqlite3.Connection, data: bytes, filename: str, logger: str | None = None
) -> dict:
    """What an upload would contain. Saves nothing."""
    parsed = parse_file(data, filename)
    suggested = suggest_units(parsed)
    guessed = logger_key(logger) if logger else logger_in_filename(conn, filename)

    by_logger: dict[str | None, list[ParsedRow]] = {}
    for row in parsed.rows:
        by_logger.setdefault(logger_key(row.logger) if row.logger else None, []).append(row)

    def known_fridge(branch: str, fridge: str) -> bool:
        return bool(conn.execute(
            "SELECT 1 FROM fridges f JOIN branches b ON b.id = f.branch_id"
            " WHERE b.key = ? AND f.key = ?", (name_key(branch), name_key(fridge)),
        ).fetchone())

    loggers = []
    for key, rows in by_logger.items():
        number = key or guessed
        saved = repo.find_logger(conn, number) if number else None
        current = None
        if saved:
            place = repo.fridge_at(conn, saved["id"], datetime.max)
            current = conn.execute(
                "SELECT b.name AS branch, f.name AS fridge FROM fridges f"
                " JOIN branches b ON b.id = f.branch_id WHERE f.id = ?", (place,),
            ).fetchone()
        times = sorted({row.time for row in rows})
        step = detect_interval(times)
        named = {
            (name_key(r.branch), name_key(r.fridge)): (r.branch, r.fridge) for r in rows if r.fridge
        }
        loggers.append({
            "number": number,
            "known": saved is not None,
            "rows": len(rows),
            "failed": sum(row.temperature is None for row in rows),
            "first": times[0],
            "last": times[-1],
            "unit": saved["unit"] if saved else suggested[key],
            "suggested_unit": suggested[key],
            "interval_minutes": saved["interval_minutes"] if saved
            else (step // timedelta(minutes=1) if step else 0)
            or repo.settings(conn).default_interval_minutes,
            "current": dict(current) if current else None,
            "fridges": [
                {"branch": b, "fridge": f, "is_new": not known_fridge(b, f)}
                for b, f in named.values()
            ],
        })

    earlier = conn.execute(
        "SELECT uploaded_at FROM imports WHERE fingerprint = ?",
        (hashlib.sha256(data).hexdigest(),),
    ).fetchone()
    return {
        "kind": parsed.kind,
        "columns": parsed.columns,
        "rejected": [{"line": r.line, "reason": r.reason} for r in parsed.rejected[:50]],
        "rejected_count": len(parsed.rejected),
        "already_uploaded": repo.from_db(earlier["uploaded_at"]) if earlier else None,
        "loggers": loggers,
    }


def _ensure_logger(
    conn: sqlite3.Connection, number: str, rows: list[ParsedRow], suggested_unit: str,
    unit: str | None, interval: int | None,
) -> sqlite3.Row:
    """Create a new logger, or apply what the user changed to a known one."""
    existing = repo.find_logger(conn, number)
    if existing is None:
        step = detect_interval(sorted({row.time for row in rows}))
        detected = step // timedelta(minutes=1) if step else 0
        conn.execute(
            "INSERT INTO loggers (number, unit, interval_minutes) VALUES (?, ?, ?)",
            (
                number,
                unit or suggested_unit,
                interval or detected or repo.settings(conn).default_interval_minutes,
            ),
        )
    else:
        repo.change_logger(conn, number, unit, interval)
    return repo.find_logger(conn, number)


def _place(conn: sqlite3.Connection, run: _Run, import_id: int, moved_at: datetime | None):
    """Record a move if the move history does not already say the logger is there."""
    at = moved_at or run.first
    if repo.fridge_at(conn, run.logger_id, at) == run.fridge_id:
        return
    new_logger = not conn.execute(
        "SELECT 1 FROM assignments WHERE logger_id = ?", (run.logger_id,)
    ).fetchone()
    fridge_used = conn.execute(
        "SELECT 1 FROM assignments WHERE fridge_id = ?", (run.fridge_id,)
    ).fetchone()
    if new_logger and not fridge_used and moved_at is None:
        at = repo.BEGINNING

    # An older file must not change where already saved, later readings belong.
    later = conn.execute(
        "SELECT MIN(time) FROM readings WHERE logger_id = ? AND time > ?",
        (run.logger_id, repo.to_db(run.last)),
    ).fetchone()[0]
    before = repo.fridge_at(conn, run.logger_id, repo.from_db(later)) if later else None

    repo.place_logger(conn, run.logger_id, run.fridge_id, at, import_id)

    if before is not None and repo.fridge_at(conn, run.logger_id, repo.from_db(later)) != before:
        repo.record_move(conn, run.logger_id, before, repo.from_db(later), import_id)


def import_file(
    conn: sqlite3.Connection,
    data: bytes,
    filename: str,
    *,
    logger: str | None = None,
    branch: str | None = None,
    fridge: str | None = None,
    moved_at: datetime | None = None,
    units: dict[str, str] | None = None,
    intervals: dict[str, int] | None = None,
    now: datetime | None = None,
) -> int:
    """Save a file and return the upload's id. All of it is saved, or none.

    A logger file needs `logger`, `branch` and `fridge`; the combined sheet names its
    own. `units` and `intervals` are the user's choices, keyed by logger number.
    """
    parsed = parse_file(data, filename)
    if parsed.kind == "logger" and not (logger and branch and fridge):
        raise ValueError("A logger file needs a logger number, branch and fridge.")
    suggested = suggest_units(parsed)
    units = {logger_key(k): v for k, v in (units or {}).items()}
    intervals = {logger_key(k): v for k, v in (intervals or {}).items()}

    def number_of(row: ParsedRow) -> str:
        return logger_key(row.logger if parsed.kind == "sheet" else logger)

    with conn:
        fingerprint = hashlib.sha256(data).hexdigest()
        earlier = conn.execute(
            "SELECT uploaded_at FROM imports WHERE fingerprint = ?", (fingerprint,)
        ).fetchone()
        if earlier:
            raise AlreadyUploaded(repo.from_db(earlier["uploaded_at"]))
        import_id = conn.execute(
            "INSERT INTO imports (filename, uploaded_at, fingerprint) VALUES (?, ?, ?)",
            (filename, repo.to_db(now or datetime.now().replace(microsecond=0)), fingerprint),
        ).lastrowid

        by_logger: dict[str, list[ParsedRow]] = {}
        for row in sorted(parsed.rows, key=lambda r: r.time):
            by_logger.setdefault(number_of(row), []).append(row)

        loggers = {
            number: _ensure_logger(
                conn, number, rows,
                suggested[number if parsed.kind == "sheet" else None],
                units.get(number), intervals.get(number),
            )
            for number, rows in by_logger.items()
        }

        runs: list[_Run] = []
        for number, rows in by_logger.items():
            def place_of(row: ParsedRow) -> int:
                if parsed.kind == "sheet":
                    return repo.fridge_id(conn, row.branch, row.fridge)
                return repo.fridge_id(conn, branch, fridge)

            for place, group in groupby(rows, key=place_of):
                group = list(group)
                runs.append(_Run(loggers[number]["id"], place, group[0].time, group[-1].time))
                conn.execute(
                    "INSERT INTO import_items VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        import_id, loggers[number]["id"], place,
                        repo.to_db(group[0].time), repo.to_db(group[-1].time), len(group),
                    ),
                )

        # Oldest first, so a replacement logger takes over from the one before it.
        for run in sorted(runs, key=lambda r: r.first):
            _place(conn, run, import_id, moved_at if parsed.kind == "logger" else None)

        # Readings go in after the moves, which look only at what was saved before.
        for number, rows in by_logger.items():
            unit = loggers[number]["unit"]
            conn.executemany(
                "INSERT INTO readings (logger_id, time, raw, celsius, import_id)"
                " VALUES (?, ?, ?, ?, ?)",
                [
                    (
                        loggers[number]["id"], repo.to_db(row.time), row.raw_temperature,
                        to_celsius(row.temperature, unit), import_id,
                    )
                    for row in rows
                ],
            )
    return import_id


def list_imports(conn: sqlite3.Connection) -> list[ImportRecord]:
    records = []
    for row in conn.execute("SELECT * FROM imports ORDER BY uploaded_at DESC, id DESC").fetchall():
        items = conn.execute(
            "SELECT i.*, l.number, f.name AS fridge, b.name AS branch FROM import_items i"
            " JOIN loggers l ON l.id = i.logger_id"
            " LEFT JOIN fridges f ON f.id = i.fridge_id"
            " LEFT JOIN branches b ON b.id = f.branch_id WHERE i.import_id = ?",
            (row["id"],),
        ).fetchall()
        records.append(
            ImportRecord(
                row["id"], row["filename"], repo.from_db(row["uploaded_at"]),
                [
                    ImportItem(
                        i["number"], i["branch"], i["fridge"], repo.from_db(i["first_time"]),
                        repo.from_db(i["last_time"]), i["row_count"],
                    )
                    for i in items
                ],
            )
        )
    return records


def delete_import(conn: sqlite3.Connection, import_id: int) -> None:
    """Remove an upload's readings and moves, then whatever nothing refers to any more."""
    with conn:
        if not conn.execute("DELETE FROM imports WHERE id = ?", (import_id,)).rowcount:
            raise repo.NotFound("Unknown upload")
        # A forgotten logger also forgets a wrong unit or interval.
        conn.execute(
            "DELETE FROM loggers WHERE id NOT IN (SELECT logger_id FROM readings)"
            " AND id NOT IN (SELECT logger_id FROM assignments)"
        )
        conn.execute(
            "DELETE FROM fridges WHERE id NOT IN"
            " (SELECT fridge_id FROM assignments WHERE fridge_id IS NOT NULL)"
            " AND id NOT IN (SELECT fridge_id FROM import_items WHERE fridge_id IS NOT NULL)"
        )
        conn.execute("DELETE FROM branches WHERE id NOT IN (SELECT branch_id FROM fridges)")
