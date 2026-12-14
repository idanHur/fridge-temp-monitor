"""Turn an uploaded CSV or XLSX file into rows of time and temperature.

Two shapes are understood: a logger file (time + temperature) and Summer's combined
sheet (logger, branch, fridge, time, temperature). Columns may be in any order.
Temperatures are returned as written; unit conversion happens in cleaning.
"""

import csv
import io
import math
import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from openpyxl import load_workbook


class ParseError(ValueError):
    """The file as a whole could not be understood."""


@dataclass(frozen=True)
class ParsedRow:
    line: int
    time: datetime
    temperature: float | None  # None: the logger failed to read (e.g. ERR)
    raw_temperature: str
    logger: str | None = None
    branch: str | None = None
    fridge: str | None = None


@dataclass(frozen=True)
class RejectedRow:
    line: int
    reason: str


@dataclass(frozen=True)
class ParsedFile:
    kind: str  # "logger" or "sheet"
    rows: list[ParsedRow]
    rejected: list[RejectedRow]
    header_unit: str | None  # "C", "F" or None when the header does not say
    columns: dict[str, str]  # what each field was read from, for the preview


# --- single values ---

# Slash and dot dates are day first (Israel).
_TIMESTAMP_FORMATS = [
    f"{day} {clock}"
    for day in ("%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y")
    for clock in ("%H:%M", "%H:%M:%S")
]
_TEMPERATURE = re.compile(r"\s*([+-]?\d+(?:[.,]\d+)?)\s*(?:°\s*[CF]?|[CF])?\s*", re.I)


def parse_timestamp(text: str) -> datetime | None:
    text = re.sub(r"(?<=\d)T(?=\d)", " ", text.strip())
    for fmt in _TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            pass
    return None


def parse_temperature(text: str) -> float | None:
    match = _TEMPERATURE.fullmatch(text)
    return float(match[1].replace(",", ".")) if match else None


def _text(cell: object) -> str:
    if cell is None:
        return ""
    if isinstance(cell, datetime):
        return cell.isoformat(sep=" ")
    return str(cell).strip()


def _temperature(cell: object) -> float | None:
    if isinstance(cell, (int, float)) and not isinstance(cell, bool):
        return float(cell) if math.isfinite(cell) else None
    return parse_temperature(_text(cell))


def _timestamp(cell: object, clock: object = None) -> datetime | None:
    """Read a timestamp from one cell, or from a date cell plus a time cell."""
    if clock is not None:
        day = cell.date() if isinstance(cell, datetime) else cell
        day_text = day.isoformat() if isinstance(day, date) else _text(day)
        clock_text = clock.strftime("%H:%M:%S") if isinstance(clock, time) else _text(clock)
        return parse_timestamp(f"{day_text} {clock_text}")
    if isinstance(cell, datetime):
        # Excel stores times as fractions of a day, so round to the second.
        return (cell + timedelta(microseconds=500_000)).replace(microsecond=0)
    return parse_timestamp(_text(cell))


# --- reading the file into a grid of cells ---


