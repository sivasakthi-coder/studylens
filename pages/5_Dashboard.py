"""Phase 6: dashboard - everything for one subject at a glance."""
import pandas as pd
import streamlit as st

from core import database as db
from core.importance import data_quality, topic_frequency
from core.llm_client import LLMError
from core.ui_helpers import render_sources, seconds_to_clock, setup_page, subject_selector

setup_page("Dashboard", "📊")
st.title("📊 Dashboard")

subject = subject_selector()
if not subject:
    st.info("👈 Add a subject in the sidebar first.")
    st.stop()
sid = subject["id"]
st.subheader(subject["name"])

topics = db.get_topics(sid)
papers = db.list_papers(sid)
joined = pd.DataFrame(db.get_questions_joined(sid))
lectures = db.list_lectures(sid)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Topics", len(topics))
m2.metric("Papers", len(papers))
m3.metric("Questions", 0 if joined.empty else len(joined))
m4.metric("Lectures", len(lectures))

st.markdown("### 🔥 Top important topics")
if joined.empty:
    st.info("Upload question papers on page 1 to see this.")
else:
    for warning in data_quality(joined):
        st.warning(warning)
    freq = topic_frequency(joined)
    if freq.empty:
        st.info("Run the mapping on page 1 (tab 3).")
    else:
        st.dataframe(freq.head(5)[["rank", "unit", "topic", "papers", "years", "priority"]])

st.markdown("### 🎥 Recent lectures")
if not lectures:
    st.info("No lectures yet. Use page 2.")
for lec in lectures[:3]:
    first = lec["sections"][0]["heading"] if lec["sections"] else "-"
    length = seconds_to_clock(lec["segments"][-1]["end"]) if lec["segments"] else "-"
    st.markdown(f"- [{lec['url']}]({lec['url']}) · {length} · first section: *{first}*")

st.markdown("### 💬 Quick doubt")
quick = st.text_input("Ask a doubt (answered only from your material)", key="quick_doubt")
if quick:
    try:
        from core.rag_engine import answer_question

        with st.spinner("Searching..."):
            result = answer_question(sid, quick)
        st.markdown(result["answer"])
        render_sources(result["sources"])
    except LLMError as error:
        st.error(str(error))
    except Exception as error:
        st.error(f"Could not answer: {error}. Index your material on the Doubt Solver page first.")