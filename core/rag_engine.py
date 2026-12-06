"""Phase 4: answer a doubt using ONLY the student's own material (RAG)."""
import re

from core import config, vector_store
from core.llm_client import chat, language_instruction, load_prompt
from core.ui_helpers import seconds_to_clock, youtube_link

NOT_FOUND_TEXT = "🚫 **Out of syllabus / not found in your material.** Upload more notes or lectures, or rephrase the doubt."


def is_tamil(text):
    return bool(re.search(r"[\u0B80-\u0BFF]", text))


def describe_hit(hit):
    """Turn a search hit into a readable source label (+ video link if it is a lecture)."""
    meta = hit["meta"]
    kind = meta.get("type")
    link = None
    if kind == "syllabus":
        label = f"Syllabus – {meta.get('unit', '')}: {meta.get('topic', '')}"
    elif kind == "material":
        label = f"Notes – {meta.get('name', '')}, page {meta.get('page', '?')}"
    elif kind in ("lecture", "notes"):
        start, end = meta.get("start", 0), meta.get("end", 0)
        what = "Lecture notes" if kind == "notes" else "Lecture"
        label = f"{what} – {seconds_to_clock(start)} to {seconds_to_clock(end)}"
        if meta.get("topic"):
            label += f" ({meta['topic']})"
        if meta.get("video_id"):
            link = youtube_link(meta["video_id"], start)
    else:
        label = "Material"
    return label, link


def retrieve(subject_id, query, k=5, min_similarity=None):
    min_similarity = config.RELEVANCE_MIN if min_similarity is None else min_similarity
    return [h for h in vector_store.search(subject_id, query, k) if h["similarity"] >= min_similarity]


def answer_question(subject_id, question, history=None, k=5):
    """Return {"answer": str, "sources": [...], "found": bool}."""
    hits = retrieve(subject_id, question, k)
    if not hits:
        return {"answer": NOT_FOUND_TEXT, "sources": [], "found": False}

    sources, blocks = [], []
    for n, hit in enumerate(hits, start=1):
        label, link = describe_hit(hit)
        sources.append({"n": n, "label": label, "link": link, "similarity": hit["similarity"],
                        "snippet": hit["text"][:300]})
        blocks.append(f"[{n}] ({label})\n{hit['text']}")

    language = "Tamil" if is_tamil(question) else "English"
    system = load_prompt("rag_prompt").replace("{language_instruction}", language_instruction(language))
    context = "\n\n".join(blocks)
    recent = ""
    if history:
        lines = [f"{m['role']}: {m['content'][:300]}" for m in history[-4:]]
        recent = "Earlier conversation (for context only):\n" + "\n".join(lines) + "\n\n"
    user = f"{recent}Sources:\n{context}\n\nStudent question: {question}"

    reply = chat(system, user, temperature=0.1, max_tokens=1200)
    if "NOT_FOUND" in reply.upper() and len(reply) < 40:
        return {"answer": NOT_FOUND_TEXT, "sources": [], "found": False}
    return {"answer": reply, "sources": sources, "found": True}