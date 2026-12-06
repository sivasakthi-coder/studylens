"""Phase 5: topic-wise multiple-choice quiz."""
from core.answer_generator import NO_MATERIAL_BANNER, get_context
from core.llm_client import chat, extract_json, language_instruction, load_prompt


def _valid(item):
    try:
        options = item["options"]
        index = int(item["answer_index"])
        return (
            isinstance(item["question"], str)
            and isinstance(options, list)
            and len(options) == 4
            and len(set(map(str, options))) == 4
            and 0 <= index < 4
        )
    except (KeyError, TypeError, ValueError):
        return False


def generate_quiz(subject_id, topic, n=5, language="English"):
    """Return {"questions": [...], "has_material": bool, "banner": str}. Invalid items are dropped."""
    context, _sources = get_context(subject_id, topic, k=6)
    system = load_prompt("quiz_prompt").replace("{language_instruction}", language_instruction(language))
    user = f"Create {n} questions on: {topic}\n\nStudy material:\n{context or '(nothing found)'}"
    questions = []
    for _attempt in range(2):  # one retry if the JSON is broken
        reply = chat(system, user, temperature=0.4, max_tokens=2500)
        try:
            items = extract_json(reply)
            if isinstance(items, dict):
                items = [items]
            questions = [q for q in items if _valid(q)][:n]
        except (ValueError, TypeError):
            questions = []
        if questions:
            break
    return {"questions": questions, "has_material": bool(context), "banner": "" if context else NO_MATERIAL_BANNER}