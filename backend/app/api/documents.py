import json
import os
from pathlib import Path
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from ..documents.reader import read_document_content, UnsupportedDocument
from ..documents.matcher import check_documents, summarise_check
from ..documents.ocr import get_tesseract_status
from ..db.session import (
    session,
    save_doc_check,
    get_doc_check,
    clear_doc_check,
    save_uploaded_doc,
    list_uploaded_docs,
    delete_uploaded_doc,
)
from .deps import load_case
from ..planner.plan import make_plan
from ..schemas.facts import BusinessFacts
from .. import config

router = APIRouter(prefix="/api", tags=["documents"])
MAX_BYTES = 10 * 1024 * 1024  # 10 MB limit for documents and high-resolution scans


@router.get("/documents/ocr/status")
def ocr_status():
    """Returns the operational status of the Tesseract OCR engine."""
    return get_tesseract_status()


@router.post("/documents/check")
async def check(files: list[UploadFile] = File(...), doc_types: str = Form(...), facts: str = Form("{}"),
                case_id: int | None = Form(None)):
    """Documents are received, stored on disk, and processed locally with PyMuPDF and Tesseract OCR.
    Handles digital PDFs, scanned PDFs, mixed documents, and images.
    If case_id is given, files are stored permanently in data/uploads/{case_id}."""
    try:
        types = json.loads(doc_types)
    except Exception:
        raise HTTPException(400, "Invalid JSON format for doc_types.")

    if len(types) != len(files):
        raise HTTPException(400, "Give one document type per file.")

    try:
        facts_dict = json.loads(facts or "{}")
        profile = BusinessFacts(**facts_dict)
    except Exception:
        profile = BusinessFacts()

    docs, errors = [], []
    
    # Target directory for permanent file storage
    target_dir = None
    if case_id is not None:
        load_case(case_id)  # verify case exists (404 otherwise)
        target_dir = config.UPLOADS_DIR / str(case_id)
        target_dir.mkdir(parents=True, exist_ok=True)

    for f, t in zip(files, types):
        data = await f.read()
        if len(data) > MAX_BYTES:
            errors.append(f"{f.filename}: larger than 10 MB limit")
            continue
        if len(data) == 0:
            errors.append(f"{f.filename}: file is empty (0 bytes)")
            continue

        # Sanitize filename and save to permanent disk storage
        safe_name = Path(f.filename or "uploaded_document.pdf").name
        stored_path = ""
        if target_dir:
            file_path = target_dir / safe_name
            file_path.write_bytes(data)
            stored_path = str(file_path)
            with session() as conn:
                save_uploaded_doc(conn, case_id, safe_name, t, len(data), stored_path)

        # Process and extract text using OCR pipeline
        try:
            doc_content = read_document_content(safe_name, data)
            txt = doc_content.get("text", "")
            is_scanned = doc_content.get("content_type") in ["scanned", "mixed"]
            docs.append({
                "doc_type": t,
                "filename": safe_name,
                "text": txt,
                "is_scanned": is_scanned,
                "ocr_info": doc_content,
            })
        except UnsupportedDocument as e:
            errors.append(str(e))
        except Exception as e:
            errors.append(f"{safe_name}: Could not process document ({e})")

    required = make_plan(profile)["documents_required"] if profile.sector or profile.premises_type else []
    result = check_documents(docs, required, profile.city)

    stored_list = []
    if case_id is not None:
        with session() as conn:
            save_doc_check(conn, case_id, summarise_check(result))
            stored_list = list_uploaded_docs(conn, case_id)

    return {
        **result,
        "errors": errors,
        "saved_for_case": case_id,
        "stored_files": stored_list,
        "message": f"{len(docs)} document(s) uploaded and processed successfully." if docs else "No valid documents could be processed."
    }


@router.get("/documents/{case_id}")
def get_case_documents(case_id: int):
    """Retrieve all uploaded documents and the latest verification check for a case."""
    load_case(case_id)
    with session() as conn:
        stored = list_uploaded_docs(conn, case_id)
        doc_check = get_doc_check(conn, case_id)
    return {
        "case_id": case_id,
        "stored_files": stored,
        "last_check": doc_check,
    }


@router.get("/documents/file/{case_id}/{filename}")
def get_uploaded_file(case_id: int, filename: str):
    """Download or view an uploaded document file."""
    load_case(case_id)
    safe_name = Path(filename).name
    file_path = (config.UPLOADS_DIR / str(case_id) / safe_name).resolve()
    if not file_path.exists() or file_path.parent != (config.UPLOADS_DIR / str(case_id)).resolve():
        raise HTTPException(404, "File not found")
    media_type = "application/pdf" if safe_name.lower().endswith(".pdf") else "text/plain"
    return FileResponse(file_path, filename=safe_name, media_type=media_type)


@router.delete("/documents/{case_id}/{filename}")
def delete_document(case_id: int, filename: str):
    """Delete a stored document and remove its record. Updates or clears the check summary."""
    case = load_case(case_id)
    safe_name = Path(filename).name
    file_path = config.UPLOADS_DIR / str(case_id) / safe_name
    if file_path.exists():
        try:
            file_path.unlink()
        except OSError:
            pass
    with session() as conn:
        delete_uploaded_doc(conn, case_id, safe_name)
        stored = list_uploaded_docs(conn, case_id)
        if not stored:
            clear_doc_check(conn, case_id)
        else:
            # Re-evaluate verification on remaining stored files
            docs = []
            for item in stored:
                p = config.UPLOADS_DIR / str(case_id) / item["filename"]
                if p.exists():
                    try:
                        content = read_document_content(item["filename"], p.read_bytes())
                        docs.append({
                            "doc_type": item["doc_type"],
                            "filename": item["filename"],
                            "text": content.get("text", ""),
                            "is_scanned": content.get("content_type") in ["scanned", "mixed"],
                            "ocr_info": content,
                        })
                    except Exception:
                        pass
            if docs:
                profile = BusinessFacts(**case.get("facts", {}))
                required = make_plan(profile)["documents_required"] if profile.sector or profile.premises_type else []
                result = check_documents(docs, required, profile.city)
                save_doc_check(conn, case_id, summarise_check(result))
            else:
                clear_doc_check(conn, case_id)

    return {"status": "ok", "deleted": safe_name, "remaining": stored}


@router.get("/samples")
def samples():
    d = config.DATA_DIR / "samples"
    return sorted(p.name for p in d.glob("*") if p.is_file()) if d.exists() else []


@router.get("/samples/{name}")
def sample(name: str):
    path = (config.DATA_DIR / "samples" / name).resolve()
    if path.parent != (config.DATA_DIR / "samples").resolve() or not path.exists():
        raise HTTPException(404, "Not found")
    return FileResponse(path, filename=name)
