"""Builds the full journey plan for a set of facts: engine -> graph -> schedule."""
from ..rules.engine import evaluate, evaluate_schemes, Status
from ..rules.loader import RuleBook
from ..rules.consistency import profile_warnings
from ..schemas.facts import BusinessFacts, FACT_INFO
from .graph import build_graph
from .critical_path import schedule


def make_plan(facts: BusinessFacts, book: RuleBook | None = None) -> dict:
    ev = evaluate(facts, book)
    applies = ev.by_status(Status.APPLIES)
    graph = build_graph({r.rule.id: r.rule.depends_on for r in applies})
    sched = schedule(graph, {r.rule.id: r.duration for r in applies})
    cards = {}
    for r in applies:
        d = r.to_dict()
        d.update(level=next(i for i, lvl in enumerate(sched.levels) if r.rule.id in lvl),
                 start_day=sched.earliest_start[r.rule.id], finish_day=sched.earliest_finish[r.rule.id],
                 slack_days=sched.slack[r.rule.id], on_critical_path=r.rule.id in sched.critical_path,
                 waits_for=[p for p in graph.preds(r.rule.id)])
        cards[r.rule.id] = d
    documents = sorted({doc for r in applies for doc in r.rule.documents})
    fees_known = [r.rule.fee_inr for r in applies if r.rule.fee_inr is not None]
    return {
        "facts": facts.model_dump(),
        "sector": {"key": facts.sector, "name": ev.sector_name, "status": ev.sector_status, "notice": ev.notice},
        "applies": [cards[n] for lvl in sched.levels for n in lvl],
        "need_info": [r.to_dict() for r in ev.by_status(Status.NEED_INFO)],
        "not_applicable": [r.to_dict() for r in ev.by_status(Status.NOT_APPLICABLE)],
        "questions": [{"fact": f, **FACT_INFO.get(f, {"label": f, "question": f"Please provide {f}"})}
                      for f in sorted(ev.missing_facts, key=lambda x: list(FACT_INFO).index(x) if x in FACT_INFO else 99)],
        "levels": sched.levels,
        "critical_path": sched.critical_path,
        "start_first": sched.critical_path[0] if sched.critical_path else None,
        "total_days": sched.total_days,
        "total_is_estimate": sched.total_is_estimate,
        "unknown_duration": sched.unknown_duration,
        "documents_required": documents,
        "known_fees_inr": sum(fees_known),
        "fees_unknown_count": len(applies) - len(fees_known),
        "schemes": evaluate_schemes(facts, book),
        "warnings": profile_warnings(facts),
        "disclaimer": "Sourced guidance and preparation support, not legal approval. Rule book is a dated snapshot.",
    }
