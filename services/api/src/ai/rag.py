"""
MSGI One — Permission-Aware Institutional RAG Pipeline
Pipeline: Document -> Validation -> Chunking -> Metadata Extraction ->
          Permission Filtering -> Context Assembly -> Source Citations.
Never invents institutional facts when no authorized documents exist.
"""

import hashlib
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List

_INJECTION_PATTERNS = (
    re.compile(r"(?i)\bignore\s+(all\s+)?(previous|prior|above)\s+instructions?\b"),
    re.compile(r"(?i)</?system>"),
    re.compile(r"(?i)\[/?inst\]"),
    re.compile(r"(?i)<<\s*/?sys\s*>>"),
)


def sanitize_untrusted_text(text: str) -> str:
    """Neutralize prompt-injection control sequences in retrieved document text."""
    cleaned = text
    for pattern in _INJECTION_PATTERNS:
        cleaned = pattern.sub("[sanitized-directive]", cleaned)
    return cleaned


@dataclass
class InstitutionalDocument:
    id: str
    title: str
    content: str
    source_uri: str
    allowed_roles: List[str] = field(default_factory=lambda: ["student", "alumni", "faculty", "recruiter", "admin"])
    visibility: str = "institutional"  # public | institutional | restricted


@dataclass
class DocumentChunk:
    chunk_id: str
    document_id: str
    title: str
    source_uri: str
    text: str
    allowed_roles: List[str]
    chunk_index: int


