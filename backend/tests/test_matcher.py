"""Document checker on the bundled sample PDFs (planted mismatch)."""
from datetime import date
from app import config
from app.documents.reader import read_text
from app.documents.matcher import check_documents, extract_fields

S = config.DATA_DIR / "samples"


def load(name, doc_type):
    return {"doc_type": doc_type, "filename": name, "text": read_text(name, (S / name).read_bytes())}


def test_fields_are_extracted_from_pdf():
    f = extract_fields(load("rent_agreement_sample.pdf", "premises_proof")["text"])
    assert "Sneha" in f["name"] and "411038" in f["address"] and f["valid_till"] == "31/03/2027"


def test_planted_address_mismatch_is_flagged():
    docs = [load("rent_agreement_sample.pdf", "premises_proof"), load("electricity_bill_sample.pdf", "address_proof")]
    res = check_documents(docs, ["premises_proof", "address_proof", "photo"], "Pune", today=date(2026, 11, 17))
    kinds = [f["kind"] for f in res["findings"]]
    assert "address_mismatch" in kinds                      # Shop 12 vs Shop 21
    assert "name_mismatch" not in kinds
    assert res["missing"] == ["photo"]


def test_expired_document_is_flagged():
    res = check_documents([load("old_noc_sample.pdf", "owner_noc")], [], "Pune", today=date(2026, 11, 17))
    assert any(f["kind"] == "expired" for f in res["findings"])
