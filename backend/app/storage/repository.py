"""Reading and writing branches, fridges, loggers, moves and settings.

A reading belongs to a logger. Which fridge shows it is decided by the move history,
so changing a move never copies or deletes readings.
"""

import sqlite3
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from app.domain.cleaning import Reading, clean_readings, logger_key, name_key, to_celsius
from app.domain.parsing import parse_temperature

class NotFound(LookupError):
    pass


# A logger's first placement covers everything it ever recorded.
BEGINNING = datetime.min


def to_db(time: datetime) -> str:
    return time.isoformat(sep=" ")


def from_db(text: str) -> datetime:
    return datetime.fromisoformat(text)


# --- settings ---


@dataclass(frozen=True)
class Settings:
    limit: float = 5.0  # °C
    display_unit: str = "C"
    default_interval_minutes: int = 15


def settings(conn: sqlite3.Connection) -> Settings:
    saved = dict(conn.execute("SELECT name, value FROM settings").fetchall())
    defaults = Settings()
    return Settings(
        limit=float(saved.get("limit", defaults.limit)),
        display_unit=saved.get("display_unit", defaults.display_unit),
        default_interval_minutes=int(
            saved.get("default_interval_minutes", defaults.default_interval_minutes)
        ),
    )


def save_settings(conn: sqlite3.Connection, **changes) -> Settings:
    updated = replace(settings(conn), **changes)
    if updated.display_unit not in ("C", "F") or updated.default_interval_minutes < 1:
        raise ValueError("Invalid setting")
    with conn:
        conn.executemany(
            "INSERT OR REPLACE INTO settings VALUES (?, ?)",
            [(name, str(getattr(updated, name))) for name in changes],
        )
    return updated


# --- fridges and loggers ---


def fridge_id(conn: sqlite3.Connection, branch: str, fridge: str) -> int:
    """Find a fridge by name, creating it and its branch if needed."""
    branch, fridge = " ".join(branch.split()), " ".join(fridge.split())
    if not branch or not fridge:
        raise ValueError("Branch and fridge are required")
    conn.execute(
        "INSERT OR IGNORE INTO branches (name, key) VALUES (?, ?)", (branch, name_key(branch))
    )
    branch_id = conn.execute(
        "SELECT id FROM branches WHERE key = ?", (name_key(branch),)
    ).fetchone()["id"]
    conn.execute(
        "INSERT OR IGNORE INTO fridges (branch_id, name, key) VALUES (?, ?, ?)",
        (branch_id, fridge, name_key(fridge)),
    )
    return conn.execute(
        "SELECT id FROM fridges WHERE branch_id = ? AND key = ?", (branch_id, name_key(fridge))
    ).fetchone()["id"]


def find_logger(conn: sqlite3.Connection, number: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM loggers WHERE number = ?", (logger_key(number),)
    ).fetchone()


def _require_logger(conn: sqlite3.Connection, number: str) -> sqlite3.Row:
    logger = find_logger(conn, number)
    if logger is None:
        raise NotFound(f"Unknown logger {number}")
    return logger


def update_logger(
    conn: sqlite3.Connection, number: str, unit: str | None = None,
    interval_minutes: int | None = None,
) -> None:
    with conn:
        change_logger(conn, number, unit, interval_minutes)


def change_logger(
    conn: sqlite3.Connection, number: str, unit: str | None, interval_minutes: int | None
) -> None:
    """update_logger inside a transaction the caller already owns."""
    logger = _require_logger(conn, number)
    if unit not in (None, "C", "F") or (interval_minutes is not None and interval_minutes < 1):
        raise ValueError("Invalid unit or interval")
    if interval_minutes is not None:
        conn.execute(
            "UPDATE loggers SET interval_minutes = ? WHERE id = ?",
            (interval_minutes, logger["id"]),
        )
    if unit is not None and unit != logger["unit"]:
        conn.execute("UPDATE loggers SET unit = ? WHERE id = ?", (unit, logger["id"]))
        # Recompute from what the file actually said.
        rows = conn.execute(
            "SELECT id, raw FROM readings WHERE logger_id = ?", (logger["id"],)
        ).fetchall()
        conn.executemany(
            "UPDATE readings SET celsius = ? WHERE id = ?",
            [(to_celsius(parse_temperature(r["raw"]), unit), r["id"]) for r in rows],
        )