def _decode(data: bytes) -> str:
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    for encoding in ("utf-8-sig", "cp1255"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            pass
    return data.decode("latin-1")


def _read_csv(data: bytes) -> list[list[object]]:
    text = _decode(data)
    sample = [line for line in text.splitlines() if line.strip()][:30]
    # Ties go to the earlier one: "3,8" in a semicolon file must not win over ";".
    delimiter = max("\t;,", key=lambda mark: sum(mark in line for line in sample))
    return list(csv.reader(io.StringIO(text), delimiter=delimiter))


def _read_xlsx(data: bytes) -> list[list[object]]:
    try:
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        try:
            return [list(row) for row in book.worksheets[0].iter_rows(values_only=True)]
        finally:
            book.close()
    except Exception as error:  # openpyxl raises many unrelated types
        raise ParseError("This Excel file could not be opened.") from error


# --- finding the columns ---

_HEADERS = {
    "timestamp": {"timestamp", "datetime", "date time", "date and time", "תאריך ושעה"},
    "date": {"date", "תאריך"},
    "time": {"time", "שעה", "זמן"},
    "temperature": {"temp", "temperature", "value", "reading", "טמפרטורה"},
    "logger": {"logger", "logger id", "logger no", "logger number"},
    "branch": {"branch"},
    "fridge": {"fridge"},
}
_FAHRENHEIT = re.compile(r"℉|°\s*f\b|\(\s*f\s*\)|fahrenheit|\bdeg\s*f\b", re.I)
_CELSIUS = re.compile(r"℃|°\s*c\b|\(\s*c\s*\)|celsius|\bdeg\s*c\b", re.I)


def _header_field(cell: object) -> str | None:
    name = _text(cell).lower()
    name = re.sub(r"\(.*?\)|\[.*?\]|°\s*[cf]?|℃|℉", " ", name)
    name = " ".join(re.sub(r"[^\w]|_", " ", name).split())
    name = re.sub(r" (c|f|celsius|fahrenheit)$", "", name)
    return next((field for field, names in _HEADERS.items() if name in names), None)


def _unit_in(header: str) -> str | None:
    if _FAHRENHEIT.search(header):
        return "F"
    return "C" if _CELSIUS.search(header) else None


def _find_header(grid: list[list[object]]) -> tuple[int, dict[str, int]] | None:
    for index, row in enumerate(grid[:20]):
        found: dict[str, int] = {}
        for column, cell in enumerate(row):
            field = _header_field(cell)
            if field:
                found.setdefault(field, column)
        if "temperature" in found and found.keys() & {"timestamp", "date", "time"}:
            return index, found
    return None


def _is_counter(values: list[float]) -> bool:
    return len(values) > 1 and all(b - a == 1 for a, b in zip(values, values[1:]))


def _guess_columns(grid: list[list[object]]) -> tuple[int, dict[str, int]] | None:
    """No recognised header: work out the columns from the values themselves.

    Returns the index of the row before the first reading, and the columns.
    """
    start = next(
        (i for i, row in enumerate(grid) if any(_timestamp(cell) for cell in row)), None
    )
    if start is None:
        return None
    rows = [row for row in grid[start:] if any(_text(cell) for cell in row)]
    width = max(len(row) for row in rows)
    columns = [[row[i] if i < len(row) else None for row in rows] for i in range(width)]

    times = [sum(_timestamp(cell) is not None for cell in column) for column in columns]
    time_column = times.index(max(times))

    candidates = []
    for i, column in enumerate(columns):
        numbers = [n for n in map(_temperature, column) if n is not None]
        if i != time_column and len(numbers) * 2 >= len(rows) and not _is_counter(numbers):
            has_fraction = any(not n.is_integer() for n in numbers)
            candidates.append((not has_fraction, i))
    if not candidates:
        return None
    return start - 1, {"timestamp": time_column, "temperature": min(candidates)[1]}


# --- putting it together ---


def parse_file(data: bytes, filename: str) -> ParsedFile:
    is_excel = filename.lower().endswith((".xlsx", ".xlsm")) or data.startswith(b"PK")
    grid = _read_xlsx(data) if is_excel else _read_csv(data)

    located = _find_header(grid) or _guess_columns(grid)
    if located is None:
        raise ParseError("Could not find a time column and a temperature column.")
    header_index, columns = located
    header = grid[header_index] if header_index >= 0 else []

    def name_of(column: int) -> str:
        named = _text(header[column]) if column < len(header) else ""
        return named or f"column {column + 1}"

    kind = "sheet" if {"logger", "branch", "fridge"} <= columns.keys() else "logger"
    time_column = columns.get("timestamp", columns.get("date", columns.get("time")))
    clock_column = (
        columns.get("time") if "timestamp" not in columns and "date" in columns else None
    )

    rows: list[ParsedRow] = []
    rejected: list[RejectedRow] = []
    for index in range(header_index + 1, len(grid)):
        cells = grid[index]
        if not any(_text(cell) for cell in cells):
            continue
        line = index + 1

        def cell(column: int | None) -> object:
            return cells[column] if column is not None and column < len(cells) else None

        clock = cell(clock_column) if clock_column is not None else None
        when = _timestamp(cell(time_column), clock)
        if when is None:
            shown = " ".join(filter(None, (_text(cell(time_column)), _text(clock))))
            rejected.append(RejectedRow(line, f"Time not understood: '{shown}'"))
            continue

        labels = {}
        if kind == "sheet":
            labels = {f: _text(cell(columns[f])) for f in ("logger", "branch", "fridge")}
            missing = [field for field, value in labels.items() if not value]
            if missing:
                rejected.append(RejectedRow(line, f"Missing {', '.join(missing)}"))
                continue

        raw = cell(columns["temperature"])
        rows.append(ParsedRow(line, when, _temperature(raw), _text(raw), **labels))

    if not rows:
        raise ParseError("No readings found in this file.")

    return ParsedFile(
        kind=kind,
        rows=rows,
        rejected=rejected,
        header_unit=_unit_in(name_of(columns["temperature"])),
        columns={field: name_of(column) for field, column in columns.items()},
    )
