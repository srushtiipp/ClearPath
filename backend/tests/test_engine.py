"""Rules engine: three-valued logic, sector handling. No AI needed."""
from app.rules.engine import evaluate, evaluate_condition, Status
from app.rules.models import Node
from app.schemas.facts import BusinessFacts

FULL = dict(sector="food_processing", food_category="general_manufacturing", city="Pune", premises_type="home", annual_turnover_lakh=8, employees=0,
            stage="planning", supply_type="goods", uses_power=False, sells_packaged=False, interstate_sales=False,
            sells_on_marketplace=False, exports_food=False)


def ids(ev, status):
    return {r.rule.id for r in ev.by_status(status)}


def test_three_valued_all_any():
    n = Node(all=[{"fact": "a", "op": "gt", "value": 1}, {"fact": "b", "op": "eq", "value": True}])
    assert evaluate_condition(n, {"a": 2, "b": True})[0] is True
    assert evaluate_condition(n, {"a": 0})[0] is False                 # one FALSE decides, b irrelevant
    v, missing, _ = evaluate_condition(n, {"a": 2})
    assert v is None and missing == {"b"}                             # unknown -> ask for b
    o = Node(any=[{"fact": "a", "op": "gt", "value": 1}, {"fact": "b", "op": "eq", "value": True}])
    assert evaluate_condition(o, {"a": 2})[0] is True                  # one TRUE decides
    assert evaluate_condition(o, {"a": 0})[0] is None


def test_home_bakery_small():
    ev = evaluate(BusinessFacts(**FULL))
    assert ids(ev, Status.APPLIES) == {"FSSAI_BASIC", "PROF_TAX_PTEC", "UDYAM_REG"}
    assert not ev.by_status(Status.NEED_INFO)


def test_fssai_thresholds_2026():
    for t, expected in [(150, "FSSAI_BASIC"), (151, "FSSAI_STATE"), (5000, "FSSAI_STATE"), (5001, "FSSAI_CENTRAL")]:
        ev = evaluate(BusinessFacts(**{**FULL, "annual_turnover_lakh": t}))
        fssai = {i for i in ids(ev, Status.APPLIES) if i.startswith("FSSAI")}
        assert fssai == {expected}, (t, fssai)


def test_gst_threshold_goods_vs_services_and_interstate():
    assert "GST_REG" in ids(evaluate(BusinessFacts(**{**FULL, "annual_turnover_lakh": 41})), Status.APPLIES)
    assert "GST_REG" not in ids(evaluate(BusinessFacts(**{**FULL, "annual_turnover_lakh": 39})), Status.APPLIES)
    assert "GST_REG" in ids(evaluate(BusinessFacts(**{**FULL, "supply_type": "services", "annual_turnover_lakh": 25})), Status.APPLIES)
    assert "GST_REG" in ids(evaluate(BusinessFacts(**{**FULL, "interstate_sales": True})), Status.APPLIES)


def test_missing_fact_asks_never_guesses():
    ev = evaluate(BusinessFacts(sector="food_processing", city="Pune", premises_type="home", employees=0))
    assert "FSSAI_BASIC" in ids(ev, Status.NEED_INFO)
    assert "annual_turnover_lakh" in ev.missing_facts
    assert "FSSAI_BASIC" not in ids(ev, Status.APPLIES)


def test_factory_threshold_osh_code():
    base = {**FULL, "premises_type": "industrial", "uses_power": True, "pollution_category": "green"}
    assert "FACTORY_LICENCE" not in ids(evaluate(BusinessFacts(**{**base, "employees": 15})), Status.APPLIES)
    assert "FACTORY_LICENCE" in ids(evaluate(BusinessFacts(**{**base, "employees": 20})), Status.APPLIES)
    assert "FACTORY_LICENCE" not in ids(evaluate(BusinessFacts(**{**base, "uses_power": False, "employees": 30})), Status.APPLIES)


def test_uncovered_sector_shows_horizontal_with_notice():
    ev = evaluate(BusinessFacts(**{**FULL, "sector": "textiles", "food_category": None, "premises_type": "rented", "employees": 3}))
    assert ev.sector_status == "rules_not_yet_added" and "not yet added" in ev.notice
    assert not any(i.startswith("FSSAI") for i in ids(ev, Status.APPLIES))
    assert "SHOPACT_INTIMATION" in ids(ev, Status.APPLIES)


def test_unknown_sector_notice():
    ev = evaluate(BusinessFacts(**{**FULL, "sector": None}))
    assert ev.sector_status == "unknown" and ev.notice


# ---- rule book fixes (Nov 2026 audit) ----

