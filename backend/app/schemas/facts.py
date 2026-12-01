"""
The fact schema: the ONLY thing the AI is allowed to produce.

Every field is optional on purpose: None means "we don't know yet -> ask the
user", never "assume a default". The rules engine reads these facts; the AI
never sees the rules and never decides which approvals apply.
"""
from typing import Literal
from pydantic import BaseModel, Field

# FSSAI "Kind of Business" groups used by the rule book (FoSCoS eligibility chart, updated 01.04.2026).
FoodCategory = Literal[
    "general_manufacturing",          # bakery, snacks, sweets, spices, beverages ...
    "grain_milling",                  # grain / cereal / pulse milling: State licence at any turnover
    "dairy_processing",
    "meat_processing",
    "food_service",                   # tiffin, catering, cloud kitchen
    "proprietary_food_supplements",   # proprietary food, health supplements, nutraceuticals: Central licence
    "eou_exporter",                   # 100% export-oriented unit: Central licence
]
# CPCB categories (Blue = essential environmental services, added 2025).
PollutionCategory = Literal["white", "green", "orange", "red", "blue"]


class BusinessFacts(BaseModel):
    sector: str | None = Field(default=None, description="Key from the sector registry, e.g. food_processing")
    food_category: FoodCategory | None = Field(default=None, description="FSSAI kind of business (food sector only)")
    state: str = "Maharashtra"
    city: str | None = None
    premises_type: Literal["home", "rented", "owned", "industrial"] | None = None
    annual_turnover_lakh: float | None = Field(default=None, description="Expected/actual annual turnover in Rs lakh")
    employees: int | None = None
    stage: Literal["planning", "operating"] | None = None
    supply_type: Literal["goods", "services"] | None = None
    uses_power: bool | None = Field(default=None, description="Uses powered machinery in production")
    pollution_category: PollutionCategory | None = Field(default=None, description="CPCB/MPCB pollution category of the activity")
    capital_investment_crore: float | None = Field(default=None, description="Capital investment (land, building, machinery) in Rs crore")
    sells_packaged: bool | None = Field(default=None, description="Sells pre-packaged, labelled products")
    interstate_sales: bool | None = Field(default=None, description="Sells goods to buyers in other states")
    sells_on_marketplace: bool | None = Field(default=None, description="Sells through Amazon/Flipkart/Swiggy/Zomato etc.")
    exports_food: bool | None = Field(default=None, description="Manufactures food for export (FSSAI 'exporter-manufacturer')")


# Human-readable labels and the follow-up question asked when a fact is missing.
# The ORDER of this dict is the order in which questions are asked.
FACT_INFO: dict[str, dict] = {
    "sector": {"label": "Sector", "question": "Which sector best describes the business?"},
    "food_category": {"label": "Kind of food business",
                      "question": "What kind of food business is it: general manufacturing (bakery, snacks, spices), grain/pulse milling, dairy, meat, food service (tiffin/catering), proprietary food or health supplements, or a 100% export-oriented unit?",
                      "options": ["general_manufacturing", "grain_milling", "dairy_processing", "meat_processing",
                                  "food_service", "proprietary_food_supplements", "eou_exporter"]},
    "city": {"label": "City", "question": "Which city or municipal area is the business in?"},
    "premises_type": {"label": "Premises", "question": "Where will you work from: home, a rented shop, an owned shop, or an industrial unit?",
                      "options": ["home", "rented", "owned", "industrial"]},
    "annual_turnover_lakh": {"label": "Annual turnover (Rs lakh)", "question": "What is your expected annual turnover, in Rs lakh?"},
    "employees": {"label": "Employees", "question": "How many people will work for you (excluding yourself)?"},
    "stage": {"label": "Stage", "question": "Are you still planning, or already operating?", "options": ["planning", "operating"]},
    "supply_type": {"label": "Supplies", "question": "Do you mainly sell goods or services?", "options": ["goods", "services"]},
    "uses_power": {"label": "Powered machinery", "question": "Do you use powered machines (ovens, mixers, packing machines) in production?"},
    "pollution_category": {"label": "Pollution category",
                           "question": "Which CPCB/MPCB pollution category is your activity in: white, green, orange, red or blue? (Look it up in the MPCB category list.)",
                           "options": ["white", "green", "orange", "red", "blue"]},
    "capital_investment_crore": {"label": "Capital investment (Rs crore)",
                                 "question": "What is your total capital investment (land, building, machinery), in Rs crore?"},
    "sells_packaged": {"label": "Pre-packaged products", "question": "Will you sell sealed, labelled packets (not loose or made-to-order)?"},
    "interstate_sales": {"label": "Sales to other states", "question": "Will you sell goods to buyers outside Maharashtra?"},
    "sells_on_marketplace": {"label": "Online marketplaces", "question": "Will you sell through Amazon, Flipkart, Swiggy, Zomato or similar platforms?"},
    "exports_food": {"label": "Exports", "question": "Will you manufacture food for export outside India?"},
}
