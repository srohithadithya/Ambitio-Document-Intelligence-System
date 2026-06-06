from __future__ import annotations

import re
from pathlib import Path

from .models import Evidence, ProcessedDocument


OCR_REPLACEMENTS = {
    "\u2013": "-",
    "\u2014": "-",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "0wner": "Owner",
    "0wners": "Owners",
    "Acre5": "Acres",
    "rnortgage": "mortgage",
}


def read_source(path: Path) -> tuple[str, list[tuple[int, str]]]:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        text = path.read_text(encoding="utf-8")
        return text, [(1, text)]
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("Install pypdf to extract PDF text: pip install pypdf") from exc
        reader = PdfReader(str(path))
        pages = [(i + 1, page.extract_text() or "") for i, page in enumerate(reader.pages)]
        return "\n\n".join(text for _, text in pages), pages
    raise ValueError(f"Unsupported input type: {path.suffix}")


def normalize_text(text: str) -> str:
    cleaned = text
    for bad, good in OCR_REPLACEMENTS.items():
        cleaned = cleaned.replace(bad, good)
    cleaned = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def uncertainty_flags(text: str) -> list[str]:
    flags: list[str] = []
    markers = ["illegible", "unclear", "[?]", "?", "smudged", "handwritten"]
    lowered = text.lower()
    for marker in markers:
        if marker in lowered:
            flags.append(f"Potentially unclear source marker: {marker}")
    return flags


def extract_structured_fields(text: str) -> dict[str, str | list[str]]:
    patterns = {
        "property": r"(?:Property|Premises|Parcel)\s*[:\-]\s*(.+)",
        "owner": r"(?:Owner|Grantor|Seller)\s*[:\-]\s*(.+)",
        "buyer": r"(?:Buyer|Grantee|Purchaser)\s*[:\-]\s*(.+)",
        "recording_date": r"(?:Recorded|Recording Date)\s*[:\-]\s*([A-Za-z0-9, ]+)",
        "instrument": r"(?:Instrument|Document Type)\s*[:\-]\s*(.+)",
        "consideration": r"(?:Consideration|Amount)\s*[:\-]\s*(.+)",
    }
    fields: dict[str, str | list[str]] = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            fields[key] = match.group(1).strip(" .")
    fields["uncertainty_flags"] = uncertainty_flags(text)
    return fields


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text.replace("\n", " "))
    return [part.strip() for part in parts if len(part.strip()) > 20]


def chunk_pages(doc_id: str, pages: list[tuple[int, str]]) -> list[Evidence]:
    chunks: list[Evidence] = []
    counter = 1
    prefix = "".join(part[:3] for part in doc_id.split("_"))[:12].upper()
    for page, text in pages:
        sentences = split_sentences(normalize_text(text))
        buffer: list[str] = []
        for sentence in sentences:
            buffer.append(sentence)
            if len(" ".join(buffer)) > 360:
                chunks.append(Evidence(f"{prefix}-{counter}", doc_id, page, " ".join(buffer)))
                counter += 1
                buffer = []
        if buffer:
            chunks.append(Evidence(f"{prefix}-{counter}", doc_id, page, " ".join(buffer)))
            counter += 1
    return chunks


def process_document(path: Path) -> ProcessedDocument:
    raw_text, raw_pages = read_source(path)
    clean_pages = [(page, normalize_text(text)) for page, text in raw_pages]
    clean_text = normalize_text(raw_text)
    doc_id = path.stem.replace(" ", "_").lower()
    return ProcessedDocument(
        doc_id=doc_id,
        source_path=str(path),
        raw_text=raw_text,
        clean_text=clean_text,
        structured=extract_structured_fields(clean_text),
        chunks=chunk_pages(doc_id, clean_pages),
    )
