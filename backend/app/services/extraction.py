"""File -> raw text. PDF (pdfplumber with PyMuPDF fallback), DOCX, TXT/MD."""
import io
import logging
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf as fitz  # PyMuPDF
import pdfplumber
from docx import Document

from app.core.errors import ExtractionError, FileTooLarge, UnsupportedFileType

log = logging.getLogger(__name__)

SUPPORTED = {".pdf", ".docx", ".txt", ".md"}
MIN_CHARS_PER_PAGE = 50  # below this we treat a PDF as scanned


@dataclass
class ExtractedDocument:
    text: str
    source_type: str
    pages: int = 1
    has_tables: bool = False
    is_scanned: bool = False
    warnings: list[str] = field(default_factory=list)


def extract(filename: str, data: bytes, max_bytes: int) -> ExtractedDocument:
    if len(data) > max_bytes:
        raise FileTooLarge(f"File exceeds {max_bytes // (1024 * 1024)} MB limit.")
    ext = Path(filename or "").suffix.lower()
    if ext not in SUPPORTED:
        raise UnsupportedFileType(
            f"'{ext or 'unknown'}' is not supported yet. Use: {', '.join(sorted(SUPPORTED))}."
        )
    try:
        if ext == ".pdf":
            return _from_pdf(data)
        if ext == ".docx":
            return _from_docx(data)
        return ExtractedDocument(text=data.decode("utf-8", errors="ignore"), source_type=ext[1:])
    except (UnsupportedFileType, FileTooLarge):
        raise
    except Exception as exc:  # corrupt files, encrypted PDFs, etc.
        log.exception("extraction failed")
        raise ExtractionError(f"Could not read this {ext} file: {exc}") from exc


def _from_pdf(data: bytes) -> ExtractedDocument:
    texts: list[str] = []
    has_tables = False
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        pages = len(pdf.pages)
        for page in pdf.pages:
            texts.append(page.extract_text() or "")
            has_tables = has_tables or bool(page.find_tables())

    warnings: list[str] = []
    # Multi-column layouts often interleave in pdfplumber; PyMuPDF's sorted blocks read better.
    plumber_text = "\n".join(texts)
    with fitz.open(stream=data, filetype="pdf") as doc:
        fitz_text = "\n".join(p.get_text("text", sort=True) for p in doc)
    text = fitz_text if len(fitz_text.strip()) > len(plumber_text.strip()) * 1.1 else plumber_text

    is_scanned = len(text.strip()) < MIN_CHARS_PER_PAGE * max(pages, 1)
    if is_scanned:
        warnings.append("This PDF looks scanned (little selectable text). OCR is not enabled yet.")
    if has_tables:
        warnings.append("Tables detected: some ATS parsers read tables poorly.")
    return ExtractedDocument(text, "pdf", pages, has_tables, is_scanned, warnings)


def _from_docx(data: bytes) -> ExtractedDocument:
    doc = Document(io.BytesIO(data))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells))
    warnings = ["Tables detected: some ATS parsers read tables poorly."] if doc.tables else []
    return ExtractedDocument("\n".join(parts), "docx", 1, bool(doc.tables), False, warnings)
