# ClearPath: Final Project Document (v2)

An AI-assisted approval planner for entrepreneurs in Maharashtra. Based on SIH26130 (Streamlining Industrial Approvals and Compliance Software, Government of Maharashtra). Updated 17 November 2026 with the layered multi-sector design.

---

## 1. One-line summary
ClearPath turns a business owner's plain-language description into verified facts, uses a sourced rule book to decide which approvals apply, and plans the whole journey (order, parallel steps, bottleneck, documents, deadlines) without sending personal data to an AI.

---

## 2. The problem we are solving
Entrepreneurs and industrial units may need multiple registrations, permissions, licences, no-objection certificates, inspections and renewals from different authorities. Requirements vary by sector, location, project size and stage. Applicants struggle to:
* Identify which approvals apply to them.
* Understand documentation requirements and spot inconsistencies between their own documents.
* Know the order of approvals, which can run in parallel, and how long the whole journey will take.
* Monitor timelines, respond to departmental queries and find incentives or support schemes.

Departments face incomplete applications, repeated scrutiny, manual coordination and limited visibility of bottlenecks.

**Why a plain chatbot is not enough.** A chatbot answers from memory, cannot show which rule an answer came from, cannot reliably say "I need more information", cannot compute an ordering or critical path, and should not be handed identity documents.

---

## 3. Core design ideas
1. **The AI never decides which approvals apply.** The AI extracts structured facts. A rules engine written in normal code checks them against a rule book built from official sources. Every result shows its rule and source. A missing fact means the system asks, never guesses.
2. **Documents never go to the AI.** Documents are read and checked locally. Anything that does reach the AI is redacted first.
3. **The product plans the journey, not just a checklist.** Approvals form a dependency graph, from which code computes order, parallel steps and the critical path.
4. **The engine does not care about the sector.** Only the rule files change per sector.

In short: **the LLM extracts facts, the rules engine decides, and graph algorithms plan.**

---

## 4. Sector strategy: grow in layers
The AI is not the limit on how many sectors we can support. The verified rule book is. Each rule must be checked by a person against an official source, so sectors are added one at a time.

| Layer | What | Notes |
|---|---|---|
| **1. Horizontal rules** | Approvals that apply to many sectors, for example GST, Udyam registration, Shop and Establishment, trade licence, pollution consent | Written once and cover most businesses. Exact conditions checked against official sources. |
| **2. One sector in depth** | Food processing, with its own approvals, dependencies and documents | The sector we test and measure properly. |
| **3. More sectors** | For example textiles, small engineering units, IT services | Each is a new YAML file with no code changes. This proves the design scales. |
| **4. Sector registry** | A list of sectors (for example based on NIC divisions) where unfinished ones show "rules not yet added" | Honest about 100 sectors without pretending to cover them. |

### How the engine handles sectors
* Horizontal rules are always evaluated.
* If the user's sector is marked covered, its sector rules are evaluated too.
* If the sector is marked "rules not yet added", the app shows the horizontal results plus a clear notice, never a made-up answer.
* If the sector is unknown, the app shows horizontal results and asks which sector.

**AI as a drafting assistant for rules (optional).** We can give an AI an official page and ask it to draft the YAML, but every line is verified by a person before the rule is marked `verified: true`. Unverified rules are ignored in production mode.

---

## 5. Scope of the prototype
* **Region:** Maharashtra, with Pune as the example city.
* **Layer 1:** a handful of horizontal rules, verified.
* **Layer 2:** food processing (for example home bakery, packaged snacks unit, small factory), with about 15 to 20 approvals in total across layers 1 and 2.
* **Layer 4:** a registry of around 10 sectors, one marked covered.
* The rule book is a dated snapshot, and the report says so.

*Out of scope for now:* real inspection scheduling, automatic drafting of departmental replies, user accounts and logins, a mobile app, live regulatory change alerts.

---

## 6. Features

### 6.1 Core features
| # | Feature | What it does |
|---|---|---|
| 1 | **Guided intake** | The user describes the business. The AI extracts facts into a fixed schema. Missing facts trigger follow-up questions. |
| 2 | **Rules engine** | Evaluates horizontal and sector rules against the facts. Returns applies, not applicable, or needs more information for each approval. |
| 3 | **Approval Journey Planner (unique feature)** | Dependency graph, parallel plan, critical path and what-if comparison. |
| 4 | **Document checker** | Reads uploaded documents locally, flags missing documents and mismatches in names, addresses and dates, showing both sources. |
| 5 | **Tracker** | Pending, submitted and overdue items against official service timelines. |

### 6.2 The Approval Journey Planner
1. **Dependency graph.** Each approval is a node; "needs this first" is an arrow.
2. **Parallel plan.** Code works out what can be filed at the same time and what must wait.
3. **Critical path.** Code finds the chain of steps that decides the total time and tells the user which approval to start first.
4. **What-if simulator.** If the user moves from a home kitchen to a rented shop, or raises turnover, the app shows which approvals appear or disappear and how total time and cost change.
5. **Delay tracking.** Actual dates are compared with official timelines, with warnings on missed deadlines.

