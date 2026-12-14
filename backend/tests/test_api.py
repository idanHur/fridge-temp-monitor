import io

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.main import create_app
from tests.test_parsing import SAMPLE

WARM = b"Time,Temp\n2026-09-14 06:00,4\n2026-09-14 06:15,6\n2026-09-14 06:30,7\n"
CHOICES = {"logger": "TL-9", "branch": "Eilat", "fridge": "Milk"}


@pytest.fixture
def client(tmp_path):
    (tmp_path / "index.html").write_text("<title>app</title>")
    return TestClient(create_app(tmp_path / "test.db", static_dir=tmp_path))


def upload(client, data=WARM, name="TL-9.csv", url="/api/imports", **fields):
    return client.post(url, files={"file": (name, data)}, data=fields)


def test_preview_shows_what_was_found_and_saves_nothing(client):
    data = b"Time,Temp\n2026-09-14 06:00,38.3\nbroken,1\n"

    body = upload(client, data, "export tl_0231.csv", "/api/imports/preview").json()

    [logger] = body["loggers"]
    assert (logger["number"], logger["unit"], logger["known"]) == ("TL-0231", "F", False)
    assert body["rejected"][0]["line"] == 3
    assert client.get("/api/fridges").json()["fridges"] == []


def test_typed_names_are_imported_and_show_in_the_overview_and_fridge_page(client):
    assert upload(client, **CHOICES).status_code == 200

    overview = client.get("/api/fridges").json()
    [fridge] = overview["fridges"]
    assert (fridge["branch"], fridge["logger"], fridge["level"]) == ("Eilat", "TL-9", "problem")
    assert "open_incident" in [item["kind"] for item in overview["attention"]]
    detail = client.get(f"/api/fridges/{fridge['id']}").json()
    assert len(detail["readings"]) == 3
    assert detail["incidents"][0]["duration_minutes"] == 15


def test_report_csv_for_all_fridges_or_one_in_the_chosen_unit(client):
    upload(client, SAMPLE.read_bytes(), SAMPLE.name)

    everything = client.get("/api/report.csv").content.decode("utf-8-sig")
    assert "Cream cakes" in everything and "Jerusalem" in everything
    assert "Brief spike, possibly a door opening" in everything

    client.put("/api/settings", json={"display_unit": "F"})
    cream = next(f for f in client.get("/api/fridges").json()["fridges"] if f["fridge"] == "Cream cakes")
    one = client.get(f"/api/report.csv?fridge_id={cream['id']}&from=2026-09-14&to=2026-09-14").text
    assert "Jerusalem" not in one
    assert "44.8" in one and "°F" in one  # 7.1 °C


def test_uploads_are_listed_refused_twice_and_can_be_deleted(client):
    upload(client, **CHOICES)

    assert upload(client, **CHOICES).status_code == 409
    [record] = client.get("/api/imports").json()
    assert client.delete(f"/api/imports/{record['id']}").status_code == 200
    assert client.get("/api/fridges").json()["fridges"] == []


def test_moves_can_be_added_listed_and_deleted(client):
    upload(client, **CHOICES)

    move = {"branch": "Eilat", "fridge": "Cakes", "start": "2026-09-14T06:15"}
    assert client.post("/api/loggers/TL-9/moves", json=move).status_code == 200
    _, added = client.get("/api/loggers/TL-9/moves").json()
    assert (added["fridge"], added["readings"]) == ("Cakes", 2)

    assert client.delete(f"/api/moves/{added['id']}").status_code == 200
    assert client.delete("/api/moves/999").status_code == 404


def test_readings_left_in_no_fridge_need_attention(client):
    upload(client, **CHOICES)
    [first] = client.get("/api/loggers/TL-9/moves").json()

    client.delete(f"/api/moves/{first['id']}")

    [item] = [i for i in client.get("/api/fridges").json()["attention"] if i["kind"] == "unassigned"]
    assert (item["logger"], item["value"]) == ("TL-9", 3)


def test_logger_and_settings_can_be_changed_and_bad_input_is_refused(client):
    upload(client, **CHOICES)

    assert client.put("/api/loggers/TL-9", json={"interval_minutes": 30}).status_code == 200
    assert client.get("/api/loggers").json()[0]["interval_minutes"] == 30
    assert client.put("/api/settings", json={"limit": 8}).json()["limit"] == 8
    assert client.put("/api/settings", json={"display_unit": "K"}).status_code == 422
    bad = upload(client, b"Name,Phone\n", **CHOICES)
    assert bad.status_code == 400 and "time column" in bad.json()["detail"]


def test_serves_the_frontend_for_app_pages_but_not_for_unknown_api_calls(client):
    assert "<title>app</title>" in client.get("/fridges/3").text
    assert client.get("/api/nope").status_code == 404


def test_report_does_not_count_a_failed_reading_as_data(client):
    upload(client, b"Time,Temp\n2026-09-14 06:00,4\n2026-09-14 06:15,ERR\n", **CHOICES)

    report = client.get("/api/report.csv").content.decode("utf-8-sig")

    assert "Data covers,2026-09-14 06:00,2026-09-14 06:00" in report
    assert "Failed reading,2026-09-14 06:15" in report


def test_report_data_for_all_fridges_or_one(client):
    upload(client, SAMPLE.read_bytes(), SAMPLE.name)

    everything = client.get("/api/report").json()
    assert len(everything["fridges"]) == 5
    cream = next(f for f in everything["fridges"] if f["fridge"] == "Cream cakes")
    assert cream["incidents"][0]["duration_minutes"] == 30
    one = client.get(f"/api/report?fridge_id={cream['id']}").json()
    assert [f["fridge"] for f in one["fridges"]] == ["Cream cakes"]


def test_excel_report_columns_are_wide_enough_to_read(client):
    upload(client, SAMPLE.read_bytes(), SAMPLE.name)

    sheet = load_workbook(io.BytesIO(client.get("/api/report.xlsx").content)).active

    for column in sheet.iter_cols():
        longest = max(len(str(cell.value or "")) for cell in column)
        assert sheet.column_dimensions[column[0].column_letter].width > longest


def test_report_file_names_carry_the_dates(client):
    upload(client, **CHOICES)

    def name(url):
        return client.get(url).headers["content-disposition"]

    assert "fridge-report_2026-09-14_to_2026-09-14.xlsx" in name("/api/report.xlsx")
    assert "fridge-report_2026-09-01_to_2026-09-30.csv" in name(
        "/api/report.csv?from=2026-09-01&to=2026-09-30"
    )


def test_report_says_yes_or_no_to_whether_a_duration_could_be_longer(client):
    upload(client, SAMPLE.read_bytes(), SAMPLE.name)

    lines = client.get("/api/report.csv").content.decode("utf-8-sig").splitlines()

    assert "Could be longer?" in lines[0]
    assert any("Above limit" in line and ",30,Yes," in line for line in lines)
    assert any("Brief spike" in line and ",15,No," in line for line in lines)
    assert any("Data covers" in line and ",45,Not relevant,," in line for line in lines)
