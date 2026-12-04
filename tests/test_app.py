import pytest
from fastapi.testclient import TestClient

from app import app

client = TestClient(app)
DAY = "2026-12-03"
NEXT_DAY = "2026-12-04"


def entry(start, end, project="Demo", day=DAY):
    return {"day": day, "project": project, "start": start, "end": end}


def audit(*entries, **options):
    response = client.post("/audit", json={"entries": list(entries), **options})
    assert response.status_code == 200, response.text
    return response.json()


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_adjacent_entries_are_valid():
    result = audit(entry("10:00", "11:00"), entry("09:00", "10:00", " Demo "))
    assert result["ready_for_review"] is True
    assert result["issues"] == []
    assert result["submitted_minutes"] == 120
    assert result["unique_minutes"] == 120
    assert result["minutes_by_project"] == {"Demo": 120}
    assert result["unique_minutes_by_project"] == {"Demo": 120}


def test_overlapping_entries_flagged_across_projects():
    result = audit(entry("09:00", "10:00"), entry("09:30", "10:30", "Other"))
    assert result["ready_for_review"] is False
    assert result["issues"] == [{"type": "overlap", "entries": [1, 2], "day": DAY}]
    assert result["submitted_minutes"] == 120
    assert result["unique_minutes"] == 90
    assert result["minutes_by_day"] == {DAY: 120}
    assert result["unique_minutes_by_day"] == {DAY: 90}
    assert result["minutes_by_project"] == {"Demo": 60, "Other": 60}
    assert result["unique_minutes_by_project"] == {"Demo": 60, "Other": 60}


def test_nested_intervals_keep_the_furthest_end():
    result = audit(
        entry("10:00", "11:00"),
        entry("09:00", "13:00"),
        entry("12:00", "14:00"),
        entry("15:00", "16:00"),
    )
    assert [issue["entries"] for issue in result["issues"]] == [[1, 2], [2, 3]]
    assert result["submitted_minutes"] == 480
    assert result["unique_minutes"] == 360
    assert result["unique_minutes_by_project"] == {"Demo": 360}


def test_same_time_different_days_not_overlap():
    result = audit(entry("08:00", "13:00"), entry("08:00", "13:00", day=NEXT_DAY))
    assert result["ready_for_review"] is True
    assert result["issues"] == []
    assert result["warnings"] == []
    assert result["submitted_minutes"] == result["unique_minutes"] == 600
    assert result["minutes_by_day"] == result["unique_minutes_by_day"] == {DAY: 300, NEXT_DAY: 300}
    assert result["unique_minutes_by_project"] == {"Demo": 600}


def test_duplicate_entries_inflate_submitted_time_without_triggering_overtime():
    shift = entry("09:00", "14:00")
    result = audit(shift, shift)
    assert result["ready_for_review"] is False
    assert result["issues"] == [{"type": "overlap", "entries": [1, 2], "day": DAY}]
    assert result["submitted_minutes"] == 600
    assert result["unique_minutes"] == 300
    assert result["minutes_by_project"] == {"Demo": 600}
    assert result["unique_minutes_by_project"] == {"Demo": 300}
    assert result["warnings"] == []


@pytest.mark.parametrize(
    ("start", "end"),
    [
        ("10:00", "09:00"),
        ("09:00", "09:00"),
        ("23:00", "01:00"),
        ("09:60", "10:00"),
        ("09:00", "24:00"),
        ("09:00:00", "10:00"),
        ("09:00", "10:00+01:00"),
        (32400, "10:00"),
    ],
)
def test_invalid_interval_rejected(start, end):
    response = client.post("/audit", json={"entries": [entry(start, end)]})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][:3] == ["body", "entries", 0]


@pytest.mark.parametrize(
    ("project", "day"),
    [("  ", DAY), ("Demo", "2026-02-30"), ("Demo", "2026-12-03T00:00:00")],
)
def test_invalid_entry_fields_rejected(project, day):
    response = client.post("/audit", json={"entries": [entry("09:00", "10:00", project, day)]})
    assert response.status_code == 422


@pytest.mark.parametrize("count", [0, 101])
def test_out_of_range_entry_count_rejected(count):
    response = client.post("/audit", json={"entries": [entry("09:00", "10:00")] * count})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "entries"]


def test_default_threshold_warns_only_above_eight_hours_on_each_date():
    result = audit(entry("09:00", "17:01", day=NEXT_DAY), entry("09:00", "17:00"))
    assert result["ready_for_review"] is True
    assert result["daily_threshold_minutes"] == 480
    assert result["warnings"] == [
        {"type": "daily_hours_exceeded", "day": NEXT_DAY, "unique_minutes": 481, "threshold_minutes": 480}
    ]


def test_threshold_can_be_overridden_per_request():
    shift = entry("09:00", "17:30")
    result = audit(shift, daily_threshold_minutes=510)
    assert result["daily_threshold_minutes"] == 510
    assert result["warnings"] == []
    assert audit(shift)["warnings"][0]["threshold_minutes"] == 480


@pytest.mark.parametrize("threshold", [0, 1441, 1.5, True])
def test_invalid_threshold_rejected(threshold):
    response = client.post(
        "/audit", json={"entries": [entry("09:00", "10:00")], "daily_threshold_minutes": threshold}
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "daily_threshold_minutes"]
