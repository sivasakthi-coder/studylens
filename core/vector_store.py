"""Phase 4: ChromaDB storage so the doubt solver can search your syllabus, notes and lectures."""
import re

import chromadb

from core import config
from core.embeddings import embed

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    return _client


def _collection(subject_id):
    return _get_client().get_or_create_collection(
        name=f"studylens_{subject_id}", metadata={"hnsw:space": "cosine"}
    )


def chunk_text(text, size=900, overlap=150):
    """Split long text into overlapping pieces, cutting at sentence ends where possible."""
    text = re.sub(r"\s+", " ", text).strip()
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            cut = text.rfind(". ", start + size // 2, end)
            if cut != -1:
                end = cut + 1
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def add_chunks(subject_id, ids, texts, metadatas):
    """Store chunks (upsert). Metadata values must be str / int / float / bool."""
    if not texts:
        return 0
    clean = [{k: v for k, v in m.items() if v is not None} for m in metadatas]
    _collection(subject_id).upsert(
        ids=ids, documents=texts, embeddings=embed(texts).tolist(), metadatas=clean
    )
    return len(texts)


def delete_where(subject_id, where):
    try:
        _collection(subject_id).delete(where=where)
    except Exception:
        pass


def count(subject_id):
    return _collection(subject_id).count()


def search(subject_id, query, k=5):
    """Return [{"text", "meta", "similarity"}] sorted best first."""
    col = _collection(subject_id)
    total = col.count()
    if total == 0:
        return []
    result = col.query(query_embeddings=embed([query]).tolist(), n_results=min(k, total))
    hits = []
    for text, meta, dist in zip(result["documents"][0], result["metadatas"][0], result["distances"][0]):
        hits.append({"text": text, "meta": meta or {}, "similarity": 1.0 - float(dist)})
    return hits


# ---------------- indexing helpers ----------------
def index_syllabus(subject_id, topics):
    delete_where(subject_id, {"type": "syllabus"})
    ids = [f"syl-{t['id']}" for t in topics]
    texts = [f"{t['unit']}: {t['topic']}" for t in topics]
    metas = [{"type": "syllabus", "unit": t["unit"], "topic": t["topic"]} for t in topics]
    return add_chunks(subject_id, ids, texts, metas)


def index_lecture(subject_id, lecture):
    """Index transcript windows (type 'lecture') and generated notes (type 'notes')."""
    from core.notes_generator import build_windows

    lid = lecture["id"]
    delete_where(subject_id, {"lecture_id": lid})
    ids, texts, metas = [], [], []
    for i, w in enumerate(build_windows(lecture["segments"], 900)):
        ids.append(f"lec{lid}-t{i}")
        texts.append(w["text"])
        metas.append(
            {"type": "lecture", "lecture_id": lid, "video_id": lecture["video_id"],
             "start": float(w["start"]), "end": float(w["end"])}
        )
    for i, s in enumerate(lecture["sections"]):
        ids.append(f"lec{lid}-n{i}")
        texts.append(f"{s['heading']}\n{s['notes']}")
        metas.append(
            {"type": "notes", "lecture_id": lid, "video_id": lecture["video_id"],
             "start": float(s["start"]), "end": float(s["end"]), "topic": s.get("topic_label", "")}
        )
    return add_chunks(subject_id, ids, texts, metas)


def index_pdf_pages(subject_id, name, pages):
    """Index notes PDF page by page. Returns number of chunks."""
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    delete_where(subject_id, {"source": safe})
    ids, texts, metas = [], [], []
    for page_no, page_text in enumerate(pages, start=1):
        for j, piece in enumerate(chunk_text(page_text)):
            ids.append(f"mat-{safe}-{page_no}-{j}")
            texts.append(piece)
            metas.append({"type": "material", "source": safe, "name": name, "page": page_no})
    return add_chunks(subject_id, ids, texts, metas)