"""Syllabus text -> list of {"unit": ..., "topic": ...} rows.

Works for the common college format:
    UNIT I   INTRODUCTION   9
    Topic one; topic two; topic three. ...
The user can always correct the result in the UI, so the parser only has to be "good enough".
"""
import re

UNIT_RE = re.compile(r"^\s*UNIT\s*[-–:.]?\s*([IVXLC]+|\d+)\b[\s\-–:.]*(.*)$", re.IGNORECASE)
STOP_RE = re.compile(
    r"^\s*(TOTAL\b|TEXT\s*BOOKS?|REFERENCES?|COURSE\s+OUTCOMES?|SUGGESTED|WEB\s+RESOURCES|"
    r"LIST\s+OF\s+EXPERIMENTS)",
    re.IGNORECASE,
)
SPLIT_RE = re.compile(r"[.;•●▪◦]\s+|[.;•●▪◦]$")


def _clean_topic(text):
    text = re.sub(r"^[\s\-–•●▪◦\d.)(]+", "", text)  # leading bullets / numbering
    return text.strip(" \t,:-–")


def _split_long(part):
    """Very long pieces are split on commas so topics stay small enough to map well."""
    if len(part) <= 100:
        return [part]
    pieces = [p.strip() for p in re.split(r",\s+", part) if p.strip()]
    merged = []
    for piece in pieces:
        if merged and len(piece) < 15:
            merged[-1] += ", " + piece
        else:
            merged.append(piece)
    return merged


def _topics_from_lines(lines):
    text = re.sub(r"\s+", " ", " ".join(lines))
    topics = []
    for part in SPLIT_RE.split(text):
        for piece in _split_long(part):
            cleaned = _clean_topic(piece)
            if len(cleaned) >= 4:
                topics.append(cleaned)
    return topics


def parse_syllabus(text):
    units = []
    current = None
    stopped = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        match = UNIT_RE.match(line)
        if match:
            stopped = False
            title = re.sub(
                r"\s*\(?\d+\)?\s*(periods?|hours?|hrs?)?\s*$", "", match.group(2), flags=re.IGNORECASE
            ).strip()
            label = f"Unit {match.group(1).upper()}" + (f" - {title}" if title else "")
            current = {"unit": label, "lines": []}
            units.append(current)
            continue
        if STOP_RE.match(line):
            stopped = True
            continue
        if current is not None and not stopped:
            current["lines"].append(line)

    if not units:  # no "UNIT" headings found: put everything into one unit
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        units = [{"unit": "Unit 1", "lines": lines}]

    rows = []
    for unit in units:
        seen = set()
        for topic in _topics_from_lines(unit["lines"]):
            key = topic.lower()
            if key not in seen:
                seen.add(key)
                rows.append({"unit": unit["unit"], "topic": topic})
    return rows