class InstitutionalRAGPipeline:
    """In-session / DB-backed permission-aware chunk store and retriever."""

    def __init__(self) -> None:
        self._chunks: Dict[str, DocumentChunk] = {}

    def ingest_document(self, doc: InstitutionalDocument, chunk_size: int = 400) -> List[DocumentChunk]:
        """Validate, deduplicate, and chunk an authorized institutional document."""
        if not doc.content or not doc.content.strip():
            raise ValueError("Document content cannot be empty.")

        text = doc.content.strip()
        created: List[DocumentChunk] = []
        for idx, start in enumerate(range(0, len(text), chunk_size)):
            segment = text[start : start + chunk_size].strip()
            if not segment:
                continue
            digest = hashlib.sha256(f"{doc.id}:{idx}:{segment}".encode()).hexdigest()[:16]
            chunk = DocumentChunk(
                chunk_id=f"{doc.id}-{digest}",
                document_id=doc.id,
                title=doc.title,
                source_uri=doc.source_uri,
                text=segment,
                allowed_roles=list(doc.allowed_roles),
                chunk_index=idx,
            )
            self._chunks[chunk.chunk_id] = chunk
            created.append(chunk)
        return created

    def retrieve(
        self,
        query: str,
        user_roles: List[str],
        top_k: int = 3,
    ) -> Dict[str, Any]:
        """Retrieve source-grounded chunks filtered strictly by user_roles before LLM exposure."""
        if not self._chunks:
            return {
                "grounded": False,
                "chunks": [],
                "message": "No authorized institutional documents are currently ingested.",
            }

        q_terms = {t.lower() for t in query.split() if len(t) > 2}
        scored: List[tuple[int, DocumentChunk]] = []
        for chunk in self._chunks.values():
            if not any(role in chunk.allowed_roles for role in user_roles):
                continue
            c_lower = f"{chunk.title} {chunk.text}".lower()
            score = sum(1 for term in q_terms if term in c_lower)
            if score > 0:
                scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        selected = [
            {
                "chunk_id": c.chunk_id,
                "document_id": c.document_id,
                "title": c.title,
                "source_uri": c.source_uri,
                "excerpt": sanitize_untrusted_text(c.text),
                "score": s,
            }
            for s, c in scored[:top_k]
        ]
        return {
            "grounded": len(selected) > 0,
            "chunks": selected,
            "message": None if selected else "No matching authorized document excerpts found.",
        }

    def build_grounded_context(
        self,
        query: str,
        user_roles: List[str],
        top_k: int = 3,
    ) -> Dict[str, Any]:
        """Assemble sanitized context with explicit source citations for Gemini synthesis."""
        res = self.retrieve(query=query, user_roles=user_roles, top_k=top_k)
        if not res["grounded"]:
            return {
                "grounded": False,
                "context_block": "",
                "citations": [],
                "message": res["message"],
            }
        lines: List[str] = []
        citations: List[Dict[str, Any]] = []
        for idx, ch in enumerate(res["chunks"], start=1):
            lines.append(f"[Source {idx}: {ch['title']} ({ch['source_uri']})]\n{ch['excerpt']}")
            citations.append({
                "index": idx,
                "chunk_id": ch["chunk_id"],
                "document_id": ch["document_id"],
                "title": ch["title"],
                "source_uri": ch["source_uri"],
            })
        return {
            "grounded": True,
            "context_block": "\n\n".join(lines),
            "citations": citations,
            "message": None,
        }

    async def hydrate_from_db(self, db: Any) -> int:
        """Load LearningResource rows from PostgreSQL into the permission-aware RAG index."""
        from sqlalchemy import select

        from src.db.models.ai import LearningResource

        rows = (await db.execute(select(LearningResource))).scalars().all()
        ingested = 0
        for row in rows:
            doc_id = f"lr-{row.resource_id}"
            if any(c.document_id == doc_id for c in self._chunks.values()):
                continue
            content = (
                f"Course: {row.title}. Provider: {row.provider}. "
                f"Target Skill: {row.target_skill}. Difficulty: {row.difficulty}. "
                f"Duration: {float(row.duration_hours)} hours. Rating: {float(row.rating)}."
            )
            self.ingest_document(
                InstitutionalDocument(
                    id=doc_id,
                    title=row.title,
                    content=content,
                    source_uri=row.url,
                    allowed_roles=["student", "alumni", "faculty", "recruiter", "admin"],
                    visibility="institutional",
                )
            )
            ingested += 1
        return ingested

    async def is_pgvector_available(self, db: Any) -> bool:
        """Check whether the pgvector extension is installed in the target PostgreSQL database."""
        from sqlalchemy import text

        if db.get_bind().dialect.name != "postgresql":
            return False
        res = await db.execute(text("SELECT 1 FROM pg_extension WHERE extname = 'vector'"))
        return res.scalar() is not None

    async def retrieve_pgvector_alumni(
        self,
        db: Any,
        query_embedding: List[float],
        user_roles: List[str],
        top_k: int = 3,
    ) -> Dict[str, Any]:
        """
        Provider-independent pgvector cosine-similarity retrieval over public.alumni_profiles.embedding.
        Enforces user_roles / verified-profile visibility BEFORE returning context to Gemini.
        Never substitutes double precision[] for pgvector operators.
        """
        if not await self.is_pgvector_available(db):
            return {
                "grounded": False,
                "pgvector_available": False,
                "chunks": [],
                "message": "pgvector extension is not installed in this PostgreSQL instance; hosted Supabase verification required.",
            }
        if len(query_embedding) != 1536:
            raise ValueError(f"Expected 1536-dimensional embedding for alumni_profiles.embedding, got {len(query_embedding)}.")

        from sqlalchemy import text

        vec_literal = "[" + ",".join(f"{float(v):.8f}" for v in query_embedding) + "]"
        is_privileged = any(r in ("admin", "faculty") for r in user_roles)
        sql = text(
            """
            SELECT ap.id::text AS profile_id,
                   u.first_name,
                   u.last_name,
                   ap.headline,
                   ap.current_company,
                   ap.current_title,
                   ap.industry,
                   1 - (ap.embedding <=> CAST(:qvec AS vector)) AS similarity
            FROM public.alumni_profiles ap
            JOIN public.users u ON u.id = ap.user_id
            WHERE ap.embedding IS NOT NULL
              AND (:is_priv OR u.is_verified = TRUE)
            ORDER BY ap.embedding <=> CAST(:qvec AS vector)
            LIMIT :top_k
            """
        )
        rows = (await db.execute(sql, {"qvec": vec_literal, "is_priv": is_privileged, "top_k": top_k})).mappings().all()
        chunks = [
            {
                "chunk_id": f"pgvec-alumni-{r['profile_id']}",
                "document_id": f"alumni-{r['profile_id']}",
                "title": f"{r['first_name']} {r['last_name']} — {r['current_title'] or 'Alumni'}",
                "source_uri": f"pgvector://public.alumni_profiles/{r['profile_id']}",
                "excerpt": sanitize_untrusted_text(
                    f"{r['headline'] or ''} | {r['current_company'] or ''} | {r['industry'] or ''}".strip(" |")
                ),
                "score": round(float(r["similarity"] or 0.0), 4),
            }
            for r in rows
        ]
        return {
            "grounded": len(chunks) > 0,
            "pgvector_available": True,
            "chunks": chunks,
            "message": None if chunks else "No matching pgvector alumni embeddings found.",
        }


rag_pipeline = InstitutionalRAGPipeline()
