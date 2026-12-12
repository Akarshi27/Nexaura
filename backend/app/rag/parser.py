"""Document validation, text extraction (PDF, DOCX, TXT, MD), and structure-preserving chunking."""

import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import fitz  # PyMuPDF
from docx import Document as DocxDocument

from app.core.config import get_settings
from app.core.errors import AppError


@dataclass
class ExtractedChunk:
    text: str
    section: Optional[str]
    page_number: Optional[int]
    chunk_index: int


SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    """Strip directory parts and unsafe characters from uploaded filenames."""
    base = Path(filename).name.strip()
    cleaned = SAFE_FILENAME_RE.sub("_", base)
    return cleaned or "uploaded_document"


def validate_upload(filename: str, content: bytes) -> str:
    """Validate file extension and size against configured limits. Returns normalized extension."""
    settings = get_settings()
    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_extensions_list:
        raise AppError(
            400,
            "UNSUPPORTED_FILE_TYPE",
            f"File type '{ext or 'unknown'}' is not supported. Allowed types: {', '.join(settings.allowed_extensions_list)}.",
        )
    if not content:
        raise AppError(400, "EMPTY_FILE", "Uploaded file is empty.")
    if len(content) > settings.max_upload_bytes:
        raise AppError(
            400,
            "FILE_TOO_LARGE",
            f"Uploaded file exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
        )
    return ext


def _chunk_text(
    text: str,
    chunk_size: int,
    overlap: int,
    section: Optional[str],
    page_number: Optional[int],
    start_index: int,
) -> List[ExtractedChunk]:
    cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [
            ExtractedChunk(
                text=cleaned,
                section=section,
                page_number=page_number,
                chunk_index=start_index,
            )
        ]

    chunks: List[ExtractedChunk] = []
    step = max(50, chunk_size - overlap)
    pos = 0
    idx = start_index
    while pos < len(cleaned):
        end = min(len(cleaned), pos + chunk_size)
        slice_text = cleaned[pos:end].strip()
        if slice_text:
            chunks.append(
                ExtractedChunk(
                    text=slice_text,
                    section=section,
                    page_number=page_number,
                    chunk_index=idx,
                )
            )
            idx += 1
        if end >= len(cleaned):
            break
        pos += step
    return chunks


def extract_and_chunk(filename: str, content: bytes) -> List[ExtractedChunk]:
    """Extract readable text and metadata chunks from PDF, DOCX, TXT, or Markdown."""
    settings = get_settings()
    ext = validate_upload(filename, content)
    chunk_size = settings.rag_chunk_size
    overlap = settings.rag_chunk_overlap
    chunks: List[ExtractedChunk] = []
    next_idx = 0

    try:
        if ext == ".pdf":
            doc = fitz.open(stream=content, filetype="pdf")
            for page_idx in range(len(doc)):
                page_text = doc[page_idx].get_text("text") or ""
                if page_text.strip():
                    page_chunks = _chunk_text(
                        page_text,
                        chunk_size,
                        overlap,
                        section=f"Page {page_idx + 1}",
                        page_number=page_idx + 1,
                        start_index=next_idx,
                    )
                    chunks.extend(page_chunks)
                    next_idx += len(page_chunks)
            doc.close()

        elif ext == ".docx":
            docx_doc = DocxDocument(io.BytesIO(content))
            current_section = "Document Body"
            buffer: List[str] = []
            for para in docx_doc.paragraphs:
                text = para.text.strip()
                if not text:
                    continue
                style_name = para.style.name.lower() if para.style and para.style.name else ""
                if "heading" in style_name:
                    if buffer:
                        built = _chunk_text("\n".join(buffer), chunk_size, overlap, current_section, None, next_idx)
                        chunks.extend(built)
                        next_idx += len(built)
                        buffer = []
                    current_section = text[:120]
                else:
                    buffer.append(text)
            if buffer:
                built = _chunk_text("\n".join(buffer), chunk_size, overlap, current_section, None, next_idx)
                chunks.extend(built)

        elif ext in {".md", ".txt"}:
            try:
                raw_text = content.decode("utf-8")
            except UnicodeDecodeError:
                raw_text = content.decode("latin-1")

            if ext == ".md":
                current_section = "Overview"
                buffer = []
                for line in raw_text.splitlines():
                    heading_match = re.match(r"^(#{1,4})\s+(.+)$", line.strip())
                    if heading_match:
                        if buffer:
                            built = _chunk_text("\n".join(buffer), chunk_size, overlap, current_section, None, next_idx)
                            chunks.extend(built)
                            next_idx += len(built)
                            buffer = []
                        current_section = heading_match.group(2).strip()[:120]
                    else:
                        buffer.append(line)
                if buffer:
                    built = _chunk_text("\n".join(buffer), chunk_size, overlap, current_section, None, next_idx)
                    chunks.extend(built)
            else:
                chunks.extend(_chunk_text(raw_text, chunk_size, overlap, "Text Content", None, 0))

    except AppError:
        raise
    except Exception as exc:
        raise AppError(
            400,
            "DOCUMENT_PARSE_ERROR",
            f"Unable to parse '{sanitize_filename(filename)}'. Please ensure the file is valid and unencrypted.",
        ) from exc

    if not chunks:
        raise AppError(
            400,
            "NO_READABLE_TEXT",
            f"No readable text could be extracted from '{sanitize_filename(filename)}'.",
        )
    return chunks
