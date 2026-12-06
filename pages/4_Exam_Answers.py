"""Phase 5: 2-mark / 14-mark answers, simple explanation, quiz and PDF export."""
import pandas as pd
import streamlit as st

from core import database as db
from core.answer_generator import generate_answer
from core.importance import find_repeated_questions, topic_frequency
from core.llm_client import LLMError
from core.pdf_export import answers_to_pdf
from core.quiz_generator import generate_quiz
from core.ui_helpers import render_sources, setup_page, subject_selector

setup_page("Exam Answers", "📝")
st.title("📝 Exam-Ready Answers")

subject = subject_selector()
if not subject:
    st.info("👈 Add a subject in the sidebar first.")
    st.stop()
sid = subject["id"]
topics = db.get_topics(sid)

# ---------------------------------------------------------------- choose what to study
mode = st.radio(
    "What do you want to study?",
    ["A syllabus topic", "A repeated question from old papers", "My own question"],
    horizontal=True,
)
query = ""
if mode == "A syllabus topic":
    if not topics:
        st.info("Save syllabus topics on page 1 first.")
    else:
        df = pd.DataFrame(db.get_questions_joined(sid))
        ordered = list(topics)
        if not df.empty:  # most important topics first
            freq = topic_frequency(df)
            if not freq.empty:
                rank = {(r["unit"], r["topic"]): int(r["rank"]) for _, r in freq.iterrows()}
                ordered.sort(key=lambda t: rank.get((t["unit"], t["topic"]), 10**6))
        pick = st.selectbox(
            "Topic (most repeated in old papers first)", ordered, format_func=lambda t: f"{t['unit']} | {t['topic']}"
        )
        query = pick["topic"]
elif mode == "A repeated question from old papers":
    df = pd.DataFrame(db.get_questions_joined(sid))
    if df.empty:
        st.info("Upload question papers on page 1 first.")
    else:
        if st.button("Find repeated questions"):
            with st.spinner("Comparing questions..."):
                st.session_state[f"rep_{sid}"] = find_repeated_questions(df)
        repeated = st.session_state.get(f"rep_{sid}")
        if repeated is not None and not repeated.empty:
            idx = st.selectbox(
                "Question",
                list(range(len(repeated))),
                format_func=lambda i: f"({repeated.loc[i, 'times']}x) {repeated.loc[i, 'question'][:90]}",
            )
            query = repeated.loc[idx, "question"]
        elif repeated is not None:
            st.info("No question repeated in 2 or more papers.")
else:
    query = st.text_input("Type the question or topic")

lang_label = st.radio("Answer language", ["English", "Tamil", "Both (English + Tamil)"], horizontal=True)
language = "Both" if lang_label.startswith("Both") else lang_label

tab_ans, tab_quiz = st.tabs(["✍️ Answers", "🧠 Quiz"])

# ---------------------------------------------------------------- answers
with tab_ans:
    store_key = f"answers_{sid}"
    labels = {"2mark": "2-mark answer", "14mark": "14-mark answer", "simple": "Simple explanation"}
    cols = st.columns(3)
    for col, kind in zip(cols, labels):
        if col.button(f"Generate: {labels[kind]}", key=f"gen_{kind}"):
            if not query.strip():
                st.warning("Choose or type a question first.")
            else:
                with st.spinner("Writing the answer..."):
                    try:
                        result = generate_answer(sid, query, kind, language)
                        state = st.session_state.setdefault(store_key, {"query": query, "results": {}})
                        if state["query"] != query:
                            state = st.session_state[store_key] = {"query": query, "results": {}}
                        state["results"][kind] = result
                    except LLMError as error:
                        st.error(str(error))

    state = st.session_state.get(store_key)
    if state and state["results"]:
        st.subheader(state["query"])
        pdf_sections = []
        for kind, result in state["results"].items():
            st.markdown(f"#### {labels[kind]}")
            st.markdown(result["text"])
            render_sources(result["sources"])
            pdf_sections.append((labels[kind], result["text"]))
        try:
            pdf_bytes = answers_to_pdf(f"{subject['name']}: {state['query'][:80]}", pdf_sections)
            st.download_button("⬇️ Download as PDF", pdf_bytes, "studylens_answers.pdf", "application/pdf")
        except Exception as error:
            st.warning(f"PDF export failed ({error}).")
        md = "\n\n".join(f"## {h}\n\n{t}" for h, t in pdf_sections)
        st.download_button("⬇️ Download as Markdown (works for Tamil)", md, "studylens_answers.md")

# ---------------------------------------------------------------- quiz
with tab_quiz:
    n = st.slider("Number of questions", 3, 10, 5)
    if st.button("🧠 Generate quiz"):
        if not query.strip():
            st.warning("Choose or type a topic first.")
        else:
            with st.spinner("Creating questions..."):
                try:
                    quiz = generate_quiz(sid, query, n, language)
                    st.session_state[f"quiz_{sid}"] = {"topic": query, **quiz, "checked": False}
                except LLMError as error:
                    st.error(str(error))

    quiz = st.session_state.get(f"quiz_{sid}")
    if quiz:
        if not quiz["questions"]:
            st.error("The AI did not return a usable quiz. Please try again.")
        else:
            if quiz["banner"]:
                st.warning(quiz["banner"])
            st.subheader(f"Quiz: {quiz['topic']}")
            for i, q in enumerate(quiz["questions"]):
                st.radio(f"{i + 1}. {q['question']}", q["options"], index=None, key=f"quiz_{sid}_{i}")
            if st.button("✅ Check answers"):
                quiz["checked"] = True
            if quiz["checked"]:
                score = 0
                for i, q in enumerate(quiz["questions"]):
                    chosen = st.session_state.get(f"quiz_{sid}_{i}")
                    correct = q["options"][int(q["answer_index"])]
                    if chosen == correct:
                        score += 1
                        st.success(f"{i + 1}. Correct ✔  {q.get('explanation', '')}")
                    else:
                        st.error(f"{i + 1}. Correct answer: **{correct}**. {q.get('explanation', '')}")
                st.metric("Score", f"{score} / {len(quiz['questions'])}")