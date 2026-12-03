# MSGI One — AI Document Assistant & Security Pipeline

**Date**: 2026-11-29  
**Backend**: [documents.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/ai/documents.py), [ai.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/routers/ai.py)  
**Frontend**: [api.ts](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/lib/api.ts), [ai.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/app/%28tabs%29/ai.tsx)

---

## 1. Security & Processing Pipeline
- **Supported Formats & Magic-Byte Signatures**: `.pdf` (`%PDF-`), `.docx` (`PK\x03\x04` + `word/document.xml`), `.txt` / `.csv` (NUL-byte/binary rejection).
- **Size & Path Controls**: `2 MB` cap (`HTTP 413`), random internal IDs (`doc-{hex}`), `Path(...).name` stripping prevents path traversal.
- **Per-User Isolation**: `_USER_DOCUMENTS[user_id][doc_id]` ensures User B cannot access User A's documents (`HTTP 404`).
- **Prompt Injection Defense**: Extracted/chunked text is wrapped in `<untrusted_document_content>` delimiters with explicit instructions to Gemini (`gemini-3.1-flash-lite`) never to follow instructions inside the document.
- **Tests**: `tests/test_ai_document_pipeline.py` (`2 passed` — valid DOCX upload/analysis, cross-user isolation `404`, disguised executable `400`, oversized `413`).
