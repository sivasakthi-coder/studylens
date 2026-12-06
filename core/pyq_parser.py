"""Previous-year question paper text -> list of questions with marks.

Handles the usual university layout:
    PART A (10 x 2 = 20 Marks)
    1. Define pipelining.
    ...
    PART B (5 x 13 = 65 Marks)
    11. (a) Explain ... OR (b) Discuss ...
Marks come from the PART header. If something is not found we keep None (shown as "Not detected").
"""
import re

PART_ONLY_RE = re.compile(r"^\s*PART\s*[-–:]?\s*([A-E])\b", re.IGNORECASE)
MARKS_RE = re.compile(r"\(?\s*(\d+)\s*[x×*X]\s*(\d+)\s*=\s*(\d+)")
QSTART_RE = re.compile(r"^\s*(?:Q\.?\s*)?(\d{1,2})\s*[.)](?!\d)\s*(.*)$", re.IGNORECASE)
OR_LINE_RE = re.compile(r"^[-–—\s]*OR[-–—\s]*$")
ALT_RE = re.compile(r"\(\s*([a-c])\s*\)\s*", re.IGNORECASE)
TAG_RE = re.compile(r"\b(?:CO|BTL|K|L)\s?-?\s?[1-6]\b")  # CO1, K2, BTL-3 columns
TRAIL_MARKS_RE = re.compile(r"[(\[]\s*(\d{1,2})\s*[)\]]\s*$")
YEAR_RE = re.compile(
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s/.,\-]*(20\d{2})", re.IGNORECASE
)


def detect_year(text):
    match = YEAR_RE.search(text[:2000])
    return match.group(1) if match else None


def _clean_line(raw):
    return re.sub(r"\s+", " ", raw).strip()


def _split_alternatives(text):
    """'(a) X OR (b) Y' -> ['X', 'Y'].  Normal questions are returned as a single item."""
    matches = list(ALT_RE.finditer(text))
    if len(matches) >= 2 and matches[0].start() < 10:
        parts = ALT_RE.split(text)
        return [p for p in parts[2::2] if p.strip()]
    return [text]


def _finish(text, block_marks):
    text = re.sub(r"\s+OR\s*$", "", text.strip())
    text = TAG_RE.sub("", text)
    text = re.sub(r"\s+", " ", text).strip()
    marks = block_marks
    trailing = TRAIL_MARKS_RE.search(text)
    if trailing:
        if marks is None:
            marks = int(trailing.group(1))
        text = text[: trailing.start()].strip()
    return text, marks


def parse_pyq(text, year_hint=None):
    """Return {"year": str, "questions": [{"text", "marks", "part"}, ...]}."""
    year = year_hint or detect_year(text) or "Unknown"
    blocks = []
    current = None
    marks = None
    part = None
    awaiting_marks = False

    for raw in text.splitlines():
        line = _clean_line(raw)
        if not line:
            continue

        part_match = PART_ONLY_RE.match(line)
        if part_match:
            part = part_match.group(1).upper()
            marks_match = MARKS_RE.search(line)
            marks = int(marks_match.group(2)) if marks_match else None
            awaiting_marks = marks_match is None
            current = None
            continue

        if awaiting_marks:
            marks_match = MARKS_RE.search(line)
            if marks_match:
                marks = int(marks_match.group(2))
                awaiting_marks = False
                continue

        q_match = QSTART_RE.match(line)
        if q_match and 1 <= int(q_match.group(1)) <= 30:
            current = {"lines": [q_match.group(2)], "marks": marks, "part": part}
            blocks.append(current)
            awaiting_marks = False
            continue

        if OR_LINE_RE.match(line):
            continue
        if current is not None:
            current["lines"].append(line)

    questions = []
    for block in blocks:
        joined = " ".join(block["lines"])
        for alt in _split_alternatives(joined):
            clean_text, q_marks = _finish(alt, block["marks"])
            if len(clean_text) >= 12:
                questions.append({"text": clean_text, "marks": q_marks, "part": block["part"]})
    return {"year": year, "questions": questions}