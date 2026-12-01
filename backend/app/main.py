"""
ClearPath API.  Run from the backend folder:  uvicorn app.main:app --reload --port 8000
Docs: http://localhost:8000/docs

Design in one line: the AI extracts facts, the rules engine decides, graph code plans.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from . import config
from .api import intake, plan, cases, documents, department
from .db.session import connect
from .rules.loader import default_rulebook

app = FastAPI(title="ClearPath API", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])
connect().close()            # create tables
default_rulebook()           # fail fast if the rule book is invalid

for r in (intake.router, plan.router, cases.router, documents.router, department.router):
    app.include_router(r)


@app.get("/api/health")
def health():
    book = default_rulebook()
    return {"status": "ok", "model": config.GEMINI_MODEL, "rules": len(book.all_rules()),
            "strict_verified": config.STRICT_VERIFIED}
