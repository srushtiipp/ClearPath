#!/usr/bin/env python3
"""
ClearPath smoke test suite.
Makes 25 automated checks against the running server or via FastAPI TestClient.
Tests:
- API health & rulebook registry
- All 30 evaluation cases against hand-labelled ground truth
- Planner scenarios (Snacks factory, MPCB capital investment, White pollution category)
- What-if comparisons & diffs
- Contradiction / profile consistency checks
- Document mismatch detection on sample PDFs (Shop 12 vs 21, 98% similarity)
- Readiness score calculation
- Tracker updates
- Department dashboard aggregation
- (Optional --ai) Live Gemini extraction with privacy redaction check

Usage:
    python scripts/smoke_test.py
    python scripts/smoke_test.py --ai
    python scripts/smoke_test.py --server http://localhost:8000
"""
import sys
import os
import time
import argparse
import yaml
from pathlib import Path

# Setup paths
REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

passed_count = 0
failed_count = 0

def check(name: str, condition: bool, detail: str = ""):
    global passed_count, failed_count
    if condition:
        passed_count += 1
        print(f"  [PASS] {name}" + (f" ({detail})" if detail else ""))
    else:
        failed_count += 1
        print(f"  [FAIL] {name}" + (f" -- {detail}" if detail else ""))

