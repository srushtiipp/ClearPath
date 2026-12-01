"""
THE RULES ENGINE -- decides which approvals apply. Plain code, no AI.

Three-valued logic (Kleene):
  each condition is TRUE, FALSE or UNKNOWN (fact missing).
  all: FALSE if any FALSE; TRUE if all TRUE; otherwise UNKNOWN
  any: TRUE  if any TRUE;  FALSE if all FALSE; otherwise UNKNOWN
Result per rule:
  TRUE    -> applies
  FALSE   -> not applicable
  UNKNOWN -> need more info, naming exactly which facts are missing
So a missing fact makes the system ASK, never guess.
"""
from dataclasses import dataclass, field
from ..schemas.facts import BusinessFacts, FACT_INFO
from .loader import RuleBook, default_rulebook
from .models import Node, Rule, Status


def _compare(op, actual, expected) -> bool:
    if op == "eq":
        return str(actual).lower() == str(expected).lower() if isinstance(actual, str) else actual == expected
    if op == "ne":
        return actual != expected
    if op == "in":
        return actual in expected
    if op == "gt":
        return actual > expected
    if op == "gte":
        return actual >= expected
    if op == "lt":
        return actual < expected
    if op == "lte":
        return actual <= expected
    raise ValueError(op)


def evaluate_condition(node: Node, facts: dict) -> tuple[bool | None, set[str], list[str]]:
    """Return (value, missing_facts, reasons). value None = UNKNOWN."""
    if node.fact is not None:
        actual = facts.get(node.fact)
        if actual is None:
            return None, {node.fact}, []
        ok = _compare(node.op, actual, node.value)
        label = FACT_INFO.get(node.fact, {}).get("label", node.fact)
        return ok, set(), [f"{label} = {actual} ({node.op} {node.value}: {'yes' if ok else 'no'})"]
    children = [evaluate_condition(c, facts) for c in (node.all or node.any)]
    values = [c[0] for c in children]
    missing = set().union(*(c[1] for c in children)) if children else set()
    reasons = [r for c in children for r in c[2]]
    if node.all is not None:
        if any(v is False for v in values):
            # a definite FALSE decides it: missing facts elsewhere don't matter
            return False, set(), [r for c in children if c[0] is False for r in c[2]]
        return (True, set(), reasons) if all(v is True for v in values) else (None, missing, reasons)
    if any(v is True for v in values):
        return True, set(), [r for c in children if c[0] is True for r in c[2]]
    return (False, set(), reasons) if all(v is False for v in values) else (None, missing, reasons)


def rule_duration(rule: Rule, facts: dict) -> tuple[int | None, bool]:
    """(days, is_official) for THIS business. An official timeline that is conditional
    (official_timeline_if) is used only when its condition is TRUE; if the condition is
    FALSE or UNKNOWN we fall back to the labelled estimate (possibly None = unknown)."""
    if rule.official_timeline_days is not None:
        if rule.official_timeline_if is None or evaluate_condition(rule.official_timeline_if, facts)[0] is True:
            return rule.official_timeline_days, True
    return rule.estimate_days, False


@dataclass
class RuleResult:
    rule: Rule
    status: Status
    missing: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    days: int | None = None
    days_official: bool = False

    @property
    def duration(self) -> tuple[int | None, bool]:
        return self.days, self.days_official

    def to_dict(self) -> dict:
        r = self.rule
        days, official = self.days, self.days_official
        return {
            "id": r.id, "name": r.name, "authority": r.authority, "layer": r.layer,
            "mandatory": r.mandatory, "status": self.status.value, "missing_facts": self.missing,
            "reasons": self.reasons, "why": r.why, "documents": r.documents,
            "depends_on": r.depends_on, "depends_basis": r.depends_basis,
            "days": days, "days_official": official,
            "timeline_note": r.timeline_note or r.estimate_note,
            "fee_inr": r.fee_inr, "fee_note": r.fee_note,
            "source": r.source, "source_note": r.source_note,
            "last_checked": str(r.last_checked), "verified": r.verified,
        }


@dataclass
class Evaluation:
    results: list[RuleResult]
    sector_status: str            # covered | rules_not_yet_added | unknown | not_in_registry
    sector_name: str | None
    notice: str | None

    def by_status(self, status: Status) -> list[RuleResult]:
        return [r for r in self.results if r.status == status]

    @property
    def missing_facts(self) -> list[str]:
        seen = []
        for r in self.by_status(Status.NEED_INFO):
            for f in r.missing:
                if f not in seen:
                    seen.append(f)
        return seen


def evaluate(facts: BusinessFacts, book: RuleBook | None = None) -> Evaluation:
    book = book or default_rulebook()
    data = facts.model_dump()
    sector = facts.sector
    if sector is None:
        status, name = "unknown", None
        notice = "Sector not known yet: showing approvals that apply to every business. Tell us your sector for the full list."
    elif sector not in book.sectors:
        status, name = "not_in_registry", None
        notice = f"'{sector}' is not in our sector registry: showing approvals that apply to every business."
    else:
        s = book.sectors[sector]
        status, name = s.status, s.name
        notice = None if s.status == "covered" else (
            f"Sector rules for '{s.name}' are not yet added. Showing horizontal approvals only; "
            "sector-specific approvals may also apply.")
    results = []
    for rule in book.rules_for(sector):
        value, missing, reasons = evaluate_condition(rule.applies_if, data)
        st = Status.APPLIES if value is True else Status.NOT_APPLICABLE if value is False else Status.NEED_INFO
        days, official = rule_duration(rule, data)
        results.append(RuleResult(rule, st, sorted(missing), reasons, days, official))
    return Evaluation(results, status, name, notice)


def evaluate_schemes(facts: BusinessFacts, book: RuleBook | None = None) -> list[dict]:
    book = book or default_rulebook()
    out = []
    for s in book.schemes:
        value, missing, reasons = evaluate_condition(s.applies_if, facts.model_dump())
        st = "eligible" if value is True else "not_eligible" if value is False else "need_info"
        out.append({"id": s.id, "name": s.name, "benefit": s.benefit, "status": st, "missing_facts": sorted(missing),
                    "reasons": reasons, "source": s.source, "last_checked": str(s.last_checked), "verified": s.verified})
    return out
