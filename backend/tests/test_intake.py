"""Intake with a FAKE AI: redaction happens before the AI, contradictions are detected."""
from app.intake.extractor import extract_facts, ExtractionOutput
from app.intake.questions import contradictions, merge
from app.schemas.facts import BusinessFacts


class FakeAI:
    def __init__(self):
        self.seen = None

    def structured(self, system, user, schema):
        self.seen = user
        return ExtractionOutput(facts=BusinessFacts(sector="food_processing", city="Pune", premises_type="home",
                                                    annual_turnover_lakh=8)), 10


def test_ai_only_sees_redacted_text():
    ai = FakeAI()
    out = extract_facts("I am Sneha Kulkarni, PAN ABCDE1234F, home bakery in Pune, 8 lakh a year.", ai)
    assert "ABCDE1234F" not in ai.seen and "Sneha" not in ai.seen
    assert out["facts"].sector == "food_processing"


def test_unknown_sector_from_ai_is_rejected():
    class BadAI(FakeAI):
        def structured(self, s, u, schema):
            return ExtractionOutput(facts=BusinessFacts(sector="space_mining")), 5
    out = extract_facts("We mine asteroids from Pune for a living.", BadAI())
    assert out["facts"].sector is None and out["unclear"]


def test_contradiction_and_merge():
    saved = BusinessFacts(premises_type="home", annual_turnover_lakh=8, employees=0)
    new = BusinessFacts(premises_type="rented", annual_turnover_lakh=None)
    c = contradictions(saved, new)
    assert [x["fact"] for x in c] == ["premises_type"]
    m = merge(saved, new)
    assert m.annual_turnover_lakh == 8 and m.premises_type == "rented"   # None never erases a known fact
