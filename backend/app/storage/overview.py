"""Every fridge with its current logger and status."""

import sqlite3
from dataclasses import dataclass
from datetime import datetime

from app.domain.status import LEVELS, FridgeStatus, assess_fridge
from app.storage import repository as repo


@dataclass(frozen=True)
class FridgeView:
    id: int
    branch: str
    fridge: str
    logger: str | None
    status: FridgeStatus


@dataclass(frozen=True)
class Overview:
    fridges: list[FridgeView]  # worst first
    newest: datetime | None  # latest reading uploaded


def assess_all(conn: sqlite3.Connection) -> Overview:
    newest_text = conn.execute("SELECT MAX(time) FROM readings").fetchone()[0]
    newest = repo.from_db(newest_text) if newest_text else None
    limit = repo.settings(conn).limit
    numbers = dict(conn.execute("SELECT id, number FROM loggers").fetchall())

    views = []
    rows = conn.execute(
        "SELECT f.id, f.name AS fridge, b.name AS branch FROM fridges f"
        " JOIN branches b ON b.id = f.branch_id"
    ).fetchall()
    for row in rows:
        current = repo.loggers_in(conn, row["id"], datetime.max)
        status = assess_fridge(
            repo.fridge_readings(conn, row["id"]),
            limit=limit,
            newest=newest or datetime.min,
            has_logger=bool(current),
        )
        logger = numbers[current[0]] if current else None
        views.append(FridgeView(row["id"], row["branch"], row["fridge"], logger, status))

    views.sort(key=lambda v: (LEVELS.index(v.status.level), v.branch, v.fridge))
    return Overview(views, newest)
