"""
REDACTION -- runs BEFORE any text is sent to the AI.

Rule-based masking (regular expressions, no AI): IDs, phone numbers, emails,
bank details and names introduced by common cues are replaced by placeholders
such as [PAN_1]. The original values are never logged or stored by this module.

Honest limitation: pattern matching cannot catch every name or address (e.g. a
name written without a cue). The evaluation measures the leak rate on planted
fake IDs, and the report states it.
"""
import re
from dataclasses import dataclass, field

# Order matters: more specific patterns first (a GSTIN contains a PAN; an account number
# after an 'account' cue is labelled ACCOUNT before the Aadhaar pattern can claim it).
PATTERNS: list[tuple[str, re.Pattern]] = [
    ("GSTIN", re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b")),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),
    ("ACCOUNT", re.compile(r"\b(?i:bank\s+account|account|acct|a/c)\.?\s*(?i:no\.?|number|num)?\s*[:#-]?\s*(?P<v>\d{9,18})\b")),
    ("AADHAAR", re.compile(r"\b[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}\b")),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("PHONE", re.compile(r"(?:\+91[\s-]?|\b0)?\b[6-9]\d{4}[\s-]?\d{5}\b")),
    ("IFSC", re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")),
    # Bank account numbers. A bare 9-12 digit number is NOT masked on its own: it is
    # more often an amount ("turnover Rs 150000000") and masking it breaks extraction.
    # So 9-18 digits are masked only after a bank cue ("account", "a/c", "acct"), and
    # bare numbers only when 13-18 digits long (too long to be a rupee amount).
    # Only the named group `v` is replaced, so the cue word stays readable.
    ("ACCOUNT", re.compile(r"(?<![\d.,])\b(?P<v>\d{13,18})\b")),
]
# The cue words are case-insensitive; the NAME itself must be Capitalised words
# (case-sensitive), optionally with one middle initial like "R.".
NAME_CUE = re.compile(
    r"\b(?i:my name is|i am|i'm|name\s*:|proprietor\s*:|owner\s*:|mr\.?|mrs\.?|ms\.?|shri|smt\.?|dr\.?)\s+"
    r"([A-Z][a-z]+(?:\s+[A-Z]\.)?(?:\s+[A-Z][a-z]+){0,2})\b")


@dataclass
class Redaction:
    text: str
    items: list[dict] = field(default_factory=list)     # [{type, placeholder}] -- no original values

    @property
    def counts(self) -> dict:
        c = {}
        for i in self.items:
            c[i["type"]] = c.get(i["type"], 0) + 1
        return c


def redact(text: str) -> Redaction:
    items, counters = [], {}

    def placeholder(kind: str) -> str:
        counters[kind] = counters.get(kind, 0) + 1
        ph = f"[{kind}_{counters[kind]}]"
        items.append({"type": kind, "placeholder": ph})
        return ph

    def sub(m, kind):
        if "v" in m.re.groupindex:          # replace only the value, keep the cue word
            s0, a, b = m.group(0), m.start("v") - m.start(0), m.end("v") - m.start(0)
            return s0[:a] + placeholder(kind) + s0[b:]
        return placeholder(kind)

    out = text
    for kind, pat in PATTERNS:
        out = pat.sub(lambda m, k=kind: sub(m, k), out)

    def name_sub(m):
        cue = m.group(0)[: m.start(1) - m.start(0)]
        return cue + placeholder("NAME")
    out = NAME_CUE.sub(name_sub, out)
    return Redaction(out, items)
