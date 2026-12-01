"""
ClearPath evaluation: ClearPath vs a plain chatbot on 30 made-up cases.

Run from the repo root, with the backend virtualenv active:
    python eval/run_eval.py              # full run (uses the AI)
    python eval/run_eval.py --offline    # rule book check: engine on the stated facts vs the hand labels (no AI)
    python eval/run_eval.py --limit 5    # quick run on 5 cases

Ground truth is NOT produced by the engine. Every case carries `expected_approvals`,
hand-labelled from the statutory thresholds (see cases.yaml header). So:
  offline mode  tests the RULE BOOK: engine(stated facts) vs hand labels. A wrong threshold = a miss.
  full mode     tests EXTRACTION + RULE BOOK end to end, and the plain chatbot, against the same labels.

Metrics
  missed approvals (false negatives) = expected - predicted
  wrong approvals  (false positives) = predicted - expected
  asked when info was missing        expected_questions (C21-C25) all asked?
  fact accuracy / guessed facts      extracted facts vs the facts actually stated (full mode)
  plan stability                     plan from extracted facts == plan from stated facts (full mode)
  source citation                    every approval carries a source link
  leak rate                          planted IDs found in the text sent to the AI / all planted IDs x 100%
                                     (measured on the redactor's output, so it works offline too)
Writes eval/results/results[_offline].md and _raw.json.
"""
import argparse, json, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import yaml  # noqa: E402
from app.schemas.facts import BusinessFacts  # noqa: E402
from app.planner.plan import make_plan  # noqa: E402
from app.privacy.redactor import redact  # noqa: E402

GROUPS = [  # (rule ids, keywords) -- deliberately lenient to the chatbot
    (["GST_REG"], ["gst"]),
    (["UDYAM_REG"], ["udyam", "msme registration", "udyog aadhaar"]),
    (["SHOPACT_INTIMATION", "OSH_ESTABLISHMENT_REG"], ["shop act", "shops and establishment", "shop and establishment", "gumasta", "shops & establishment"]),
    (["OSH_ESTABLISHMENT_REG"], ["osh code", "establishment registration", "labour code registration"]),
    (["PROF_TAX_PTEC", "PROF_TAX_PTRC"], ["professional tax"]),
    (["ESIC_REG"], ["esic", "esi registration", "state insurance"]),
    (["EPF_REG"], ["epf", "provident fund"]),
    (["MPCB_CTE"], ["consent to establish"]),
    (["MPCB_CTO"], ["consent to operate"]),
    (["MPCB_CTE", "MPCB_CTO", "MPCB_WHITE_INTIMATION"], ["mpcb", "pollution control"]),
    (["FACTORY_LICENCE"], ["factory licen", "factories act", "factory registration", "factory license", "osh code"]),
    (["FIRE_NOC"], ["fire noc", "fire safety", "fire department", "fire brigade", "fire licen"]),
    (["PMC_TRADE_LICENCE"], ["trade licen", "trade license", "municipal", "pmc", "health licen", "eating house"]),
    (["LEGAL_METROLOGY"], ["legal metrology", "packaged commodit"]),
    (["FSSAI_BASIC"], ["fssai registration", "basic registration", "basic fssai"]),
    (["FSSAI_STATE"], ["state licen", "state fssai"]),
    (["FSSAI_CENTRAL"], ["central licen", "central fssai"]),
    (["FSSAI_BASIC", "FSSAI_STATE", "FSSAI_CENTRAL"], ["fssai", "food licen", "food safety"]),
]
CHATBOT_SYSTEM = "You are a helpful assistant."
CHATBOT_USER = ("I am starting / running a business in Maharashtra, India. {text}\n"
                "Which government registrations, licences and approvals do I need? List them.")


def applies(plan):
    return {c["id"] for c in plan["applies"]}


def chatbot_predicts(answer: str, expected: set) -> set:
    a = answer.lower()
    pred = set()
    for ids, words in GROUPS:
        if any(w in a for w in words):
            hit = [i for i in ids if i in expected]
            pred |= set(hit) if hit else {ids[0]}
    return pred


def fact_scores(truth: dict, got: dict):
    fields = [f for f in BusinessFacts.model_fields if f != "state"]
    correct, guessed = 0, []
    for f in fields:
        t, g = truth.get(f), got.get(f)
        if t is None and g is not None:
            guessed.append(f)
        if (t is None and g is None) or (t is not None and g is not None and
                                          (abs(float(t) - float(g)) < 0.5 if isinstance(t, (int, float)) and not isinstance(t, bool)
                                           else str(t).lower() == str(g).lower())):
            correct += 1
    return correct, len(fields), guessed


