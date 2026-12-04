"""
routes/chat.py
Two endpoints consumed by the React frontend:

  POST /api/chat/upload   — ingest a document, return session_id
  POST /api/chat/message  — send a query (+ optional session_id), get an answer
"""

import logging
import uuid
from typing import Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, status
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from services.rag_service import ingest_document, answer_query, answer_query_with_web_search
from config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


def _sanitize_history(history: Optional[list[dict]]) -> list[dict]:
    """Accept only short user/assistant turns; never forward arbitrary fields."""
    safe = []
    for turn in (history or [])[-15:]:
        if not isinstance(turn, dict):
            continue
        role, content = turn.get("role"), turn.get("content")
        if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
            safe.append({"role": role, "content": content.strip()[:4000]})
    return safe


# ─── Request / Response models ────────────────────────────────────────────────

class MessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    session_id: Optional[str] = Field(default=None, max_length=64)
    history: Optional[list[dict]] = Field(default=None, max_length=30)
    use_web_search: bool = False         # when True, answer via live web search instead of RAG


class UploadResponse(BaseModel):
    session_id: str
    filename: str
    file_type: str
    num_chunks: int
    message: str


class MessageResponse(BaseModel):
    answer: str
    used_rag: bool
    used_web_search: bool = False
    sources: list = Field(default_factory=list)


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.post(
    "/upload",
    response_model=UploadResponse,
    summary="Upload a medical document for RAG ingestion",
)
async def upload_document(file: UploadFile = File(...)):
    """
    Accepts a PDF or image file, runs the full ingestion pipeline
    (parse → chunk → embed → upsert to Pinecone), and returns a
    session_id the client must send with every subsequent /message call.
    """
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No filename provided.",
        )

    # Validate file type early
    allowed_extensions = {".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp", ".txt"}
    ext = "." + file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(allowed_extensions))}",
        )

    try:
        file_bytes = await file.read(settings.MAX_UPLOAD_BYTES + 1)
        if len(file_bytes) > settings.MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail=f"File exceeds the {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit")
        result = await run_in_threadpool(ingest_document, filename=file.filename, file_bytes=file_bytes)
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))
    except Exception as e:
        logger.exception("Error during document ingestion: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Document processing failed. Please check the file and try again.",
        )

    return UploadResponse(
        session_id=result["session_id"],
        filename=result["filename"],
        file_type=result["file_type"],
        num_chunks=result["num_chunks"],
        message=(
            f"✅ Document '{result['filename']}' processed successfully. "
            f"{result['num_chunks']} chunks indexed. You can now ask questions about it."
        ),
    )


@router.post(
    "/message",
    response_model=MessageResponse,
    summary="Send a query and receive a RAG-powered answer",
)
async def send_message(request: MessageRequest):
    """
    Accepts a user message and an optional session_id (from a previous /upload).
    - If session_id is present:  retrieve relevant chunks → generate contextual answer.
    - If session_id is absent:   fall back to pure LLM (general medical Q&A).
    """
    if not request.message.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message cannot be empty.",
        )

    if request.session_id:
        try:
            uuid.UUID(request.session_id)
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="Invalid document session ID")

    try:
        history = _sanitize_history(request.history)
        if request.use_web_search:
            # ── Web search path ──────────────────────────────────────────────
            result = await run_in_threadpool(
                answer_query_with_web_search, query=request.message.strip(), history=history
            )
        else:
            # ── Existing RAG / pure LLM path ─────────────────────────────────
            result = await run_in_threadpool(
                answer_query, query=request.message.strip(), session_id=request.session_id, history=history
            )
    except Exception as e:
        logger.exception("Error generating response: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate a response. Please try again.",
        )

    return MessageResponse(
        answer=result["answer"],
        used_rag=result["used_rag"],
        used_web_search=result.get("used_web_search", False),
        sources=result.get("sources", []),
    )
