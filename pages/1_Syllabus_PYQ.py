"""Phase 1: syllabus + previous-year papers -> most important topics."""
import re

import pandas as pd
import plotly.express as px
import streamlit as st

from core import database as db
from core.importance import data_quality, find_repeated_questions, topic_frequency
from core.pdf_reader import read_pdf, save_upload
from core.pyq_parser import parse_pyq
from core.syllabus_parser import parse_syllabus
from core.topic_mapper import best_topics, topic_label
from core.ui_helpers import setup_page, subject_selector

setup_page("Syllabus & PYQ", "📘")
st.title("📘 Syllabus + PYQ Analyzer")

subject = subject_selector()
if not subject:
    st.info("👈 Add a subject in the sidebar first.")
    st.stop()
sid = subject["id"]

tab1, tab2, tab3, tab4 = st.tabs(
    ["1️⃣ Syllabus", "2️⃣ Question papers", "3️⃣ Map questions", "4️⃣ Important topics"]
)

# ------------------------------------------------------------------ 1. syllabus
with tab1:
    st.write("Upload the syllabus PDF. StudyLens splits it into **Unit → Topics**. You can edit everything.")
    syl_file = st.file_uploader("Syllabus PDF", type=["pdf"], key="syl_pdf")
    if syl_file and st.button("📖 Read syllabus"):
        path = save_upload(syl_file, "syllabus")
        info = read_pdf(path)
        if info["scanned"]:
            st.error("This PDF looks scanned (no selectable text). OCR is not added yet. Use a text PDF.")
        else:
            rows = parse_syllabus(info["text"])
            st.session_state[f"draft_{sid}"] = pd.DataFrame(rows, columns=["unit", "topic"])
            st.success(f"Found {len(rows)} topics. Please check and correct them below.")

    draft = st.session_state.get(f"draft_{sid}")
    if draft is None:
        saved = db.get_topics(sid)
        draft = pd.DataFrame([{"unit": t["unit"], "topic": t["topic"]} for t in saved], columns=["unit", "topic"])

    edited = st.data_editor(draft, num_rows="dynamic", key=f"topic_editor_{sid}")
    st.caption("Add, delete or fix rows. Each topic should be short (a few words).")
    if st.button("💾 Save topics"):
        db.save_topics(sid, edited.to_dict("records"))
        st.session_state.pop(f"draft_{sid}", None)
        st.success("Topics saved. Question mapping was reset, so run the mapping again (tab 3).")

# ------------------------------------------------------------------ 2. papers
with tab2:
    st.write("Upload one or more previous-year papers (PDF). Add the year for each file.")
    pyq_files = st.file_uploader("PYQ PDFs", type=["pdf"], accept_multiple_files=True, key="pyq_pdfs")
    years = {}
    for f in pyq_files or []:
        guess = re.search(r"(20\d{2})", f.name)
        years[f.name] = st.text_input(
            f"Year for {f.name}", value=guess.group(1) if guess else "", key=f"year_{f.name}"
        )
    if pyq_files and st.button("📥 Read papers and save questions"):
        for f in pyq_files:
            path = save_upload(f, "pyq")
            info = read_pdf(path)
            if info["scanned"]:
                st.error(f"{f.name}: looks scanned (no selectable text). Skipped.")
                continue
            parsed = parse_pyq(info["text"], year_hint=years.get(f.name, "").strip() or None)
            if not parsed["questions"]:
                st.warning(f"{f.name}: no questions detected. Try another PDF.")
                continue
            db.delete_paper(sid, path.name)
            db.add_questions(sid, path.name, parsed["year"], parsed["questions"])
            st.success(f"{f.name}: {len(parsed['questions'])} questions saved (year {parsed['year']}).")

    papers = db.list_papers(sid)
    if papers:
        st.markdown("**Saved papers**")
        st.dataframe(pd.DataFrame(papers))
        chosen_paper = st.selectbox("Check / fix a paper", [p["paper"] for p in papers])
        qs = db.get_questions(sid, chosen_paper)
        qdf = pd.DataFrame(
            [{"id": q["id"], "year": q["year"], "marks": q["marks"], "text": q["text"], "delete": False} for q in qs]
        )
        st.caption("Wrong question? Edit the text/marks, or tick delete. Marks empty = not detected.")
        fixed = st.data_editor(qdf, key=f"qeditor_{chosen_paper}", column_config={"id": None}, disabled=["id"])
        c1, c2 = st.columns(2)
        if c1.button("💾 Save changes to this paper"):
            for row in fixed.to_dict("records"):
                if row["delete"]:
                    db.delete_question(int(row["id"]))
                else:
                    marks = None if pd.isna(row["marks"]) else int(row["marks"])
                    db.update_question(int(row["id"]), row["text"], marks, row["year"])
            st.success("Saved.")
            st.rerun()
        if c2.button("🗑️ Delete the whole paper"):
            db.delete_paper(sid, chosen_paper)
            st.rerun()

