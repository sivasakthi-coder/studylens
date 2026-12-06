"""Match free text (questions, lecture sections) to the closest syllabus topic."""
from core.embeddings import embed


def topic_text(topic):
    return f"{topic['unit']}: {topic['topic']}"


def best_topics(texts, topics, min_score=0.25):
    """For every text return {"topic": topic dict or None, "score": float}.

    If the best score is below min_score the topic is None ("not matched").
    """
    if not texts or not topics:
        return [{"topic": None, "score": 0.0} for _ in texts]
    text_vecs = embed(texts)
    topic_vecs = embed([topic_text(t) for t in topics])
    sims = text_vecs @ topic_vecs.T
    results = []
    for i in range(len(texts)):
        j = int(sims[i].argmax())
        score = float(sims[i, j])
        results.append({"topic": topics[j] if score >= min_score else None, "score": score})
    return results


def topic_label(topic):
    return f"{topic['unit']} | {topic['topic']}" if topic else "Not matched"