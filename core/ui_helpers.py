"""Small Streamlit helpers shared by every page."""
import streamlit as st

from core import database as db


def setup_page(title, icon="🔍"):
    """Must be the first Streamlit call on every page."""
    st.set_page_config(page_title=f"{title} · StudyLens", page_icon=icon, layout="wide")


def subject_selector():
    """Sidebar subject picker. Returns {"id", "name"} or None when no subject exists yet."""
    subjects = db.list_subjects()
    with st.sidebar:
        st.markdown("### 📚 Subject")
        if subjects:
            ids = [s["id"] for s in subjects]
            names = {s["id"]: s["name"] for s in subjects}
            current = st.session_state.get("subject_id")
            index = ids.index(current) if current in ids else 0
            chosen = st.selectbox("Select subject", ids, index=index, format_func=lambda i: names[i])
            st.session_state["subject_id"] = chosen
        with st.expander("➕ Add new subject", expanded=not subjects):
            new_name = st.text_input("Subject name", key="new_subject_name")
            if st.button("Add subject"):
                if new_name.strip():
                    st.session_state["subject_id"] = db.add_subject(new_name.strip())
                    st.rerun()
                else:
                    st.warning("Type a subject name first.")
    if not subjects:
        return None
    chosen = st.session_state["subject_id"]
    return {"id": chosen, "name": names[chosen]}


def seconds_to_clock(seconds):
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def youtube_link(video_id, seconds):
    return f"https://www.youtube.com/watch?v={video_id}&t={int(seconds)}s"


def render_sources(sources):
    """Show the sources used for an answer (Unit/Topic, notes page, lecture timestamp)."""
    if not sources:
        return
    with st.expander(f"📎 Sources ({len(sources)})"):
        for s in sources:
            line = f"**[{s['n']}] {s['label']}** · match {s['similarity']:.0%}"
            if s.get("link"):
                line += f" · [▶ open video]({s['link']})"
            st.markdown(line)
            st.caption(s["snippet"])