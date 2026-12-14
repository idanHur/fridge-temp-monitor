import io
from datetime import datetime
from pathlib import Path

import pytest
from openpyxl import Workbook

from app.domain.parsing import ParseError, parse_file, parse_temperature, parse_timestamp

SAMPLE = Path(__file__).parents[2] / "samples" / "summer_week.csv"
SIX = datetime(2026, 9, 14, 6, 0)


def csv(text: str, encoding: str = "utf-8"):
    return parse_file(text.encode(encoding), "file.csv")


def values(parsed):
    return [(row.time, row.temperature) for row in parsed.rows]


def test_reads_both_date_styles_day_first():
    assert parse_timestamp("2026-09-14 06:00") == SIX
    assert parse_timestamp("14/09/2026 06:00:00") == SIX
    assert parse_timestamp("09/14/2026 06:00") is None


def test_reads_temperatures_and_treats_junk_as_unreadable():
    assert [parse_temperature(t) for t in ("3.8", "3,8", "-1°C")] == [3.8, 3.8, -1.0]
    assert [parse_temperature(t) for t in ("ERR", "", "nan")] == [None, None, None]


@pytest.mark.parametrize(
    "text",
    [
        "Temp,Time\n3.8,2026-09-14 06:00\n",
        "Time;Temp\n2026-09-14 06:00;3,8\n",
        "Date\tTime\tTemperature (°C)\n14/09/2026\t06:00\t3.8\n",
        "Serial: 123\n\nTime,Temp\n2026-09-14 06:00,3.8\n",
        "1,2026-09-14 06:00,3.8\n",
    ],
    ids=["moved-columns", "semicolon", "split-date-tab", "preamble", "no-header"],
)
def test_copes_with_different_layouts(text):
    assert values(csv(text)) == [(SIX, 3.8)]


def test_keeps_err_readings_and_rejects_rows_without_a_time():
    parsed = csv("Time,Temp\n2026-09-14 06:00,ERR\nbroken,4.0\n")

    assert values(parsed) == [(SIX, None)]
    assert parsed.rows[0].raw_temperature == "ERR"
    assert parsed.rejected[0].line == 3


def test_reads_a_hebrew_windows_file_and_the_unit_in_its_header():
    parsed = csv("תאריך ושעה,טמפרטורה (F)\n2026-09-14 06:00,38.3\n", "cp1255")

    assert values(parsed) == [(SIX, 38.3)]
    assert parsed.header_unit == "F"


def test_reads_summers_sample_rows():
    parsed = parse_file(SAMPLE.read_bytes(), SAMPLE.name)

    assert (parsed.kind, len(parsed.rows), parsed.rejected) == ("sheet", 16, [])
    err = parsed.rows[12]
    assert (err.logger, err.branch, err.fridge, err.temperature) == ("TL-0231", "Haifa", "Dairy", None)


def test_reads_excel():
    book = Workbook()
    book.active.append(["Time", "Temp"])
    book.active.append([SIX, 3.8])
    buffer = io.BytesIO()
    book.save(buffer)

    assert values(parse_file(buffer.getvalue(), "file.xlsx")) == [(SIX, 3.8)]


def test_refuses_files_it_cannot_understand():
    for data, name in [(b"", "a.csv"), (b"Name,Phone\nDana,050\n", "a.csv"), (b"junk", "a.xlsx")]:
        with pytest.raises(ParseError):
            parse_file(data, name)
