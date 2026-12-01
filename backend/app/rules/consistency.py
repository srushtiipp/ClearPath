"""
PROFILE CONSISTENCY WARNINGS -- plain code, no AI.

Flags combinations of facts that are unusual enough to be worth a second look
BEFORE the user relies on the plan (often a typo or a misread description).
These are prompts to check, not legal findings: the wording says "please check",
never "this is illegal". The plan is still computed from the facts as given.
"""
from ..schemas.facts import BusinessFacts

MANUFACTURING = {"food_processing", "textiles", "engineering", "pharma", "printing", "furniture"}


def profile_warnings(f: BusinessFacts) -> list[dict]:
    out = []

    def warn(code, message, facts):
        out.append({"code": code, "message": message, "facts": facts})

    if f.premises_type == "home" and f.employees is not None and f.employees >= 20:
        warn("home_many_workers", f"A home premises with {f.employees} workers is unusual. Please check the premises type "
             "or the headcount; municipal zoning and workplace-safety rules may limit this.", ["premises_type", "employees"])
    if (f.uses_power is False and f.annual_turnover_lakh is not None and f.annual_turnover_lakh > 500
            and f.sector in MANUFACTURING):
        warn("high_turnover_no_power", "Manufacturing turnover above Rs 5 crore without powered machinery is unusual. "
             "Please confirm 'Powered machinery': it decides the factory licence threshold (20 vs 40 workers).",
             ["uses_power", "annual_turnover_lakh"])
    if f.supply_type == "services" and f.sells_packaged is True:
        warn("services_but_packaged", "You said you mainly sell services, but also that you sell pre-packaged products. "
             "Please check 'Mainly sells': packaged goods bring in packaging (Legal Metrology) rules.",
             ["supply_type", "sells_packaged"])
    if f.food_category is not None and f.sector not in (None, "food_processing"):
        warn("food_category_wrong_sector", "A kind of food business is set, but the sector is not food processing. "
             "Please check the sector.", ["food_category", "sector"])
    if f.pollution_category is not None and f.premises_type not in (None, "industrial"):
        warn("pollution_category_not_industrial", "A pollution category is set, but this prototype only checks MPCB "
             "consents for industrial premises. Please check the premises type.", ["pollution_category", "premises_type"])
    if f.exports_food is True and f.sector not in (None, "food_processing"):
        warn("food_export_wrong_sector", "'Exports food' is set, but the sector is not food processing.", ["exports_food", "sector"])
    return out
