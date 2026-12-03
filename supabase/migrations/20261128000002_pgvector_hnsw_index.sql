-- ====================================================================
-- MSGI One — pgvector HNSW Similarity Index (Prepared Migration)
-- STATUS: PREPARED — DO NOT APPLY TO STAGING WITHOUT EXPLICIT APPROVAL
-- Evaluates alumni_profiles.embedding (vector(1536)) for cosine similarity (<=>).
-- Guarded so databases without pgvector skip index creation safely.
-- ====================================================================

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector') THEN
        CREATE INDEX IF NOT EXISTS idx_alumni_profiles_embedding_hnsw
            ON public.alumni_profiles
            USING hnsw (embedding vector_cosine_ops)
            WITH (m = 16, ef_construction = 64);
    END IF;
END
$$;
