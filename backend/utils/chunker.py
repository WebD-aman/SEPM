"""
utils/chunker.py
Splits extracted document text into overlapping chunks for embedding.
"""

import logging
from typing import List

logger = logging.getLogger(__name__)


def split_text_into_chunks(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> List[str]:
    """
    Split text into overlapping chunks using LangChain's RecursiveCharacterTextSplitter.

    Args:
        text:          Full document text.
        chunk_size:    Target size of each chunk in characters.
        chunk_overlap: Number of characters shared between consecutive chunks.

    Returns:
        List of text chunk strings.
    """
    if not text or not text.strip():
        return []
    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("Require chunk_size > 0 and 0 <= chunk_overlap < chunk_size")

    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", "! ", "? ", " ", ""],
            length_function=len,
            is_separator_regex=False,
        )
        chunks = splitter.split_text(text)
    except ImportError:
        # Lightweight fallback for minimal deployments and unit tests.
        source = text.strip()
        chunks = []
        start = 0
        while start < len(source):
            end = min(start + chunk_size, len(source))
            if end < len(source):
                boundary = max(source.rfind(sep, start, end) for sep in ("\n\n", "\n", ". ", " "))
                if boundary > start + chunk_size // 2:
                    end = boundary + (2 if source[boundary:boundary + 2] == ". " else 1)
            chunk = source[start:end].strip()
            if chunk:
                chunks.append(chunk)
            if end >= len(source):
                break
            start = max(start + 1, end - chunk_overlap)
    # Filter out empty / whitespace-only chunks
    chunks = [c.strip() for c in chunks if c.strip()]

    logger.info(
        "Split document into %d chunks (size=%d, overlap=%d)",
        len(chunks), chunk_size, chunk_overlap
    )
    return chunks
