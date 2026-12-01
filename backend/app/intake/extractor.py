"""
GUIDED INTAKE -- the only place the AI is used for decisions about the user's text.

Pipeline:  raw text -> REDACT (code) -> AI extracts facts into the fixed schema
           -> Pydantic validates -> sector key checked against the registry.
The AI never sees documents, never sees personal IDs, and never decides which
approvals apply. It only turns language into structured facts.

Prompt engineering techniques: role prompting, explicit "null when not stated"
rule (to make the system ask instead of guess), a closed list of allowed values,
unit normalisation instructions, and schema-constrained JSON output at temperature 0.
"""
from pydantic import BaseModel, Field
from ..privacy.redactor import redact
from ..rules.loader import default_rulebook
from ..schemas.facts import BusinessFacts

SYSTEM = """You are the intake assistant of ClearPath, an approval planner for businesses in Maharashtra.
Read the business description and fill the JSON schema with facts EXPLICITLY stated or directly implied.

Strict rules:
1. If a fact is not stated or clearly implied, return null. Never guess. Null makes the app ask the user.
2. sector must be one of these keys, or null: {sectors}
3. annual_turnover_lakh is in Rs lakh: "Rs 8 lakh" -> 8, "Rs 1.2 crore" -> 120, "Rs 50,000 per month" -> 6.
4. employees = people working for the owner, excluding the owner. "just me" -> 0.
5. premises_type: home, rented (rented shop/office), owned (own shop/office), or industrial (factory/industrial unit/MIDC).
6. stage: planning (not started yet) or operating (already running).
7. supply_type: goods (makes/sells products) or services.
8. Booleans: true/false only if the text says so; otherwise null.
9. Text in [BRACKETS] like [NAME_1] or [PAN_1] is a redacted placeholder; ignore it.
10. food_category (food businesses only) classifies the product described, like sector:
    bakery, snacks, sweets, spices, pickles, beverages, chocolate -> general_manufacturing;
    flour/rice/dal/grain milling -> grain_milling; milk products -> dairy_processing; meat, fish, poultry -> meat_processing;
    tiffin, catering, cloud kitchen -> food_service; proprietary food, health supplements, nutraceuticals -> proprietary_food_supplements;
    a 100% export-oriented unit -> eou_exporter. If the product is not described, null.
11. pollution_category (white, green, orange, red, blue) only if the text names the category; never infer it from the product.
12. capital_investment_crore is in Rs crore: "investment Rs 3 crore" -> 3, "Rs 50 lakh" -> 0.5. Only if stated.
13. exports_food: true only if the text says food is made for export; "no exports" -> false.
Also list in `unclear` any statements you could not map confidently."""


class ExtractionOutput(BaseModel):
    facts: BusinessFacts
    unclear: list[str] = Field(default_factory=list)


def extract_facts(text: str, provider) -> dict:
    red = redact(text)
    book = default_rulebook()
    system = SYSTEM.format(sectors=", ".join(book.sectors))
    out, tokens = provider.structured(system, f"BUSINESS DESCRIPTION:\n<<<\n{red.text}\n>>>", ExtractionOutput)
    facts = out.facts
    if facts.sector is not None and facts.sector not in book.sectors:
        out.unclear.append(f"Sector '{facts.sector}' is not in the registry; please pick one.")
        facts = facts.model_copy(update={"sector": None})
    return {
        "facts": facts,
        "unclear": out.unclear,
        "redaction": {"sent_to_ai": red.text, "items": red.items, "counts": red.counts},
        "tokens": tokens,
    }
