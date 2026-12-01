"""Journey planner: parallel levels, critical path, cycles, what-if."""
import pytest
from app.planner.graph import build_graph, parallel_levels, CycleError
from app.planner.critical_path import schedule
from app.planner.plan import make_plan
from app.planner.whatif import what_if
from app.schemas.facts import BusinessFacts


def test_levels_and_critical_path_textbook():
    g = build_graph({"A": [], "B": [], "C": ["A"], "D": ["B", "C"]})
    assert parallel_levels(g) == [["A", "B"], ["C"], ["D"]]
    s = schedule(g, {"A": (10, True), "B": (3, True), "C": (5, False), "D": (2, True)})
    assert s.critical_path == ["A", "C", "D"] and s.total_days == 17
    assert s.slack["B"] == 12 and s.slack["A"] == 0
    assert s.total_is_estimate is True                  # C is an estimate


def test_dependency_on_non_applicable_rule_is_dropped():
    g = build_graph({"X": ["NOT_APPLICABLE"]})
    assert g.edges == [] and parallel_levels(g) == [["X"]]


def test_cycle_detected():
    with pytest.raises(CycleError):
        parallel_levels(build_graph({"A": ["B"], "B": ["A"]}))


FACTORY = BusinessFacts(sector="food_processing", food_category="general_manufacturing", city="Pune",
                        premises_type="industrial", annual_turnover_lakh=400, employees=25, stage="planning",
                        supply_type="goods", uses_power=True, pollution_category="green", capital_investment_crore=3,
                        sells_packaged=True, interstate_sales=True, sells_on_marketplace=False, exports_food=False)


def test_factory_plan_uses_official_mpcb_timelines():
    p = make_plan(FACTORY)
    assert p["critical_path"] == ["MPCB_CTE", "FACTORY_LICENCE", "MPCB_CTO"]
    assert p["start_first"] == "MPCB_CTE" and p["total_days"] == 90
    cte = next(c for c in p["applies"] if c["id"] == "MPCB_CTE")
    assert cte["days_official"] is True and cte["days"] == 30


def test_whatif_home_to_rented_shop():
    home = BusinessFacts(sector="food_processing", food_category="general_manufacturing", city="Pune", premises_type="home", annual_turnover_lakh=8, employees=0,
                         stage="planning", supply_type="goods", uses_power=False, sells_packaged=False,
                         interstate_sales=False, sells_on_marketplace=False, exports_food=False)
    w = what_if(home, {"premises_type": "rented", "employees": 2})
    appeared = {c["id"] for c in w["appeared"]}
    assert {"PMC_TRADE_LICENCE", "SHOPACT_INTIMATION", "PROF_TAX_PTRC"} <= appeared
    assert w["days_after"] >= w["days_before"]


def test_readiness_score_components():
    from app.planner.readiness import calculate_readiness
    p = make_plan(FACTORY)
    r0 = calculate_readiness(p)                                   # no document check yet
    assert r0["components"]["facts"]["value"] == 1.0 and r0["components"]["documents"]["value"] == 0
    assert r0["score"] == 65                                     # 0.40*1 + 0.35*0 + 0.25*1
    docs = [{"doc_type": d, "filename": f"{d}.pdf"} for d in p["documents_required"]]
    clean = calculate_readiness(p, {"uploaded": docs, "findings": [], "missing": []})
    assert clean["score"] == 100
    bad = calculate_readiness(p, {"uploaded": docs, "missing": [],
                                  "findings": [{"kind": "address_mismatch", "severity": "high", "doc_types": ["premises_proof"]}]})
    assert bad["score"] < 100 and "premises_proof" in bad["components"]["documents"]["flagged"]


def test_plan_includes_profile_warnings():
    p = make_plan(FACTORY.model_copy(update={"premises_type": "home"}))
    assert any(w["code"] == "home_many_workers" for w in p["warnings"])
