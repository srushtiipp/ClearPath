"""
DEPARTMENT VIEW -- aggregate picture across the cases saved in THIS ClearPath instance.

Everything here is computed from the local database (saved cases, their plans, tracker
dates and stored document-check summaries). No external or simulated numbers: with no
saved cases the dashboard is empty, and the UI says so.
"""
from collections import Counter, defaultdict
from datetime import date
from fastapi import APIRouter
from ..db.session import session, list_cases, get_case, tracker_rows, get_doc_check
from ..planner.plan import make_plan
from ..planner.readiness import calculate_readiness
from ..schemas.facts import BusinessFacts
from ..tracker.service import tracker_view

router = APIRouter(prefix="/api/department", tags=["department"])


def _days(a: str | None, b: str | None) -> int | None:
    if not a or not b:
        return None
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


@router.get("/dashboard")
def dashboard():
    with session() as conn:
        rows = list_cases(conn)
        cases = [(get_case(conn, r["id"]), tracker_rows(conn, r["id"]), get_doc_check(conn, r["id"])) for r in rows]

    per_case, crit, kinds, names = [], Counter(), Counter(), {}
    auth = defaultdict(lambda: {"approvals": 0, "planned_days": [], "submitted": 0, "done": 0,
                                "actual_days": [], "within_official": 0, "with_official": 0, "overdue": 0})
    overdue_total = 0
    for case, trows, doc_check in cases:
        plan = make_plan(BusinessFacts(**case["facts"]))
        ready = calculate_readiness(plan, doc_check)
        tv = {t["id"]: t for t in tracker_view(plan, trows)}
        for c in plan["applies"]:
            names[c["id"]] = c["name"]
            a = auth[c["authority"]]
            a["approvals"] += 1
            if c["days"] is not None:
                a["planned_days"].append(c["days"])
            t = trows.get(c["id"])
            if t and t["status"] in ("submitted", "done"):
                a["submitted"] += 1
            if t and t["status"] == "done":
                a["done"] += 1
                d = _days(t["submitted_on"], t["completed_on"])
                if d is not None:
                    a["actual_days"].append(d)
                    if c["days_official"] and c["days"] is not None:
                        a["with_official"] += 1
                        a["within_official"] += d <= c["days"]
            if tv.get(c["id"], {}).get("overdue"):
                a["overdue"] += 1
                overdue_total += 1
        for rid in plan["critical_path"]:
            crit[rid] += 1
        for f in (doc_check or {}).get("findings", []):
            kinds[f["kind"]] += 1
        per_case.append({"id": case["id"], "name": case["name"], "version": len(case["versions"]),
                         "readiness": ready["score"], "readiness_level": ready["level"],
                         "approvals": len(plan["applies"]), "need_info": len(plan["need_info"]),
                         "total_days": plan["total_days"], "total_is_estimate": plan["total_is_estimate"],
                         "start_first": plan["start_first"], "documents_checked": doc_check is not None})

    avg = lambda xs: round(sum(xs) / len(xs), 1) if xs else None
    return {
        "data_note": "Computed only from the cases saved in this ClearPath instance. Planned days come from the rule book; "
                     "actual days and SLA come from dates entered in the tracker. No simulated data.",
        "case_count": len(per_case),
        "avg_readiness": avg([c["readiness"] for c in per_case]),
        "overdue_total": overdue_total,
        "cases": sorted(per_case, key=lambda c: c["readiness"]),
        "authorities": sorted([{"authority": k, "approvals": v["approvals"], "avg_planned_days": avg(v["planned_days"]),
                                "submitted": v["submitted"], "done": v["done"], "avg_actual_days": avg(v["actual_days"]),
                                "sla_within_official": v["within_official"], "sla_measured": v["with_official"],
                                "overdue": v["overdue"]} for k, v in auth.items()], key=lambda a: -a["approvals"]),
        "bottlenecks": [{"id": rid, "name": names.get(rid, rid), "cases_on_critical_path": n} for rid, n in crit.most_common(5)],
        "document_issues": [{"kind": k, "count": n} for k, n in kinds.most_common()],
    }
