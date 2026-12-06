"""StudyLens - home page. Run with:  streamlit run app.py"""
import streamlit as st

from core import config
from core import database as db
from core.ui_helpers import setup_page, subject_selector

setup_page("Home", "🔍")
st.title("🔍 StudyLens")
st.caption("Focus on what matters in your syllabus.")

subject = subject_selector()
if not subject:
    st.info("👈 Start by adding your first subject in the sidebar (example: Computer System and Architecture).")
    st.stop()

sid = subject["id"]
topics = db.get_topics(sid)
questions = db.get_questions(sid)
papers = db.list_papers(sid)
lectures = db.list_lectures(sid)

st.subheader(f"Setup checklist for: {subject['name']}")
st.write(f"{'✅' if topics else '⬜'} Syllabus topics saved: **{len(topics)}**  → page *1 Syllabus PYQ*")
st.write(f"{'✅' if papers else '⬜'} Question papers uploaded: **{len(papers)}** ({len(questions)} questions)")
st.write(f"{'✅' if lectures else '⬜'} YouTube lectures converted: **{len(lectures)}**  → page *2 YouTube Notes*")
st.write(f"{'✅' if config.GROQ_API_KEY else '⬜'} Groq API key in .env (needed for notes, doubts, answers)")

st.markdown(
    """
**How to use**
1. **Syllabus PYQ**: upload syllabus + old question papers, check the mapping, see the most important topics.
2. **YouTube Notes**: paste a lecture link, get notes with clickable timestamps.
3. **Doubt Solver**: ask doubts, answers come only from your syllabus, notes and lectures.
4. **Exam Answers**: 2-mark / 14-mark answers, simple explanation, quiz, PDF export.
5. **Dashboard**: everything at a glance.
"""
)