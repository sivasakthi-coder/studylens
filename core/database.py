"""SQLite storage. Everything the app saves (topics, questions, lectures) lives here."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from core.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS subjects(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS topics(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL,
    unit TEXT,
    topic TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS questions(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL,
    paper TEXT,
    year TEXT,
    marks INTEGER,
    part TEXT,
    text TEXT NOT NULL,
    topic_id INTEGER,
    score REAL,
    manual INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS lectures(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL,
    video_id TEXT,
    url TEXT,
    language TEXT,
    source TEXT,
    sections_json TEXT,
    segments_json TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS materials(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL,
    name TEXT,
    kind TEXT,
    chunks INTEGER,
    created_at TEXT
);
"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)


def _rows(cursor):
    return [dict(r) for r in cursor.fetchall()]


# ---------------- subjects ----------------
def add_subject(name):
    with get_conn() as conn:
        conn.execute("INSERT OR IGNORE INTO subjects(name) VALUES (?)", (name,))
        row = conn.execute("SELECT id FROM subjects WHERE name=?", (name,)).fetchone()
        return row["id"]


def list_subjects():
    with get_conn() as conn:
        return _rows(conn.execute("SELECT * FROM subjects ORDER BY name"))


# ---------------- topics ----------------
def get_topics(subject_id):
    with get_conn() as conn:
        return _rows(
            conn.execute("SELECT * FROM topics WHERE subject_id=? ORDER BY id", (subject_id,))
        )


def save_topics(subject_id, rows):
    """Replace all topics of a subject. Question mappings are reset (topic ids change)."""
    with get_conn() as conn:
        conn.execute("DELETE FROM topics WHERE subject_id=?", (subject_id,))
        conn.execute(
            "UPDATE questions SET topic_id=NULL, score=NULL, manual=0 WHERE subject_id=?",
            (subject_id,),
        )
        for r in rows:
            topic = str(r.get("topic", "")).strip()
            if topic:
                conn.execute(
                    "INSERT INTO topics(subject_id, unit, topic) VALUES (?,?,?)",
                    (subject_id, str(r.get("unit", "")).strip(), topic),
                )


# ---------------- questions ----------------
def add_questions(subject_id, paper, year, rows):
    with get_conn() as conn:
        for r in rows:
            conn.execute(
                "INSERT INTO questions(subject_id, paper, year, marks, part, text) VALUES (?,?,?,?,?,?)",
                (subject_id, paper, year, r.get("marks"), r.get("part"), r["text"]),
            )


def delete_paper(subject_id, paper):
    with get_conn() as conn:
        conn.execute("DELETE FROM questions WHERE subject_id=? AND paper=?", (subject_id, paper))


def list_papers(subject_id):
    with get_conn() as conn:
        return _rows(
            conn.execute(
                "SELECT paper, MAX(year) AS year, COUNT(*) AS questions FROM questions "
                "WHERE subject_id=? GROUP BY paper ORDER BY paper",
                (subject_id,),
            )
        )


def get_questions(subject_id, paper=None):
    with get_conn() as conn:
        if paper:
            cur = conn.execute(
                "SELECT * FROM questions WHERE subject_id=? AND paper=? ORDER BY id",
                (subject_id, paper),
            )
        else:
            cur = conn.execute("SELECT * FROM questions WHERE subject_id=? ORDER BY id", (subject_id,))
        return _rows(cur)


def get_questions_joined(subject_id):
    """Questions together with their mapped topic (topic columns are NULL if unmapped)."""
    with get_conn() as conn:
        return _rows(
            conn.execute(
                "SELECT q.id, q.paper, q.year, q.marks, q.part, q.text, q.topic_id, q.score, "
                "q.manual, t.unit, t.topic FROM questions q "
                "LEFT JOIN topics t ON q.topic_id = t.id WHERE q.subject_id=? ORDER BY q.id",
                (subject_id,),
            )
        )


def update_question(qid, text, marks, year):
    with get_conn() as conn:
        conn.execute(
            "UPDATE questions SET text=?, marks=?, year=? WHERE id=?", (text, marks, year, qid)
        )


def delete_question(qid):
    with get_conn() as conn:
        conn.execute("DELETE FROM questions WHERE id=?", (qid,))


def set_question_topic(qid, topic_id, score, manual):
    with get_conn() as conn:
        conn.execute(
            "UPDATE questions SET topic_id=?, score=?, manual=? WHERE id=?",
            (topic_id, score, manual, qid),
        )


# ---------------- lectures ----------------
def save_lecture(subject_id, video_id, url, language, source, sections, segments):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO lectures(subject_id, video_id, url, language, source, sections_json, "
            "segments_json, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (
                subject_id,
                video_id,
                url,
                language,
                source,
                json.dumps(sections, ensure_ascii=False),
                json.dumps(segments, ensure_ascii=False),
                datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )
        return cur.lastrowid


def _lecture_row(r):
    r["sections"] = json.loads(r.pop("sections_json") or "[]")
    r["segments"] = json.loads(r.pop("segments_json") or "[]")
    return r


def list_lectures(subject_id):
    with get_conn() as conn:
        rows = _rows(
            conn.execute("SELECT * FROM lectures WHERE subject_id=? ORDER BY id DESC", (subject_id,))
        )
    return [_lecture_row(r) for r in rows]


def delete_lecture(lecture_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM lectures WHERE id=?", (lecture_id,))


# ---------------- materials (notes PDFs indexed for the doubt solver) ----------------
def add_material(subject_id, name, kind, chunks):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO materials(subject_id, name, kind, chunks, created_at) VALUES (?,?,?,?,?)",
            (subject_id, name, kind, chunks, datetime.now().strftime("%Y-%m-%d %H:%M")),
        )


def list_materials(subject_id):
    with get_conn() as conn:
        return _rows(
            conn.execute("SELECT * FROM materials WHERE subject_id=? ORDER BY id DESC", (subject_id,))
        )


init_db()