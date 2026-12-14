"""Make parsed rows comparable: one unit, one order, one reading per time."""

import statistics
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from app.domain.parsing import ParsedFile

# A working fridge never averages 32 °C, but 32-45 °F is exactly fridge range.
FAHRENHEIT_FROM = 32.0
# Starting value for the setting; each logger then has its own interval.
DEFAULT_INTERVAL = timedelta(minutes=15)


@dataclass(frozen=True)
class Reading:
    time: datetime
    celsius: float | None  # None: the logger failed to read
    conflict: bool = False  # two different values were reported for this time
    interval: timedelta = DEFAULT_INTERVAL  # how often its logger records


def name_key(name: str) -> str:
    """Key for matching branch and fridge names: "tel aviv" is "Tel Aviv"."""
    return "".join(name.split()).casefold()


def logger_key(number: str) -> str:
    return "".join(number.split()).upper()


def to_celsius(value: float | None, unit: str) -> float | None:
    if value is None or unit == "C":
        return value
    return round((value - 32) * 5 / 9, 2)


def suggest_units(parsed: ParsedFile) -> dict[str | None, str]:
    """Suggest "C" or "F" per logger (key None for a logger file, which has no number).

    Only a suggestion: the user confirms it once per logger.
    """
    values: dict[str | None, list[float]] = {}
    for row in parsed.rows:
        key = logger_key(row.logger) if row.logger else None
        values.setdefault(key, [])
        if row.temperature is not None:
            values[key].append(row.temperature)

    # A combined sheet has one column title for many loggers, so only values count there.
    header = parsed.header_unit if parsed.kind == "logger" else None

    def unit_of(numbers: list[float]) -> str:
        if header:
            return header
        return "F" if numbers and statistics.median(numbers) >= FAHRENHEIT_FROM else "C"

    return {key: unit_of(numbers) for key, numbers in values.items()}


def clean_readings(readings: Iterable[Reading]) -> list[Reading]:
    """Sort one logger's readings by time and keep one per time.

    Of two different temperatures the warmer is kept, so a problem is never hidden.
    """
    by_time: dict[datetime, Reading] = {}
    for reading in readings:
        kept = by_time.get(reading.time)
        if kept is None or kept.celsius is None:
            by_time[reading.time] = reading
        elif reading.celsius is not None and reading.celsius != kept.celsius:
            warmer = max(kept.celsius, reading.celsius)
            by_time[reading.time] = replace(kept, celsius=warmer, conflict=True)
    return [by_time[time] for time in sorted(by_time)]
