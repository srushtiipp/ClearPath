"""
OCR and Document Intelligence Module for ClearPath.
Handles digital, scanned, and mixed PDFs as well as image formats using PyMuPDF and Tesseract OCR.
Extracts student academic fields (name, roll, reg, marks, total, percentage, grade)
and performs automated numerical consistency validation.
"""
import io
import os
import re
import shutil
from datetime import date, datetime
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None


def _find_tesseract() -> str | None:
    """Locate the Tesseract executable across Windows, macOS, and Linux."""
    found = shutil.which("tesseract")
    if found:
        return found
    candidates = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Tesseract-OCR" / "tesseract.exe"),
        "/opt/homebrew/bin/tesseract",
        "/usr/local/bin/tesseract",
        "/usr/bin/tesseract",
    ]
    for path in candidates:
        if path and Path(path).is_file():
            return path
    return None


try:
    import pytesseract
    tess_path = _find_tesseract()
    if tess_path:
        pytesseract.pytesseract.tesseract_cmd = tess_path
except ImportError:
    pytesseract = None


class OCRProcessingError(Exception):
    pass


def get_tesseract_status() -> dict:
    """Check whether Tesseract is installed, accessible, and operational."""
    cmd = pytesseract.pytesseract.tesseract_cmd if pytesseract else None
    available = False
    version = None
    if cmd and Path(cmd).exists() or (cmd and shutil.which(cmd)):
        try:
            version = str(pytesseract.get_tesseract_version())
            available = True
        except Exception:
            available = False
    return {
        "available": available,
        "executable": cmd,
        "version": version,
    }


def preprocess_image_for_ocr(pil_img: Image.Image) -> Image.Image:
    """Preprocess image to enhance OCR text recognition accuracy."""
    # Convert to grayscale
    gray = pil_img.convert("L")
    # Increase contrast slightly
    enhancer = ImageEnhance.Contrast(gray)
    contrasted = enhancer.enhance(1.6)
    # Resize up if very small
    w, h = contrasted.size
    if w < 1200 or h < 1200:
        factor = 2 if max(w, h) < 1500 else 1.5
        new_w, new_h = int(w * factor), int(h * factor)
        contrasted = contrasted.resize((new_w, new_h), Image.Resampling.LANCZOS)
    return contrasted


def extract_ocr_from_image(pil_img: Image.Image) -> dict:
    """
    Run Tesseract OCR on a PIL image.
    Returns:
        {
            "text": str,
            "confidence": float (0-100),
            "word_count": int
        }
    """
    if not pytesseract:
        raise OCRProcessingError("pytesseract is not installed.")

    processed = preprocess_image_for_ocr(pil_img)
    try:
        text = pytesseract.image_to_string(processed)
        data = pytesseract.image_to_data(processed, output_type=pytesseract.Output.DICT)
    except Exception as e:
        raise OCRProcessingError(f"Tesseract OCR execution failed: {e}")

    confidences = []
    n_boxes = len(data["text"])
    for i in range(n_boxes):
        w = data["text"][i].strip()
        conf = float(data["conf"][i])
        if w and conf >= 0:
            confidences.append(conf)

    avg_conf = round(sum(confidences) / len(confidences), 2) if confidences else 0.0
    return {
        "text": text,
        "confidence": avg_conf,
        "word_count": len(confidences),
    }