def list_loggers(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT number, unit, interval_minutes FROM loggers ORDER BY number")
    return [dict(row) for row in rows]


# --- moves ---


@dataclass(frozen=True)
class Move:
    id: int
    branch: str | None
    fridge: str | None  # None: taken out, in no fridge
    start: datetime | None  # None: from the beginning
    by_upload: bool
    readings: int  # readings shown under this move
    replaced: list[str]  # loggers this move took out of the fridge


def fridge_at(conn: sqlite3.Connection, logger_id: int, time: datetime) -> int | None:
    row = conn.execute(
        "SELECT fridge_id FROM assignments WHERE logger_id = ? AND start <= ?"
        " ORDER BY start DESC, id DESC LIMIT 1",
        (logger_id, to_db(time)),
    ).fetchone()
    return row["fridge_id"] if row else None


def loggers_in(conn: sqlite3.Connection, fridge: int, time: datetime) -> list[int]:
    ids = conn.execute(
        "SELECT DISTINCT logger_id FROM assignments WHERE fridge_id = ?", (fridge,)
    ).fetchall()
    return [r["logger_id"] for r in ids if fridge_at(conn, r["logger_id"], time) == fridge]


def record_move(
    conn: sqlite3.Connection, logger_id: int, fridge: int | None, start: datetime,
    import_id: int | None = None,
) -> None:
    conn.execute(
        "INSERT INTO assignments (logger_id, fridge_id, start, import_id) VALUES (?, ?, ?, ?)",
        (logger_id, fridge, to_db(start), import_id),
    )


def place_logger(
    conn: sqlite3.Connection, logger_id: int, fridge: int, start: datetime,
    import_id: int | None = None,
) -> None:
    """Put a logger in a fridge, taking out the logger it replaces."""
    seen = start if start != BEGINNING else datetime.max
    for other in loggers_in(conn, fridge, seen):
        if other != logger_id:
            record_move(conn, other, None, start, import_id)
    record_move(conn, logger_id, fridge, start, import_id)


def _taken_out_by(conn: sqlite3.Connection, move_id: int) -> list[sqlite3.Row]:
    """The "taken out" entries that exist only because this move replaced another logger."""
    return conn.execute(
        "SELECT out.id, l.number FROM assignments move"
        " JOIN assignments out ON out.start = move.start AND out.logger_id != move.logger_id"
        "   AND out.fridge_id IS NULL"
        " JOIN loggers l ON l.id = out.logger_id"
        " WHERE move.id = ? AND move.fridge_id ="
        "   (SELECT fridge_id FROM assignments before WHERE before.logger_id = out.logger_id"
        "     AND (before.start, before.id) < (out.start, out.id)"
        "     ORDER BY before.start DESC, before.id DESC LIMIT 1)",
        (move_id,),
    ).fetchall()


def add_move(
    conn: sqlite3.Connection, number: str, branch: str, fridge: str, start: datetime
) -> None:
    logger = _require_logger(conn, number)
    with conn:
        place_logger(conn, logger["id"], fridge_id(conn, branch, fridge), start)


def remove_unused_fridges(conn: sqlite3.Connection) -> None:
    """Drop fridges that no move or upload refers to, such as a mistyped one."""
    conn.execute(
        "DELETE FROM fridges WHERE id NOT IN"
        " (SELECT fridge_id FROM assignments WHERE fridge_id IS NOT NULL)"
        " AND id NOT IN (SELECT fridge_id FROM import_items WHERE fridge_id IS NOT NULL)"
    )
    conn.execute("DELETE FROM branches WHERE id NOT IN (SELECT branch_id FROM fridges)")


def _require_move(conn: sqlite3.Connection, move_id: int) -> None:
    if not conn.execute("SELECT 1 FROM assignments WHERE id = ?", (move_id,)).fetchone():
        raise NotFound("Unknown move")


def edit_move(
    conn: sqlite3.Connection, move_id: int, branch: str | None = None,
    fridge: str | None = None, start: datetime | None = None,
) -> None:
    with conn:
        _require_move(conn, move_id)
        if branch is not None and fridge is not None:
            conn.execute(
                "UPDATE assignments SET fridge_id = ? WHERE id = ?",
                (fridge_id(conn, branch, fridge), move_id),
            )
        if start is not None:
            conn.execute("UPDATE assignments SET start = ? WHERE id = ?", (to_db(start), move_id))
        remove_unused_fridges(conn)


def delete_move(conn: sqlite3.Connection, move_id: int) -> None:
    """Delete a move that never happened: the fridge before it covers that period.

    A logger that the move replaced goes back into the fridge.
    """
    with conn:
        _require_move(conn, move_id)
        ids = [move_id, *(row["id"] for row in _taken_out_by(conn, move_id))]
        conn.executemany("DELETE FROM assignments WHERE id = ?", [(i,) for i in ids])
        remove_unused_fridges(conn)


def move_history(conn: sqlite3.Connection, number: str) -> list[Move]:
    logger = _require_logger(conn, number)
    rows = conn.execute(
        "SELECT a.*, f.name AS fridge, b.name AS branch FROM assignments a"
        " LEFT JOIN fridges f ON f.id = a.fridge_id"
        " LEFT JOIN branches b ON b.id = f.branch_id"
        " WHERE a.logger_id = ? ORDER BY a.start, a.id",
        (logger["id"],),
    ).fetchall()
    moves = []
    for row, following in zip(rows, [*rows[1:], None]):
        count = conn.execute(
            "SELECT COUNT(DISTINCT time) FROM readings"
            " WHERE logger_id = ? AND time >= ? AND time < ?",
            (logger["id"], row["start"], following["start"] if following else "9999"),
        ).fetchone()[0]
        start = from_db(row["start"])
        moves.append(
            Move(
                row["id"], row["branch"], row["fridge"], None if start == BEGINNING else start,
                row["import_id"] is not None, count,
                [out["number"] for out in _taken_out_by(conn, row["id"])],
            )
        )
    return moves


# --- readings ---


def fridge_readings(conn: sqlite3.Connection, fridge: int) -> list[Reading]:
    """Every reading that the move history places in this fridge, cleaned."""
    loggers = conn.execute(
        "SELECT DISTINCT l.* FROM loggers l JOIN assignments a ON a.logger_id = l.id"
        " WHERE a.fridge_id = ?",
        (fridge,),
    ).fetchall()
    readings = []
    for logger in loggers:
        interval = timedelta(minutes=logger["interval_minutes"])
        moves = conn.execute(
            "SELECT fridge_id, start FROM assignments WHERE logger_id = ? ORDER BY start, id",
            (logger["id"],),
        ).fetchall()
        # One query per stay in this fridge, not one per reading.
        for move, following in zip(moves, [*moves[1:], None]):
            if move["fridge_id"] != fridge:
                continue
            rows = conn.execute(
                "SELECT time, celsius FROM readings"
                " WHERE logger_id = ? AND time >= ? AND time < ?",
                (logger["id"], move["start"], following["start"] if following else "9999"),
            )
            readings += [
                Reading(from_db(row["time"]), row["celsius"], interval=interval) for row in rows
            ]
    return clean_readings(readings)


def unassigned_readings(conn: sqlite3.Connection) -> dict[str, int]:
    """Readings that no fridge shows, per logger."""
    rows = conn.execute(
        "SELECT l.number, COUNT(DISTINCT r.time) AS total FROM readings r"
        " JOIN loggers l ON l.id = r.logger_id"
        " WHERE (SELECT a.fridge_id FROM assignments a"
        "        WHERE a.logger_id = r.logger_id AND a.start <= r.time"
        "        ORDER BY a.start DESC, a.id DESC LIMIT 1) IS NULL"
        " GROUP BY l.number"
    ).fetchall()
    return {row["number"]: row["total"] for row in rows}
