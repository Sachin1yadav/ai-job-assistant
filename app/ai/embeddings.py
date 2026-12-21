"""Local sentence-transformers embeddings (normalized), loaded once and warmed up at startup."""

import logging
import threading
from functools import lru_cache

from app.core.config import settings

log = logging.getLogger(__name__)


@lru_cache
def _model():
    # Lazy import: PyTorch is slow to load.
    from langchain_huggingface import HuggingFaceEmbeddings

    log.info("Loading embedding model %s ...", settings.EMBEDDING_MODEL)
    return HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL,
        encode_kwargs={"normalize_embeddings": True},
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    return _model().embed_documents(texts) if texts else []


def embed_query(text: str) -> list[float]:
    return _model().embed_query(text)


def warm_up_in_background() -> None:
    """Load the model in a background thread."""
    threading.Thread(target=_model, daemon=True).start()
