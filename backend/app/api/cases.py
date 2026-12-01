from datetime import date
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from ..db.session import session, create_case, add_version, list_cases, delete_case, tracker_rows, upsert_tracker, get_doc_check
from ..planner.plan import make_plan
from ..planner.readiness import calculate_readiness
from ..schemas.facts import BusinessFacts
from ..tracker.service import tracker_view
from .deps import load_case, facts_of

router = APIRouter(prefix="/api/cases", tags=["cases"])


class CreateCase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    facts: BusinessFacts


class NewVersion(BaseModel):
    facts: BusinessFacts
    note: str = ""


@router.get("")
def all_cases():
    with session() as conn:
        return list_cases(conn)


@router.post("")
def create(body: CreateCase):
    with session() as conn:
        cid = create_case(conn, body.name, body.facts.model_dump())
    return load_case(cid)


@router.get("/{case_id}")
def get(case_id: int):
    case = load_case(case_id)
    plan = make_plan(facts_of(case))
    with session() as conn:
        doc_check = get_doc_check(conn, case_id)
    return {**case, "plan": plan, "doc_check": doc_check, "readiness": calculate_readiness(plan, doc_check)}


@router.post("/{case_id}/versions")
def new_version(case_id: int, body: NewVersion):
    """Confirmed profile change -> new version; the plan is recalculated from it."""
    case = load_case(case_id)
    if body.facts.model_dump() == case["facts"]:
        return {**case, "plan": make_plan(facts_of(case)), "unchanged": True}
    changed = [k for k, v in body.facts.model_dump().items() if case["facts"].get(k) != v]
    with session() as conn:
        add_version(conn, case_id, body.facts.model_dump(), body.note or f"Changed: {', '.join(changed)}")
    return get(case_id)


@router.delete("/{case_id}")
def delete(case_id: int):
    load_case(case_id)
    with session() as conn:
        delete_case(conn, case_id)
    return {"deleted": case_id}


@router.get("/{case_id}/history")
def history(case_id: int):
    case = load_case(case_id)
    out = []
    for v in case["versions"]:
        p = make_plan(BusinessFacts(**v["facts"]))
        out.append({"version": v["version"], "note": v["note"], "created_at": v["created_at"], "facts": v["facts"],
                    "approvals": [c["id"] for c in p["applies"]], "total_days": p["total_days"],
                    "need_info": len(p["need_info"])})
    return out


@router.get("/{case_id}/tracker")
def tracker(case_id: int):
    case = load_case(case_id)
    with session() as conn:
        rows = tracker_rows(conn, case_id)
    return tracker_view(make_plan(facts_of(case)), rows)


class TrackerUpdate(BaseModel):
    status: str = Field(pattern="^(pending|submitted|done)$")
    submitted_on: date | None = None
    completed_on: date | None = None


@router.put("/{case_id}/tracker/{rule_id}")
def update_tracker(case_id: int, rule_id: str, body: TrackerUpdate):
    case = load_case(case_id)
    plan = make_plan(facts_of(case))
    if rule_id not in {c["id"] for c in plan["applies"]}:
        raise HTTPException(400, f"{rule_id} is not in this case's plan")
    with session() as conn:
        upsert_tracker(conn, case_id, rule_id, body.status,
                       body.submitted_on.isoformat() if body.submitted_on else None,
                       body.completed_on.isoformat() if body.completed_on else None)
    return tracker(case_id)
