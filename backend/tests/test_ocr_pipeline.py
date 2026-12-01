"""
Comprehensive test suite for Tesseract OCR pipeline, scanned PDF detection,
academic student marksheet information extraction, arithmetic validation, and API endpoints.
"""
import io
import fitz
import pytest
from PIL import Image, ImageDraw, ImageFont
from fastapi.testclient import TestClient

from app.main import app
from app.documents.ocr import (
    get_tesseract_status,
    process_document_ocr,
    extract_student_information,
    validate_student_information,
    OCRProcessingError,
)
from app.documents.reader import read_document_content, read_text, UnsupportedDocument
from app.documents.matcher import check_documents


client = TestClient(app)


def create_digital_pdf(text: str) -> bytes:
    """Generate an in-memory PDF with native digital text layer."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((50, 72), text, fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def create_scanned_pdf(text: str) -> bytes:
    """
    Generate an in-memory scanned PDF:
    Renders text onto a PIL raster image, then embeds ONLY the raster image in a PDF with NO text layer.
    """
    img = Image.new("RGB", (1200, 1600), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    # Draw text cleanly with high resolution for Tesseract OCR
    y = 100
    for line in text.splitlines():
        if line.strip():
            draw.text((100, y), line.strip(), fill=(0, 0, 0))
            y += 45

    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format="PNG")
    img_bytes = img_byte_arr.getvalue()

    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    # Insert raster image covering page
    page.insert_image(page.rect, stream=img_bytes)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_tesseract_engine_available():
    """Verify that Tesseract OCR executable is installed and reachable."""
    status = get_tesseract_status()
    assert status["available"] is True
    assert status["version"] is not None
    assert "5." in status["version"] or "4." in status["version"]


def test_digital_pdf_no_ocr_needed():
    """Digital PDFs with text layers should NOT invoke OCR and should have 100% confidence."""
    content = "This is a digital document with clear text layer.\nName: Rahul Sharma\nAddress: Flat 101, MG Road, Pune"
    pdf_bytes = create_digital_pdf(content)
    res = read_document_content("digital.pdf", pdf_bytes)
    assert res["content_type"] == "digital"
    assert res["ocr_used"] is False
    assert res["ocr_confidence"] == 100.0
    assert "Rahul Sharma" in res["text"]


def test_scanned_pdf_tesseract_ocr():
    """Scanned PDFs (image-only) MUST be rendered and processed via Tesseract OCR."""
    marksheet_text = """
    CENTRAL BOARD OF SECONDARY EDUCATION
    CANDIDATE NAME: AARAV PATEL
    ROLL NO: 8192034
    REGISTRATION NO: REG-2023-7741
    INSTITUTION: DELHI PUBLIC SCHOOL
    EXAMINATION: SENIOR SCHOOL CERTIFICATE
    MARKS OBTAINED: 450
    TOTAL MARKS: 500
    PERCENTAGE: 90%
    GRADE: A1
    """
    pdf_bytes = create_scanned_pdf(marksheet_text)

    # PyMuPDF native get_text should see 0 text characters
    raw_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    assert len(raw_doc[0].get_text().strip()) == 0
    raw_doc.close()

    # OCR pipeline should detect scanned page, execute Tesseract, and extract text
    res = read_document_content("scanned_marksheet.pdf", pdf_bytes)
    assert res["content_type"] == "scanned"
    assert res["ocr_used"] is True
    assert res["ocr_confidence"] > 50.0  # Tesseract confidence score
    assert "AARAV" in res["text"] or "PATEL" in res["text"]
    assert "450" in res["text"]
    assert "500" in res["text"]


def test_mixed_pdf_routing():
    """Multi-page PDF where page 1 is digital and page 2 is scanned."""
    doc = fitz.open()
    # Page 1: Digital text
    p1 = doc.new_page(width=595, height=842)
    p1.insert_text((50, 72), "Digital page one content with plenty of text to qualify as digital layer.", fontsize=14)

    # Page 2: Scanned image
    img = Image.new("RGB", (1000, 1000), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.text((80, 100), "Scanned Page Two Content: Roll No 992211", fill=(0, 0, 0))
    img_bytes = io.BytesIO()
    img.save(img_bytes, format="PNG")

    p2 = doc.new_page(width=595, height=842)
    p2.insert_image(p2.rect, stream=img_bytes.getvalue())

    pdf_bytes = doc.tobytes()
    doc.close()

    res = read_document_content("mixed.pdf", pdf_bytes)
    assert res["content_type"] == "mixed"
    assert res["ocr_used"] is True
    assert len(res["pages"]) == 2
    assert res["pages"][0]["is_ocr"] is False
    assert res["pages"][1]["is_ocr"] is True


def test_student_marksheet_numerical_consistency_valid():
    """Verify that a student marksheet with matching arithmetic passes validation."""
    text = """
    Candidate Name: Rohan Verma
    Roll No: 2024-CS-042
    Registration No: ENR-99214
    Institution: Pune Institute of Technology
    Examination: B.Tech Computer Engineering
    Marks Obtained: 460
    Total Marks: 500
    Percentage: 92%
    Grade: Distinction
    """
    info = extract_student_information(text)
    assert info["student_name"] == "Rohan Verma"
    assert info["roll_no"] == "2024-CS-042"
    assert info["marks_obtained"] == 460.0
    assert info["total_marks"] == 500.0
    assert info["percentage"] == 92.0

    val = validate_student_information(info, ocr_confidence=95.0)
    assert val["is_valid"] is True
    assert any(c["code"] == "MARKS_RANGE_VALID" and c["passed"] for c in val["checks"])
    assert any(c["code"] == "PERCENTAGE_MATCH" and c["passed"] for c in val["checks"])
    assert not val["missing_fields"]


def test_student_marksheet_marks_overflow_flagged():
    """Marks obtained > Total marks must be flagged as arithmetic error."""
    text = """
    Candidate Name: Fake Student
    Roll No: 12345
    Institution: Test College
    Marks Obtained: 550
    Total Marks: 500
    Percentage: 110%
    """
    info = extract_student_information(text)
    val = validate_student_information(info)
    assert val["is_valid"] is False
    overflow = [c for c in val["checks"] if c["code"] == "MARKS_OVERFLOW"]
    assert len(overflow) == 1
    assert overflow[0]["severity"] == "high"


def test_student_marksheet_percentage_mismatch_flagged():
    """Stated percentage not matching obtained/total marks ratio must be flagged."""
    text = """
    Candidate Name: Inconsistent Student
    Roll No: 12345
    Institution: Test College
    Marks Obtained: 400
    Total Marks: 500
    Percentage: 95%
    """
    info = extract_student_information(text)
    assert info["marks_obtained"] == 400.0
    assert info["total_marks"] == 500.0
    assert info["percentage"] == 95.0  # 400/500 is 80%, not 95%

    val = validate_student_information(info)
    assert val["is_valid"] is False
    mismatch = [c for c in val["checks"] if c["code"] == "PERCENTAGE_MISMATCH"]
    assert len(mismatch) == 1
    assert mismatch[0]["severity"] == "high"


def test_corrupted_and_empty_pdf_handling():
    """Graceful error handling for corrupted and empty documents."""
    with pytest.raises(UnsupportedDocument):
        read_document_content("corrupted.pdf", b"NOT_A_REAL_PDF_DATA")

    with pytest.raises(UnsupportedDocument):
        read_document_content("empty.pdf", b"")


def test_api_documents_ocr_status():
    """Test API endpoint for OCR status."""
    res = client.get("/api/documents/ocr/status")
    assert res.status_code == 200
    data = res.json()
    assert data["available"] is True


def test_api_documents_check_with_student_marksheet():
    """Test POST /api/documents/check with student marksheet."""
    marksheet_content = """
    Candidate Name: Priya Joshi
    Roll No: 7721
    Institution: Mumbai University
    Examination: B.Sc IT
    Marks Obtained: 450
    Total Marks: 500
    Percentage: 90%
    """
    pdf_bytes = create_digital_pdf(marksheet_content)

    response = client.post(
        "/api/documents/check",
        files=[("files", ("marksheet.pdf", pdf_bytes, "application/pdf"))],
        data={
            "doc_types": '["student_marksheet"]',
            "facts": "{}",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    doc = data["documents"][0]
    assert doc["student_info"]["student_name"] == "Priya Joshi"
    assert doc["student_info"]["marks_obtained"] == 450.0
    assert doc["validation"]["is_valid"] is True
