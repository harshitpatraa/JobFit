"""Orchestrates extract -> clean -> parse -> score. Pure/sync so it can run in a worker."""
from app.ats.scorer import score_resume
from app.core.errors import EmptyDocument
from app.nlp.cleaning import clean_text
from app.nlp.parser import parse_resume
from app.schemas.resume import AnalysisResponse, DocumentMeta, ParseResponse
from app.services.extraction import extract


def _prepare(filename: str, data: bytes, max_bytes: int):
    doc = extract(filename, data, max_bytes)
    cleaned = clean_text(doc.text)
    if len(cleaned.text.strip()) < 30:
        hint = " It looks scanned; OCR support is planned." if doc.is_scanned else ""
        raise EmptyDocument("No readable text found in this file." + hint)
    meta = DocumentMeta(filename=filename, source_type=doc.source_type, pages=doc.pages,
                        has_tables=doc.has_tables, is_scanned=doc.is_scanned, warnings=doc.warnings)
    return doc, cleaned, meta, parse_resume(cleaned.text)


def parse_bytes(filename: str, data: bytes, max_bytes: int) -> ParseResponse:
    _, _, meta, parsed = _prepare(filename, data, max_bytes)
    return ParseResponse(document=meta, parsed=parsed)


def analyze_bytes(filename: str, data: bytes, max_bytes: int) -> AnalysisResponse:
    doc, cleaned, meta, parsed = _prepare(filename, data, max_bytes)
    ats = score_resume(parsed, doc, cleaned.text, cleaned.bullet_markers)
    return AnalysisResponse(document=meta, parsed=parsed, ats=ats)


def match_bytes(filename: str, data: bytes, jd_text: str, max_bytes: int, embedder):
    from app.services.matching import match_resume

    _, cleaned, _, parsed = _prepare(filename, data, max_bytes)
    return parsed, match_resume(parsed, cleaned.text, jd_text, embedder)


def load_resume(filename: str, data: bytes, max_bytes: int):
    """Public entry: returns (ExtractedDocument, CleanResult, DocumentMeta, ParsedResume)."""
    return _prepare(filename, data, max_bytes)
