"""Transcript segments -> structured notes sections (one section per transcript window)."""
from core.llm_client import chat, language_instruction, load_prompt


def build_windows(segments, target_chars):
    """Group consecutive segments into windows of about target_chars characters."""
    windows = []
    current = None
    for seg in segments:
        if current is None:
            current = {"start": seg["start"], "end": seg["end"], "text": seg["text"]}
        else:
            current["end"] = seg["end"]
            current["text"] += " " + seg["text"]
        if len(current["text"]) >= target_chars:
            windows.append(current)
            current = None
    if current:
        windows.append(current)
    return windows


def _parse_reply(reply, number):
    heading = f"Section {number}"
    lines = reply.strip().splitlines()
    if lines and lines[0].strip().upper().startswith("TITLE:"):
        heading = lines[0].split(":", 1)[1].strip() or heading
        lines = lines[1:]
    return heading, "\n".join(lines).strip()


def generate_notes(segments, language="English", max_windows=12, progress=None):
    """Return a list of {"heading", "notes", "start", "end"}.

    max_windows keeps the number of LLM calls small so the free Groq limit is not hit.
    progress(done, total) is an optional callback for a progress bar.
    """
    total_chars = sum(len(s["text"]) for s in segments)
    target = max(3500, total_chars // max_windows + 1)
    windows = build_windows(segments, target)
    system = load_prompt("notes_prompt").replace("{language_instruction}", language_instruction(language))

    sections = []
    for i, window in enumerate(windows, start=1):
        user = f"Transcript part (from {int(window['start'])}s to {int(window['end'])}s):\n\n{window['text']}"
        reply = chat(system, user, temperature=0.2, max_tokens=1500)
        heading, notes = _parse_reply(reply, i)
        sections.append({"heading": heading, "notes": notes, "start": window["start"], "end": window["end"]})
        if progress:
            progress(i, len(windows))
    return sections