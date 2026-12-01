"""
APPLICATION READINESS SCORE (0-100) -- how ready this dossier is to file.

    Readiness = 0.40 * C_facts + 0.35 * V_docs + 0.25 * M_approvals

C_facts      profile completeness: share of the facts the rule book asks about
             (for this sector) that are known.
V_docs       share of the documents the plan requires that were uploaded and have
             no high-severity finding (name/address mismatch, expired).
             0 until a document check has been run for the case.
M_approvals  share of mandatory approvals that are decided (not waiting on info).

The weights are the team's design choice, shown openly in the UI. Plain code, no AI.
"""
from ..rules.loader import RuleBook, default_rulebook, _facts_in

WEIGHTS = {"facts": 0.40, "documents": 0.35, "approvals": 0.25}


def calculate_readiness(plan: dict, doc_check: dict | None = None, book: RuleBook | None = None) -> dict:
    book = book or default_rulebook()
    facts = plan["facts"]
    referenced = set()
    for r in book.rules_for(facts.get("sector")):
        referenced |= _facts_in(r.applies_if)
    known = sorted(f for f in referenced if facts.get(f) is not None)
    c = len(known) / len(referenced) if referenced else 1.0

    required = plan["documents_required"]
    if doc_check is None:
        v, clean, flagged = 0.0, [], []
        doc_note = "No document check run yet."
    else:
        uploaded = {d["doc_type"] for d in doc_check.get("uploaded", [])}
        flagged = sorted({t for f in doc_check.get("findings", []) if f.get("severity") == "high" for t in f.get("doc_types", [])})
        clean = sorted(t for t in required if t in uploaded and t not in flagged)
        v = len(clean) / len(required) if required else 1.0
        doc_note = f"{len(clean)} of {len(required)} required documents uploaded with no high-severity issue."

    mand_applies = [x for x in plan["applies"] if x["mandatory"]]
    mand_pending = [x for x in plan["need_info"] if x["mandatory"]]
    total = len(mand_applies) + len(mand_pending)
    m = len(mand_applies) / total if total else 1.0

    score = round(100 * (WEIGHTS["facts"] * c + WEIGHTS["documents"] * v + WEIGHTS["approvals"] * m))
    return {
        "score": score,
        "level": "high" if score >= 80 else "medium" if score >= 50 else "low",
        "weights": WEIGHTS,
        "components": {
            "facts": {"value": round(c, 3), "known": len(known), "asked_about": len(referenced),
                      "note": f"{len(known)} of {len(referenced)} facts the rule book uses are known."},
            "documents": {"value": round(v, 3), "checked": doc_check is not None, "clean": clean, "flagged": flagged,
                          "required": len(required), "note": doc_note},
            "approvals": {"value": round(m, 3), "decided": len(mand_applies), "waiting_for_info": len(mand_pending),
                          "note": f"{len(mand_applies)} of {total} mandatory approvals decided."},
        },
    }
