"""Shared helpers for the API routes."""
from fastapi import HTTPException
from ..schemas.facts import BusinessFacts
from ..db.session import session, get_case


def load_case(case_id: int) -> dict:
    with session() as conn:
        case = get_case(conn, case_id)
    if not case:
        raise HTTPException(404, "Case not found")
    return case


def facts_of(case: dict) -> BusinessFacts:
    return BusinessFacts(**case["facts"])
