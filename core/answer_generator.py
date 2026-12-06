"""Phase 5: 2-mark, 14-mark and simple answers (material first, general knowledge clearly marked)."""
from core import vector_store
from core.llm_client import chat, language_instruction, load_prompt
from core.rag_engine import describe_hit, retrieve

PROMPT_FILES = {"2mark": "answer_2mark_prompt", "14mark": "answer_14mark_prompt", "simple": "answer_simple_prompt"}
NO_MATERIAL_BANNER = (
    "⚠️ **Not found in your uploaded material.** This answer uses general knowledge "
    "(outside your material). Check it with your notes.\n\n"
)


def get_context(subject_id, query, k=6):
    """Return (context_text, sources). Empty if nothing relevant is indexed."""
    try:
        hits = retrieve(subject_id, query, k, min_similarity=0.25)
    except Exception:
        hits = []
    blocks, sources = [], []
    for n, hit in enumerate(hits, start=1):
        label, link = describe_hit(hit)
        sources.append({"n": n, "label": label, "link": link, "similarity": hit["similarity"],
                        "snippet": hit["text"][:300]})
        blocks.append(f"[{n}] ({label})\n{hit['text']}")
    return "\n\n".join(blocks), sources


def generate_answer(subject_id, query, kind="14mark", language="English"):
    """kind: '2mark' | '14mark' | 'simple'. language: 'English' | 'Tamil' | 'Both'."""
    context, sources = get_context(subject_id, query)
    system = load_prompt(PROMPT_FILES[kind]).replace("{language_instruction}", language_instruction(language))
    user = f"Question / topic: {query}\n\nStudy material from the student's own uploads:\n{context or '(nothing found)'}"
    text = chat(system, user, temperature=0.3, max_tokens=2800 if kind == "14mark" else 1200)
    has_material = bool(context)
    if not has_material:
        text = NO_MATERIAL_BANNER + text
    return {"text": text, "sources": sources, "has_material": has_material}