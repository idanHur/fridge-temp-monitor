from datetime import datetime, timedelta

from app.domain.cleaning import Reading
from app.domain.incidents import detect_interval, find_gaps, find_incidents


def minutes(n: int) -> timedelta:
    return timedelta(minutes=n)


def at(n: int) -> datetime:
    """n minutes after 06:00."""
    return datetime(2026, 9, 14, 6, 0) + minutes(n)


def every_quarter(*temps):
    return [Reading(at(15 * i), t) for i, t in enumerate(temps)]


def only_incident(readings, limit=5.0):
    [found] = find_incidents(readings, limit)
    return found


def test_one_high_reading_between_normal_ones_is_a_spike():
    assert only_incident(every_quarter(4.0, 9.4, 4.3)).kind == "spike"


def test_reports_when_it_went_above_the_limit_and_for_how_long():
    found = only_incident(every_quarter(4.0, 5.4, 7.1, 6.0, 4.8))

    assert (found.kind, found.start, found.end) == ("incident", at(15), at(60))
    assert (found.duration, found.peak, found.at_least, found.open) == (minutes(45), 7.1, False, False)


def test_data_ending_while_high_is_open_and_at_least_that_long():
    found = only_incident(every_quarter(4.6, 5.4, 6.3, 7.1))

    assert (found.duration, found.open, found.at_least) == (minutes(30), True, True)


def test_a_single_high_last_reading_is_unconfirmed():
    assert only_incident(every_quarter(4.0, 9.0)).kind == "unconfirmed"


def test_the_limit_itself_is_not_above_the_limit():
    readings = every_quarter(5.0, 5.0, 4.0)

    assert find_incidents(readings, 5.0) == []
    assert only_incident(readings, 4.5).kind == "incident"


def test_missing_data_is_a_gap_but_one_failed_reading_is_not():
    readings = every_quarter(3.8, None, 3.9) + [Reading(at(165), 4.0)]

    [gap] = find_gaps(readings)
    assert (gap.start, gap.end) == (at(30), at(165))


def test_a_gap_inside_an_incident_is_counted_as_time_without_data():
    readings = every_quarter(4.0, 6.0, 7.0) + [Reading(at(150), 8.0), Reading(at(165), 4.0)]

    found = only_incident(readings)
    assert (found.duration, found.without_data) == (minutes(150), minutes(120))


def test_recovery_hidden_by_a_gap_is_at_least_up_to_the_last_high_reading():
    readings = every_quarter(4.0, 6.0, 7.0) + [Reading(at(150), 4.0)]

    found = only_incident(readings)
    assert (found.end, found.at_least, found.open) == (at(30), True, False)


def test_each_loggers_own_interval_decides_what_a_gap_is():
    hourly = [Reading(at(60 * i), 4.0, interval=minutes(60)) for i in range(3)]

    assert find_gaps(hourly) == []


def test_suggests_an_interval_from_the_file_when_it_can():
    assert detect_interval([at(0), at(30), at(60), at(200)]) == minutes(30)
    assert detect_interval([at(0)]) is None


def test_one_high_reading_from_a_slow_logger_is_not_dismissed_as_a_spike():
    hourly = [Reading(at(60 * i), t, interval=minutes(60)) for i, t in enumerate([4.0, 9.0, 4.0])]

    assert only_incident(hourly).kind == "unconfirmed"
