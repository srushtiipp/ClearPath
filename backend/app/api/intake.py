from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from ..intake.extractor import extract_facts
from ..intake.questions import contradictions, merge
from ..llm.gemini import get_provider
from ..planner.plan import make_plan
from ..schemas.facts import BusinessFacts

router = APIRouter(prefix="/api/intake", tags=["intake"])


class ExtractRequest(BaseModel):
    text: str = Field(min_length=10, max_length=4000)
    existing_facts: BusinessFacts | None = None


@router.post("/extract")
def extract(body: ExtractRequest):
    """Text -> redaction -> AI fact extraction -> preview. Nothing is saved until the user confirms."""
    try:
        out = extract_facts(body.text, get_provider())
    except RuntimeError as e:
        raise HTTPException(500, str(e))
    except Exception as e:
        raise HTTPException(502, f"AI extraction failed: {type(e).__name__}: {e}")
    conflicts = contradictions(body.existing_facts, out["facts"])
    merged = merge(body.existing_facts, out["facts"])
    plan = make_plan(merged)
    return {"facts": merged.model_dump(), "extracted": out["facts"].model_dump(), "contradictions": conflicts,
            "questions": plan["questions"], "warnings": plan["warnings"], "unclear": out["unclear"], "redaction": out["redaction"],
            "tokens": out["tokens"]}
