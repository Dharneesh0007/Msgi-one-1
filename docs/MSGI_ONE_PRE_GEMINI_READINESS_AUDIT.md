# MSGI One — Pre-Gemini Readiness Audit (Post-Audit Corrective Update)

**Audit Scope**: Post-audit verification of Phases 16–22 corrective implementation prior to enabling live Gemini. Zero modifications made to `MSGI-One-Staging` (`mwoteosgwhkbcuwrccii`).

---

## 1. Gemini Readiness & 16 Specialist Capabilities
- **Model Configuration**: Default `GEMINI_MODEL` updated to `gemini-3.8-flash` (verified against Google Gemini API documentation and `google-genai` `3.6.1`), configurable via `GEMINI_MODEL`. No silent model substitution on failure.
- **Provider Status**: `AIProvider.get_provider_status()` reports explicit `status: "unavailable"` when `AI_PROVIDER=gemini` without `GEMINI_API_KEY`, and `live_connectivity_verified: false` until an actual authenticated `generate_content` call succeeds.
- **16 Specialist Capabilities (`services/api/src/ai/capabilities.py`)**: All 16 capabilities are registered in `CAPABILITY_REGISTRY` with typed `CapabilityInput`/`CapabilityOutput`, `CapabilitySpec` (`allowed_roles`, `authorized_tools`, `max_items`, `system_instruction`), and PostgreSQL repository execution via `run_command_centre_async(..., db=db)`:
  1. `alumni_discovery` → `alumni_agent` (`AlumniRepository.search_directory`)
  2. `global_connect` → `global_connect_agent` (`GlobalRepository.get_aggregated_locations`, `list_chapters`)
  3. `career_recommendation` → `career_agent` (`JobsRepository.search_active_jobs`, `analyze_career_skill_gap_async`)
  4. `mentor_matching` → `mentorship_agent` (`MentorRepository.list_available_mentors`)
  5. `event_management` → `events_agent` (`EventsRepository.list_upcoming_events`)
  6. `collaboration` → `collaboration_agent` (`ExtendedRepository.list_projects`)
  7. `startup_ecosystem` → `startup_agent` (`ExtendedRepository.list_startups`)
  8. `learning_advisor` → `learning_agent` (`LearningRepository.list_by_skill_and_difficulty`)
  9. `community` → `community_agent` (`CommunityRepository.list_discoverable`)
  10. `giving_social_impact` → `impact_agent` (`ExtendedRepository.list_impact_programmes`)
  11. `institutional_intelligence` → `institutional_intelligence_agent` (`AdminRepository.list_pending_verifications`, `admin`/`faculty` RBAC)
  12. `trust_safety` → `trust_safety_agent` (injection/safety gate)
  13. `rag_knowledge` → `rag_knowledge_agent` (`rag_pipeline.build_grounded_context`, `retrieve_pgvector_alumni`)
  14. `recommendation` → `recommendation_agent` (cross-domain career + learning + mentorship)
  15. `analytics` → `analytics_agent` (role-scoped SQLAlchemy `count()` aggregates, `admin`/`faculty` RBAC)
  16. `notification` → `notification_agent` (`NotificationsRepository.get_user_notifications` scoped to `user.id`)
- **Production AI Guardrail (`services/api/src/core/config.py`)**: `validate_production_database_settings()` now rejects `AI_PROVIDER=deterministic` in `staging` and `production`, while preserving deterministic mode for `development`/offline tests.

---

## 2. Database Compatibility & pgvector
- **pgvector Retrieval (`services/api/src/ai/rag.py`, `supabase/migrations/20261128000002_pgvector_hnsw_index.sql`)**:
  - Added `retrieve_pgvector_alumni()` executing cosine similarity (`<=>`) on `public.alumni_profiles.embedding` (`vector(1536)`) with `user_roles` / `is_verified` permission filtering before context assembly.
  - Added prepared `HNSW` index migration (`idx_alumni_profiles_embedding_hnsw` using `vector_cosine_ops`, guarded by `pg_extension` check, **not** applied to staging).
  - On local Windows PostgreSQL 17.12 (where `pgvector` is absent), `is_pgvector_available()` returns `False` honestly without substituting `double precision[]`. Hosted Supabase validation is still required for `pgvector` operators and HNSW index execution.

---

## 3. Evidence Summary
- `services/api`: `python -m pytest tests/ -q` → **133 passed in 4.69s**
- `services/api` (offline `ENVIRONMENT=development`): `python -m src.ai.evaluation` → **15/15 Passed**
- `ruff check` on modified AI/config/router files → **All checks passed**
- Live Gemini API end-to-end → **Awaiting user `GEMINI_API_KEY` & authorization**
