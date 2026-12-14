from datetime import datetime, timedelta

from app.domain.cleaning import Reading
from app.domain.status import assess_fridge, attention_list

START = datetime(2026, 9, 14, 0, 0)
HOUR = timedelta(hours=1)


def hourly(temps):
    return [Reading(START + i * HOUR, t, interval=HOUR) for i, t in enumerate(temps)]


def assess(readings, newest=None, has_logger=True):
    newest = newest or (readings[-1].time if readings else START)
    return assess_fridge(readings, limit=5.0, newest=newest, has_logger=has_logger)


def kinds(status):
    return [issue.kind for issue in status.issues]


def test_a_slow_climb_below_the_limit_is_a_warning():
    status = assess(hourly([3.0] * 48 + [4.2] * 24))

    assert (status.level, kinds(status)) == ("warning", ["warming"])


def test_a_stable_fridge_is_ok_and_needs_two_days_of_history_to_be_called_warming():
    assert assess(hourly([3.0] * 72)).level == "ok"
    assert assess(hourly([3.0] * 12 + [4.5] * 24)).level == "ok"


def test_an_incident_still_open_is_a_problem():
    status = assess(hourly([4.0, 4.0, 6.0, 7.0]))

    assert (status.level, status.latest_celsius) == ("problem", 7.0)
    assert kinds(status) == ["open_incident"]


def test_a_past_incident_warns_for_seven_days():
    readings = hourly([4.0, 6.0, 7.0] + [4.0] * 24)

    assert kinds(assess(readings)) == ["recent_incident"]
    assert assess(readings, newest=START + timedelta(days=9)).level != "warning"


def test_reports_a_silent_logger_a_missing_logger_and_missing_data():
    silent = assess(hourly([4.0] * 5), newest=START + timedelta(days=3))

    assert (silent.level, kinds(silent)) == ("no_data", ["stale"])
    assert kinds(assess(hourly([4.0] * 5), has_logger=False)) == ["no_logger"]
    assert kinds(assess([])) == ["no_data"]


def test_attention_list_puts_the_worst_first_and_says_when_data_is_old():
    fridges = {1: assess([], has_logger=False), 2: assess(hourly([4.0, 6.0, 7.0])), 3: assess(hourly([4.0] * 3))}

    listed = attention_list(fridges, newest=START, now=START + timedelta(days=10))

    assert [(item.fridge_id, item.issue.kind) for item in listed] == [
        (None, "old_data"),
        (2, "open_incident"),
        (1, "no_logger"),
    ]
