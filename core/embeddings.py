"""Sentence embeddings (meaning vectors). The model downloads once, then works offline."""
from functools import lru_cache

import numpy as np

from core.config import EMBED_MODEL


@lru_cache(maxsize=1)
def get_model():
    from sentence_transformers import SentenceTransformer  # imported late: it is slow to import

    return SentenceTransformer(EMBED_MODEL)


def embed(texts):
    """Return an (n, d) numpy array of unit-length vectors, so dot product = cosine similarity."""
    texts = [str(t) for t in texts]
    if not texts:
        return np.zeros((0, 1))
    return get_model().encode(
        texts, normalize_embeddings=True, show_progress_bar=False, convert_to_numpy=True
    )