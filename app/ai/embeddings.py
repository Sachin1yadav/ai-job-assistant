"""Embeddings: turn text into a list of numbers that captures its meaning.

    "Built REST APIs with FastAPI"  ->  [0.12, -0.03, 0.88, ...]  (384 numbers)

Two texts with similar meaning get similar numbers, even with different words. We compare them
with "cosine similarity" (1.0 = same meaning, 0 = unrelated).

Model: all-MiniLM-L6-v2, a small, popular open-source model. It runs LOCALLY through
LangChain's HuggingFaceEmbeddings wrapper (sentence-transformers under the hood):
free, private (your resume never leaves the server), and no rate limits.
The first load takes a while (it imports PyTorch), so main.py warms it up at startup.
"""

import logging
import threading
from functools import lru_cache

from app.core.config import settings

log = logging.getLogger(__name__)


@lru_cache  # load the model once, keep it in memory
def _model():
    # Imported here, not at the top: it's heavy, and the app should start fast without it.
    from langchain_huggingface import HuggingFaceEmbeddings

    log.info("Loading embedding model %s ...", settings.EMBEDDING_MODEL)
    return HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL,
        encode_kwargs={"normalize_embeddings": True},  # length 1 -> cosine similarity = dot product
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    return _model().embed_documents(texts) if texts else []


def embed_query(text: str) -> list[float]:
    return _model().embed_query(text)


def warm_up_in_background() -> None:
    """Start loading the model in a background thread, so the first real request is fast."""
    threading.Thread(target=_model, daemon=True).start()
