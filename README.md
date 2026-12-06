# 🔍 StudyLens

AI-powered, syllabus-aligned exam preparation assistant. Focus on what matters in your syllabus.

[![Live Demo](https://img.shields.io/badge/Live-Demo-success)](https://studylens-ted11.streamlit.app/)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)

> First load may take a minute (free hosting wakes up from sleep).

## 📌 Problem

Students waste hours watching long lectures and guessing which topics matter for exams. StudyLens analyses the syllabus and previous year papers so you study what is actually asked.

## ✨ Features

- **Syllabus + PYQ analyzer:** upload syllabus and old papers, get the most repeated topics and questions (ranking uses real repeat frequency, never AI guesses)
- **YouTube lecture to notes:** notes with clickable timestamps, mapped to syllabus topics
- **Tamil lecture support:** Whisper audio transcription when captions are missing
- **Doubt solver (RAG):** answers only from your syllabus, notes and lectures, with sources. Says "not found" instead of guessing
- **Exam answers:** 2-mark, 14-mark, simple explanation, quiz, PDF export

## 📸 Screenshots

| Important topics                                             | Doubt solver                                         | Dashboard                                      |
| ------------------------------------------------------------ | ---------------------------------------------------- | ---------------------------------------------- |
| ![Important topics](assets/screenshots/important_topics.png) | ![Doubt solver](assets/screenshots/doubt_solver.png) | ![Dashboard](assets/screenshots/dashboard.png) |

## 🧰 Tech Stack

Python, Streamlit, Groq LLM, ChromaDB, Whisper, sentence embeddings, pytest

## 🏗️ Architecture

```
Syllabus PDF ──► parser ──► topics ─┐
PYQ PDFs ─────► parser ──► questions ─► embeddings ─► topic mapping ─► frequency ranking
                                      │
YouTube link ─► captions / Whisper ─► LLM notes ─► mapped to topics + timestamps
                                      │
Notes PDFs ───────────────────────────┴─► ChromaDB ─► retrieve ─► Groq LLM ─► answer + sources
```

## ⚙️ Run Locally

```
git clone https://github.com/sivasakthi-coder/studylens.git
cd studylens
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
streamlit run app.py
```

Put your free Groq key in `.env` (get it from https://console.groq.com → API Keys).
Optional: install ffmpeg (helps Whisper with long lectures). Tamil PDF export needs `assets/fonts/NotoSansTamil-Regular.ttf`.

## 🧪 Run Tests

```
pytest
```

## ⚠️ Known Limits

- Scanned (photo) PDFs are not supported yet (no OCR)
- Auto captions and Tamil transcription can contain mistakes
- Free Groq tier has rate limits
- Question parsing is rule-based. Use the edit table to fix any wrongly split question

## 🔮 Future Scope

- OCR support for scanned papers
- Flashcards and spaced-repetition revision
- Study planner based on exam date

## 👤 Author

**Sivasakthi Thangaraj** · [LinkedIn](https://www.linkedin.com/in/sivasakthi-thangaraj-4a3675381/) · [GitHub](https://github.com/sivasakthi-coder)
