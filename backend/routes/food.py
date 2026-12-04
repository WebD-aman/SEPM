from config import settings
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from typing import Dict, Any, Optional
import logging
from starlette.concurrency import run_in_threadpool
from services.food_service import check_food_safety
from utils.document_parser import parse_uploaded_file

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/safety", response_model=Dict[str, Any])
async def check_food_endpoint(
    food_text: str = Form(""),
    disease: str = Form(""),
    symptoms: str = Form(""),
    allergies: str = Form("None"),
    food_image: Optional[UploadFile] = File(None),
    med_report: Optional[UploadFile] = File(None)
):
    
    if not food_text and not food_image:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Food name/description or an image of the food is required."
        )

    # Parse optional medical report text
    report_text = ""
    if med_report and med_report.filename:
        try:
            report_bytes = await med_report.read(settings.MAX_UPLOAD_BYTES + 1)
            if len(report_bytes) > settings.MAX_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Uploaded file exceeds the configured size limit")
            report_text, _ = await run_in_threadpool(parse_uploaded_file, med_report.filename, report_bytes)
            logger.info(f"Successfully extracted {len(report_text)} chars from {med_report.filename}")
        except HTTPException:
            raise
        except Exception as e:
            logger.warning(f"Failed to parse optional medical report for food safety: {e}")
            report_text = "Parsing failed, report ignored."

    # Read the food image bytes if provided
    food_bytes = None
    if food_image and food_image.filename:
        food_bytes = await food_image.read(settings.MAX_UPLOAD_BYTES + 1)
        if len(food_bytes) > settings.MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Uploaded file exceeds the configured size limit")

    try:
        result = await run_in_threadpool(
            check_food_safety,
            food_text=food_text,
            disease=disease,
            symptoms=symptoms,
            allergies=allergies,
            report_text=report_text,
            file_bytes=food_bytes
        )
        return result
    except Exception as e:
        logger.exception("Error during food safety check")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="The requested analysis could not be completed. Please try again."
        )

from pydantic import BaseModel

class SuggestionRequest(BaseModel):
    field_type: str
    partial_text: str

def _generate_suggestions(field_type: str, partial_text: str) -> dict:
    import json
    from groq import Groq
    settings.require_groq()
    client = Groq(api_key=settings.GROQ_API_KEY)
    prompt = f"""
You are a medical autocomplete assistant.
Field category: {field_type!r}
Typed prefix: {partial_text!r}
Return 6 concise completions that begin with the typed prefix and belong only to the requested category.
Return only JSON: {{"suggestions": ["..."]}}
"""
    completion = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": "Return valid JSON only."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        max_tokens=180,
    )
    payload = json.loads(completion.choices[0].message.content or "{}")
    suggestions = payload.get("suggestions", [])
    if not isinstance(suggestions, list):
        return {"suggestions": []}
    prefix = partial_text.casefold()
    cleaned = [
        item.strip() for item in suggestions
        if isinstance(item, str) and item.strip().casefold().startswith(prefix)
    ]
    return {"suggestions": cleaned[:8]}


@router.post("/suggest")
async def suggest_endpoint(request: SuggestionRequest):
    field_type = request.field_type.strip()[:80]
    partial_text = request.partial_text.strip()[:100]
    if len(partial_text) < 2 or not field_type:
        return {"suggestions": []}
    try:
        return await run_in_threadpool(_generate_suggestions, field_type, partial_text)
    except Exception:
        logger.exception("Autocomplete generation failed")
        return {"suggestions": []}
