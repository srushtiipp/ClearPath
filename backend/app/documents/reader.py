"""
Reads uploaded documents LOCALLY with PyMuPDF and Tesseract OCR.
Supports:
- Digital PDFs (native selectable text)
- Scanned PDFs (automatic OCR using Tesseract)
- Mixed PDFs (page-by-page digital and OCR routing)
- Plain text (.txt)
- Image files (.png, .jpg, .jpeg)
"""
from .ocr import process_document_ocr, OCRProcessingError


class UnsupportedDocument(Exception):
    pass


def read_document_content(filename: str, data: bytes) -> dict:
    """
    Process document and return structured text, OCR metrics, and page breakdown.
    """
    try:
        return process_document_ocr(filename, data)
    except OCRProcessingError as e:
        raise UnsupportedDocument(str(e))
    except Exception as e:
        raise UnsupportedDocument(f"{filename}: Could not read document ({e}).")


def read_text(filename: str, data: bytes) -> str:
    """
    Extract all readable text from the document (native or OCR).
    Maintains backward compatibility with legacy string interface.
    """
    res = read_document_content(filename, data)
    text = res["text"].strip()
    if not text:
        raise UnsupportedDocument(f"{filename}: No readable text found in document.")
    return text