def run(offline: bool, limit: int | None, delay: float):
    cases = yaml.safe_load((ROOT / "eval" / "cases" / "cases.yaml").read_text(encoding="utf-8"))["cases"][:limit]
    provider = None
    if not offline:
        from app.llm.gemini import get_provider
        from app.intake.extractor import extract_facts
        provider = get_provider()
    rows = []
    for c in cases:
        truth = c["truth"]
        tplan = make_plan(BusinessFacts(**truth))          # used ONLY for plan-stability, never as ground truth
        expected = set(c["expected_approvals"])            # hand labels
        expected_ask = set(c.get("expected_questions", []))
        row = {"id": c["id"], "expected": sorted(expected), "expected_ask": sorted(expected_ask),
               "group": "missing_info" if c["id"] in {f"C{i}" for i in range(21, 26)} else
                        "other_sector" if int(c["id"][1:]) >= 26 else "complete"}
        planted = c.get("planted", [])
        if offline:
            facts, sent = truth, redact(c["text"]).text     # redaction is local code: measurable without the AI
        else:
            print(f"{c['id']} ...", flush=True)
            out = extract_facts(c["text"], provider)
            facts, sent = out["facts"].model_dump(), out["redaction"]["sent_to_ai"]
            time.sleep(delay)
        plan = make_plan(BusinessFacts(**facts))
        pred, asks = applies(plan), {q["fact"] for q in plan["questions"]}
        fc, ft, guessed = fact_scores(truth, facts)
        row["clearpath"] = {
            "predicted": sorted(pred), "missed": sorted(expected - pred), "wrong": sorted(pred - expected),
            "facts_correct": fc, "facts_total": ft, "guessed_facts": guessed,
            "asked": sorted(asks), "asked_needed": sorted(expected_ask & asks),
            "asked_all_needed": expected_ask <= asks,
            "critical_path_ok": plan["critical_path"] == tplan["critical_path"],
            "total_days_ok": plan["total_days"] == tplan["total_days"],
            "all_cited": all(card["source"] for card in plan["applies"]),
            "planted": list(planted),
            "leaked": [p for p in planted if sent is not None and p in sent],
            "sector_notice": bool(plan["sector"]["notice"]),
        }
        if not offline:
            answer, _ = provider.text(CHATBOT_SYSTEM, CHATBOT_USER.format(text=c["text"]))
            time.sleep(delay)
            cp = chatbot_predicts(answer, expected)
            row["chatbot"] = {
                "predicted": sorted(cp), "missed": sorted(expected - cp), "wrong": sorted(cp - expected),
                "asked_a_question": "?" in answer, "cites_url": bool(re.search(r"https?://", answer)),
                "leaked": list(planted),     # a plain chatbot receives the raw text, IDs included
                "answer": answer,
            }
        rows.append(row)
    return rows


def summarise(rows, offline):
    def tot(side, key):
        return sum(len(r[side][key]) for r in rows if side in r)
    exp = sum(len(r["expected"]) for r in rows)
    leaked = sum(len(r["clearpath"]["leaked"]) for r in rows)
    n_planted = sum(len(r["clearpath"]["planted"]) for r in rows)
    leak_rate = f"{100 * leaked / n_planted:.1f}%" if n_planted else "-"
    mi = [r for r in rows if r["group"] == "missing_info"]
    lines = ["# ClearPath evaluation results", "",
             f"Cases: {len(rows)}  |  Expected approvals in total: {exp}  |  Mode: {'offline (true facts, no AI)' if offline else 'full'}", "",
             "| Metric | ClearPath | Plain chatbot |", "|---|---|---|",
             f"| Missed approvals | {tot('clearpath','missed')} / {exp} | {tot('chatbot','missed') if not offline else '-'} / {exp} |",
             f"| Wrong approvals (not required) | {tot('clearpath','wrong')} | {tot('chatbot','wrong') if not offline else '-'} |",
             f"| Every approval cites a source | {sum(r['clearpath']['all_cited'] for r in rows)}/{len(rows)} cases | "
             f"{sum(r['chatbot']['cites_url'] for r in rows) if not offline else '-'}/{len(rows)} cases include any URL |",
             f"| Missing-info cases: asked for every essential fact | {sum(r['clearpath']['asked_all_needed'] for r in mi)}/{len(mi)} | "
             f"{sum(r['chatbot']['asked_a_question'] for r in mi) if not offline else '-'}/{len(mi)} asked any question |",
             f"| Personal-data leak rate (planted IDs reaching the AI) | {leak_rate} ({leaked}/{n_planted}) | 100% ({n_planted}/{n_planted}, raw text) |",
             ]
    if not offline:
        lines.insert(-1, f"| Plan from extracted facts = plan from stated facts (critical path) | "
                         f"{sum(r['clearpath']['critical_path_ok'] for r in rows)}/{len(rows)} | not computed |")
    if not offline:
        fc = sum(r['clearpath']['facts_correct'] for r in rows); ft = sum(r['clearpath']['facts_total'] for r in rows)
        g = sum(len(r['clearpath']['guessed_facts']) for r in rows)
        lines += [f"| Fact extraction accuracy | {100*fc/ft:.0f}% ({fc}/{ft}) | n/a |",
                  f"| Facts guessed (not in text) | {g} | n/a |"]
    lines += ["", "## Per case", "", "| Case | Group | Expected | ClearPath missed | ClearPath wrong | Chatbot missed | Chatbot wrong |",
              "|---|---|---|---|---|---|---|"]
    for r in rows:
        cb = r.get("chatbot", {})
        lines.append(f"| {r['id']} | {r['group']} | {len(r['expected'])} | {', '.join(r['clearpath']['missed']) or '-'} | "
                     f"{', '.join(r['clearpath']['wrong']) or '-'} | {', '.join(cb.get('missed', [])) or '-'} | {', '.join(cb.get('wrong', [])) or '-'} |")
    lines += ["", "Notes: the chatbot is scored leniently (a generic mention such as 'FSSAI' or 'Shop Act' counts for the right variant). "
              "Approvals the chatbot names that are outside ClearPath's rule book are not counted as wrong. "
              "Expected lists are hand-labelled per case from the statutory thresholds (cases.yaml), not produced by the engine. "
              "Offline mode runs the engine on the stated facts, so it tests the rule book against those labels."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--delay", type=float, default=2.0, help="seconds between AI calls (free-tier rate limits)")
    a = ap.parse_args()
    rows = run(a.offline, a.limit, a.delay)
    out = ROOT / "eval" / "results"
    out.mkdir(exist_ok=True)
    md = summarise(rows, a.offline)
    name = "results_offline" if a.offline else "results"
    (out / f"{name}.md").write_text(md, encoding="utf-8")
    (out / f"{name}_raw.json").write_text(json.dumps(rows, indent=2, default=str), encoding="utf-8")
    print(md)
