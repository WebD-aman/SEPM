"""Cached sentence-transformer embedding model."""
import logging
import os
from functools import lru_cache
from typing import List

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

from config import settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_embedding_model():
    logger.info("Loading embedding model: %s", settings.EMBEDDING_MODEL)
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer(settings.EMBEDDING_MODEL)
        dimension = model.get_sentence_embedding_dimension()
        if dimension != settings.EMBEDDING_DIMENSION:
            raise RuntimeError(
                f"Embedding dimension mismatch: model={dimension}, configured={settings.EMBEDDING_DIMENSION}. "
                "Update EMBEDDING_DIMENSION or choose the matching model/index."
            )
        logger.info("Embedding model loaded (dimension=%s)", dimension)
        return model
    except ImportError as exc:
        raise RuntimeError("sentence-transformers is not installed") from exc


def embed_texts(texts: List[str]) -> List[List[float]]:
    if not texts:
        return []
    normalized = [str(text).strip() for text in texts]
    if any(not text for text in normalized):
        raise ValueError("Cannot embed empty text")
    vectors = get_embedding_model().encode(
        normalized, show_progress_bar=False, convert_to_numpy=True,
        normalize_embeddings=True, batch_size=32,
    )
    return vectors.tolist()


def embed_query(query: str) -> List[float]:
    if not query or not query.strip():
        raise ValueError("Query cannot be empty")
    return embed_texts([query.strip()])[0]
