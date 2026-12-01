# ClearPath

An AI-assisted approval planner for entrepreneurs in Maharashtra (based on SIH26130).

**The LLM extracts facts, the rules engine decides, and graph algorithms plan.**
Personal data is redacted before any AI call; documents are checked locally and never sent to the AI.

## Run it

Needs Python 3.10+, Node 18+, and your own free Gemini key (https://aistudio.google.com).

**Backend** (terminal 1)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env               # paste your key into .env
pytest -q                          # 42 tests, no key needed (also works from the repo root: pytest.ini)
uvicorn app.main:app --reload --port 8000
```

**Frontend** (terminal 2)
```bash
cd frontend
npm install
npm run dev                        # http://localhost:5173
```

**Evaluation** (repo root, backend venv active)
```bash
python eval/run_eval.py --offline   # rule book vs hand-labelled expected approvals + leak rate, no AI
python eval/run_eval.py             # ClearPath vs plain chatbot, 30 cases (~120 AI calls)
```

## Demo script
1. New case → example "Home bakery" → Read my description. Show the redacted text the AI saw.
   Toggle the Redaction inspector between "Your description" and "Sent to the AI" (try the "With personal data" example).
2. Profile: turnover is empty → highlighted + follow-up question. Fill 8 lakh, Confirm & save.
3. Header: readiness score, total days, critical path. Journey plan: dependency graph (critical path in red), sources, badges.
4. What-if → "Home → rented shop" (or move the sliders and press Compare): +/- approvals, days and fees.
5. Documents → download the two sample PDFs, upload as premises proof + address proof → planted mismatch (Shop 12 vs Shop 21) flagged with both sources.
6. New case → "Textiles (no rules yet)" → horizontal approvals + honest notice.
7. Sidebar → Department view: readiness per application, bottlenecks, document issues (computed from saved cases only).

## Layout
```
data/                      all rules live here (YAML), not in code
  registry.yaml            10 sectors, 1 covered
  rules/horizontal/        Layer 1: GST, Udyam, OSH Code registration, Shops Act intimation, prof. tax, ESIC, EPF, MPCB (by category), factory, fire, PMC, legal metrology
  rules/sectors/           Layer 2: food_processing.yaml (FSSAI 2026 tiers + kind of business)
  schemes/schemes.yaml     support schemes
  samples/                 made-up PDFs with a planted mismatch
backend/app/
  schemas/facts.py         BusinessFacts: the only thing the AI produces
  rules/                   models, loader, three-valued engine, profile consistency warnings
  planner/                 graph (topological levels), critical path, what-if, readiness score
  intake/                  AI extraction + follow-up questions + contradictions
  privacy/redactor.py      masking before any AI call
  documents/               local PDF/text reading + mismatch checks
  tracker/, db/, llm/, api/ (api/department.py = department dashboard)
eval/                      30 cases with hand-labelled expected approvals + runner (ClearPath vs plain chatbot)
docs/                      sources, failure log
```
Adding a sector = a new YAML file in `data/rules/sectors/` + one line in `registry.yaml`. No code changes (tested in `tests/test_loader.py`).

Not legal advice: sourced guidance and preparation support. The rule book is a dated snapshot (17 Nov 2026).
