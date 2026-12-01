"""Privacy: planted fake IDs must not reach the AI input."""
from app.privacy.redactor import redact

PLANTED = ["ABCDE1234F", "27ABCDE1234F1Z5", "2345 6789 0123", "9876543210", "sneha.k@example.com",
           "SBIN0001234", "123456789012345"]


def test_planted_ids_are_removed():
    text = ("I am Sneha Kulkarni, PAN ABCDE1234F, GSTIN 27ABCDE1234F1Z5, Aadhaar 2345 6789 0123. "
            "Call 9876543210 or mail sneha.k@example.com. Bank IFSC SBIN0001234, account 123456789012345. "
            "I want to start a home bakery in Pune with turnover around 8 lakh.")
    r = redact(text)
    leaked = [p for p in PLANTED if p in r.text]
    assert leaked == [], leaked
    assert "Sneha" not in r.text and "Kulkarni" not in r.text and "ulkarni" not in r.text
    assert "home bakery in Pune" in r.text and "8 lakh" in r.text      # business facts survive
    assert r.counts["GSTIN"] == 1 and r.counts["PAN"] == 1


def test_lowercase_phrases_not_treated_as_names():
    r = redact("I am planning a bakery. I am Not Sure about turnover.")
    assert "planning a bakery" in r.text


def test_full_name_with_initial_is_removed_whole():
    for text in ["My name is Sneha Kulkarni, PAN ABCDE1234F.", "Proprietor: Rohan S. Patil", "I'm Priya Shah from Pune"]:
        r = redact(text)
        for part in ["Sneha", "Kulkarni", "Rohan", "Patil", "Priya", "Shah"]:
            assert part not in r.text, (text, r.text)
    assert "from Pune" in redact("I'm Priya Shah from Pune").text


def test_amounts_are_not_masked_as_account_numbers():
    for text in ["Turnover Rs 150000000 per year", "Turnover of \u20b9 200000000 per year", "investing 1000000000 in machinery"]:
        r = redact(text)
        assert r.text == text and not r.items, (text, r.text)


def test_account_numbers_after_a_cue_are_masked():
    for text, value in [("Account 123456789012", "123456789012"), ("a/c no: 987654321098", "987654321098"),
                        ("bank account number 12345678901", "12345678901")]:
        r = redact(text)
        assert value not in r.text and "[ACCOUNT_1]" in r.text, (text, r.text)
