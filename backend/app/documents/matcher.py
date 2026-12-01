"""
DOCUMENT CHECKER -- finds mismatches BETWEEN the user's own documents and validates internal consistency.
Includes:
- Plain regex & fuzzy matching for business documents (Rent, Electricity, PAN, NOC)
- Specialized OCR & Student Academic Marksheet validation (Marks arithmetic, percentages, roll/reg numbers)
- Disclaimers on automated extraction vs official registrar authenticity
"""
import re
from datetime import date, datetime
from difflib import SequenceMatcher
from .ocr import extract_student_information, validate_student_information

try:
    from rapidfuzz import fuzz

    def similarity(a: str, b: str) -> float:
        return fuzz.token_sort_ratio(a, b)
except ImportError:
    def similarity(a: str, b: str) -> float:
        a2, b2 = " ".join(sorted(a.split())), " ".join(sorted(b.split()))
        return 100 * SequenceMatcher(None, a2, b2).ratio()

LABELS = {
    "name": r"(?:name|tenant|licensee|consumer name|applicant|proprietor|owner name|student name|candidate name)",
    "address": r"(?:address|premises address|supply address|property address)",
    "valid_till": r"(?:valid till|valid upto|valid up to|expiry date|expires on|end date)",
    "date": r"(?:date|bill date|issue date|start date|result date)",
}
ABBREV = {"rd": "road", "nr": "near", "opp": "opposite", "apt": "apartments", "apts": "apartments", "bldg": "building", "no": ""}
DATE_FORMATS = ["%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d", "%d %B %Y", "%d %b %Y", "%B %d, %Y"]


def parse_date(s: str) -> date | None:
    s = s.strip().rstrip(".")
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def extract_fields(text: str) -> dict:
    fields = {}
    for key, label in LABELS.items():
        m = re.search(rf"^\s*{label}\s*[:\-]\s*(.+)$", text, re.IGNORECASE | re.MULTILINE)
        if m:
            fields[key] = m.group(1).strip()
    return fields


def norm_address(a: str) -> str:
    words = re.sub(r"[^\w\s]", " ", a.lower()).split()
    return " ".join(ABBREV.get(w, w) for w in words if ABBREV.get(w, w))


def numbers(a: str) -> list[str]:
    return re.findall(r"\d+", a)


def is_student_doc(doc_type: str, text: str) -> bool:
    student_types = {"student_marksheet", "degree_certificate", "transcript", "diploma", "school_leaving_certificate"}
    if doc_type in student_types:
        return True
    lower = text.lower()
    return bool(re.search(r"\b(marks|roll\s*no|semester|cgpa|examination|student|candidate)\b", lower))


