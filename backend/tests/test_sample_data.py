from make_sample_data import combined_sheet

from app.storage import repository as repo
from app.storage.db import connect
from app.storage.imports import import_file
from app.storage.overview import assess_all


def test_the_twelve_branch_sample_shows_the_situations_summer_described(tmp_path):
    db = connect(tmp_path / "demo.db")

    import_file(db, combined_sheet().encode(), "twelve_branches.csv")

    views = {(v.branch, v.fridge): v for v in assess_all(db).fridges}
    kinds = {key: {i.kind for i in v.status.issues} for key, v in views.items()}
    assert len({branch for branch, _ in views}) == 12
    assert {"open_incident", "warming"} <= kinds["Rishon LeZion", "Dairy"]  # dying for two days
    assert "gap" in kinds["Jerusalem", "Dairy"]
    assert "recent_incident" in kinds["Ashdod", "Walk-in"]
    assert "no_logger" in kinds["Tel Aviv", "Walk-in"]  # its logger moved to Display 2
    assert repo.find_logger(db, "TL-1005")["unit"] == "F"  # the old Haifa logger
    assert sum(v.status.level == "ok" for v in views.values()) >= 20  # door openings are fine
    db.close()
