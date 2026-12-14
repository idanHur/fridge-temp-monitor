import io
from datetime import date, datetime, time
from pathlib import Path

import pytest
from openpyxl import Workbook

from app.domain.parsing import (
    ParseError,
    parse_file,
    parse_temperature,
    parse_timestamp,
)

SAMPLE = Path(__file__).parents[2] / "samples" / "summer_week.csv"
SIX = datetime(2026, 9, 14, 6, 0)


def csv(text: str, encoding: str = "utf-8"):
    return parse_file(text.encode(encoding), "file.csv")


def xlsx(*rows):
    book = Workbook()
    for row in rows:
        book.active.append(row)
    buffer = io.BytesIO()
    book.save(buffer)
    return parse_file(buffer.getvalue(), "file.xlsx")


def values(parsed):
    return [(row.time, row.temperature) for row in parsed.rows]


# --- single values ---


@pytest.mark.parametrize(
    "text",
    [
        "2026-09-14 06:00",
        "2026-09-14 06:00:00",
        "2026-09-14T06:00",
        "14/09/2026 06:00",
        "14.09.2026 06:00",
        " 14/9/2026 6:00 ",
    ],
)
def test_reads_timestamps(text):
    assert parse_timestamp(text) == SIX


def test_slash_dates_are_day_first():
    assert parse_timestamp("03/04/2026 06:00") == datetime(2026, 4, 3, 6, 0)


@pytest.mark.parametrize(
    "text", ["", "yesterday", "2026-13-01 06:00", "09/14/2026 06:00", "2026-09-14"]
)
def test_rejects_what_is_not_a_timestamp(text):
    assert parse_timestamp(text) is None


@pytest.mark.parametrize(
    "text, expected",
    [("3.8", 3.8), (" 4 ", 4.0), ("-1.5", -1.5), ("3,8", 3.8), ("4.1°C", 4.1), ("38.3 F", 38.3)],
)
def test_reads_temperatures(text, expected):
    assert parse_temperature(text) == expected


@pytest.mark.parametrize("text", ["ERR", "", "--", "nan", "inf", "3.8.1"])
def test_unreadable_temperature_is_none(text):
    assert parse_temperature(text) is None


# --- logger files (time and temperature only) ---


def test_reads_a_logger_file():
    parsed = csv("Time,Temp\n2026-09-14 06:00,3.8\n2026-09-14 06:15,3.9\n")

    assert parsed.kind == "logger"
    assert values(parsed) == [(SIX, 3.8), (datetime(2026, 9, 14, 6, 15), 3.9)]
    assert parsed.rejected == []


@pytest.mark.parametrize(
    "text",
    [
        "Temp,Time\n3.8,2026-09-14 06:00\n",
        "Time;Temp\n2026-09-14 06:00;3,8\n",
        "Time\tTemp\n2026-09-14 06:00\t3.8\n",
        "Timestamp,Temperature (°C)\n2026-09-14 06:00,3.8\n",
        "Date,Time,Temp\n14/09/2026,06:00,3.8\n",
        "No.,Date/Time,Temperature\n1,2026-09-14 06:00,3.8\n",
        "Logger export\nSerial: 123\n\nTime,Temp\n2026-09-14 06:00,3.8\n",
    ],
    ids=["moved", "semicolon", "tab", "renamed", "date+time", "extra-column", "preamble"],
)
def test_copes_with_different_layouts(text):
    assert values(csv(text)) == [(SIX, 3.8)]


def test_finds_columns_by_their_values_when_there_is_no_header():
    parsed = csv("1,2026-09-14 06:00,3.8\n2,2026-09-14 06:15,3.9\n3,2026-09-14 06:30,ERR\n")

    assert [row.temperature for row in parsed.rows] == [3.8, 3.9, None]


def test_finds_columns_by_their_values_when_headers_are_unknown():
    assert values(csv("aaa,bbb\n3.8,2026-09-14 06:00\n")) == [(SIX, 3.8)]


@pytest.mark.parametrize("encoding", ["utf-8-sig", "utf-16", "cp1255"])
def test_reads_common_encodings(encoding):
    parsed = csv("תאריך ושעה,טמפרטורה\n2026-09-14 06:00,3.8\n", encoding)

    assert values(parsed) == [(SIX, 3.8)]


def test_err_is_kept_as_a_failed_reading():
    [row] = csv("Time,Temp\n2026-09-14 06:00,ERR\n").rows

    assert row.temperature is None
    assert row.raw_temperature == "ERR"


def test_rows_without_a_readable_time_are_rejected_with_line_number():
    parsed = csv("Time,Temp\n2026-09-14 06:00,3.8\nbroken,4.0\n\n")

    assert len(parsed.rows) == 1
    [bad] = parsed.rejected
    assert bad.line == 3
    assert "broken" in bad.reason


@pytest.mark.parametrize(
    "header, unit",
    [("Temp (F)", "F"), ("Temperature °F", "F"), ("Temp (°C)", "C"), ("Temp", None)],
)
def test_reports_the_unit_named_in_the_header(header, unit):
    assert csv(f"Time,{header}\n2026-09-14 06:00,38.3\n").header_unit == unit


@pytest.mark.parametrize(
    "text",
    ["", "hello\nworld\n", "Name,Phone\nDana,050\n", "Time,Temp\n"],
    ids=["empty", "one-column", "unrelated", "header-only"],
)
def test_refuses_files_it_cannot_understand(text):
    with pytest.raises(ParseError):
        csv(text)


# --- combined sheet ---


def test_reads_summers_sample_rows():
    parsed = parse_file(SAMPLE.read_bytes(), SAMPLE.name)

    assert parsed.kind == "sheet"
    assert len(parsed.rows) == 16
    assert parsed.rejected == []
    haifa_err = parsed.rows[12]
    assert (haifa_err.logger, haifa_err.branch, haifa_err.fridge) == ("TL-0231", "Haifa", "Dairy")
    assert haifa_err.time == datetime(2026, 9, 14, 6, 30)
    assert haifa_err.temperature is None


def test_sheet_row_without_logger_branch_or_fridge_is_rejected():
    parsed = csv(
        "Logger,Branch,Fridge,Time,Temp\n"
        "TL-1,Haifa,Dairy,2026-09-14 06:00,3\n"
        "TL-1,,Dairy,2026-09-14 06:15,3\n"
    )

    assert len(parsed.rows) == 1
    assert parsed.rejected[0].line == 3


# --- Excel ---


def test_reads_xlsx_with_real_date_cells():
    parsed = xlsx(["Time", "Temp"], [SIX, 3.8], ["14/09/2026 06:15", "ERR"])

    assert values(parsed) == [(SIX, 3.8), (datetime(2026, 9, 14, 6, 15), None)]


def test_reads_xlsx_with_separate_date_and_time_cells():
    parsed = xlsx(["Date", "Time", "Temp"], [date(2026, 9, 14), time(6, 0), 3.8])

    assert values(parsed) == [(SIX, 3.8)]


def test_refuses_a_broken_xlsx():
    with pytest.raises(ParseError):
        parse_file(b"not a workbook", "file.xlsx")
