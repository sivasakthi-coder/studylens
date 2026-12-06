"""Phase 4: doubt solver. Answers come only from your syllabus, notes PDFs and lectures."""
import streamlit as st

from core import database as db
from core import vector_store
from core.llm_client import LLMError
from core.pdf_reader import read_pdf, save_upload
from core.rag_engine import answer_question
from core.ui_helpers import render_sources, setup_page, subject_selector

setup_page("Doubt Solver", "💬")
st.title("💬 Syllabus-Aligned Doubt Solver")

subject = subject_selector()
if not subject:
    st.info("👈 Add a subject in the sidebar first.")
    st.stop()
sid = subject["id"]

tab_chat, tab_data = st.tabs(["💬 Ask a doubt", "📥 Add / refresh material"])

with tab_data:
    st.metric("Chunks in the search index", vector_store.count(sid))
    st.write("The solver can answer only from what you add here.")

    c1, c2 = st.columns(2)
    if c1.button("Index syllabus topics"):
        topics = db.get_topics(sid)
        if not topics:
            st.warning("Save syllabus topics on page 1 first.")
        else:
            with st.spinner("Indexing..."):
                n = vector_store.index_syllabus(sid, topics)
            st.success(f"{n} syllabus topics indexed.")
    if c2.button("Index all saved lectures"):
        lectures = db.list_lectures(sid)
        if not lectures:
            st.warning("No saved lectures. Use page 2 first.")
        else:
            with st.spinner("Indexing lectures..."):
                total = sum(vector_store.index_lecture(sid, lec) for lec in lectures)
            st.success(f"{total} lecture chunks indexed from {len(lectures)} lecture(s).")

    st.markdown("**Notes / textbook PDFs**")
    notes_files = st.file_uploader("Upload notes PDFs", type=["pdf"], accept_multiple_files=True, key="notes_pdfs")
    if notes_files and st.button("Index these PDFs"):
        for f in notes_files:
            path = save_upload(f, "notes")
            info = read_pdf(path)
            if info["scanned"]:
                st.error(f"{f.name}: looks scanned (no selectable text). Skipped.")
                continue
            with st.spinner(f"Indexing {f.name}..."):
                n = vector_store.index_pdf_pages(sid, f.name, info["pages"])
            db.add_material(sid, f.name, "notes", n)
            st.success(f"{f.name}: {n} chunks indexed.")

    materials = db.list_materials(sid)
    if materials:
        st.markdown("**Indexed notes**")
        st.dataframe(materials)

with tab_chat:
    key = f"chat_{sid}"
    history = st.session_state.setdefault(key, [])
    if vector_store.count(sid) == 0:
        st.info("Nothing is indexed yet. Open the 'Add / refresh material' tab first.")

    for message in history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            render_sources(message.get("sources"))

    question = st.chat_input("Type your doubt (Tamil or English)")
    if question:
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Searching your material..."):
                try:
                    result = answer_question(sid, question, history)
                except LLMError as error:
                    result = {"answer": f"⚠️ {error}", "sources": [], "found": False}
            st.markdown(result["answer"])
            render_sources(result["sources"])
        history.append({"role": "user", "content": question})
        history.append({"role": "assistant", "content": result["answer"], "sources": result["sources"]})

    if history and st.button("Clear chat"):
        st.session_state[key] = []
        st.rerun()