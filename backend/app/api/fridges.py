"""Overview, one fridge, and the inspector's report files."""

import csv
import io
import sqlite3
from datetime import date, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from openpyxl import Workbook
from openpyxl.styles import Font

from app.api.common import attention, database
from app.domain.incidents import Incident, find_gaps, find_incidents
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


def _incident(i: Incident) -> dict:
    return {
        "kind": i.kind, "label": KIND_LABELS[i.kind], "start": i.start, "end": i.end,
        "duration_minutes": i.duration // timedelta(minutes=1), "peak": i.peak,
        "at_least": i.at_least, "open": i.open,
        "without_data_minutes": i.without_data // timedelta(minutes=1),
    }


@router.get("/fridges/{fridge_id}")
def detail(db: Database, fridge_id: int, first: From = None, to: date | None = None):
    view = _view(db, fridge_id)
    history = _history(db, fridge_id, first, to)
    return {
        "id": view.id, "branch": view.branch, "fridge": view.fridge, "logger": view.logger,
        "level": view.status.level, "issues": view.status.issues,
        "last_time": view.status.last_time,
        "settings": repo.settings(db),
        "readings": history["readings"],
        "incidents": [_incident(i) for i in history["incidents"]],
        "gaps": history["gaps"],
    }


def _report(
    db: sqlite3.Connection, fridge_id: int | None, first: date | None, to: date | None
) -> list[dict]:
    """What the inspector is told, shared by the screen and the CSV."""
    views = [_view(db, fridge_id)] if fridge_id is not None else assess_all(db).fridges
    report = []
    for view in sorted(views, key=lambda v: (v.branch, v.fridge)):
        history = _history(db, view.id, first, to)
        valid = [r.time for r in history["readings"] if r.celsius is not None]
        report.append({
            "id": view.id, "branch": view.branch, "fridge": view.fridge,
            # A failed reading is not data.
            "covers": {"start": valid[0], "end": valid[-1]} if valid else None,
            "failed": [r.time for r in history["readings"] if r.celsius is None],
            "incidents": [_incident(i) for i in history["incidents"]] if valid else [],
            "gaps": history["gaps"],
        })
    return report


@router.get("/report")
def report(db: Database, fridge_id: int | None = None, first: From = None, to: date | None = None):
    return {"settings": repo.settings(db), "fridges": _report(db, fridge_id, first, to)}


def _safe(text: str) -> str:
    """Stop a spreadsheet from running a name that looks like a formula."""
    return f"'{text}" if text.startswith(("=", "+", "-", "@")) else text


def _report_table(
    db: sqlite3.Connection, fridge_id: int | None, first: date | None, to: date | None
) -> tuple[list[list], str]:
    """The report as rows (header first), and a file name stating its dates."""
    settings = repo.settings(db)
    unit = settings.display_unit

    def shown(celsius: float) -> float:
        return round(celsius * 9 / 5 + 32 if unit == "F" else celsius, 1)

    table = [[
        "Branch", "Fridge", "What", "From", "To", "Minutes", "Could be longer?",
        f"Peak °{unit}", f"Limit °{unit}",
    ]]
    report = _report(db, fridge_id, first, to)
    for fridge in report:

        def row(what, start=None, end=None, longer=None, peak=None):
            table.append([
                _safe(fridge["branch"]), _safe(fridge["fridge"]), what, start, end,
                (end - start) // timedelta(minutes=1) if start else None,
                "Not relevant" if longer is None else "Yes" if longer else "No",
                shown(peak) if peak is not None else None, shown(settings.limit),
            ])

        covers = fridge["covers"]
        if covers:
            row("Data covers", covers["start"], covers["end"])
        else:
            row("No data for these dates")
        for failed in fridge["failed"]:
            row("Failed reading", failed, failed)
        if not covers:
            continue
        if not fridge["incidents"]:
            row("No reading above the limit")
        for i in fridge["incidents"]:
            row(i["label"], i["start"], i["end"], i["at_least"], i["peak"])
        for gap in fridge["gaps"]:
            row("No data", gap.start, gap.end)

    # Dates not asked for are taken from the data.
    covered = [f["covers"] for f in report if f["covers"]]
    start = first or min((c["start"].date() for c in covered), default=None)
    end = to or max((c["end"].date() for c in covered), default=None)
    name = f"fridge-report_{start}_to_{end}" if start and end else "fridge-report_no-data"
    return table, name


def _attachment(filename: str) -> dict[str, str]:
    return {"Content-Disposition": f'attachment; filename="{filename}"'}


def _as_text(value: object) -> object:
    return value.strftime("%Y-%m-%d %H:%M") if isinstance(value, datetime) else value


@router.get("/report.csv")
def report_csv(
    db: Database, fridge_id: int | None = None, first: From = None, to: date | None = None
):
    table, name = _report_table(db, fridge_id, first, to)
    out = io.StringIO()
    csv.writer(out).writerows([_as_text(value) for value in row] for row in table)
    # The byte order mark lets Excel read Hebrew names.
    return Response(
        out.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers=_attachment(f"{name}.csv"),
    )


@router.get("/report.xlsx")
def report_excel(
    db: Database, fridge_id: int | None = None, first: From = None, to: date | None = None
):
    """The same rows as the CSV, but a format that can keep column widths."""
    table, name = _report_table(db, fridge_id, first, to)
    book = Workbook()
    sheet = book.active
    sheet.title = "Fridge report"
    for row in table:
        sheet.append(row)
    for cells in sheet.iter_cols():
        for cell in cells:
            if isinstance(cell.value, datetime):
                cell.number_format = "yyyy-mm-dd hh:mm"
        longest = max(len(str(_as_text(cell.value) or "")) for cell in cells)
        # Room to spare: a date shown in a too narrow column turns into ####.
        sheet.column_dimensions[cells[0].column_letter].width = longest + 4
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    out = io.BytesIO()
    book.save(out)
    return Response(
        out.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=_attachment(f"{name}.xlsx"),
    )
