"""How is each fridge doing, and what should Summer look at first?

"Now" means the newest reading uploaded, not the clock: files arrive weekly.
Issues carry numbers and times, not sentences, so the UI can show °C or °F.
"""

import statistics
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.domain.cleaning import Reading
from app.domain.incidents import find_gaps, find_incidents

WARMING_RISE = 1.0  # °C
RECENT = timedelta(days=7)
STALE_AFTER = timedelta(days=2)
DAY = timedelta(days=1)

# Lower is worse; used to sort fridges and the attention list.
LEVELS = ("problem", "warning", "no_data", "ok")
_LEVEL_OF = {
    "open_incident": "problem",
    "warming": "warning",
    "recent_incident": "warning",
    "unconfirmed": "warning",
    "gap": "warning",
    "stale": "no_data",
    "no_logger": "no_data",
    "no_data": "no_data",
    "old_data": "no_data",
}


@dataclass(frozen=True)
class Issue:
    kind: str
    start: datetime | None = None
    end: datetime | None = None
    value: float | None = None  # peak or rise in °C, or age in days for old_data


@dataclass(frozen=True)
class FridgeStatus:
    level: str
    issues: list[Issue]  # worst first
    latest_celsius: float | None
    last_time: datetime | None


@dataclass(frozen=True)
class AttentionItem:
    fridge_id: int | None  # None: about all the data
    issue: Issue


def warming_rise(readings: list[Reading]) -> float | None:
    """Rise of the last day's median over the median of the 3 days before it.

    Medians ignore door openings. None without two full days of history.
    """
    valid = [r for r in readings if r.celsius is not None]
    if not valid or valid[-1].time - valid[0].time < 2 * DAY - valid[-1].interval:
        return None
    end = valid[-1].time
    last_day = [r.celsius for r in valid if r.time > end - DAY]
    before = [r.celsius for r in valid if end - 4 * DAY < r.time <= end - DAY]
    if not before:
        return None
    return round(statistics.median(last_day) - statistics.median(before), 2)


def _level(issues: list[Issue]) -> str:
    return min((_LEVEL_OF[i.kind] for i in issues), key=LEVELS.index, default="ok")


def assess_fridge(
    readings: list[Reading], *, limit: float, newest: datetime, has_logger: bool
) -> FridgeStatus:
    """Assess one fridge from its cleaned readings.

    `newest` is the latest reading time across all loggers.
    """
    valid = [r for r in readings if r.celsius is not None]
    last = valid[-1] if valid else None
    recent_from = newest - RECENT
    issues = []

    for found in find_incidents(readings, limit):
        if found.open and found.kind == "incident":
            kind = "open_incident"
        elif found.end < recent_from or found.kind == "spike":
            continue
        else:
            kind = "unconfirmed" if found.kind == "unconfirmed" else "recent_incident"
        issues.append(Issue(kind, found.start, found.end, found.peak))

    rise = warming_rise(readings)
    if rise is not None and rise >= WARMING_RISE:
        issues.append(Issue("warming", end=last.time, value=rise))
    issues += [Issue("gap", g.start, g.end) for g in find_gaps(readings) if g.end >= recent_from]

    if not has_logger:
        issues.append(Issue("no_logger", start=last.time if last else None))
    elif last is None:
        issues.append(Issue("no_data"))
    elif newest - last.time > STALE_AFTER:
        issues.append(Issue("stale", start=last.time))

    issues.sort(key=lambda i: LEVELS.index(_LEVEL_OF[i.kind]))
    return FridgeStatus(
        level=_level(issues),
        issues=issues,
        latest_celsius=last.celsius if last else None,
        last_time=last.time if last else None,
    )


def attention_list(
    fridges: dict[int, FridgeStatus], *, newest: datetime, now: datetime
) -> list[AttentionItem]:
    """Every issue of every fridge, worst first, after a note if uploads have stopped."""
    items = [AttentionItem(key, issue) for key, status in fridges.items() for issue in status.issues]
    items.sort(key=lambda item: LEVELS.index(_LEVEL_OF[item.issue.kind]))
    age = now - newest
    if fridges and age > RECENT:
        items.insert(0, AttentionItem(None, Issue("old_data", start=newest, value=age.days)))
    return items