def fssai(ev):
    return {i for i in ids(ev, Status.APPLIES) if i.startswith("FSSAI")}


def test_grain_milling_needs_state_licence_at_any_turnover():
    for t in (5, 140, 9000):
        ev = evaluate(BusinessFacts(**{**FULL, "food_category": "grain_milling", "annual_turnover_lakh": t}))
        assert fssai(ev) == {"FSSAI_STATE"}, (t, fssai(ev))


def test_supplements_and_eou_need_central_licence_at_any_turnover():
    for cat in ("proprietary_food_supplements", "eou_exporter"):
        ev = evaluate(BusinessFacts(**{**FULL, "food_category": cat, "annual_turnover_lakh": 5}))
        assert fssai(ev) == {"FSSAI_CENTRAL"}, (cat, fssai(ev))


def test_fssai_tiers_are_mutually_exclusive_for_exporters():
    ev = evaluate(BusinessFacts(**{**FULL, "exports_food": True, "annual_turnover_lakh": 8}))
    assert fssai(ev) == {"FSSAI_CENTRAL"}


def test_unknown_food_category_asks():
    ev = evaluate(BusinessFacts(**{**FULL, "food_category": None}))
    assert "food_category" in ev.missing_facts and not fssai(ev)


def test_mpcb_by_pollution_category():
    base = {**FULL, "premises_type": "industrial"}
    white = ids(evaluate(BusinessFacts(**{**base, "pollution_category": "white"})), Status.APPLIES)
    assert "MPCB_WHITE_INTIMATION" in white and not {"MPCB_CTE", "MPCB_CTO"} & white
    for cat in ("green", "orange", "red", "blue"):
        got = ids(evaluate(BusinessFacts(**{**base, "pollution_category": cat})), Status.APPLIES)
        assert {"MPCB_CTE", "MPCB_CTO"} <= got, cat
    ev = evaluate(BusinessFacts(**{**base, "pollution_category": None}))
    assert "MPCB_CTE" in ids(ev, Status.NEED_INFO) and "pollution_category" in ev.missing_facts


def test_mpcb_official_30_days_only_for_green_up_to_100_crore():
    base = {**FULL, "premises_type": "industrial", "pollution_category": "green"}
    cte = lambda f: next(r for r in evaluate(BusinessFacts(**f)).results if r.rule.id == "MPCB_CTE")
    assert cte({**base, "capital_investment_crore": 5}).duration == (30, True)
    assert cte({**base, "capital_investment_crore": 150}).duration == (None, False)
    assert cte({**base, "capital_investment_crore": None}).duration == (None, False)     # unknown -> not claimed official
    assert cte({**base, "pollution_category": "orange", "capital_investment_crore": 5}).duration == (None, False)
    assert all(not r.rule.verified for r in evaluate(BusinessFacts(**base)).results if r.rule.id.startswith("MPCB"))


def test_osh_registration_replaces_shops_act_registration_at_10_workers():
    for prem in ("home", "rented", "industrial"):
        ev = evaluate(BusinessFacts(**{**FULL, "premises_type": prem, "employees": 12, "pollution_category": "green"}))
        assert "OSH_ESTABLISHMENT_REG" in ids(ev, Status.APPLIES) and "SHOPACT_INTIMATION" not in ids(ev, Status.APPLIES)
    ev = evaluate(BusinessFacts(**{**FULL, "premises_type": "home", "employees": 3}))
    assert "SHOPACT_INTIMATION" in ids(ev, Status.APPLIES)            # no premises filter any more


def test_udyam_does_not_wait_for_gst():
    from app.rules.loader import default_rulebook
    assert default_rulebook().get("UDYAM_REG").depends_on == []


def test_factory_needs_a_manufacturing_sector():
    base = {**FULL, "premises_type": "rented", "uses_power": True, "employees": 25}
    assert "FACTORY_LICENCE" in ids(evaluate(BusinessFacts(**base)), Status.APPLIES)
    it = {**base, "sector": "it_services", "food_category": None, "supply_type": "services"}
    assert "FACTORY_LICENCE" not in ids(evaluate(BusinessFacts(**it)), Status.APPLIES)


def test_profile_warnings():
    from app.rules.consistency import profile_warnings
    codes = lambda **kw: {w["code"] for w in profile_warnings(BusinessFacts(**{**FULL, **kw}))}
    assert codes() == set()
    assert "home_many_workers" in codes(premises_type="home", employees=25)
    assert "high_turnover_no_power" in codes(uses_power=False, annual_turnover_lakh=600)
    assert "services_but_packaged" in codes(supply_type="services", sells_packaged=True)