# ------------------------------------------------------------------ 3. mapping
with tab3:
    topics = db.get_topics(sid)
    questions = db.get_questions(sid)
    if not topics or not questions:
        st.info("Save syllabus topics (tab 1) and question papers (tab 2) first.")
    else:
        min_score = st.slider("Minimum match score (lower = map more questions)", 0.0, 0.6, 0.25, 0.05)
        st.caption("First run downloads the language model (~470 MB) and can take a few minutes.")
        if st.button("🤖 Map all questions to topics"):
            with st.spinner("Matching questions to topics..."):
                to_map = [q for q in questions if not q["manual"]]
                results = best_topics([q["text"] for q in to_map], topics, min_score)
                for q, r in zip(to_map, results):
                    db.set_question_topic(q["id"], r["topic"]["id"] if r["topic"] else None, r["score"], 0)
            st.success(f"Mapped {len(to_map)} questions. Your manual corrections were kept.")

        joined = db.get_questions_joined(sid)
        labels = {t["id"]: topic_label(t) for t in topics}
        none_label = "— not matched —"
        options = [none_label] + list(labels.values())
        label_to_id = {v: k for k, v in labels.items()}
        only_low = st.checkbox("Show only weak matches (score below 0.40 or not matched)")
        rows = []
        for q in joined:
            score = q["score"] if q["score"] is not None else 0.0
            if only_low and q["topic_id"] is not None and score >= 0.40:
                continue
            rows.append(
                {
                    "id": q["id"],
                    "question": q["text"],
                    "score": round(score, 2),
                    "topic": labels.get(q["topic_id"], none_label),
                }
            )
        if rows:
            map_df = pd.DataFrame(rows)
            edited_map = st.data_editor(
                map_df,
                key="map_editor",
                column_config={
                    "id": None,
                    "topic": st.column_config.SelectboxColumn("Topic", options=options, width="large"),
                },
                disabled=["id", "question", "score"],
            )
            if st.button("💾 Save my corrections"):
                changed = 0
                for old, new in zip(map_df.to_dict("records"), edited_map.to_dict("records")):
                    if old["topic"] != new["topic"]:
                        db.set_question_topic(int(new["id"]), label_to_id.get(new["topic"]), 1.0, 1)
                        changed += 1
                st.success(f"{changed} correction(s) saved.")
        else:
            st.info("Nothing to show.")

# ------------------------------------------------------------------ 4. importance
with tab4:
    joined = db.get_questions_joined(sid)
    df = pd.DataFrame(joined)
    if df.empty:
        st.info("Upload question papers first.")
    else:
        for warning in data_quality(df):
            st.warning(warning)
        freq = topic_frequency(df)
        if freq.empty:
            st.info("No mapped questions yet. Run the mapping in tab 3.")
        else:
            st.caption("Ranking = in how many different papers a topic appeared (then question count, then marks).")
            top = freq.head(15)
            fig = px.bar(
                top.sort_values("papers"),
                x="papers",
                y="topic",
                color="unit",
                orientation="h",
                hover_data=["questions", "years", "total_marks"],
                title="Most repeated topics (number of papers)",
            )
            st.plotly_chart(fig)

            st.subheader("Unit-wise important topics")
            for unit, group in freq.groupby("unit", sort=False):
                with st.expander(unit, expanded=False):
                    st.dataframe(group.drop(columns=["unit"]).reset_index(drop=True))
            st.download_button(
                "⬇️ Download topic ranking (CSV)", freq.to_csv(index=False).encode("utf-8-sig"), "important_topics.csv"
            )

        st.subheader("🔁 Questions repeated across papers")
        threshold = st.slider("Similarity to treat two questions as the same", 0.6, 0.95, 0.80, 0.05)
        if st.button("Find repeated questions"):
            with st.spinner("Comparing questions..."):
                st.session_state[f"repeat_{sid}"] = find_repeated_questions(df, threshold)
        repeated = st.session_state.get(f"repeat_{sid}")
        if repeated is not None:
            if repeated.empty:
                st.info("No question repeated in 2 or more papers (with this similarity).")
            else:
                st.dataframe(repeated)
                st.download_button(
                    "⬇️ Download repeated questions (CSV)",
                    repeated.to_csv(index=False).encode("utf-8-sig"),
                    "repeated_questions.csv",
                )