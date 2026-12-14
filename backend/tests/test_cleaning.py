from datetime import datetime

from app.domain.cleaning import (
    Reading,
    clean_readings,
    logger_key,
    name_key,
    suggest_units,
    to_celsius,
)
from app.domain.parsing import parse_file
from tests.test_parsing import SAMPLE

SIX = datetime(2026, 9, 14, 6, 0)
LATER = datetime(2026, 9, 14, 6, 15)


def test_converts_fahrenheit():
    assert [to_celsius(v, "F") for v in (38.3, 41.0, None)] == [3.5, 5.0, None]


def test_suggests_a_unit_per_logger_in_the_combined_sheet():
    units = suggest_units(parse_file(SAMPLE.read_bytes(), SAMPLE.name))

    assert units == {"TL-0512": "C", "TL-0417": "C", "TL-0231": "F", "TL-0388": "C"}


def test_a_logger_files_own_header_decides_its_unit():
    parsed = parse_file("Time,Temp (°C)\n2026-09-14 06:00,35\n".encode(), "TL-1.csv")

    assert suggest_units(parsed) == {None: "C"}


def test_sorts_and_counts_an_identical_reading_once():
    cleaned = clean_readings([Reading(LATER, 3.9), Reading(SIX, 3.8), Reading(LATER, 3.9)])

    assert cleaned == [Reading(SIX, 3.8), Reading(LATER, 3.9)]


def test_keeps_the_warmer_of_two_different_readings_and_flags_it():
    cleaned = clean_readings([Reading(SIX, 6.0), Reading(SIX, 3.9), Reading(SIX, None)])

    assert cleaned == [Reading(SIX, 6.0, conflict=True)]


def test_names_and_logger_numbers_match_despite_typing_differences():
    assert name_key("tel aviv") == name_key(" Tel  Aviv ")
    assert name_key("Display 2") != name_key("Display 3")
    assert logger_key(" tl - 0512 ") == "TL-0512"
