"""Extract policy text locally; do not mix internal documents with official references."""

from io import BytesIO
from pathlib import Path
import re

MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_PAGES = 40
MAX_TEXT = 60_000


def extract_document(filename, raw):
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError("File exceeds 8 MB.")
    suffix = Path(filename).suffix.lower()
    if suffix == ".txt":
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as e:
            raise ValueError("TXT must be UTF-8.") from e
        pages = [{"page": 1, "text": text[:MAX_TEXT]}]
        truncated = len(text) > MAX_TEXT
    elif suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(raw))
        if reader.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported.")
        if len(reader.pages) > MAX_PAGES:
            raise ValueError("PDF exceeds 40 pages for this prototype.")
        pages = []
        remaining = MAX_TEXT
        truncated = False
        for i, p in enumerate(reader.pages, 1):
            text = p.extract_text() or ""
            if len(text) > remaining:
                truncated = True
            pages.append({"page": i, "text": text[:remaining]})
            remaining -= len(pages[-1]["text"])
    else:
        raise ValueError("Supported files: .pdf or UTF-8 .txt")
    if not any(p["text"].strip() for p in pages):
        raise ValueError("No selectable text found. Scanned PDFs require OCR first.")
    return {"filename": Path(filename).name, "pages": pages, "truncated": truncated}


def split_clauses(document, max_chars=1200):
    result = []
    for page in document["pages"]:
        parts = re.split(r"\n\s*\n|(?<=[.!؟؛])\s+(?=[^\d])", page["text"])
        for part in parts:
            part = " ".join(part.split()).strip()
            if len(part) < 12:
                continue
            if len(part) > max_chars:
                sentences = re.split(r"(?<=[.؛!?؟])\s+", part)
                buffer = ""
                for sentence in sentences:
                    if len(buffer) + len(sentence) > max_chars and buffer:
                        result.append({"page": page["page"], "text": buffer.strip()})
                        buffer = ""
                    buffer = (buffer + " " + sentence).strip()
                if buffer:
                    result.append({"page": page["page"], "text": buffer})
            else:
                result.append({"page": page["page"], "text": part})
    return result
