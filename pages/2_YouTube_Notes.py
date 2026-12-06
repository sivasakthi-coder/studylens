"""Phase 2 (+3): YouTube lecture -> notes with timestamps, mapped to your syllabus."""
import pandas as pd
import streamlit as st

from core import database as db
from core.llm_client import LLMError
from core.notes_generator import generate_notes
from core.topic_mapper import best_topics, topic_label
from core.ui_helpers import seconds_to_clock, setup_page, subject_selector, youtube_link
from core.youtube_transcript import TranscriptUnavailable, extract_video_id, get_transcript

try:  # Phase 3 module. The page still works without it.
    from core import whisper_stt
except Exception:
    whisper_stt = None

setup_page("YouTube Notes", "🎥")
st.title("🎥 YouTube Lecture → Notes + Timestamps")

subject = subject_selector()
if not subject:
    st.info("👈 Add a subject in the sidebar first.")
    st.stop()
sid = subject["id"]
topics = db.get_topics(sid)


def render_lecture(lecture, prefix):
    """Show notes, topic-wise revision timestamps and transcript of one saved lecture."""
    video_id = lecture["video_id"]
    sections = lecture["sections"]
    st.caption(f"Source: {lecture['source']} · language: {lecture['language']} · saved {lecture['created_at']}")

    jump = st.selectbox(
        "▶ Play from a section",
        range(len(sections)),
        format_func=lambda i: f"{seconds_to_clock(sections[i]['start'])}  {sections[i]['heading']}",
        key=f"{prefix}_jump_{lecture['id']}",
    )
    st.video(lecture["url"], start_time=int(sections[jump]["start"]))

    t_notes, t_rev, t_tr = st.tabs(["📝 Notes", "🔁 Revision by topic", "📜 Transcript"])
    with t_notes:
        for s in sections:
            link = youtube_link(video_id, s["start"])
            st.markdown(f"### {s['heading']}")
            st.markdown(
                f"[▶ {seconds_to_clock(s['start'])} – {seconds_to_clock(s['end'])}]({link}) · "
                f"Topic: **{s.get('topic_label', 'Not matched')}**"
            )
            st.markdown(s["notes"])
            st.divider()
        all_notes = "\n\n".join(f"## {s['heading']}\n\n{s['notes']}" for s in sections)
        st.download_button("⬇️ Download notes (Markdown)", all_notes, f"lecture_{video_id}_notes.md", key=f"{prefix}_dl_{lecture['id']}")
    with t_rev:
        st.write("Syllabus topic → exactly where it is explained in the video.")
        grouped = {}
        for s in sections:
            grouped.setdefault(s.get("topic_label", "Not matched"), []).append(s)
        for label, items in grouped.items():
            st.markdown(f"**{label}**")
            for s in items:
                link = youtube_link(video_id, s["start"])
                st.markdown(f"- [{seconds_to_clock(s['start'])} – {seconds_to_clock(s['end'])}]({link}) {s['heading']}")
    with t_tr:
        tr = pd.DataFrame(
            [{"time": seconds_to_clock(x["start"]), "text": x["text"]} for x in lecture["segments"]]
        )
        st.dataframe(tr)


tab_new, tab_saved = st.tabs(["➕ New lecture", "📚 Saved lectures"])

with tab_new:
    url = st.text_input("YouTube lecture link")
    c1, c2 = st.columns(2)
    lang_label = c1.selectbox("Notes language", ["English", "Tamil", "Both (English + Tamil)"])
    notes_lang = "Both" if lang_label.startswith("Both") else lang_label
    min_score = c2.slider("Topic match strictness", 0.0, 0.6, 0.25, 0.05)
    if not topics:
        st.warning("No syllabus topics saved yet. Notes will work, but topic mapping needs page 1 first.")

    if st.button("1️⃣ Get transcript"):
        st.session_state.pop("tx_error", None)
        video_id = extract_video_id(url)
        if not video_id:
            st.error("This does not look like a YouTube link.")
        else:
            with st.spinner("Fetching captions..."):
                try:
                    result = get_transcript(video_id)
                    result.update({"video_id": video_id, "url": url.strip()})
                    st.session_state["tx"] = result
                except TranscriptUnavailable as error:
                    st.session_state.pop("tx", None)
                    st.session_state["tx_error"] = {"message": str(error), "video_id": video_id, "url": url.strip()}

    err = st.session_state.get("tx_error")
    if err:
        st.warning(f"No captions: {err['message']}")
        if whisper_stt is None:
            st.info("Audio transcription (Whisper) is added in Phase 3.")
        else:
            st.markdown("**Transcribe the audio with Whisper instead** (good for Tamil lectures)")
            w1, w2 = st.columns(2)
            backend = w1.selectbox("Whisper backend", ["groq", "local"])
            audio_lang = w2.selectbox("Audio language", ["Tamil", "English", "Auto-detect"])
            st.caption("Tamil transcription can be less accurate than English. Check the transcript.")
            if st.button("🎙️ Transcribe audio"):
                code = {"Tamil": "ta", "English": "en", "Auto-detect": None}[audio_lang]
                with st.spinner("Downloading audio and transcribing... this can take several minutes"):
                    try:
                        result = whisper_stt.transcribe_url(err["url"], err["video_id"], backend, code)
                        result.update({"video_id": err["video_id"], "url": err["url"]})
                        st.session_state["tx"] = result
                        st.session_state.pop("tx_error", None)
                        st.rerun()
                    except whisper_stt.WhisperError as error:
                        st.error(str(error))

    tx = st.session_state.get("tx")
    if tx:
        minutes = tx["segments"][-1]["end"] / 60
        kind = "auto-generated" if tx["generated"] else "human-made"
        st.success(f"Transcript ready: {len(tx['segments'])} lines, about {minutes:.0f} min, {kind} ({tx['source']}).")
        if tx["generated"]:
            st.caption("Auto-generated text can have mistakes (especially Tamil and technical words).")
        if st.button("2️⃣ Generate notes"):
            bar = st.progress(0.0, text="Writing notes...")
            try:
                sections = generate_notes(
                    tx["segments"], notes_lang, progress=lambda d, t: bar.progress(d / t, text=f"Writing notes {d}/{t}")
                )
                matches = best_topics([f"{s['heading']}. {s['notes'][:400]}" for s in sections], topics, min_score)
                for s, m in zip(sections, matches):
                    s["topic_label"] = topic_label(m["topic"])
                    s["topic_score"] = round(m["score"], 2)
                lecture_id = db.save_lecture(
                    sid, tx["video_id"], tx["url"], tx["language"], tx["source"], sections, tx["segments"]
                )
                bar.empty()
                st.success("Notes saved. See the 'Saved lectures' tab or scroll down.")
                lecture = [l for l in db.list_lectures(sid) if l["id"] == lecture_id][0]
                render_lecture(lecture, 'new')
            except LLMError as error:
                bar.empty()
                st.error(str(error))

with tab_saved:
    lectures = db.list_lectures(sid)
    if not lectures:
        st.info("No saved lectures yet.")
    for lec in lectures:
        with st.expander(f"{lec['url']}  ·  {lec['created_at']}"):
            render_lecture(lec, 'saved')
            if st.button("🗑️ Delete this lecture", key=f"del_{lec['id']}"):
                db.delete_lecture(lec["id"])
                st.rerun()