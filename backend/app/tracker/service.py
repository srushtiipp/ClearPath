"""
TRACKER -- compares actual dates with the official (or estimated) timeline.
due date = submitted date + timeline days; overdue if still not done after that.
"""
from datetime import date, timedelta


def tracker_view(plan: dict, rows: dict, today: date | None = None) -> list[dict]:
    today = today or date.today()
    items = []
    for card in plan["applies"]:
        row = rows.get(card["id"], {})
        status = row.get("status", "pending")
        submitted = row.get("submitted_on")
        due, overdue, days_left = None, False, None
        if submitted and card["days"] is not None:
            due_d = date.fromisoformat(submitted) + timedelta(days=card["days"])
            due = due_d.isoformat()
            days_left = (due_d - today).days
            overdue = status != "done" and today > due_d
        items.append({"id": card["id"], "name": card["name"], "status": status, "submitted_on": submitted,
                      "completed_on": row.get("completed_on"), "timeline_days": card["days"],
                      "timeline_official": card["days_official"], "due_on": due, "days_left": days_left,
                      "overdue": overdue, "on_critical_path": card["on_critical_path"],
                      "waits_for": card["waits_for"]})
    return items
