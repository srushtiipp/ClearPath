"""Rule book data models. Rules are DATA (YAML), validated by these schemas."""
from __future__ import annotations
from datetime import date
from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field, model_validator


class Leaf(BaseModel):
    fact: str
    op: Literal["eq", "ne", "gt", "gte", "lt", "lte", "in"]
    value: Any


class Node(BaseModel):
    """A condition tree: either a leaf, or all/any of child conditions."""
    all: list["Node"] | None = None
    any: list["Node"] | None = None
    fact: str | None = None
    op: str | None = None
    value: Any = None

    @model_validator(mode="after")
    def _one_kind(self):
        kinds = sum(x is not None for x in (self.all, self.any, self.fact))
        if kinds != 1:
            raise ValueError("A condition must be exactly one of: all, any, or a fact leaf")
        if self.fact is not None:
            Leaf(fact=self.fact, op=self.op, value=self.value)   # validate the leaf
        return self


class Rule(BaseModel):
    id: str
    name: str
    authority: str = ""
    layer: Literal["horizontal", "sector"]
    sector: str = "all"
    mandatory: bool = True
    applies_if: Node
    why: str = ""
    depends_on: list[str] = Field(default_factory=list)
    depends_basis: str = ""
    documents: list[str] = Field(default_factory=list)
    official_timeline_days: int | None = None
    # Optional: the official timeline holds only when this condition is TRUE for the
    # business (e.g. MPCB 30 days only for Green category up to Rs 100 crore).
    # Otherwise the estimate (or "unknown") is used. Evaluated by the engine.
    official_timeline_if: Node | None = None
    timeline_note: str = ""
    estimate_days: int | None = None
    estimate_note: str = ""
    fee_inr: int | None = None
    fee_note: str = ""
    source: str
    source_note: str = ""
    last_checked: date
    verified: bool = False

    @property
    def duration(self) -> tuple[int | None, bool]:
        """(days, is_official) ignoring business facts. Prefer engine.rule_duration(rule, facts)."""
        if self.official_timeline_days is not None and self.official_timeline_if is None:
            return self.official_timeline_days, True
        return self.estimate_days, False


class Scheme(BaseModel):
    id: str
    name: str
    benefit: str
    applies_if: Node
    source: str
    last_checked: date
    verified: bool = False


class Sector(BaseModel):
    key: str
    name: str
    nic_division: str = ""
    status: Literal["covered", "rules_not_yet_added"]
    rule_file: str | None = None


class Status(str, Enum):
    APPLIES = "applies"
    NOT_APPLICABLE = "not_applicable"
    NEED_INFO = "need_info"


Node.model_rebuild()
