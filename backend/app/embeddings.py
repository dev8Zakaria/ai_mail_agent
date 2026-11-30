"""Embeddings multilingues. Si le modèle est indisponible, le code appelant se replie sur TF-IDF."""
import logging
from functools import lru_cache

import numpy as np

log = logging.getLogger(__name__)
MODEL = "intfloat/multilingual-e5-small"


@lru_cache(maxsize=1)
def _model():
    try:
        from sentence_transformers import SentenceTransformer
        try:  # d'abord le cache local : démarrage possible hors ligne
            return SentenceTransformer(MODEL, device="cpu", local_files_only=True)
        except Exception:
            return SentenceTransformer(MODEL, device="cpu")
    except Exception as e:
        log.warning("Embeddings indisponibles, repli sur TF-IDF : %s", e)
        return None


def available() -> bool:
    return _model() is not None


def encode(texts, prefix="query: ") -> np.ndarray:
    return _model().encode([prefix + t for t in texts], normalize_embeddings=True, show_progress_bar=False)