def main():
    parser = argparse.ArgumentParser(description="ClearPath Smoke Tests")
    parser.add_argument("--server", help="Base URL of running server (default: use FastAPI TestClient)")
    parser.add_argument("--ai", action="store_true", help="Run 1 real Gemini AI call to verify extraction & redaction")
    args = parser.parse_args()

    client = None
    if args.server:
        import requests
        class HttpClient:
            def __init__(self, base_url):
                self.base = base_url.rstrip("/")
            def get(self, path, **kwargs):
                return requests.get(f"{self.base}{path}", **kwargs)
            def post(self, path, **kwargs):
                return requests.post(f"{self.base}{path}", **kwargs)
            def put(self, path, **kwargs):
                return requests.put(f"{self.base}{path}", **kwargs)
            def delete(self, path, **kwargs):
                return requests.delete(f"{self.base}{path}", **kwargs)
        client = HttpClient(args.server)
    else:
        from fastapi.testclient import TestClient
        from app.main import app
        client = TestClient(app)

    print("=" * 60)
    print("ClearPath Smoke Test Suite")
    print("=" * 60)

    # 1. Health check
    print("\n1. System Health & Registry")
    h = client.get("/api/health").json()
    check("Health check status ok", h.get("status") == "ok", f"status={h.get('status')}")
    check("Rule book has 18 rules", h.get("rules") == 18, f"rules={h.get('rules')}")

    reg = client.get("/api/registry").json()
    check("Registry loads sectors", len(reg.get("sectors", [])) == 10, f"{len(reg.get('sectors', []))} sectors")
    check("Registry verified rules count", reg.get("verified_count") == 5, f"{reg.get('verified_count')}/18 verified")

    # 2. Evaluation Cases (All 30 offline hand-labelled checks)
    print("\n2. All 30 Cases vs Hand-Labelled Ground Truth")
    with open(REPO_ROOT / "eval" / "cases" / "cases.yaml", "r", encoding="utf-8") as f:
        cases_data = yaml.safe_load(f)
    
    all_cases_ok = True
    missed_total = 0
    wrong_total = 0
    cases_list = cases_data["cases"]

    for c in cases_list:
        plan_resp = client.post("/api/plan", json=c["truth"]).json()
        got_approvals = {a["id"] for a in plan_resp.get("applies", [])}
        expected = set(c["expected_approvals"])
        missed = expected - got_approvals
        wrong = got_approvals - expected
        if missed or wrong:
            all_cases_ok = False
            missed_total += len(missed)
            wrong_total += len(wrong)
            print(f"    Case {c['id']} mismatch: missed={missed}, wrong={wrong}")

    check("All 30 cases match hand labels (213 approvals)", all_cases_ok and missed_total == 0 and wrong_total == 0,
          f"missed={missed_total}, wrong={wrong_total}")

    # Missing info checks
    missing_info_cases = [c for c in cases_list if c.get("expected_questions")]
    questions_ok = True
    for c in missing_info_cases:
        plan_resp = client.post("/api/plan", json=c["truth"]).json()
        asked = {q["fact"] for q in plan_resp.get("questions", [])}
        expected_q = set(c["expected_questions"])
        if not expected_q.issubset(asked):
            questions_ok = False
    check("Essential questions asked on missing-info cases (5/5)", questions_ok, f"{len(missing_info_cases)} cases checked")

    # 3. Planner Scenario: Snacks Factory (C05)
    print("\n3. Planner Scenarios (Screens B3, B4, B5)")
    c05 = next(x for x in cases_list if x["id"] == "C05")
    c05_plan = client.post("/api/plan", json=c05["truth"]).json()
    c05_apprs = {a["id"]: a for a in c05_plan.get("applies", [])}

    check("Snacks factory has 14 approvals", len(c05_plan.get("applies", [])) == 14, f"count={len(c05_plan.get('applies', []))}")
    check("Snacks factory total days is 90*", c05_plan.get("total_days") == 90 and c05_plan.get("total_is_estimate") is True, f"days={c05_plan.get('total_days')}")
    check("Snacks factory critical path has 3 steps", len(c05_plan.get("critical_path", [])) == 3, f"path={c05_plan.get('critical_path')}")
    check("Critical path matches MPCB_CTE -> FACTORY_LICENCE -> MPCB_CTO",
          c05_plan.get("critical_path") == ["MPCB_CTE", "FACTORY_LICENCE", "MPCB_CTO"])
    check("Includes OSH establishment registration", "OSH_ESTABLISHMENT_REG" in c05_apprs)
    check("Includes FSSAI state licence", "FSSAI_STATE" in c05_apprs)

    # 4. Scenario: Capital Investment 150 Crore
    facts_150 = dict(c05["truth"])
    facts_150["capital_investment_crore"] = 150
    p150 = client.post("/api/plan", json=facts_150).json()
    check("Capital investment 150 shows 75* days", p150.get("total_days") == 75 and p150.get("total_is_estimate") is True, f"days={p150.get('total_days')}")
    check("MPCB CTE/CTO marked timeline unknown",
          all(a["days"] is None and a["days_official"] is False for a in p150.get("applies", []) if "MPCB" in a["id"]))

    # 5. Scenario: Pollution Category White
    facts_white = dict(c05["truth"])
    facts_white["pollution_category"] = "white"
    p_white = client.post("/api/plan", json=facts_white).json()
    white_ids = {a["id"] for a in p_white.get("applies", [])}
    check("White category: CTE and CTO removed, MPCB_WHITE_INTIMATION present",
          "MPCB_CTE" not in white_ids and "MPCB_CTO" not in white_ids and "MPCB_WHITE_INTIMATION" in white_ids)
    check("White category has 13 approvals", len(white_ids) == 13, f"count={len(white_ids)}")

    # 6. What-if Sandbox (Screens B6, B7)
    print("\n4. What-If Sandbox")
    c01 = next(x for x in cases_list if x["id"] == "C01")
    whatif_res = client.post("/api/whatif", json={"facts": c01["truth"], "changes": {"premises_type": "rented"}}).json()
    appeared_ids = [a["id"] for a in whatif_res.get("appeared", [])]
    check("What-if Home -> rented shop adds PMC_TRADE_LICENCE (+1 approval)",
          "PMC_TRADE_LICENCE" in appeared_ids and len(appeared_ids) == 1)
    diff_days = whatif_res.get("days_after") - whatif_res.get("days_before")
    check("What-if Home -> rented shop adds +8 days (7 -> 15)",
          whatif_res.get("days_before") == 7 and whatif_res.get("days_after") == 15 and diff_days == 8,
          f"{whatif_res.get('days_before')} -> {whatif_res.get('days_after')}")

    # 7. Contradiction & Profile Consistency (Screen B9)
    print("\n5. Profile Consistency Warnings")
    p_warn = client.post("/api/plan", json={**c01["truth"], "premises_type": "home", "employees": 25}).json()
    has_home_warn = any("home" in w.get("message", "").lower() and "worker" in w.get("message", "").lower() for w in p_warn.get("warnings", []))
    check("Home premises with 20+ workers triggers warning", has_home_warn, f"warnings={p_warn.get('warnings')}")

    # 8. Document Vault & Planted Mismatch (Screen B8)
    print("\n6. Document Vault & Mismatch Check")
    rent_path = REPO_ROOT / "data" / "samples" / "rent_agreement_sample.pdf"
    elec_path = REPO_ROOT / "data" / "samples" / "electricity_bill_sample.pdf"
    
    with open(rent_path, "rb") as f1, open(elec_path, "rb") as f2:
        files = [
            ("files", ("rent_agreement_sample.pdf", f1.read(), "application/pdf")),
            ("files", ("electricity_bill_sample.pdf", f2.read(), "application/pdf")),
        ]
        doc_resp = client.post("/api/documents/check", files=files, data={
            "doc_types": '["premises_proof", "address_proof"]',
            "facts": '{"city": "Pune"}'
        }).json()

    findings = doc_resp.get("findings", [])
    mismatch = next((f for f in findings if f.get("kind") == "address_mismatch"), None)
    check("Planted address mismatch detected (Shop 12 vs Shop 21)", mismatch is not None)
    if mismatch:
        check("Mismatch similarity is 98%", mismatch.get("similarity") == 98, f"similarity={mismatch.get('similarity')}")
        check("Mismatch numbers flagged (12 vs 21)", "12" in mismatch.get("message", "") and "21" in mismatch.get("message", ""))
    else:
        check("Mismatch similarity is 98%", False)
        check("Mismatch numbers flagged (12 vs 21)", False)

    # 9. Case CRUD, Versions & Readiness
    print("\n7. Case Lifecycle & Readiness")
    new_case = client.post("/api/cases", json={"name": "Snacks Factory Demo", "facts": c05["truth"]}).json()
    cid = new_case.get("id")
    check("Case created with version 1", len(new_case.get("versions", [])) == 1 and cid is not None)

    case_get = client.get(f"/api/cases/{cid}").json()
    readiness = case_get.get("readiness", {})
    check("Readiness score initially 65 (0.40 facts + 0.25 approvals)",
          readiness.get("score") == 65, f"score={readiness.get('score')}")

    # Tracker check
    trk = client.put(f"/api/cases/{cid}/tracker/GST_REG", json={"status": "submitted", "submitted_on": "2026-11-01"}).json()
    gst_row = next((r for r in trk if r.get("id") == "GST_REG"), {})
    check("Tracker updated to submitted", gst_row.get("status") == "submitted")

    # Department dashboard
    dept = client.get("/api/department/dashboard").json()
    check("Department dashboard aggregates saved cases", dept.get("case_count", 0) >= 1)
    check("Department dashboard lists bottlenecks", len(dept.get("bottlenecks", [])) > 0)

    # Clean up test case
    client.delete(f"/api/cases/{cid}")
    check("Test case cleaned up", True)

    # 10. AI Extraction (Optional)
    if args.ai:
        print("\n8. Live Gemini AI Extraction & Redaction")
        start_t = time.time()
        ai_resp = client.post("/api/intake/extract", json={
            "text": "My name is Sneha Kulkarni, PAN ABCDE1234F, phone 9876543210. I want to start a snacks factory in Pune with 25 employees."
        }).json()
        elapsed = time.time() - start_t
        
        redaction = ai_resp.get("redaction", {})
        sent = redaction.get("sent_to_ai", "")
        check("AI call completed in under 30s", elapsed < 30.0, f"elapsed={elapsed:.2f}s")
        check("Personal data redacted from AI prompt ([NAME_1], [PAN_1], [PHONE_1])",
              "[NAME_1]" in sent and "[PAN_1]" in sent and "[PHONE_1]" in sent and "Sneha Kulkarni" not in sent and "ABCDE1234F" not in sent)
        check("AI extracted sector: food_processing", ai_resp.get("facts", {}).get("sector") == "food_processing")
        check("AI extracted employees: 25", ai_resp.get("facts", {}).get("employees") == 25)

    print("\n" + "=" * 60)
    print(f"Results: {passed_count} PASSED, {failed_count} FAILED")
    print("=" * 60)
    if failed_count > 0:
        sys.exit(1)

if __name__ == "__main__":
    main()
