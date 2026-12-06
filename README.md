# 🔍 StudyLens

**Focus on what matters in your syllabus.**
An AI-powered, syllabus-aligned exam preparation assistant (Python + Streamlit).

## Features

- **Syllabus + PYQ analyzer**: upload syllabus and old papers, get the most repeated topics and questions (ranking uses real repeat frequency, never AI guesses).
- **YouTube lecture to notes**: notes with clickable timestamps, mapped to syllabus topics.
- **Tamil lecture support**: Whisper audio transcription when captions are missing.
- **Doubt solver (RAG)**: answers only from your syllabus, notes and lectures, with sources. Says "not found" instead of guessing.
- **Exam answers**: 2-mark, 14-mark, simple explanation, quiz, PDF export.

## Architecture

```
 Syllabus PDF ──► parser ──► topics ─┐
 PYQ PDFs ─────► parser ──► questions ─► embeddings ─► topic mapping ─► frequency ranking
                                       │
 YouTube link ─► captions / Whisper ─► LLM notes ─► mapped to topics + timestamps
                                       │
 Notes PDFs ───────────────────────────┴─► ChromaDB ─► retrieve ─► Groq LLM ─► answer + sources
```

## Setup (Windows)

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      (then put your Groq key in .env)
streamlit run app.py
```

Free Groq key: https://console.groq.com → API Keys.
Optional: install **ffmpeg** (helps Whisper with long lectures). Tamil PDF export needs `assets/fonts/NotoSansTamil-Regular.ttf`.

## Run the tests

```
pytest
```

## Accuracy test (fill this after you try it)

| #   | Question | Expected topic | Mapped topic | Correct? |
| --- | -------- | -------------- | ------------ | -------- |
| 1   |          |                |              |          |

Doubt solver test: ask 20 questions (10 inside the syllabus, 10 outside) and note how many were answered correctly / correctly refused.

## Known limits

- Scanned (photo) PDFs are not supported yet (no OCR).
- Auto captions and Tamil transcription can contain mistakes.
- Free Groq tier has rate limits.
- Question parsing is rule-based. Use the edit table to fix any wrongly split question.

## Screenshots

### Important topics

![Important topics](assets/screenshots/important_topics.png)

### Doubt solver

![Doubt solver](assets/screenshots/doubt_solver.png)

### Dashboard

![Dashboard](assets/screenshots/dashboard.png)
