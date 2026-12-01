"""
SQLite persistence: cases, versioned business profiles, and the tracker.
Every confirmed profile change creates a NEW version (history is never overwritten).
"""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from .. import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS profile_versions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id     INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    version     INTEGER NOT NULL,
    facts_json  TEXT NOT NULL,
    note        TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL,
    UNIQUE (case_id, version)
);
CREATE TABLE IF NOT EXISTS tracker (
    case_id      INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    rule_id      TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'pending',   -- pending | submitted | done
    submitted_on TEXT,
    completed_on TEXT,
    updated_at   TEXT NOT NULL,
    PRIMARY KEY (case_id, rule_id)
);
-- Last document check per case. Stores only document TYPES, file names and finding
-- kinds -- never the documents' text or the names/addresses read from them.
CREATE TABLE IF NOT EXISTS doc_checks (
    case_id     INTEGER PRIMARY KEY REFERENCES cases(id) ON DELETE CASCADE,
    checked_at  TEXT NOT NULL,
    result_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS uploaded_documents (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id     INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    filename    TEXT NOT NULL,
    doc_type    TEXT NOT NULL,
    file_size   INTEGER NOT NULL,
    stored_path TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    UNIQUE (case_id, filename)
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path: str | None = None) -> sqlite3.Connection:
    path = path or config.DB_PATH
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if path != ":memory:":
        conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    return conn


@contextmanager
def session(path: str | None = None):
    conn = connect(path)
    try:
        yield conn
    finally:
        conn.close()


def create_case(conn, name: str, facts: dict, note: str = "Initial profile") -> int:
    with conn:
        cid = conn.execute("INSERT INTO cases(name, created_at) VALUES (?,?)", (name, now())).lastrowid
        conn.execute("INSERT INTO profile_versions(case_id, version, facts_json, note, created_at) VALUES (?,?,?,?,?)",
                     (cid, 1, json.dumps(facts), note, now()))
    return cid


def add_version(conn, case_id: int, facts: dict, note: str) -> int:
    with conn:
        v = conn.execute("SELECT COALESCE(MAX(version),0)+1 FROM profile_versions WHERE case_id=?", (case_id,)).fetchone()[0]
        conn.execute("INSERT INTO profile_versions(case_id, version, facts_json, note, created_at) VALUES (?,?,?,?,?)",
                     (case_id, v, json.dumps(facts), note, now()))
    return v


def list_cases(conn) -> list[dict]:
    rows = conn.execute("""SELECT c.id, c.name, c.created_at, MAX(p.version) AS version, MAX(p.created_at) AS updated_at
                           FROM cases c JOIN profile_versions p ON p.case_id = c.id
                           GROUP BY c.id ORDER BY updated_at DESC""").fetchall()
    return [dict(r) for r in rows]


def get_case(conn, case_id: int) -> dict | None:
    c = conn.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
    if not c:
        return None
    versions = conn.execute("SELECT version, facts_json, note, created_at FROM profile_versions WHERE case_id=? ORDER BY version",
                            (case_id,)).fetchall()
    vs = [{"version": v["version"], "facts": json.loads(v["facts_json"]), "note": v["note"], "created_at": v["created_at"]}
          for v in versions]
    return {"id": c["id"], "name": c["name"], "created_at": c["created_at"], "versions": vs, "facts": vs[-1]["facts"]}


def delete_case(conn, case_id: int):
    with conn:
        conn.execute("DELETE FROM cases WHERE id=?", (case_id,))


def tracker_rows(conn, case_id: int) -> dict:
    return {r["rule_id"]: dict(r) for r in conn.execute("SELECT * FROM tracker WHERE case_id=?", (case_id,))}


def upsert_tracker(conn, case_id: int, rule_id: str, status: str, submitted_on: str | None, completed_on: str | None):
    with conn:
        conn.execute("""INSERT INTO tracker(case_id, rule_id, status, submitted_on, completed_on, updated_at)
                        VALUES (?,?,?,?,?,?)
                        ON CONFLICT(case_id, rule_id) DO UPDATE SET status=excluded.status,
                          submitted_on=excluded.submitted_on, completed_on=excluded.completed_on, updated_at=excluded.updated_at""",
                     (case_id, rule_id, status, submitted_on, completed_on, now()))


def save_doc_check(conn, case_id: int, summary: dict):
    with conn:
        conn.execute("""INSERT INTO doc_checks(case_id, checked_at, result_json) VALUES (?,?,?)
                        ON CONFLICT(case_id) DO UPDATE SET checked_at=excluded.checked_at, result_json=excluded.result_json""",
                     (case_id, now(), json.dumps(summary)))


def get_doc_check(conn, case_id: int) -> dict | None:
    r = conn.execute("SELECT checked_at, result_json FROM doc_checks WHERE case_id=?", (case_id,)).fetchone()
    return {**json.loads(r["result_json"]), "checked_at": r["checked_at"]} if r else None


def clear_doc_check(conn, case_id: int):
    with conn:
        conn.execute("DELETE FROM doc_checks WHERE case_id=?", (case_id,))


def save_uploaded_doc(conn, case_id: int, filename: str, doc_type: str, file_size: int, stored_path: str):
    with conn:
        conn.execute("""INSERT INTO uploaded_documents(case_id, filename, doc_type, file_size, stored_path, created_at)
                        VALUES (?,?,?,?,?,?)
                        ON CONFLICT(case_id, filename) DO UPDATE SET
                            doc_type=excluded.doc_type,
                            file_size=excluded.file_size,
                            stored_path=excluded.stored_path,
                            created_at=excluded.created_at""",
                     (case_id, filename, doc_type, file_size, stored_path, now()))


def list_uploaded_docs(conn, case_id: int) -> list[dict]:
    rows = conn.execute("SELECT id, case_id, filename, doc_type, file_size, created_at FROM uploaded_documents WHERE case_id=? ORDER BY created_at DESC",
                        (case_id,)).fetchall()
    return [dict(r) for r in rows]


def delete_uploaded_doc(conn, case_id: int, filename: str):
    with conn:
        conn.execute("DELETE FROM uploaded_documents WHERE case_id=? AND filename=?", (case_id, filename))
