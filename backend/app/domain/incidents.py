"""When was a fridge above the limit, for how long, and when do we simply not know?

Works on one fridge's cleaned readings (sorted, one per time).
"""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.domain.cleaning import Reading

# With a longer interval, "one high reading" could be an hour or more of warmth.
LONGEST_SPIKE_INTERVAL = timedelta(minutes=30)


@dataclass(frozen=True)
class Gap:
    start: datetime  # last reading before the silence
    end: datetime  # first reading after it


@dataclass(frozen=True)
class Incident:
    kind: str  # "incident", "spike" or "unconfirmed"
    start: datetime
    end: datetime
    peak: float
    at_least: bool  # the true duration may be longer
    open: bool  # still above the limit when the data ends
    without_data: timedelta  # part of the duration covered by gaps

    @property
    def duration(self) -> timedelta:
        return self.end - self.start


def detect_interval(times: list[datetime]) -> timedelta | None:
    """Suggest a new logger's interval: the most common step between its times.

    The shortest wins a tie. None if there are too few times to tell.
    """
    steps = Counter(b - a for a, b in zip(times, times[1:]))
    if not steps:
        return None
    return min(steps, key=lambda step: (-steps[step], step))


def find_gaps(readings: list[Reading]) -> list[Gap]:
    """Stretches longer than twice the logger's interval without a temperature.

    Failed readings (ERR) count as missing.
    """
    valid = [r for r in readings if r.celsius is not None]
    return [
        Gap(a.time, b.time)
        for a, b in zip(valid, valid[1:])
        if b.time - a.time > 2 * max(a.interval, b.interval)
    ]


def find_incidents(readings: list[Reading], limit: float) -> list[Incident]:
    gaps = find_gaps(readings)
    gap_starts = {gap.start for gap in gaps}
    valid = [r for r in readings if r.celsius is not None]

    incidents = []
    first = 0
    while first < len(valid):
        if valid[first].celsius <= limit:
            first += 1
            continue
        last = first
        while last + 1 < len(valid) and valid[last + 1].celsius > limit:
            last += 1
        incidents.append(_describe(valid, first, last, gaps, gap_starts))
        first = last + 1
    return incidents


def _describe(
    valid: list[Reading], first: int, last: int, gaps: list[Gap], gap_starts: set[datetime]
) -> Incident:
    start = valid[first].time
    data_ends = last == len(valid) - 1
    # We saw it recover only if a normal reading follows without a gap.
    recovered = not data_ends and valid[last].time not in gap_starts
    end = valid[last + 1].time if recovered else valid[last].time

    if first < last:
        kind = "incident"
    else:
        brief = recovered and valid[first].interval <= LONGEST_SPIKE_INTERVAL
        kind = "spike" if brief else "unconfirmed"

    return Incident(
        kind=kind,
        start=start,
        end=end,
        peak=max(r.celsius for r in valid[first : last + 1]),
        at_least=not recovered or first == 0,
        open=data_ends,
        without_data=sum(
            (g.end - g.start for g in gaps if g.start >= start and g.end <= end), timedelta()
        ),
    )
