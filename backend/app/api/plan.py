from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from ..planner.plan import make_plan
from ..planner.whatif import what_if
from ..planner.graph import CycleError
from ..rules.loader import default_rulebook
from ..schemas.facts import BusinessFacts

router = APIRouter(prefix="/api", tags=["plan"])


@router.get("/registry")
def registry():
    book = default_rulebook()
    rules = book.all_rules()
    return {"snapshot_date": book.snapshot_date, "strict_verified": book.strict_verified,
            "sectors": [s.model_dump() for s in book.sectors.values()],
            "rule_count": len(rules), "verified_count": sum(r.verified for r in rules),
            "rules": [{"id": r.id, "name": r.name, "layer": r.layer, "sector": r.sector, "verified": r.verified,
                       "source": r.source, "last_checked": str(r.last_checked)} for r in rules]}


@router.get("/schemes")
def schemes():
    book = default_rulebook()
    return [{"id": s.id, "name": s.name, "benefit": s.benefit, "source": s.source,
             "last_checked": str(s.last_checked), "verified": s.verified,
             "status": "eligible", "reasons": [], "missing_facts": []} for s in book.schemes]


@router.post("/plan")
def plan(facts: BusinessFacts):
    try:
        return make_plan(facts)
    except CycleError as e:
        raise HTTPException(500, str(e))


class WhatIfRequest(BaseModel):
    facts: BusinessFacts
    changes: dict


@router.post("/whatif")
def whatif(body: WhatIfRequest):
    allowed = set(BusinessFacts.model_fields)
    bad = set(body.changes) - allowed
    if bad:
        raise HTTPException(400, f"Unknown facts: {sorted(bad)}")
    try:
        return what_if(body.facts, body.changes)
    except ValueError as e:
        raise HTTPException(400, str(e))
