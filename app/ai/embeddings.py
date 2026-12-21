"""Local embeddings with fastembed (ONNX Runtime, no PyTorch), loaded once and warmed up at startup.

Same all-MiniLM-L6-v2 weights as sentence-transformers, so stored vectors stay compatible.
"""

import logging
import threading
from functools import lru_cache

import numpy as np

from app.core.config import settings

log = logging.getLogger(__name__)


@lru_cache
def _model():
    from fastembed import TextEmbedding

    log.info("Loading embedding model %s ...", settings.EMBEDDING_MODEL)
    return TextEmbedding(settings.EMBEDDING_MODEL)


def _normalize(vectors) -> list[list[float]]:
    arr = np.asarray(list(vectors), dtype=np.float32)
    arr /= np.linalg.norm(arr, axis=1, keepdims=True)
    return arr.tolist()


def embed_texts(texts: list[str]) -> list[list[float]]:
    return _normalize(_model().embed(texts)) if texts else []


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]


def warm_up_in_background() -> None:
    """Load the model in a background thread."""
    threading.Thread(target=_model, daemon=True).start()
