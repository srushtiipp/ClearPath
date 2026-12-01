"""
WHAT-IF SIMULATOR: change one or more facts and compare the two plans.

Shows which approvals appear or disappear, and how total time, known fees and
the critical path change. Pure recomputation -- no AI involved.
"""
from ..schemas.facts import BusinessFacts
from .plan import make_plan


def what_if(facts: BusinessFacts, changes: dict, book=None) -> dict:
    after_facts = facts.model_copy(update=changes)
    BusinessFacts.model_validate(after_facts.model_dump())        # reject invalid values
    before, after = make_plan(facts, book), make_plan(after_facts, book)
    b_ids = {c["id"]: c for c in before["applies"]}
    a_ids = {c["id"]: c for c in after["applies"]}
    return {
        "changes": changes,
        "before": before,
        "after": after,
        "appeared": [a_ids[i] for i in a_ids if i not in b_ids],
        "disappeared": [b_ids[i] for i in b_ids if i not in a_ids],
        "unchanged": [i for i in a_ids if i in b_ids],
        "days_before": before["total_days"], "days_after": after["total_days"],
        "fees_before": before["known_fees_inr"], "fees_after": after["known_fees_inr"],
        "critical_path_changed": before["critical_path"] != after["critical_path"],
    }