def check_documents(docs: list[dict], required: list[str], city: str | None = None, today: date | None = None) -> dict:
    """
    docs: list of dicts with:
      - doc_type: str
      - filename: str
      - text: str
      - ocr_info: optional dict from read_document_content
    """
    today = today or date.today()
    parsed = []

    for d in docs:
        text = d.get("text", "")
        fields = extract_fields(text)
        doc_type = d.get("doc_type", "")
        ocr_info = d.get("ocr_info") or {}
        ocr_conf = ocr_info.get("ocr_confidence", 100.0)

        # Check if student academic document
        student_info = None
        validation = None
        if is_student_doc(doc_type, text):
            student_info = extract_student_information(text)
            validation = validate_student_information(student_info, ocr_confidence=ocr_conf)
            # Sync student name into fields for cross-matching if missing
            if student_info.get("student_name") and not fields.get("name"):
                fields["name"] = student_info["student_name"]

        parsed.append({
            **d,
            "fields": fields,
            "student_info": student_info,
            "validation": validation,
            "ocr_info": ocr_info,
        })

    findings = []
    uploaded = {d["doc_type"] for d in docs}
    missing = [r for r in required if r not in uploaded]

    # Cross-document field matching
    for i, a in enumerate(parsed):
        for b in parsed[i + 1:]:
            na, nb = a["fields"].get("name"), b["fields"].get("name")
            if na and nb:
                s = similarity(na.lower(), nb.lower())
                if s < 85:
                    findings.append({
                        "kind": "name_mismatch", "severity": "high", "similarity": round(s),
                        "a": {"doc": a["filename"], "value": na},
                        "b": {"doc": b["filename"], "value": nb},
                        "message": "Names differ between documents."
                    })
            aa, ab = a["fields"].get("address"), b["fields"].get("address")
            if aa and ab:
                s = similarity(norm_address(aa), norm_address(ab))
                if numbers(aa) != numbers(ab):
                    findings.append({
                        "kind": "address_mismatch", "severity": "high", "similarity": round(s),
                        "a": {"doc": a["filename"], "value": aa},
                        "b": {"doc": b["filename"], "value": ab},
                        "message": f"Numbers in the address differ ({', '.join(numbers(aa))} vs {', '.join(numbers(ab))})."
                    })
                elif s < 85:
                    findings.append({
                        "kind": "address_mismatch", "severity": "medium", "similarity": round(s),
                        "a": {"doc": a["filename"], "value": aa},
                        "b": {"doc": b["filename"], "value": ab},
                        "message": "Addresses look different."
                    })

    # Single-document checks & Academic validations
    for d in parsed:
        vt = d["fields"].get("valid_till")
        if vt:
            dt = parse_date(vt)
            if dt and dt < today:
                findings.append({
                    "kind": "expired", "severity": "high",
                    "a": {"doc": d["filename"], "value": vt},
                    "message": f"Document expired on {dt.isoformat()}."
                })
        addr = d["fields"].get("address")
        if city and addr and city.lower() not in addr.lower():
            findings.append({
                "kind": "city_mismatch", "severity": "medium",
                "a": {"doc": d["filename"], "value": addr},
                "b": {"doc": "Business profile", "value": city},
                "message": f"Address does not mention {city}."
            })

        # Append academic validation issues
        if d.get("validation"):
            v = d["validation"]
            for c in v.get("checks", []):
                if not c.get("passed", True):
                    findings.append({
                        "kind": c["code"].lower(),
                        "severity": c.get("severity", "medium"),
                        "a": {"doc": d["filename"], "value": str(d.get("student_info") or {})},
                        "message": c["message"]
                    })

        # Notice for scanned documents
        if d.get("is_scanned") or (d.get("ocr_info") and d["ocr_info"].get("ocr_used")):
            conf = d.get("ocr_info", {}).get("ocr_confidence", 0)
            if conf < 60:
                findings.append({
                    "kind": "low_ocr_confidence", "severity": "medium",
                    "a": {"doc": d["filename"], "value": f"OCR Confidence: {conf}%"},
                    "message": f"Low OCR text confidence ({conf}%). Verification relies on scanned image text; manual inspection recommended."
                })

    has_severe = any(f["severity"] == "high" for f in findings)
    ok = not has_severe and not missing

    return {
        "documents": [
            {
                "doc_type": d["doc_type"],
                "filename": d["filename"],
                "fields": d["fields"],
                "student_info": d.get("student_info"),
                "validation": d.get("validation"),
                "ocr_info": d.get("ocr_info"),
                "is_scanned": d.get("is_scanned", False),
            }
            for d in parsed
        ],
        "missing": missing,
        "findings": findings,
        "ok": ok,
        "authenticity_notice": (
            "Authenticity Disclaimer: This system extracts and validates data consistency from uploaded documents (using OCR for scans). "
            "It does not cross-verify records against external university registrars or government portals."
        ),
    }


def summarise_check(result: dict) -> dict:
    """What we keep about a document check: types, file names, finding kinds. No values."""
    by_file = {d["filename"]: d["doc_type"] for d in result["documents"]}
    findings = []
    for f in result["findings"]:
        docs = [f["a"]["doc"]] + ([f["b"]["doc"]] if f.get("b") else [])
        findings.append({
            "kind": f["kind"], "severity": f["severity"],
            "doc_types": sorted({by_file[d] for d in docs if d in by_file})
        })
    return {
        "uploaded": [{"doc_type": d["doc_type"], "filename": d["filename"]} for d in result["documents"]],
        "findings": findings,
        "missing": result["missing"]
    }
