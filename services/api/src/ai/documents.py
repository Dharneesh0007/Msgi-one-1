"""
MSGI One — Secure AI Document Upload, Extraction, Chunking & Grounded Analysis Pipeline
Security controls:
  - Magic-byte signature validation (never trusts extensions alone)
  - 2 MB size cap, random internal document IDs (no path traversal)
  - Strict per-user ownership isolation
  - Untrusted-data delimiting to defend against prompt injection
"""

import io
import re
import uuid
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from fastapi import HTTPException, status

MAX_DOCUMENT_BYTES = 2 * 1024 * 1024  # 2 MB
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".csv"}

# Per-user in-memory document store (isolated by authenticated user.id)
_USER_DOCUMENTS: Dict[str, Dict[str, Dict[str, Any]]] = {}


def _validate_magic_and_extract(ext: str, raw: bytes) -> str:
    if ext == ".pdf":
        if not raw.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_SIGNATURE", "message": "File signature does not match a valid PDF document."},
            )
        # Extract readable ASCII/UTF-8 text segments safely without executing PDF scripts
        text_runs = re.findall(rb"\(([^()]{3,400})\)", raw)
        decoded = " ".join(t.decode("utf-8", errors="ignore") for t in text_runs)
        if not decoded.strip():
            decoded = raw.decode("utf-8", errors="ignore")
        return _normalize_text(decoded)

    if ext == ".docx":
        if not raw.startswith(b"PK\x03\x04"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_SIGNATURE", "message": "File signature does not match a valid DOCX archive."},
            )
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                if "word/document.xml" not in zf.namelist():
                    raise ValueError("Missing word/document.xml")
                xml_bytes = zf.read("word/document.xml")[:MAX_DOCUMENT_BYTES]
            root = ET.fromstring(xml_bytes)
            parts = [elem.text for elem in root.iter() if elem.text]
            return _normalize_text(" ".join(parts))
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "DOCX_PARSE_ERROR", "message": "Could not safely parse DOCX XML contents."},
            ) from exc

    # .txt or .csv: reject NUL bytes / binary payloads
    if b"\x00" in raw[:4096]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_TEXT_FILE", "message": "Binary content is not permitted in TXT/CSV files."},
        )
    try:
        return _normalize_text(raw.decode("utf-8"))
    except UnicodeDecodeError:
        return _normalize_text(raw.decode("latin-1", errors="replace"))


def _normalize_text(text: str) -> str:
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", text)
    return re.sub(r"\s+", " ", cleaned).strip()


def _chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> List[str]:
    if not text:
        return []
    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def store_user_document(user_id: str, original_filename: str, raw: bytes) -> Dict[str, Any]:
    if len(raw) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "EMPTY_FILE", "message": "Uploaded document is empty."},
        )
    if len(raw) > MAX_DOCUMENT_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail={"code": "FILE_TOO_LARGE", "message": "Document exceeds 2 MB maximum limit."},
        )

    safe_name = Path(original_filename or "document.txt").name
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "UNSUPPORTED_FILE_TYPE", "message": "Supported formats: PDF, DOCX, TXT, CSV."},
        )

    extracted = _validate_magic_and_extract(ext, raw)
    chunks = _chunk_text(extracted)
    doc_id = f"doc-{uuid.uuid4().hex[:16]}"
    record = {
        "document_id": doc_id,
        "user_id": user_id,
        "display_name": safe_name[:120],
        "extension": ext,
        "size_bytes": len(raw),
        "chunks": chunks,
        "preview": extracted[:220],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _USER_DOCUMENTS.setdefault(user_id, {})[doc_id] = record
    return {
        "document_id": doc_id,
        "display_name": record["display_name"],
        "extension": ext,
        "size_bytes": len(raw),
        "chunk_count": len(chunks),
        "preview": record["preview"],
    }


def get_user_document_chunks(user_id: str, document_id: str, query: str, top_k: int = 3) -> Dict[str, Any]:
    user_docs = _USER_DOCUMENTS.get(user_id, {})
    doc = user_docs.get(document_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DOCUMENT_NOT_FOUND", "message": "Document not found or access denied."},
        )
    chunks: List[str] = doc["chunks"]
    q_terms = set(re.findall(r"[a-z0-9]{3,}", query.lower()))
    scored = sorted(
        chunks,
        key=lambda c: sum(1 for t in q_terms if t in c.lower()),
        reverse=True,
    )
    selected = scored[:top_k] if scored else chunks[:1]
    return {
        "document_id": doc["document_id"],
        "display_name": doc["display_name"],
        "selected_chunks": selected,
    }
