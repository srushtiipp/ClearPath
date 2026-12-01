from datetime import date
from app.tracker.service import tracker_view

PLAN = {"applies": [{"id": "A", "name": "A", "days": 7, "days_official": False, "on_critical_path": True, "waits_for": []}]}


def test_overdue_after_timeline():
    rows = {"A": {"status": "submitted", "submitted_on": "2026-11-01"}}
    item = tracker_view(PLAN, rows, today=date(2026, 11, 17))[0]
    assert item["due_on"] == "2026-11-08" and item["overdue"] is True


def test_done_is_never_overdue():
    rows = {"A": {"status": "done", "submitted_on": "2026-11-01", "completed_on": "2026-11-20"}}
    assert tracker_view(PLAN, rows, today=date(2026, 11, 30))[0]["overdue"] is False
