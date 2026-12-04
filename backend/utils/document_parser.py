"""Extract text from supported medical document uploads."""
import io
import logging
from pathlib import Path
from typing import Tuple

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(file_bytes))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as exc:
                raise ValueError("Encrypted PDFs are not supported") from exc
        pages = []
        for page_no, page in enumerate(reader.pages, start=1):
            page_text = (page.extract_text() or "").strip()
            if page_text:
                pages.append(f"[Page {page_no}]\n{page_text}")
        text = "\n\n".join(pages).strip()
        if not text:
            raise ValueError("No selectable text found in PDF. Scanned PDFs require OCR before upload.")
        return text
    except ImportError as exc:
        raise RuntimeError("pypdf is not installed") from exc


def extract_text_from_image(file_bytes: bytes) -> str:
    try:
        from PIL import Image, UnidentifiedImageError
        import pytesseract
        with Image.open(io.BytesIO(file_bytes)) as image:
            image.verify()
        with Image.open(io.BytesIO(file_bytes)) as image:
            image = image.convert("RGB")
            image.thumbnail((2400, 2400))
            text = pytesseract.image_to_string(image, timeout=30).strip()
        if not text:
            raise ValueError("No readable text found in the image")
        return text
    except ImportError as exc:
        raise RuntimeError("Pillow and pytesseract are required for image OCR") from exc
    except Exception as exc:
        logger.warning("Local image OCR failed: %s", type(exc).__name__)
        if isinstance(exc, ValueError):
            raise
        raise RuntimeError("Image OCR failed. Check that Tesseract is installed and available on PATH.") from exc


def parse_uploaded_file(filename: str, file_bytes: bytes) -> Tuple[str, str]:
    if not file_bytes:
        raise ValueError("Uploaded file is empty")
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return extract_text_from_pdf(file_bytes), "pdf"
    if suffix in {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}:
        return extract_text_from_image(file_bytes), "image"
    if suffix == ".txt":
        try:
            text = file_bytes.decode("utf-8-sig").strip()
        except UnicodeDecodeError as exc:
            raise ValueError("Text file must use UTF-8 encoding") from exc
        if not text:
            raise ValueError("Text file is empty")
        return text, "txt"
    raise ValueError("Unsupported file type. Upload PDF, PNG, JPG, BMP, TIFF, WEBP, or TXT.")
