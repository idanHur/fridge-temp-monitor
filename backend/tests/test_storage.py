from datetime import datetime

import pytest

from app.storage import repository as repo
from app.storage.db import connect
from app.storage.imports import AlreadyUploaded, delete_import, import_file, list_imports
from app.storage.overview import assess_all
from tests.test_parsing import SAMPLE


@pytest.fixture
def db(tmp_path):
    conn = connect(tmp_path / "test.db")
    yield conn
    conn.close()


def day(n: int, hour: int = 6) -> datetime:
    return datetime(2026, 9, n, hour, 0)


def upload(db, *days, logger="TL-1", fridge="A", temp=4.0, **options):
    """A logger file with two readings on each of the given days."""
    lines = ["Time,Temp"]
    for n in days:
        lines += [f"2026-09-{n:02} 06:00,{temp}", f"2026-09-{n:02} 06:15,{temp}"]
    return import_file(
        db, "\n".join(lines).encode(), f"{logger}.csv",
        logger=logger, branch="Haifa", fridge=fridge, **options,
    )


def fridges(db):
    return {view.fridge: view for view in assess_all(db).fridges}


def days_in(db, fridge):
    return sorted({r.time.day for r in repo.fridge_readings(db, fridges(db)[fridge].id)})


def test_summers_sample_rows_from_file_to_statuses(db):
    import_file(db, SAMPLE.read_bytes(), SAMPLE.name)
    views = {(v.branch, v.fridge): v for v in assess_all(db).fridges}

    assert views["Rishon LeZion", "Cream cakes"].status.level == "problem"
    assert [i.kind for i in views["Tel Aviv", "Walk-in"].status.issues] == ["no_logger"]
    assert views["Tel Aviv", "Display 2"].logger == "TL-0417"
    assert views["Haifa", "Dairy"].status.latest_celsius == 3.89
    assert "gap" in [i.kind for i in views["Jerusalem", "Dairy"].status.issues]
    assert len(views) == 5


def test_the_same_file_twice_is_refused(db):
    upload(db, 1)

    with pytest.raises(AlreadyUploaded):
        upload(db, 1)


def test_a_logger_that_moves_and_comes_back_leaves_each_period_where_it_happened(db):
    upload(db, 1)
    repo.add_move(db, "TL-1", "Haifa", "B", day(5))
    repo.add_move(db, "tl-1", "haifa", "a", day(10))
    upload(db, 2, 6, 11)

    assert (days_in(db, "A"), days_in(db, "B")) == ([1, 2, 11], [6])


def test_deleting_a_mistaken_move_returns_its_readings_to_the_fridge_before(db):
    upload(db, 1, 6, 11)
    repo.add_move(db, "TL-1", "Haifa", "B", day(5))
    repo.add_move(db, "TL-1", "Haifa", "C", day(10))
    _, to_b, _ = repo.move_history(db, "TL-1")
    assert (to_b.fridge, to_b.readings) == ("B", 2)

    repo.delete_move(db, to_b.id)

    assert (days_in(db, "A"), days_in(db, "C")) == ([1, 6], [11])


def test_deleting_the_first_move_leaves_readings_in_no_fridge_and_editing_fixes_it(db):
    upload(db, 1, 6)
    repo.add_move(db, "TL-1", "Haifa", "B", day(5))
    first, second = repo.move_history(db, "TL-1")

    repo.delete_move(db, first.id)
    assert repo.unassigned_readings(db) == {"TL-1": 2}

    repo.edit_move(db, second.id, start=day(1, 0))
    assert (repo.unassigned_readings(db), days_in(db, "B")) == ({}, [1, 6])


def test_a_replacement_logger_continues_the_fridges_history(db):
    upload(db, 1)
    upload(db, 8, logger="TL-2")

    assert days_in(db, "A") == [1, 8]
    assert fridges(db)["A"].logger == "TL-2"
    assert repo.move_history(db, "TL-1")[-1].fridge is None


def test_deleting_a_mistaken_replacement_puts_the_old_logger_back(db):
    upload(db, 1)
    upload(db, 8, logger="TL-2", fridge="B")
    repo.add_move(db, "TL-2", "Haifa", "A", day(5))
    mistake = repo.move_history(db, "TL-2")[-1]
    assert mistake.replaced == ["TL-1"]

    repo.delete_move(db, mistake.id)

    assert [m.fridge for m in repo.move_history(db, "TL-1")] == ["A"]
    assert (fridges(db)["A"].logger, fridges(db)["B"].logger) == ("TL-1", "TL-2")


def test_deleting_a_wrong_upload_removes_only_what_it_added(db):
    upload(db, 1)
    wrong = upload(db, 2, logger="TL-2", fridge="Wrong")

    delete_import(db, wrong)

    assert list(fridges(db)) == ["A"]
    assert [record.filename for record in list_imports(db)] == ["TL-1.csv"]
    upload(db, 2, logger="TL-2", fridge="B")


def test_an_older_sheet_uploaded_later_does_not_take_over_newer_readings(db):
    upload(db, 10)
    sheet = b"Logger,Branch,Fridge,Time,Temp\nTL-1,Haifa,Old,2026-09-01 06:00,4\n"

    import_file(db, sheet, "old.csv")

    assert (days_in(db, "A"), days_in(db, "Old")) == ([10], [1])


def test_saved_limit_and_a_corrected_logger_unit_change_the_results(db):
    upload(db, 1, temp=40)  # suggested as Fahrenheit: 4.44 °C
    assert fridges(db)["A"].status.level == "ok"

    repo.save_settings(db, limit=4.0)
    assert fridges(db)["A"].status.level == "problem"

    repo.update_logger(db, "TL-1", unit="C")
    assert fridges(db)["A"].status.latest_celsius == 40


def test_an_upload_that_fails_halfway_saves_nothing(db):
    upload(db, 1)

    with pytest.raises(ValueError):
        upload(db, 2, fridge="   ")

    assert len(list_imports(db)) == 1


def test_a_move_date_only_adds_a_move_when_the_logger_was_somewhere_else(db):
    upload(db, 1)

    upload(db, 2, moved_at=day(2, 0))
    upload(db, 3, 4, fridge="B", moved_at=day(4, 0))

    assert [m.fridge for m in repo.move_history(db, "TL-1")] == ["A", "B"]
    assert (days_in(db, "A"), days_in(db, "B")) == ([1, 2, 3], [4])


def test_a_fridge_that_only_a_mistaken_move_created_disappears_with_it(db):
    upload(db, 1)
    repo.add_move(db, "TL-1", "Haifa", "Tpyo", day(5))
    _, mistake = repo.move_history(db, "TL-1")

    repo.delete_move(db, mistake.id)

    assert list(fridges(db)) == ["A"]