def process_document_ocr(filename: str, data: bytes) -> dict:
    """
    Process any PDF or image document:
    - Identifies digital text vs scanned pages vs mixed pages.
    - Applies Tesseract OCR on scanned pages while preserving digital text on digital pages.
    - Computes page-by-page and overall OCR confidence metrics.
    """
    name = filename.lower()
    if name.endswith(".txt"):
        text = data.decode("utf-8", errors="ignore")
        return {
            "filename": filename,
            "content_type": "digital",
            "ocr_used": False,
            "ocr_confidence": 100.0,
            "text": text,
            "pages": [{"page_number": 1, "is_ocr": False, "ocr_confidence": 100.0, "char_count": len(text)}],
            "total_pages": 1,
        }

    # Image formats (.png, .jpg, .jpeg)
    if any(name.endswith(ext) for ext in [".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".webp"]):
        try:
            img = Image.open(io.BytesIO(data))
            ocr_res = extract_ocr_from_image(img)
            return {
                "filename": filename,
                "content_type": "scanned",
                "ocr_used": True,
                "ocr_confidence": ocr_res["confidence"],
                "text": ocr_res["text"],
                "pages": [{
                    "page_number": 1,
                    "is_ocr": True,
                    "ocr_confidence": ocr_res["confidence"],
                    "char_count": len(ocr_res["text"]),
                }],
                "total_pages": 1,
            }
        except Exception as e:
            raise OCRProcessingError(f"Failed to process image file {filename}: {e}")

    # PDF format
    if name.endswith(".pdf"):
        if not fitz:
            raise OCRProcessingError("PyMuPDF (fitz) is required for PDF OCR processing.")

        try:
            doc = fitz.open(stream=data, filetype="pdf")
        except Exception as e:
            raise OCRProcessingError(f"Corrupted or invalid PDF {filename}: {e}")

        if doc.is_encrypted:
            if not doc.authenticate(""):
                raise OCRProcessingError(f"{filename}: This PDF is password-protected. Please upload an unencrypted copy.")

        if len(doc) == 0:
            raise OCRProcessingError(f"{filename}: PDF has 0 pages (empty document).")

        pages_info = []
        full_text_parts = []
        ocr_confidences = []
        any_ocr = False
        any_digital = False

        for idx, page in enumerate(doc):
            pno = idx + 1
            # Check native digital text layer
            digi_text = page.get_text() or ""
            # If native text is substantial (>= 40 characters), use digital text
            if len(digi_text.strip()) >= 40:
                any_digital = True
                full_text_parts.append(digi_text)
                pages_info.append({
                    "page_number": pno,
                    "is_ocr": False,
                    "ocr_confidence": 100.0,
                    "char_count": len(digi_text.strip()),
                })
            else:
                # Page is scanned image or lacks digital text -> run Tesseract OCR
                any_ocr = True
                try:
                    # Render page at 200 DPI
                    pix = page.get_pixmap(dpi=200)
                    img = Image.open(io.BytesIO(pix.tobytes("png")))
                    ocr_res = extract_ocr_from_image(img)
                    full_text_parts.append(ocr_res["text"])
                    ocr_confidences.append(ocr_res["confidence"])
                    pages_info.append({
                        "page_number": pno,
                        "is_ocr": True,
                        "ocr_confidence": ocr_res["confidence"],
                        "char_count": len(ocr_res["text"].strip()),
                    })
                except Exception as e:
                    # If OCR fails on this page, log error and continue
                    pages_info.append({
                        "page_number": pno,
                        "is_ocr": True,
                        "ocr_confidence": 0.0,
                        "char_count": 0,
                        "error": str(e),
                    })

        # Classify content type
        if any_ocr and any_digital:
            content_type = "mixed"
        elif any_ocr:
            content_type = "scanned"
        else:
            content_type = "digital"

        combined_text = "\n\n--- Page Break ---\n\n".join(full_text_parts)
        doc_conf = round(sum(ocr_confidences) / len(ocr_confidences), 2) if ocr_confidences else (100.0 if not any_ocr else 0.0)

        return {
            "filename": filename,
            "content_type": content_type,
            "ocr_used": any_ocr,
            "ocr_confidence": doc_conf,
            "text": combined_text,
            "pages": pages_info,
            "total_pages": len(doc),
        }

    raise OCRProcessingError(f"{filename}: Unsupported file format. Please upload PDF, TXT, or image files.")


# Regex patterns for academic marksheets and student certificates
STUDENT_PATTERNS = {
    "student_name": [
        r"(?:candidate(?:'s)?\s*name|student(?:'s)?\s*name|name\s*of\s*the\s*candidate|name\s*of\s*student|student\s*name|name)\s*[:\-]\s*([A-Za-z \.\'\-]+)",
        r"(?:mr\.|ms\.|mrs\.)\s+([A-Za-z \.\'\-]{3,35})",
    ],
    "roll_no": [
        r"(?:roll\s*(?:no|number|na)|seat\s*(?:no|number)|poll\s*(?:no|number|na)|hall\s*ticket\s*no)\s*[:\-\.]?\s*([A-Za-z0-9\-\/]+)",
    ],
    "reg_no": [
        r"(?:reg(?:istration)?\s*(?:no|number)|enrollment\s*(?:no|number)|prn\s*(?:no)?|uin)\s*[:\-\.]?\s*([A-Za-z0-9\-\/]+)",
    ],
    "institution": [
        r"(?:institution|college|university|school|board|institute|academy)\s*[:\-]\s*([A-Za-z0-9 ,\.\(\)\&]+)",
        r"([A-Za-z ]+(?:University|College|Institute|Academy|High\s*School|Public\s*School))",
    ],
    "exam_name": [
        r"(?:examination|exam|degree|course|program|class|semester)\s*[:\-]\s*([A-Za-z0-9 \.\,\(\)\-]+)",
        r"(Bachelor\s*of\s*[A-Za-z ]+|Master\s*of\s*[A-Za-z ]+|B\.Tech[A-Za-z \.]*|M\.Tech[A-Za-z \.]*|B\.Sc[A-Za-z \.]*|Higher\s*Secondary|Secondary\s*School)",
    ],
    "academic_year": [
        r"(?:academic\s*year|session|batch|year\s*of\s*passing|examination\s*year)\s*[:\-]?\s*([0-9]{4}(?:[0-9\-\/]{2,5})?)",
        r"\b(20\d\d[-/]\d{2,4})\b",
    ],
    "issue_date": [
        r"(?:date\s*of\s*issue|issue\s*date|result\s*date|date)\s*[:\-]\s*([0-9]{1,2}[\/\-\.][0-9]{1,2}[\/\-\.][0-9]{2,4}|[0-9]{1,2}\s+[A-Za-z]+\s+[0-9]{4})",
    ],
    "marks_obtained": [
        r"(?:marks\s*obtained|total\s*marks\s*obtained|obtained\s*marks|marks\s*secured|total\s*secured|grand\s*total\s*obtained)\s*[:\-\s]+([0-9]+(?:\.[0-9]+)?)",
    ],
    "total_marks": [
        r"(?:maximum\s*marks|max\s*marks|total\s*marks|max\s*total|out\s*of|aggregate\s*marks)\s*[:\-\s]+([0-9]+(?:\.[0-9]+)?)",
    ],
    "percentage": [
        r"(?:percentage|percentage\s*of\s*marks|aggregate\s*percentage|marks\s*%\s*|%\s*of\s*marks|result\s*%)\s*[:\-\s]+([0-9]+(?:\.[0-9]+)?)\s*%?",
        r"([0-9]{2}(?:\.[0-9]+)?)\s*%",
    ],
    "grade": [
        r"(?:grade|grade\s*awarded|final\s*grade|division|result)\s*[:\-]\s*([A-Za-z\+ ]+)",
    ],
}


def extract_student_information(text: str) -> dict:
    """Extract academic / student information fields using robust regex parsing."""
    fields = {}

    # Check explicit slashed score notation: e.g. "Marks: 450/500" or "Score: 450/500"
    slash_match = re.search(r"\b(?:marks|score|obtained|secured|aggregate|result)\s*[:\-]?\s*([0-9]{2,4}(?:\.[0-9]+)?)\s*\/\s*([0-9]{2,4}(?:\.[0-9]+)?)\b", text, re.IGNORECASE)
    if slash_match:
        try:
            fields["marks_obtained"] = float(slash_match.group(1))
            fields["total_marks"] = float(slash_match.group(2))
        except ValueError:
            pass

    for key, patterns in STUDENT_PATTERNS.items():
        if key in fields:
            continue
        for pat in patterns:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                val = m.group(1).split("\n")[0].strip()
                # Clean up values
                if key in ["marks_obtained", "total_marks", "percentage"]:
                    try:
                        clean_num = re.findall(r"[0-9]+(?:\.[0-9]+)?", val)
                        if clean_num:
                            fields[key] = float(clean_num[0])
                    except (ValueError, IndexError):
                        continue
                elif key in ["student_name", "institution", "exam_name"]:
                    # Clean trailing colons, semicolons, extra spaces
                    val = re.sub(r"[\:\;\|]+$", "", val).strip()
                    if len(val) >= 2:
                        fields[key] = val
                else:
                    fields[key] = val
                break

    return fields


def validate_student_information(extracted: dict, ocr_confidence: float = 100.0) -> dict:
    """
    Performs numerical and semantic consistency validation:
    - Verifies marks_obtained <= total_marks
    - Checks mathematical consistency between (marks_obtained / total_marks) * 100 and stated percentage
    - Validates OCR confidence threshold
    - Lists present and missing mandatory fields
    """
    checks = []
    is_valid = True

    # 1. OCR Confidence Score Assessment
    if ocr_confidence < 50.0:
        checks.append({
            "code": "LOW_OCR_CONFIDENCE",
            "severity": "high",
            "passed": False,
            "message": f"Low OCR text confidence ({ocr_confidence}%). The document may be blurry, low-resolution, or skewed.",
        })
    elif ocr_confidence < 70.0:
        checks.append({
            "code": "MODERATE_OCR_CONFIDENCE",
            "severity": "medium",
            "passed": True,
            "message": f"Moderate OCR text confidence ({ocr_confidence}%). Verification completed; please double-check extracted values.",
        })
    else:
        checks.append({
            "code": "HIGH_OCR_CONFIDENCE",
            "severity": "info",
            "passed": True,
            "message": f"Good OCR text confidence ({ocr_confidence}%). Text was extracted clearly.",
        })

    # 2. Numerical Consistency: Marks Range
    obtained = extracted.get("marks_obtained")
    total = extracted.get("total_marks")
    stated_pct = extracted.get("percentage")

    if obtained is not None and total is not None:
        if total <= 0:
            is_valid = False
            checks.append({
                "code": "INVALID_TOTAL_MARKS",
                "severity": "high",
                "passed": False,
                "message": f"Total maximum marks must be greater than zero (found {total}).",
            })
        elif obtained > total:
            is_valid = False
            checks.append({
                "code": "MARKS_OVERFLOW",
                "severity": "high",
                "passed": False,
                "message": f"Arithmetic Inconsistency: Marks obtained ({obtained}) exceeds total maximum marks ({total}).",
            })
        else:
            checks.append({
                "code": "MARKS_RANGE_VALID",
                "severity": "info",
                "passed": True,
                "message": f"Marks range check passed: {obtained} out of {total} maximum marks.",
            })

            # 3. Mathematical Consistency: Percentage Match
            calc_pct = round((obtained / total) * 100.0, 2)
            if stated_pct is not None:
                diff = abs(calc_pct - stated_pct)
                if diff > 1.0:  # Tolerance of 1.0% to allow for rounding in grading systems
                    is_valid = False
                    checks.append({
                        "code": "PERCENTAGE_MISMATCH",
                        "severity": "high",
                        "passed": False,
                        "message": f"Percentage Mismatch: Stated percentage is {stated_pct}%, but calculated marks ratio ({obtained}/{total}) is {calc_pct}%.",
                    })
                else:
                    checks.append({
                        "code": "PERCENTAGE_MATCH",
                        "severity": "info",
                        "passed": True,
                        "message": f"Mathematical consistency confirmed: Stated percentage ({stated_pct}%) matches marks ratio ({calc_pct}%).",
                    })
            else:
                checks.append({
                    "code": "PERCENTAGE_CALCULATED",
                    "severity": "info",
                    "passed": True,
                    "message": f"Calculated percentage from marks: {calc_pct}%.",
                })
                # Auto-populate calculated percentage if missing
                extracted["calculated_percentage"] = calc_pct

    # 4. Mandatory Field Audit
    mandatory_fields = ["student_name", "roll_no", "institution"]
    missing = [f for f in mandatory_fields if not extracted.get(f)]
    if missing:
        checks.append({
            "code": "MISSING_ACADEMIC_FIELDS",
            "severity": "medium",
            "passed": False,
            "message": f"Required academic fields not detected: {', '.join(missing)}.",
        })

    return {
        "is_valid": is_valid,
        "checks": checks,
        "missing_fields": missing,
        "extracted_fields": extracted,
        "authenticity_disclaimer": (
            "Authenticity Notice: Automated OCR extracts and verifies internal mathematical consistency "
            "from the uploaded document. It does not verify official authenticity against university registrars, "
            "state education boards, or the National Academic Depository (NAD/DigiLocker)."
        ),
    }
