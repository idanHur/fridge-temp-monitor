"""Overview, one fridge, and the inspector's CSV."""

import csv
import io
import sqlite3
from datetime import date, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.api.common import attention, database
from app.domain.incidents import find_gaps, find_incidents
from app.storage import repository as repo
from app.storage.overview import FridgeView, assess_all

router = APIRouter(prefix="/api")
Database = Annotated[sqlite3.Connection, Depends(database)]
From = Annotated[date | None, Query(alias="from")]

KIND_LABELS = {
    "incident": "Above limit",
    "spike": "Brief spike, possibly a door opening",
    "unconfirmed": "Unconfirmed high reading",
}


@router.get("/fridges")
def overview(db: Database):
    found = assess_all(db)
    return {
        "newest": found.newest,
        "settings": repo.settings(db),
        "attention": attention(db, found, datetime.now()),
        "fridges": [
            {
                "id": v.id, "branch": v.branch, "fridge": v.fridge, "logger": v.logger,
                "level": v.status.level, "issues": v.status.issues,
                "latest_celsius": v.status.latest_celsius, "last_time": v.status.last_time,
            }
            for v in found.fridges
        ],
    }


def _history(db: sqlite3.Connection, fridge: int, first: date | None, last: date | None) -> dict:
    """Readings, incidents and gaps touching the dates (both included).

    Incidents are worked out on all readings first, so one is never cut at a date edge.
    """
    start = datetime.combine(first, time.min) if first else datetime.min
    end = datetime.combine(last, time.max) if last else datetime.max
    readings = repo.fridge_readings(db, fridge)
    return {
        "readings": [r for r in readings if start <= r.time <= end],
        "incidents": [
            i for i in find_incidents(readings, repo.settings(db).limit)
            if i.start <= end and i.end >= start
        ],
        "gaps": [g for g in find_gaps(readings) if g.start <= end and g.end >= start],
    }


def _view(db: sqlite3.Connection, fridge_id: int) -> FridgeView:
    found = next((v for v in assess_all(db).fridges if v.id == fridge_id), None)
    if found is None:
        raise repo.NotFound("Unknown fridge")
    return found


@router.get("/fridges/{fridge_id}")
def detail(db: Database, fridge_id: int, first: From = None, to: date | None = None):
    view = _view(db, fridge_id)
    history = _history(db, fridge_id, first, to)
    return {
        "id": view.id, "branch": view.branch, "fridge": view.fridge, "logger": view.logger,
        "level": view.status.level, "issues": view.status.issues,
        "settings": repo.settings(db),
        "readings": history["readings"],
        "incidents": [
            {
                "kind": i.kind, "label": KIND_LABELS[i.kind], "start": i.start, "end": i.end,
                "duration_minutes": i.duration // timedelta(minutes=1), "peak": i.peak,
                "at_least": i.at_least, "open": i.open,
                "without_data_minutes": i.without_data // timedelta(minutes=1),
            }
            for i in history["incidents"]
        ],
        "gaps": history["gaps"],
    }


def _safe(text: str) -> str:
    """Stop a spreadsheet from running a name that looks like a formula."""
    return f"'{text}" if text.startswith(("=", "+", "-", "@")) else text


@router.get("/report.csv")
def report(db: Database, fridge_id: int | None = None, first: From = None, to: date | None = None):
    settings = repo.settings(db)
    unit = settings.display_unit

    def shown(celsius: float) -> float:
        return round(celsius * 9 / 5 + 32 if unit == "F" else celsius, 1)

    def when(value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M")

    views = [_view(db, fridge_id)] if fridge_id is not None else assess_all(db).fridges
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([
        "Branch", "Fridge", "What", "From", "To", "Minutes", "At least",
        f"Peak °{unit}", f"Limit °{unit}",
    ])
    for view in sorted(views, key=lambda v: (v.branch, v.fridge)):
        history = _history(db, view.id, first, to)

        def row(what, start=None, end=None, at_least=False, peak=None):
            writer.writerow([
                _safe(view.branch), _safe(view.fridge), what,
                when(start) if start else "", when(end) if end else "",
                (end - start) // timedelta(minutes=1) if start else "",
                "yes" if at_least else "",
                shown(peak) if peak is not None else "", shown(settings.limit),
            ])

        valid = [r for r in history["readings"] if r.celsius is not None]
        failed = [r for r in history["readings"] if r.celsius is None]
        if valid:
            row("Data covers", valid[0].time, valid[-1].time)
        else:
            row("No data for these dates")
        for reading in failed:
            row("Failed reading", reading.time, reading.time)
        if not valid:
            continue
        if not history["incidents"]:
            row("No reading above the limit")
        for i in history["incidents"]:
            row(KIND_LABELS[i.kind], i.start, i.end, i.at_least, i.peak)
        for gap in history["gaps"]:
            row("No data", gap.start, gap.end)

    # The byte order mark lets Excel read Hebrew names.
    return Response(
        out.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="fridge-report.csv"'},
    )