*Timelines are `null` unless an official source states them. They are never invented, and estimates are labelled as estimates.*

### 6.3 Supporting behaviour
* Persistent, versioned business profile that recalculates the plan when a fact changes.
* Contradiction detection when the user gives conflicting facts.
* Preview before saving: the AI's reading of the text is confirmed by the user first.
* Source citations everywhere: rule ID, source URL and last-checked date.
* Guidance disclaimer: sourced guidance and preparation support, not legal approval.

### 6.4 Secondary features
* **Scheme matcher.** A rule file of incentives and support schemes with eligibility conditions, each verified against an official source.
* **Department-side view.** A readiness score per application file and a bottleneck dashboard over simulated/stored data.

### 6.5 Stretch goals
Drafting responses to departmental queries, impact alerts when a rule file changes, reminders by email or in-app.

---

## 7. Privacy design
* **Documents are read locally.** Text extraction (PyMuPDF, Tesseract) and mismatch checks (rapidfuzz, dateparser) run on our server in plain code. No AI is involved.
* **Redaction before the AI.** Code replaces IDs, phone numbers and names with placeholders such as `[PAN_1]` before any AI call. The AI sees only the business description and field labels.
* **Optional local model** (for example Ollama) for the demo, so nothing leaves the machine.
* **Made-up data only in testing**, and users can delete their case at any time.

*Leak rate:* plant fake IDs in test documents and count how many reach the AI's input. Target is zero. Redaction is not perfect, and the report says so.

---

## 8. The web app

### 8.1 Screens
1. **Describe your business.** A text box for the plain-language description.
2. **Business profile.** Extracted facts as an editable form, with missing facts highlighted and follow-up questions listed. The user confirms before saving.
3. **Journey plan.** Approvals as a graph with parallel steps and the critical path highlighted, plus a total time estimate. Each card shows why it applies, required documents, status and source link. "Need more info" items are shown separately, and a notice appears for sectors without rules yet.
4. **What-if.** Change a fact and see the plan before and after side by side.
5. **Documents.** Upload area per required document, with missing documents and mismatches listed.
6. **Tracker.** Pending, in progress and done items with due dates and overdue warnings.
7. **Schemes.** Schemes the business may qualify for, with conditions and sources.
8. **Department view.** Readiness score and bottleneck dashboard on simulated data.
9. **History.** How the profile and plan changed over time.

### 8.2 Demo scenario
A user describes a home bakery in Pune. ClearPath asks for turnover and premises type, builds the journey plan with sources, and highlights the critical path. Two uploaded documents with a planted address mismatch are flagged. The user changes premises from home to rented shop and the plan updates side by side. Finally, the user picks a sector with no rules yet and the app shows the horizontal results plus an honest "rules not yet added" notice.

---

## 9. Tech stack

| Part | Tool | Why |
|---|---|---|
| **Backend** | Python + FastAPI | Already known from ContextBridge. |
| **Data shapes** | Pydantic | Fixed, validated schemas for facts, rules and AI output. |
| **Database** | SQLite (Postgres later) | Zero setup. |
| **Rule book** | YAML files in the repo | Rules are data, not code, each with source and last-checked date. |
| **Rules engine** | Our own Python evaluator | Three-valued logic: true, false, unknown. |
| **Journey planner** | Python graph code (networkx or our own) | Topological order, parallel levels, critical path. |
| **AI** | Gemini, Groq or OpenRouter via the existing provider layer | Only extracts facts, asks questions and explains, on redacted input. |
| **Redaction** | Rule-based masking in Python | Runs before any AI call. |
| **PDF and OCR** | PyMuPDF or pdfplumber, Tesseract | Local reading. |
| **Mismatch checks**| rapidfuzz and dateparser | Plain-code comparison. |
| **Frontend** | React + Vite + Tailwind, with a graph view | Reuses the Tailwind look from Windows-Ready. |
| **Testing** | pytest plus an evaluation runner | Runs the 30 test cases and produces results. |
| **Hosting** | Render, Railway or Vercel free tiers | Demo only. |

*Deliberately skipped: vector databases and RAG at the start, LangChain-style frameworks, and login and accounts.*

---

## 10. Rule engine design

### 10.1 Fact schema
Every field is optional on purpose. `None` means "ask the user".
```python
class BusinessFacts(BaseModel):
    sector: str | None = None               # key from the sector registry
    state: str = "Maharashtra"
    city: str | None = None
    premises_type: str | None = None        # home, rented, owned
    annual_turnover_lakh: float | None = None
    employees: int | None = None
    stage: str | None = None                # planning, operating
```

