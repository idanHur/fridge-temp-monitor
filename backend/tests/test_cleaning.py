from datetime import datetime

import pytest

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


def at(clock: str) -> datetime:
    return datetime.fromisoformat(f"2026-09-14 {clock}")


def logger_file(header: str, *temps):
    lines = [f"Time,{header}"] + [f"2026-09-14 {6 + i:02}:00,{t}" for i, t in enumerate(temps)]
    return parse_file("\n".join(lines).encode(), "TL-1.csv")


# --- units ---


@pytest.mark.parametrize(
    "value, unit, celsius",
    [(38.3, "F", 3.5), (41.0, "F", 5.0), (32.0, "F", 0.0), (3.8, "C", 3.8)],
)
def test_converts_to_celsius(value, unit, celsius):
    assert to_celsius(value, unit) == celsius


def test_a_failed_reading_stays_failed_after_conversion():
    assert to_celsius(None, "F") is None


@pytest.mark.parametrize(
    "header, temps, unit",
    [
        ("Temp", [38.3, 39.0], "F"),
        ("Temp", [3.8, 4.1], "C"),
        ("Temp", [3.8, 4.1, 40.0], "C"),  # one odd value does not decide
        ("Temp", [32.0, 32.0], "F"),
        ("Temp", ["ERR"], "C"),
        ("Temp (F)", [3.0], "F"),  # the header wins over the values
        ("Temp (°C)", [35.0], "C"),
    ],
)
def test_suggests_the_unit_of_a_logger_file(header, temps, unit):
    assert suggest_units(logger_file(header, *temps)) == {None: unit}


def test_suggests_a_unit_per_logger_in_the_combined_sheet():
    units = suggest_units(parse_file(SAMPLE.read_bytes(), SAMPLE.name))

    assert units == {"TL-0512": "C", "TL-0417": "C", "TL-0231": "F", "TL-0388": "C"}


def test_one_sheet_header_does_not_decide_for_every_logger():
    sheet = parse_file(
        b"Logger,Branch,Fridge,Time,Temp (C)\nTL-1,Haifa,Dairy,2026-09-14 06:00,38.3\n",
        "week.csv",
    )

    assert suggest_units(sheet) == {"TL-1": "F"}


# --- order and duplicates ---


def test_sorts_by_time():
    cleaned = clean_readings([Reading(at("06:15"), 2.0), Reading(at("05:45"), 1.0)])

    assert [r.celsius for r in cleaned] == [1.0, 2.0]


def test_counts_an_identical_reading_once():
    cleaned = clean_readings([Reading(at("06:15"), 3.9), Reading(at("06:15"), 3.9)])

    assert cleaned == [Reading(at("06:15"), 3.9)]


def test_keeps_the_warmer_of_two_different_readings_and_flags_it():
    cleaned = clean_readings([Reading(at("06:15"), 6.0), Reading(at("06:15"), 3.9)])

    assert cleaned == [Reading(at("06:15"), 6.0, conflict=True)]


def test_a_real_value_beats_a_failed_reading_without_a_flag():
    cleaned = clean_readings([Reading(at("06:15"), None), Reading(at("06:15"), 3.9)])

    assert cleaned == [Reading(at("06:15"), 3.9)]


def test_two_failed_readings_stay_one_failed_reading():
    cleaned = clean_readings([Reading(at("06:15"), None), Reading(at("06:15"), None)])

    assert cleaned == [Reading(at("06:15"), None)]


# --- names ---


@pytest.mark.parametrize("name", ["tel aviv", " Tel  Aviv ", "TELAVIV"])
def test_names_match_ignoring_case_and_spaces(name):
    assert name_key(name) == name_key("Tel Aviv")


def test_different_names_stay_different():
    assert name_key("Display 2") != name_key("Display 3")


def test_logger_numbers_match_ignoring_case_and_spaces():
    assert logger_key(" tl - 0512 ") == "TL-0512"
    assert logger_key("TL-0512") != logger_key("TL-0513")
