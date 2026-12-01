"""Follow-up questions and contradiction detection -- plain code, no AI."""
from ..schemas.facts import BusinessFacts, FACT_INFO


def contradictions(old: BusinessFacts | None, new: BusinessFacts) -> list[dict]:
    """Facts the user stated before that the new description contradicts.
    The user decides which value is right; the system never silently overwrites."""
    if old is None:
        return []
    out = []
    for k, v in new.model_dump().items():
        before = getattr(old, k)
        if v is not None and before is not None and v != before and k != "state":
            out.append({"fact": k, "label": FACT_INFO.get(k, {}).get("label", k), "saved": before, "new": v})
    return out


def merge(old: BusinessFacts | None, new: BusinessFacts) -> BusinessFacts:
    """Keep saved values where the new text says nothing (None never erases a known fact)."""
    if old is None:
        return new
    data = old.model_dump()
    data.update({k: v for k, v in new.model_dump().items() if v is not None})
    return BusinessFacts(**data)