### 10.2 Rule format
```yaml
- id: EXAMPLE_RULE
  name: Example approval
  layer: horizontal                         # horizontal or sector
  sector: all                               # all, or a sector key
  applies_if:
    - {fact: annual_turnover_lakh, op: gte, value: 12}
  depends_on: [PREMISES_PROOF]
  documents: [identity_proof, premises_proof]
  official_timeline_days: null              # only fill from an official source
  source: "<official page URL>"
  last_checked: 2026-11-17
  verified: false                           # true only after a person checks the source
```
*The thresholds above are placeholders. Every real rule, dependency and timeline must be checked against its official source.*

### 10.3 Three-valued evaluation
Each condition is true, false or unknown. If any condition is false, the rule does not apply. If none is false but some are unknown, the result is "need more info" and names the missing facts. Only when every condition is true does the rule apply.

---

## 11. Repository structure
```
clearpath/
  README.md
  .gitignore
  .env.example
  docs/
    PROJECT.md            # this document
    sources.md            # every official source used, with dates
    failure_log.md        # failing eval cases and fixes
  data/                   # all verified knowledge lives here, not in code
    registry.yaml         # sector list and status
    rules/
      horizontal/
        common.yaml
      sectors/
        food_processing.yaml
    schemes/
      schemes.yaml
  backend/
    requirements.txt
    app/
      main.py
      config.py
      api/                # FastAPI routes
        intake.py
        plan.py
        documents.py
        tracker.py
        schemes.py
      schemas/
        facts.py          # BusinessFacts
      rules/
        models.py         # Rule, Condition, Sector, Status
        loader.py
        engine.py
      planner/
        graph.py
        critical_path.py
        whatif.py
      intake/
        extractor.py      # AI text to facts
        questions.py      # follow-up questions for missing facts
      privacy/
        redactor.py
      documents/
        reader.py
        ocr.py
        matcher.py
      tracker/
        service.py
      llm/
        base.py           # provider interface
        gemini.py
        groq.py
      db/
        models.py
        session.py
    tests/
      test_engine.py
      test_loader.py
      test_planner.py
      test_redactor.py
      test_matcher.py
  frontend/               # React + Vite + Tailwind
  eval/
    cases/                # the 30 test cases with expected answers
    run_eval.py
    results/
```
*The key choice is that `data/` holds all rules and registry files outside the code. Adding a sector means adding a YAML file and a registry line, with no code changes.*

---

## 12. Evaluation plan
* Write **30 made-up business cases** in the covered sector, plus a few in other sectors to test the "rules not yet added" behaviour.
* For each case, prepare the **correct approval list and plan from official sources first**.
* Compare a **plain chatbot against ClearPath** on:
  * Missed approvals and wrong approvals.
  * Source accuracy: whether the cited source supports the claim.
  * Plan correctness: order, parallel steps, critical path and total time against a hand-built plan.
  * What-if accuracy after a fact changes.
  * Mismatch catching on planted document errors.
  * Asking versus guessing when a fact is missing.
  * Leak rate of planted personal data reaching the AI.
  * Scaling check: adding a second sector's YAML changes results with no code change.
* Report results honestly, including failures, and keep a failure log.
* Use made-up documents only.

---

## 13. Build order
1. Restructure the repo as in section 11, and agree the fact schema and rule format.
2. Write the models, loader and engine, with pytest tests using hand-made facts. No AI needed yet.
3. Write the registry and 3 to 5 horizontal rules by hand from official sources. Mark each `verified` only after checking.
4. Add the food processing rules.
5. Intake: text in, validated facts out, with redaction in front of the AI.
6. Journey planner: graph, parallel plan, critical path, then what-if.
7. Document reader and mismatch checker, running locally.
8. Web screens and tracker.
9. Scheme matcher and department view.
10. 30-case test set, chatbot baseline and results table.
11. Failure log, README and demo polish.

---

## 14. Git workflow
One `main` branch that must always run, one short branch per feature (for example `feature/rule-engine`), and pull requests reviewed before merging.

---

## 15. Risks and honest cautions
* **The rule book is the project.** If it is thin or wrong, everything else is weak. Verify every rule against an official source and keep dates.
* **The planner is only as good as its data.** Dependencies and timelines must be sourced or labelled as estimates.
* **Rules go stale.** The knowledge base is a dated snapshot.
* **Redaction is not perfect.** Report the leak rate honestly.
* **Not legal advice.** The app gives sourced guidance only.
* **Novelty.** Services like Vakilsearch and IndiaFilings already help with registrations. The claim is sourced rule-based decisions, a computed journey plan with what-if analysis, local document checking, a sector-agnostic engine, and measured accuracy.
* **Scope creep.** One sector in depth, the core features first.
* **Library versions and free-tier limits change.** Check current docs before committing.

---

## 16. Connection to SIH and the course
The problem statement is **SIH26130** (*Government of Maharashtra*, catalogue page 149), so the same work can feed an SIH submission. It addresses customised checklists, document pre-validation, reuse of verified data, parallel workflows, timeline tracking, scheme access and bottleneck analytics.

For the course, it covers structured extraction, question generation for missing information, multi-step workflow orchestration, grounded explanations from official sources, input sanitisation and measured evaluation.
