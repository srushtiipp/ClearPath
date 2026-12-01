"""Rule book loading, integrity, strict mode, and the scaling claim (new sector = new YAML, no code)."""
import shutil
import pytest
from app import config
from app.rules.loader import RuleBook, RuleBookError
from app.rules.engine import evaluate, Status
from app.schemas.facts import BusinessFacts


def test_loads_real_rulebook():
    book = RuleBook(config.DATA_DIR)
    assert len(book.all_rules()) >= 15 and "food_processing" in book.sector_rules
    assert len(book.sectors) >= 10


def test_strict_mode_ignores_unverified():
    book = RuleBook(config.DATA_DIR, strict_verified=True)
    assert all(r.verified for r in book.rules_for("food_processing"))


def test_new_sector_needs_only_yaml(tmp_path):
    d = tmp_path / "data"
    shutil.copytree(config.DATA_DIR, d)
    reg = (d / "registry.yaml").read_text(encoding="utf-8").replace(
        "{key: textiles, name: \"Textiles and garments\", nic_division: \"13-14\", status: rules_not_yet_added}",
        "{key: textiles, name: \"Textiles and garments\", nic_division: \"13-14\", status: covered, rule_file: textiles.yaml}")
    (d / "registry.yaml").write_text(reg, encoding="utf-8")
    (d / "rules" / "sectors" / "textiles.yaml").write_text("""
rules:
  - id: TEXTILE_TEST_RULE
    name: Test textile approval
    layer: sector
    sector: textiles
    applies_if: {all: [{fact: employees, op: gte, value: 1}]}
    source: "https://example.org"
    last_checked: 2026-11-17
""", encoding="utf-8")
    book = RuleBook(d)
    ev = evaluate(BusinessFacts(sector="textiles", employees=3, premises_type="rented"), book)
    assert "TEXTILE_TEST_RULE" in {r.rule.id for r in ev.by_status(Status.APPLIES)}
    assert ev.sector_status == "covered"


def test_unknown_dependency_rejected(tmp_path):
    d = tmp_path / "data"
    shutil.copytree(config.DATA_DIR, d)
    f = d / "rules" / "sectors" / "food_processing.yaml"
    f.write_text(f.read_text(encoding="utf-8").replace("depends_on: [PMC_TRADE_LICENCE]", "depends_on: [DOES_NOT_EXIST]"), encoding="utf-8")
    with pytest.raises(RuleBookError):
        RuleBook(d)
