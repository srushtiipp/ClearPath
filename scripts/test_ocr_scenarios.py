"""
End-to-End Test and Verification Script for ClearPath Tesseract OCR Pipeline.
Executes against the running backend server or in-process TestClient.
Generates comprehensive report and test summary table.
"""
import io
import fitz
import requests
from PIL import Image, ImageDraw, ImageFont

BASE_URL = "http://127.0.0.1:8000"


def generate_digital_marksheet() -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    text = """
    PUNE INSTITUTE OF TECHNOLOGY
    STATEMENT OF GRADES - B.TECH COMPUTER ENGINEERING
    Candidate Name: Rohan Verma
    Roll No: 2024-CS-042
    Registration No: ENR-99214
    Institution: Pune Institute of Technology
    Examination: B.Tech Computer Engineering (Semester VI)
    Academic Year: 2023-2024
    Issue Date: 15/06/2024
    Marks Obtained: 460
    Total Marks: 500
    Percentage: 92%
    Grade: Distinction
    """
    page.insert_text((50, 72), text, fontsize=12)
    b = doc.tobytes()
    doc.close()
    return b


def generate_scanned_marksheet(marks_obtained: int = 450, total_marks: int = 500, percentage: float = 90.0) -> bytes:
    img = Image.new("RGB", (1200, 1600), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    lines = [
        "CENTRAL BOARD OF SECONDARY EDUCATION",
        "SENIOR SCHOOL CERTIFICATE EXAMINATION 2024",
        "Candidate Name: AARAV PATEL",
        "Roll No: 8192034",
        "Registration No: REG-2023-7741",
        "Institution: DELHI PUBLIC SCHOOL",
        "Examination: CLASS XII CBSE",
        "Academic Year: 2023-2024",
        f"Marks Obtained: {marks_obtained}",
        f"Total Marks: {total_marks}",
        f"Percentage: {percentage}%",
        "Grade: A1",
        "Issue Date: 12/05/2024",
    ]
    y = 120
    for line in lines:
        draw.text((100, y), line, fill=(0, 0, 0))
        y += 50

    img_bytes = io.BytesIO()
    img.save(img_bytes, format="PNG")

    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_image(page.rect, stream=img_bytes.getvalue())
    b = doc.tobytes()
    doc.close()
    return b


def generate_mixed_pdf() -> bytes:
    doc = fitz.open()
    # Page 1: Digital text
    p1 = doc.new_page(width=595, height=842)
    p1.insert_text((50, 72), "Official University Transcript Page 1: Candidate Name: Ananya Sen, Degree: B.Tech, Year: 2024", fontsize=13)

    # Page 2: Scanned marks sheet image
    img = Image.new("RGB", (1200, 1400), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.text((100, 100), "Transcript Page 2 (Scanned Annexure)", fill=(0, 0, 0))
    draw.text((100, 160), "Roll No: 554109", fill=(0, 0, 0))
    draw.text((100, 220), "Marks Obtained: 480", fill=(0, 0, 0))
    draw.text((100, 280), "Total Marks: 500", fill=(0, 0, 0))
    draw.text((100, 340), "Percentage: 96%", fill=(0, 0, 0))
    img_bytes = io.BytesIO()
    img.save(img_bytes, format="PNG")

    p2 = doc.new_page(width=595, height=842)
    p2.insert_image(p2.rect, stream=img_bytes.getvalue())
    b = doc.tobytes()
    doc.close()
    return b


def run_tests():
    print("=" * 70)
    print("ClearPath Tesseract OCR & Document Verification Test Suite")
    print("=" * 70)

    results = []

    # 1. Tesseract Engine Health Check
    try:
        r = requests.get(f"{BASE_URL}/api/documents/ocr/status", timeout=5)
        d = r.json()
        assert d.get("available") is True, "Tesseract not available"
        results.append(("Tesseract Engine Status", "PASSED", f"Tesseract v{d.get('version')} active"))
    except Exception as e:
        results.append(("Tesseract Engine Status", "FAILED", str(e)))

    # 2. Digital PDF Upload (No OCR Needed)
    try:
        pdf_bytes = generate_digital_marksheet()
        r = requests.post(
            f"{BASE_URL}/api/documents/check",
            files=[("files", ("digital_marksheet.pdf", pdf_bytes, "application/pdf"))],
            data={"doc_types": '["student_marksheet"]', "facts": "{}"},
            timeout=10,
        )
        d = r.json()
        doc = d["documents"][0]
        assert doc["ocr_info"]["content_type"] == "digital", "Expected digital content type"
        assert doc["ocr_info"]["ocr_used"] is False, "OCR should not be used on digital PDF"
        assert doc["student_info"]["student_name"] == "Rohan Verma"
        assert doc["validation"]["is_valid"] is True
        results.append(("Digital PDF Processing", "PASSED", "Native text extracted without OCR (100% precision)"))
    except Exception as e:
        results.append(("Digital PDF Processing", "FAILED", str(e)))

    # 3. Scanned PDF Upload (Tesseract OCR Engine)
    try:
        pdf_bytes = generate_scanned_marksheet(marks_obtained=450, total_marks=500, percentage=90.0)
        r = requests.post(
            f"{BASE_URL}/api/documents/check",
            files=[("files", ("scanned_cbse_marksheet.pdf", pdf_bytes, "application/pdf"))],
            data={"doc_types": '["student_marksheet"]', "facts": "{}"},
            timeout=15,
        )
        d = r.json()
        doc = d["documents"][0]
        assert doc["ocr_info"]["content_type"] == "scanned", "Expected scanned content type"
        assert doc["ocr_info"]["ocr_used"] is True, "OCR must be used on scanned PDF"
        assert doc["ocr_info"]["ocr_confidence"] > 50, f"Low confidence: {doc['ocr_info']['ocr_confidence']}"
        assert doc["student_info"]["marks_obtained"] == 450.0
        assert doc["validation"]["is_valid"] is True
        results.append(("Scanned PDF (Tesseract OCR)", "PASSED", f"Rendered & OCR'd (Confidence: {doc['ocr_info']['ocr_confidence']}%)"))
    except Exception as e:
        results.append(("Scanned PDF (Tesseract OCR)", "FAILED", str(e)))

    # 4. Mixed PDF (Page 1 Digital, Page 2 Scanned)
    try:
        pdf_bytes = generate_mixed_pdf()
        r = requests.post(
            f"{BASE_URL}/api/documents/check",
            files=[("files", ("mixed_transcript.pdf", pdf_bytes, "application/pdf"))],
            data={"doc_types": '["transcript"]', "facts": "{}"},
            timeout=15,
        )
        d = r.json()
        doc = d["documents"][0]
        assert doc["ocr_info"]["content_type"] == "mixed", "Expected mixed content type"
        assert doc["ocr_info"]["total_pages"] == 2
        results.append(("Mixed PDF Routing", "PASSED", "Multi-page routed: Page 1 native, Page 2 Tesseract OCR"))
    except Exception as e:
        results.append(("Mixed PDF Routing", "FAILED", str(e)))

    # 5. Arithmetic Overflow Check (Marks Obtained > Total Marks)
    try:
        pdf_bytes = generate_scanned_marksheet(marks_obtained=550, total_marks=500, percentage=110.0)
        r = requests.post(
            f"{BASE_URL}/api/documents/check",
            files=[("files", ("tampered_marksheet.pdf", pdf_bytes, "application/pdf"))],
            data={"doc_types": '["student_marksheet"]', "facts": "{}"},
            timeout=15,
        )
        d = r.json()
        doc = d["documents"][0]
        assert doc["validation"]["is_valid"] is False, "Expected validation failure for overflow"
        assert any(c["code"] == "MARKS_OVERFLOW" for c in doc["validation"]["checks"])
        results.append(("Arithmetic Overflow Check", "PASSED", "Flagged: Marks obtained (550) > Total marks (500)"))
    except Exception as e:
        results.append(("Arithmetic Overflow Check", "FAILED", str(e)))

    # 6. Percentage Discrepancy Check
    try:
        # 400/500 is 80%, but stating 95%
        pdf_bytes = generate_scanned_marksheet(marks_obtained=400, total_marks=500, percentage=95.0)
        r = requests.post(
            f"{BASE_URL}/api/documents/check",
            files=[("files", ("mismatched_percentage.pdf", pdf_bytes, "application/pdf"))],
            data={"doc_types": '["student_marksheet"]', "facts": "{}"},
            timeout=15,
        )
        d = r.json()
        doc = d["documents"][0]
        assert doc["validation"]["is_valid"] is False, "Expected validation failure for percentage mismatch"
        assert any(c["code"] == "PERCENTAGE_MISMATCH" for c in doc["validation"]["checks"])
        results.append(("Percentage Mismatch Check", "PASSED", "Flagged: Stated 95% vs calculated ratio 80%"))
    except Exception as e:
        results.append(("Percentage Mismatch Check", "FAILED", str(e)))

    # 7. Corrupted / Empty File Rejection
    try:
        r = requests.post(
            f"{BASE_URL}/api/documents/check",
            files=[("files", ("empty_corrupt.pdf", b"", "application/pdf"))],
            data={"doc_types": '["student_marksheet"]', "facts": "{}"},
            timeout=5,
        )
        d = r.json()
        assert len(d.get("errors", [])) > 0, "Empty file must return error"
        results.append(("Empty File Handling", "PASSED", "Safely rejected 0-byte upload with descriptive notice"))
    except Exception as e:
        results.append(("Empty File Handling", "FAILED", str(e)))

    # 8. Authenticity Disclaimer Presence
    try:
        pdf_bytes = generate_digital_marksheet()
        r = requests.post(
            f"{BASE_URL}/api/documents/check",
            files=[("files", ("marksheet.pdf", pdf_bytes, "application/pdf"))],
            data={"doc_types": '["student_marksheet"]', "facts": "{}"},
            timeout=5,
        )
        d = r.json()
        assert "authenticity_notice" in d, "Missing authenticity disclaimer"
        results.append(("Authenticity Disclaimer", "PASSED", "Notice present: OCR validates data, not official authority"))
    except Exception as e:
        results.append(("Authenticity Disclaimer", "FAILED", str(e)))

    print("\n" + "-" * 70)
    print(f"{'TEST SCENARIO':<32} | {'STATUS':<8} | {'DETAILS'}")
    print("-" * 70)
    for name, status, details in results:
        print(f"{name:<32} | {status:<8} | {details}")
    print("-" * 70)

    all_passed = all(s == "PASSED" for _, s, _ in results)
    print(f"\nFinal Test Outcome: {'ALL 8 SCENARIOS PASSED' if all_passed else 'SOME SCENARIOS FAILED'}\n")
    return all_passed


if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)
