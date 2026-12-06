from core.pyq_parser import detect_year, parse_pyq
from core.syllabus_parser import parse_syllabus

SAMPLE_PAPER = """
Reg. No.
B.E. / B.Tech. DEGREE EXAMINATIONS, NOV/DEC 2023
Computer System and Architecture
PART A (10 x 2 = 20 Marks)
Answer ALL questions
1. Define pipelining. CO1 K2
2. What is a cache hit?
PART B (5 x 13 = 65 Marks)
11. (a) Explain the instruction pipeline with a neat diagram.
OR
(b) Discuss the types of hazards in pipelining.
PART C (1 x 15 = 15 Marks)
16. Design a direct mapped cache and explain how a block is found in it.
"""

SAMPLE_SYLLABUS = """
UNIT I  BASIC STRUCTURE OF COMPUTERS  9
Functional units; basic operational concepts; bus structures. Performance metrics.
UNIT II  PIPELINING  9
Pipeline hazards: structural, data and control; branch prediction.
TOTAL: 45 PERIODS
TEXT BOOKS
1. Some Book
"""


def test_year_detected():
    assert detect_year(SAMPLE_PAPER) == "2023"


def test_questions_and_marks():
    result = parse_pyq(SAMPLE_PAPER)
    questions = result["questions"]
    assert result["year"] == "2023"
    assert len(questions) == 5  # 2 + (a) + (b) + 1 from part C
    two_marks = [q for q in questions if q["marks"] == 2]
    thirteen = [q for q in questions if q["marks"] == 13]
    assert len(two_marks) == 2 and len(thirteen) == 2
    assert questions[0]["text"].startswith("Define pipelining")
    assert "CO1" not in questions[0]["text"]  # CO / K tags removed
    assert any(q["marks"] == 15 for q in questions)


def test_year_hint_wins():
    assert parse_pyq(SAMPLE_PAPER, year_hint="2020")["year"] == "2020"


def test_no_questions_returns_empty_not_fake():
    assert parse_pyq("just some random text without numbering")["questions"] == []


def test_syllabus_units_and_topics():
    rows = parse_syllabus(SAMPLE_SYLLABUS)
    units = {r["unit"] for r in rows}
    assert any(u.startswith("Unit I ") for u in units) and any(u.startswith("Unit II ") for u in units)
    topics = [r["topic"].lower() for r in rows]
    assert "functional units" in topics
    assert not any("some book" in t for t in topics)  # text books section ignored